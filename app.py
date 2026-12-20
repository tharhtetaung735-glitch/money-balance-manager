import os
import threading
from datetime import date, datetime
from pathlib import Path

from flask import Flask, abort, flash, redirect, render_template, request, url_for
from flask_wtf.csrf import CSRFProtect

from database import close_db, get_db, init_db
from forms import TransactionForm

BASE_DIR = Path(__file__).resolve().parent


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=BASE_DIR / "money_balance.db",
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-me"),
    )
    if test_config:
        app.config.update(test_config)

    CSRFProtect(app)
    app.teardown_appcontext(close_db)
    database_init_lock = threading.Lock()

    @app.before_request
    def initialize_database():
        if not app.extensions.get("database_initialized"):
            with database_init_lock:
                if not app.extensions.get("database_initialized"):
                    init_db()
                    app.extensions["database_initialized"] = True

    @app.template_filter("money")
    def format_money(amount):
        return f"{amount:,.0f} Ks"

    @app.get("/")
    def dashboard():
        selected_month = _selected_month()
        start = selected_month.replace(day=1)
        next_month = (
            date(start.year + 1, 1, 1)
            if start.month == 12
            else date(start.year, start.month + 1, 1)
        )
        db = get_db()
        balance = _calculate_balance(db)
        monthly = db.execute(
            """
            SELECT
                COALESCE(SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END), 0) AS income,
                COALESCE(SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END), 0) AS expenses
            FROM transactions
            WHERE transaction_date >= ? AND transaction_date < ?
            """,
            (start.isoformat(), next_month.isoformat()),
        ).fetchone()
        recent_transactions = db.execute(
            """
            SELECT * FROM transactions
            ORDER BY transaction_date DESC, id DESC
            LIMIT 5
            """
        ).fetchall()
        return render_template(
            "dashboard.html",
            balance=balance,
            monthly_income=monthly["income"],
            monthly_expenses=monthly["expenses"],
            monthly_net=monthly["income"] - monthly["expenses"],
            selected_month=selected_month.strftime("%Y-%m"),
            month_label=selected_month.strftime("%B %Y"),
            recent_transactions=recent_transactions,
        )

    @app.get("/transactions")
    def transactions():
        transaction_type = request.args.get("type", "")
        if transaction_type not in ("", "income", "expense"):
            transaction_type = ""
        category = request.args.get("category", "").strip()
        query = "SELECT * FROM transactions WHERE 1 = 1"
        parameters = []
        if transaction_type:
            query += " AND type = ?"
            parameters.append(transaction_type)
        if category:
            query += " AND category = ?"
            parameters.append(category)
        query += " ORDER BY transaction_date DESC, id DESC"

        db = get_db()
        rows = db.execute(query, parameters).fetchall()
        categories = db.execute(
            "SELECT DISTINCT category FROM transactions ORDER BY category"
        ).fetchall()
        return render_template(
            "transactions.html",
            transactions=rows,
            categories=[row["category"] for row in categories],
            selected_type=transaction_type,
            selected_category=category,
        )

    @app.route("/transactions/new", methods=["GET", "POST"])
    def new_transaction():
        form = TransactionForm()
        if form.validate_on_submit() and _insert_or_update_transaction(form):
            flash("Transaction added.", "success")
            return redirect(url_for("transactions"))
        return render_template(
            "transaction_form.html",
            form=form,
            page_title="Add transaction",
        )

    @app.route("/transactions/<int:transaction_id>/edit", methods=["GET", "POST"])
    def edit_transaction(transaction_id):
        transaction = _get_transaction(transaction_id)
        if request.method == "GET":
            form_data = dict(transaction)
            form_data["transaction_date"] = date.fromisoformat(
                transaction["transaction_date"]
            )
            form = TransactionForm(data=form_data)
        else:
            form = TransactionForm()
        if form.validate_on_submit() and _insert_or_update_transaction(
            form, transaction_id, transaction
        ):
            flash("Transaction updated.", "success")
            return redirect(url_for("transactions"))
        return render_template(
            "transaction_form.html",
            form=form,
            page_title="Edit transaction",
        )

    @app.post("/transactions/<int:transaction_id>/delete")
    def delete_transaction(transaction_id):
        transaction = _get_transaction(transaction_id)
        balance_without_transaction = _calculate_balance(get_db()) - _signed_amount(
            transaction["type"], transaction["amount"]
        )
        if balance_without_transaction < 0:
            flash(
                "This transaction cannot be deleted because it would make your balance negative.",
                "error",
            )
        else:
            get_db().execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))
            get_db().commit()
            flash("Transaction deleted.", "success")
        return redirect(url_for("transactions"))

    return app


def _selected_month():
    raw_month = request.args.get("month", "")
    if raw_month:
        try:
            return datetime.strptime(raw_month, "%Y-%m").date().replace(day=1)
        except ValueError:
            flash("That month is invalid. Showing the current month instead.", "error")
    return date.today().replace(day=1)


def _calculate_balance(db):
    row = db.execute(
        """
        SELECT COALESCE(SUM(
            CASE WHEN type = 'income' THEN amount ELSE -amount END
        ), 0) AS balance
        FROM transactions
        """
    ).fetchone()
    opening_balance = db.execute(
        "SELECT value FROM app_meta WHERE key = 'opening_balance'"
    ).fetchone()
    return row["balance"] + (int(opening_balance["value"]) if opening_balance else 0)


def _signed_amount(transaction_type, amount):
    return amount if transaction_type == "income" else -amount


def _get_transaction(transaction_id):
    transaction = (
        get_db()
        .execute("SELECT * FROM transactions WHERE id = ?", (transaction_id,))
        .fetchone()
    )
    if transaction is None:
        abort(404)
    return transaction


def _insert_or_update_transaction(form, transaction_id=None, existing=None):
    db = get_db()
    balance_without_transaction = _calculate_balance(db)
    if existing is not None:
        balance_without_transaction -= _signed_amount(
            existing["type"], existing["amount"]
        )
    new_balance = balance_without_transaction + _signed_amount(
        form.type.data, form.amount.data
    )
    if new_balance < 0:
        form.amount.errors.append("This change would make your balance negative.")
        return False

    values = (
        form.type.data,
        form.amount.data,
        form.category.data.strip(),
        form.transaction_date.data.isoformat(),
        (form.note.data or "").strip(),
    )
    if transaction_id is None:
        db.execute(
            """
            INSERT INTO transactions (type, amount, category, transaction_date, note)
            VALUES (?, ?, ?, ?, ?)
            """,
            values,
        )
    else:
        db.execute(
            """
            UPDATE transactions
            SET type = ?, amount = ?, category = ?, transaction_date = ?, note = ?
            WHERE id = ?
            """,
            (*values, transaction_id),
        )
    db.commit()
    return True


app = create_app()


if __name__ == "__main__":
    app.run()
