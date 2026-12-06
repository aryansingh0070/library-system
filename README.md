# LibraryDesk Pro

A Flask + SQLite library management web app for an academic software engineering project.

## Features
- Admin sign-in with hashed password storage
- Responsive dashboard with book, student, loan, overdue and low-stock metrics
- Book catalogue: add, edit, search, category filter and delete safeguards
- Student directory: register, edit, search and delete safeguards
- Issue and return workflow with duplicate active-issue prevention
- 14-day loan period, ₹5/day overdue fine and maximum 3 active books per student
- Active, overdue, returned and all-transaction views
- CSV exports for books, students and transactions
- SQLite database created automatically with sample data

## Run locally (macOS / Linux)
Python 3.10 or newer is recommended.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000

## Demo login
- Username: `admin`
- Password: `admin123`

This is a demo login for local evaluation. Change the password before sharing the application.

## Configuration
Set a unique secret key before deployment:

```bash
export SECRET_KEY="replace-with-a-long-random-secret"
```

For local development, Flask debug mode is enabled by default. Disable it outside local development:

```bash
export FLASK_DEBUG=0
```

Optionally set `DATABASE_PATH` to choose a custom SQLite database location.

## Project files
- `app.py` — Flask routes, database setup, authentication and library workflows
- `requirements.txt` — Python dependencies
- `.gitignore` — ignores local database, environment and cache files

The local `library.db` is intentionally not committed, so personal/sample records are not published to GitHub.
