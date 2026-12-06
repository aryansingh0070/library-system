# LibraryDesk Pro

A Flask + SQLite library management system with an administrative dashboard, catalogue management, student records, book circulation, overdue tracking and CSV exports.

## Features
- Admin login and session management
- Analytics dashboard with catalogue, member, circulation and overdue metrics
- Book catalogue with add, edit, search, category filtering and stock tracking
- Student directory with registration, editing and search
- Issue and return workflows with duplicate-issue prevention
- 14-day loan period and late fine calculation at ₹5/day
- Maximum of 3 active loans per student
- Active, overdue, returned and all-transaction views
- CSV exports for books and transactions
- Responsive layout for desktop and mobile

## Requirements
- Python 3.10+
- pip

## Run locally on macOS
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000 in your browser.

## Demo login
- Username: `admin`
- Password: `admin123`

Change the demo password before sharing the app. Set a strong secret key before deployment:
```bash
export SECRET_KEY="replace-with-a-long-random-secret"
```

## Database
The SQLite database is created automatically when the app starts. Local database files are excluded from Git to avoid publishing local/sample records.

## Project structure
- `app.py` – Flask routes, authentication, database setup and business logic
- `templates/` – Jinja2 page templates
- `static/style.css` – responsive UI styles
- `requirements.txt` – Python dependencies

## Note
This is an academic demonstration project, not a production-hardened service. Run with Flask debug mode disabled outside local development.
