# Money Balance Manager

A lightweight personal finance web app built with Python, Flask, and SQLite. Track income and expenses, review your transaction history, and see monthly totals in a responsive dashboard.

## Features

- **Dashboard:** current balance, selected-month income and expenses, net flow, and recent activity.
- **Transaction management:** add, edit, delete, and filter income and expenses by type or category.
- **Safer records:** server-side validation, parameterized SQL queries, and CSRF protection on forms.
- **Local persistence:** transaction data is stored in a SQLite database.
- **Responsive interface:** works on desktop and mobile without a frontend build step.

## Run locally

1. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   ```

   Windows PowerShell:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   macOS/Linux:

   ```bash
   source .venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Start the web app:

   ```bash
   python app.py
   ```

4. Open <http://127.0.0.1:5000>.

The database is created as `money_balance.db` the first time the app starts. For a deployed environment, set a private random `SECRET_KEY` environment variable and run behind a production-ready WSGI server; Flask's development server is for local use only.

## Testing & Code Quality

Install the development tools:

```bash
python -m pip install -r requirements-dev.txt
```

Run the pytest suite:

```bash
python -m pytest -q
```

The tests use temporary databases and do not modify your local finance data.

Run the Ruff linter:

```bash
python -m ruff check .
```

Check Ruff formatting:

```bash
python -m ruff format --check .
```

Run the Bandit security check:

```bash
python -m bandit -r app.py database.py forms.py tests -q
```

## Project structure

- `app.py` — Flask application factory, routes, and finance summaries.
- `database.py` — SQLite connection and database schema.
- `forms.py` — validated, CSRF-protected transaction form.
- `templates/` — server-rendered pages.
- `static/css/style.css` — responsive app styling.
- `tests/test_app.py` — route, calculation, validation, and CSRF tests.

## Notes

- Amounts are whole Myanmar kyat (Ks); decimal amounts are not supported.
- New and edited transactions cannot make the balance negative.
- This is a local, single-user portfolio project. It does not include user accounts, cloud sync, or financial institution integrations.
