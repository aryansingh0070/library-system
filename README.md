# LibraryDesk Pro

A Flask + SQLite library management web app for an academic software engineering project.

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/aryansingh0070/library-system)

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

## Deploy on Render
1. Click the **Deploy to Render** button above.
2. Sign in to Render and authorize access to this public GitHub repository if prompted.
3. Review the Blueprint resources, then click **Apply** / **Deploy Blueprint**.
4. Wait for the service deployment to finish. Render will display the public `.onrender.com` URL in the service page.

The repository includes `render.yaml`. It configures a Python web service, installs dependencies from `requirements.txt`, and starts Gunicorn. Render generates a random `SECRET_KEY` for the service and disables Flask debug mode.

**Free-tier note:** Free web services can spin down after 15 minutes of inactivity, so the first request after a quiet period may take about a minute. Free services use ephemeral storage; the SQLite database may be lost when the service restarts, spins down, or redeploys. Use a persistent database for records you need to keep.

## Demo login
- Username: `admin`
- Password: `admin123`

This is a demo login for local evaluation. Change the demo password before sharing the application. Do not use the demo credentials for sensitive information.

## Configuration
For a self-managed deployment, set a unique secret key and disable debug mode:

```bash
export SECRET_KEY="replace-with-a-long-random-secret"
export FLASK_DEBUG=0
export COOKIE_SECURE=1
```

Optionally set `DATABASE_PATH` to choose a custom SQLite database location.

## Project files
- `app.py` — Flask routes, database setup, authentication and library workflows
- `requirements.txt` — Python dependencies, including Gunicorn
- `render.yaml` — Render Blueprint deployment configuration
- `.gitignore` — ignores local database, environment and cache files

The local `library.db` is intentionally not committed, so personal/sample records are not published to GitHub.
