import os
import re
import tempfile
import unittest
from datetime import date
from pathlib import Path

from app import create_app


class MoneyBalanceAppTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "test.db"
        self.app = create_app(
            {
                "TESTING": True,
                "DATABASE": self.database_path,
                "SECRET_KEY": os.urandom(16).hex(),
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _csrf_token(self, path):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        match = re.search(rb'name="csrf_token"[^>]*value="([^"]+)"', response.data)
        self.assertIsNotNone(match, "The form should include its CSRF token.")
        return match.group(1).decode()

    def _post_transaction(self, **overrides):
        data = {
            "csrf_token": self._csrf_token("/transactions/new"),
            "type": "income",
            "amount": "10000",
            "category": "Salary",
            "transaction_date": "2026-12-01",
            "note": "",
        }
        data.update(overrides)
        return self.client.post("/transactions/new", data=data, follow_redirects=True)

    def test_dashboard_shows_balance_and_monthly_totals(self):
        self._post_transaction()
        self._post_transaction(
            type="expense",
            amount="2500",
            category="Food",
            transaction_date="2026-12-05",
        )

        response = self.client.get("/?month=2026-12")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"7,500 Ks", response.data)
        self.assertIn(b"10,000 Ks", response.data)
        self.assertIn(b"2,500 Ks", response.data)

    def test_expense_cannot_exceed_available_balance(self):
        response = self._post_transaction(
            type="expense",
            amount="1",
            category="Food",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"would make your balance negative", response.data)
        dashboard = self.client.get("/")
        self.assertIn(b"0 Ks", dashboard.data)

    def test_amount_must_fit_in_sqlite_integer_range(self):
        response = self._post_transaction(amount="9223372036854775808")

        self.assertIn(b"between 1 and 9,223,372,036,854,775,807 Ks", response.data)

    def test_transaction_crud_and_filters(self):
        self._post_transaction()
        expense_response = self._post_transaction(
            type="expense",
            amount="2500",
            category="Food",
            transaction_date="2026-12-05",
        )
        self.assertIn(b"Transaction added.", expense_response.data)

        filtered = self.client.get("/transactions?type=expense&category=Food")
        self.assertIn(b"Food", filtered.data)
        self.assertNotIn(b'transaction-category">Salary', filtered.data)

        with self.app.app_context():
            from database import get_db

            transaction = (
                get_db()
                .execute("SELECT id FROM transactions WHERE category = 'Food'")
                .fetchone()
            )
            transaction_id = transaction["id"]

        edit_token = self._csrf_token(f"/transactions/{transaction_id}/edit")
        blocked_edit = self.client.post(
            f"/transactions/{transaction_id}/edit",
            data={
                "csrf_token": edit_token,
                "type": "expense",
                "amount": "20000",
                "category": "Food",
                "transaction_date": "2026-12-05",
                "note": "",
            },
        )
        self.assertIn(b"would make your balance negative", blocked_edit.data)

        edited = self.client.post(
            f"/transactions/{transaction_id}/edit",
            data={
                "csrf_token": edit_token,
                "type": "expense",
                "amount": "2000",
                "category": "Groceries",
                "transaction_date": "2026-12-05",
                "note": "Weekly shop",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Transaction updated.", edited.data)
        self.assertIn(b"Groceries", edited.data)

        delete_token = self._csrf_token("/transactions")
        deleted = self.client.post(
            f"/transactions/{transaction_id}/delete",
            data={"csrf_token": delete_token},
            follow_redirects=True,
        )
        self.assertIn(b"Transaction deleted.", deleted.data)
        self.assertNotIn(b"Groceries", deleted.data)

    def test_income_cannot_be_deleted_if_it_would_make_balance_negative(self):
        self._post_transaction(amount="1000")
        self._post_transaction(
            type="expense",
            amount="800",
            category="Food",
        )
        page = self.client.get("/transactions")
        token = (
            re.search(rb'name="csrf_token"[^>]*value="([^"]+)"', page.data)
            .group(1)
            .decode()
        )

        with self.app.app_context():
            from database import get_db

            income_id = (
                get_db()
                .execute("SELECT id FROM transactions WHERE type = 'income'")
                .fetchone()["id"]
            )

        response = self.client.post(
            f"/transactions/{income_id}/delete",
            data={"csrf_token": token},
            follow_redirects=True,
        )

        self.assertIn(b"would make your balance negative", response.data)
        with self.app.app_context():
            from database import get_db

            count = (
                get_db()
                .execute("SELECT COUNT(*) AS count FROM transactions")
                .fetchone()["count"]
            )
        self.assertEqual(count, 2)

    def test_state_changing_request_requires_csrf_token(self):
        response = self.client.post(
            "/transactions/new",
            data={
                "type": "income",
                "amount": "1000",
                "category": "Salary",
                "transaction_date": "2026-12-01",
            },
        )

        self.assertEqual(response.status_code, 400)

    def test_missing_transaction_routes_return_404(self):
        edit_response = self.client.get("/transactions/999999/edit")
        self.assertEqual(edit_response.status_code, 404)

        delete_token = self._csrf_token("/transactions/new")
        delete_response = self.client.post(
            "/transactions/999999/delete",
            data={"csrf_token": delete_token},
        )
        self.assertEqual(delete_response.status_code, 404)

    def test_opening_balance_metadata_is_added_to_dashboard_balance(self):
        self.client.get("/")

        with self.app.app_context():
            from database import get_db

            db = get_db()
            db.execute(
                "INSERT OR REPLACE INTO app_meta (key, value) "
                "VALUES ('opening_balance', '92000')"
            )
            db.commit()

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"92,000 Ks", response.data)
        self.assertIn(b"0 Ks", response.data)
        self.assertNotIn(b"92,000 Ks</td>", response.data)

    def test_invalid_month_falls_back_to_current_month(self):
        response = self.client.get("/?month=not-a-month")
        current_month = date.today().strftime("%B %Y")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"That month is invalid", response.data)
        self.assertIn(current_month.encode(), response.data)


if __name__ == "__main__":
    unittest.main()
