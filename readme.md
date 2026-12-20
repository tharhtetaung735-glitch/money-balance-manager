# Money Balance Manager

A lightweight command-line personal finance tracker written in Python. Record income and expenses, see your updated balance, and save that balance locally between sessions.

## Features

- **Income and expense tracking:** Income increases the balance; expenses decrease it. Expenses cannot exceed the available balance.
- **Input validation:** The app asks again when a menu choice or transaction amount is invalid.
- **Persistent balance:** The current balance is saved in `finance_data.json` and loaded when the app starts.
- **Corrupt-file fallback:** If the saved JSON cannot be read, the app reports the problem and starts with a balance of `0`.
- **Modular structure:** The menu, transaction logic, storage, and terminal utility are kept in separate modules.

## Project structure

- `main.py` — Starts the app, displays the menu loop, and routes menu choices.
- `ui.py` — Displays the menu and validates menu choices.
- `transactions.py` — Validates amounts and applies income or expense calculations.
- `storage.py` — Loads and saves the balance as JSON.
- `terminal.py` — Provides the shared terminal-clearing function.
- `finance_data.json` — Stores the current balance.

## What was debugged

- **Income and expense behavior was reversed.** `add_expense()` now subtracts money, while `add_income()` adds it. Their prompts and messages now match their behavior.
- **Overspending was prevented.** An expense larger than the current balance is rejected, and the balance stays unchanged.
- **Invalid menu input now retries.** The app continues asking until the user enters a choice from 1 to 3 instead of leaving the input function without a valid choice.
- **Unreadable or malformed JSON now has a fallback.** `load_balance()` returns `0` after a JSON parsing or file-reading error, rather than returning `None` and risking a later calculation or display error.
- **Terminal clearing was centralized.** `clear_terminal()` lives in `terminal.py` and is shared by the UI and transaction modules.

## Run the application

From the project directory, run:

```bash
python main.py
```

## Requirements

Python 3. The application uses only Python's standard library.
