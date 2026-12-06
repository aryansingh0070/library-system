import csv
import io
import os
import sqlite3
from datetime import date, timedelta
from functools import wraps

from flask import Flask, abort, flash, make_response, redirect, render_template_string, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

ROOT = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(ROOT, "library.db"))
LOAN_DAYS = 14
FINE_PER_DAY = 5
MAX_ACTIVE_LOANS = 3

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-this-secret"),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            isbn TEXT UNIQUE,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            category TEXT DEFAULT '',
            quantity INTEGER NOT NULL DEFAULT 1 CHECK(quantity >= 0),
            available INTEGER NOT NULL DEFAULT 1 CHECK(available >= 0)
        );
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_no TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            email TEXT DEFAULT '',
            phone TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL REFERENCES books(id),
            student_id INTEGER NOT NULL REFERENCES students(id),
            issue_date TEXT NOT NULL,
            due_date TEXT NOT NULL,
            return_date TEXT,
            fine REAL NOT NULL DEFAULT 0
        );
        """)
        if not db.execute("SELECT id FROM users WHERE username='admin'").fetchone():
            db.execute(
                "INSERT INTO users(username,password_hash) VALUES(?,?)",
                ("admin", generate_password_hash("admin123")),
            )
        if db.execute("SELECT COUNT(*) FROM books").fetchone()[0] == 0:
            db.executemany(
                "INSERT INTO books(isbn,title,author,category,quantity,available) VALUES(?,?,?,?,?,?)",
                [
                    ("9780132350884", "Clean Code", "Robert C. Martin", "Programming", 4, 4),
                    ("9780201633610", "Design Patterns", "Erich Gamma et al.", "Programming", 3, 3),
                    ("9780140449136", "The Odyssey", "Homer", "Literature", 2, 2),
                ],
            )
        if db.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0:
            db.executemany(
                "INSERT INTO students(student_no,name,email,phone) VALUES(?,?,?,?)",
                [
                    ("STU001", "Aarav Sharma", "aarav@example.com", "9876543210"),
                    ("STU002", "Ananya Verma", "ananya@example.com", "9876543211"),
                ],
            )

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def today():
    return date.today().isoformat()

SHELL = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#101a32"><title>{{ title }} · LibraryDesk Pro</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap" rel="stylesheet">
<style>
:root{
  --navy:#090f1f;--ink:#edf2ff;--muted:#98a6c1;--blue:#6b8cff;--line:rgba(151,174,225,.14);
  --bg:#080e1c;--green:#45d6a2;--red:#ff7185;--amber:#ffc66d;
  --surface:rgba(18,28,49,.88);--surface2:#111d34;--shadow:0 18px 48px rgba(0,0,0,.24)
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{
  margin:0;min-height:100vh;position:relative;overflow-x:hidden;
  background:
    radial-gradient(ellipse at 13% 0%,rgba(73,105,224,.18),transparent 34%),
    radial-gradient(ellipse at 92% 14%,rgba(110,67,193,.13),transparent 28%),
    linear-gradient(145deg,#080e1c 0%,#0b1426 52%,#0b1020 100%);
  color:var(--ink);font:14px 'DM Sans',sans-serif
}
body:before,body:after{
  content:"";position:fixed;z-index:-1;pointer-events:none;border-radius:50%;filter:blur(75px);opacity:.24
}
body:before{width:300px;height:300px;background:#4169e1;top:24%;left:-190px}
body:after{width:360px;height:360px;background:#7548c7;right:-220px;bottom:5%}
header{
  position:sticky;top:0;z-index:10;background:rgba(8,14,28,.82);color:white;
  border-bottom:1px solid rgba(164,185,232,.13);backdrop-filter:blur(18px);
  -webkit-backdrop-filter:blur(18px);padding:14px max(20px,calc((100% - 1210px)/2));
  display:flex;justify-content:space-between;align-items:center;gap:18px;flex-wrap:wrap
}
.brand{font:800 17px Manrope,sans-serif;color:#fff;text-decoration:none;letter-spacing:-.4px;display:flex;align-items:center}
.brand-mark{
  display:inline-grid;place-items:center;width:34px;height:34px;margin-right:10px;border-radius:11px;
  color:#fff;background:linear-gradient(135deg,#578bff,#9264ee);box-shadow:0 6px 20px rgba(92,122,255,.36)
}
nav{display:flex;gap:5px;flex-wrap:wrap}
nav a{
  padding:9px 12px;border:1px solid transparent;border-radius:9px;color:#a8b6d2;
  text-decoration:none;font-weight:700;font-size:12px;transition:all .2s ease
}
nav a:hover{background:rgba(105,137,226,.13);border-color:rgba(124,154,239,.18);color:#fff;transform:translateY(-1px)}
main{max-width:1210px;margin:36px auto;padding:0 20px 38px}
h1,h2{font-family:Manrope,sans-serif;margin:0;color:#f4f7ff}
h1{font-size:32px;letter-spacing:-1px}h2{font-size:17px;letter-spacing:-.25px}
.muted{color:var(--muted);line-height:1.6}.eyebrow{display:block;color:#7f9cff;font-size:10px;font-weight:800;letter-spacing:1.8px;margin-bottom:9px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:15px;margin:22px 0}
.card,section{
  background:linear-gradient(145deg,rgba(21,33,58,.94),rgba(14,23,42,.92));
  border:1px solid var(--line);border-radius:17px;padding:20px;margin-bottom:17px;
  box-shadow:var(--shadow);transition:border-color .22s ease,transform .22s ease,box-shadow .22s ease
}
.grid>section{position:relative;overflow:hidden;min-height:116px}
.grid>section:after{
  content:"";position:absolute;width:95px;height:95px;right:-35px;top:-38px;border-radius:50%;
  background:rgba(101,133,255,.11);filter:blur(2px)
}
.grid>section:hover{transform:translateY(-4px);border-color:rgba(117,151,255,.38);box-shadow:0 22px 52px rgba(0,0,0,.32)}
.stat-label{color:#a8b6d2;font-size:12px;font-weight:700;letter-spacing:.15px}
.num{display:block;font:800 31px Manrope;margin-top:9px;color:#f4f7ff;letter-spacing:-1px}
.topline{display:flex;justify-content:space-between;align-items:center;gap:20px;margin-bottom:22px;flex-wrap:wrap}
.btn,button{
  display:inline-flex;align-items:center;justify-content:center;gap:7px;border:1px solid rgba(155,178,255,.22);
  border-radius:9px;padding:10px 15px;background:linear-gradient(135deg,#527eff,#7958df);
  color:white;text-decoration:none;font:700 12px 'DM Sans';cursor:pointer;box-shadow:0 7px 18px rgba(76,103,220,.2);
  transition:transform .18s ease,filter .18s ease,box-shadow .18s ease
}
.btn:hover,button:hover{transform:translateY(-2px);filter:brightness(1.12);box-shadow:0 11px 24px rgba(76,103,220,.28)}
.btn.secondary{background:rgba(87,117,194,.14);color:#c8d7ff;border-color:rgba(131,160,240,.2);box-shadow:none}
.btn.dark{background:#1c2b4a}.btn.danger{background:rgba(255,103,125,.12);color:#ff9ba9;border-color:rgba(255,113,133,.2);box-shadow:none}
input,select{
  width:auto;max-width:100%;padding:11px 12px;border:1px solid rgba(149,171,220,.2);
  border-radius:9px;margin:4px 4px 4px 0;font:12px 'DM Sans';background:#0c172b;color:#eaf0ff;
  outline:none;transition:border-color .2s ease,box-shadow .2s ease
}
input::placeholder{color:#7585a3}
input:focus,select:focus{border-color:#7797ff;box-shadow:0 0 0 3px rgba(98,132,255,.14)}
select option{background:#101c32;color:#edf2ff}
form.inline{display:inline}
.form-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:8px;align-items:end}
.field label{display:block;color:#b7c4dd;font-size:11px;font-weight:800;letter-spacing:.2px}
.field input,.field select{width:100%;margin-top:7px}
.table-wrap{overflow-x:auto;border:1px solid rgba(149,171,220,.1);border-radius:12px}
table{width:100%;border-collapse:collapse;text-align:left;font-size:12px;white-space:nowrap}
th{background:rgba(104,132,196,.11);color:#8798b8;font-size:9px;letter-spacing:1px;text-transform:uppercase}
th,td{padding:13px 11px;border-bottom:1px solid rgba(149,171,220,.1)}
td{color:#b5c2da}td b{color:#f0f4ff}tr:last-child td{border-bottom:0}
tbody tr:hover,table tr:not(:first-child):hover{background:rgba(102,133,221,.055)}
.pill{display:inline-block;padding:5px 9px;border-radius:7px;background:rgba(69,214,162,.12);color:#70e4b9;font-size:10px;font-weight:800;border:1px solid rgba(69,214,162,.13)}
.pill.red{background:rgba(255,113,133,.12);color:#ff94a3;border-color:rgba(255,113,133,.15)}
.pill.blue{background:rgba(111,145,255,.13);color:#a9bdff;border-color:rgba(111,145,255,.16)}
.msg{padding:12px 14px;background:rgba(69,214,162,.1);color:#8ce9c8;border:1px solid rgba(69,214,162,.19);border-radius:10px;margin:8px 0 12px;font-size:12px}
.msg.error{background:rgba(255,113,133,.1);color:#ff9fac;border-color:rgba(255,113,133,.18)}
.actions{display:flex;gap:6px;align-items:center}.login{max-width:440px;margin:7vh auto}
.login input{width:100%;margin:7px 0}.login section{padding:28px}
.login .btn,.login button{width:100%;margin-top:12px}
.footer{padding:22px 0;color:#657694;font-size:9px;letter-spacing:1.5px}
a{color:#9bb5ff}
@media(max-width:650px){
  header{padding:13px 16px;gap:10px}.brand{font-size:15px}nav{gap:2px}
  nav a{padding:8px 8px;font-size:11px}main{margin:23px auto;padding:0 13px 28px}
  h1{font-size:26px}.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
  .grid>section{padding:15px;min-height:105px}.num{font-size:27px}
  table{font-size:11px}.topline{gap:12px}
}
@media(prefers-reduced-motion:reduce){*,*:before,*:after{scroll-behavior:auto!important;transition:none!important}}
</style></head><body><header><a class="brand" href="/"><span class="brand-mark">L</span>LibraryDesk Pro</a>
{% if session.get('user_id') %}<nav><a href="/">Overview</a><a href="/books">Books</a><a href="/students">Students</a><a href="/issue">Issue book</a><a href="/loans">Transactions</a><a href="/logout">Sign out</a></nav>{% endif %}
</header><main>{% for category,message in get_flashed_messages(with_categories=true) %}<div class="msg {{category}}">{{message}}</div>{% endfor %}{{ body|safe }}{% if session.get('user_id') %}<div class="footer">LIBRARYDESK PRO · ACADEMIC PROJECT</div>{% endif %}</main></body></html>"""

def page(title, body, **context):
    rendered = render_template_string(body, **context)
    return render_template_string(SHELL, title=title, body=rendered)

@app.context_processor
def inject_globals():
    return {"today": today(), "fine_per_day": FINE_PER_DAY}

@app.route("/")
@login_required
def dashboard():
    with get_db() as db:
        stats = {
            "books": db.execute("SELECT COALESCE(SUM(quantity),0) FROM books").fetchone()[0],
            "available": db.execute("SELECT COALESCE(SUM(available),0) FROM books").fetchone()[0],
            "students": db.execute("SELECT COUNT(*) FROM students").fetchone()[0],
            "issued": db.execute("SELECT COUNT(*) FROM loans WHERE return_date IS NULL").fetchone()[0],
            "overdue": db.execute("SELECT COUNT(*) FROM loans WHERE return_date IS NULL AND due_date < ?", (today(),)).fetchone()[0],
            "low_stock": db.execute("SELECT COUNT(*) FROM books WHERE available <= 1").fetchone()[0],
        }
        recent = db.execute("""SELECT l.*,b.title,s.name FROM loans l
            JOIN books b ON b.id=l.book_id JOIN students s ON s.id=l.student_id
            ORDER BY l.id DESC LIMIT 7""").fetchall()
        categories = db.execute("""SELECT COALESCE(NULLIF(category,''),'Other') AS category,
            SUM(quantity) AS total FROM books GROUP BY category ORDER BY total DESC LIMIT 5""").fetchall()
    body = """<div class="topline"><div><span class="eyebrow">OVERVIEW / DASHBOARD</span><h1>Good day, {{ username }}</h1><p class="muted">Here is your library at a glance.</p></div><a class="btn" href="/issue">＋ Issue a book</a></div>
    <div class="grid">{% for label,key in [('Total book copies','books'),('Available copies','available'),('Registered students','students'),('Books on loan','issued'),('Overdue loans','overdue'),('Low-stock titles','low_stock')] %}<section><span class="stat-label">{{label}}</span><b class="num">{{stats[key]}}</b></section>{% endfor %}</div>
    <section><div class="topline"><h2>Recent transactions</h2><a class="btn secondary" href="/loans?status=all">View all</a></div><div class="table-wrap"><table><tr><th>Book / reader</th><th>Issue date</th><th>Due date</th><th>Status</th></tr>{% for r in recent %}<tr><td><b>{{r.title}}</b><br>{{r.name}}</td><td>{{r.issue_date}}</td><td>{{r.due_date}}</td><td>{% if r.return_date %}<span class="pill blue">Returned</span>{% elif r.due_date < today %}<span class="pill red">Overdue</span>{% else %}<span class="pill">On loan</span>{% endif %}</td></tr>{% else %}<tr><td colspan="4">No transactions yet.</td></tr>{% endfor %}</table></div></section>
    <section><h2>Collection categories</h2>{% for c in categories %}<p>{{c.category}} <span class="muted">— {{c.total}} copies</span></p>{% else %}<p class="muted">Add books to see category data.</p>{% endfor %}</section>"""
    return page("Dashboard", body, username=session.get("username"), stats=stats, recent=recent, categories=categories)

@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with get_db() as db:
            user = db.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session.permanent = True
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "error")
    return page("Admin login", """<section class="login"><span class="eyebrow">ADMIN PORTAL</span><h1>Welcome back</h1><p class="muted">Sign in to manage the library catalogue and circulation.</p><form method="post"><input name="username" placeholder="Username" required><input type="password" name="password" placeholder="Password" required><button>Sign in</button></form><p class="muted">Demo login: admin / admin123</p></section>""")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/books", methods=["GET", "POST"])
@login_required
def books():
    with get_db() as db:
        if request.method == "POST":
            try:
                title = request.form.get("title", "").strip()
                author = request.form.get("author", "").strip()
                quantity = int(request.form.get("quantity", "1"))
                if not title or not author or quantity < 0:
                    raise ValueError
                db.execute("""INSERT INTO books(isbn,title,author,category,quantity,available)
                    VALUES(?,?,?,?,?,?)""", (request.form.get("isbn", "").strip() or None, title, author,
                    request.form.get("category", "").strip(), quantity, quantity))
                flash("Book added to catalogue.")
            except sqlite3.IntegrityError:
                flash("That ISBN is already in the catalogue.", "error")
            except (ValueError, TypeError):
                flash("Enter a valid title, author and non-negative quantity.", "error")
            return redirect(url_for("books"))
        q = request.args.get("q", "").strip()
        category = request.args.get("category", "").strip()
        rows = db.execute("""SELECT * FROM books WHERE
            (title LIKE ? OR author LIKE ? OR COALESCE(isbn,'') LIKE ?) AND (?='' OR category=?)
            ORDER BY title""", (f"%{q}%", f"%{q}%", f"%{q}%", category, category)).fetchall()
        categories = db.execute("SELECT DISTINCT category FROM books WHERE category<>'' ORDER BY category").fetchall()
    body = """<div class="topline"><div><span class="eyebrow">CATALOGUE</span><h1>Books</h1><p class="muted">Manage titles, categories and available stock.</p></div><a class="btn secondary" href="/export/books.csv">Export CSV</a></div>
    <section><h2>Add a book</h2><form method="post" class="form-grid"><div class="field"><label>ISBN</label><input name="isbn"></div><div class="field"><label>Title</label><input name="title" required></div><div class="field"><label>Author</label><input name="author" required></div><div class="field"><label>Category</label><input name="category"></div><div class="field"><label>Quantity</label><input name="quantity" type="number" min="0" value="1" required></div><button>Add book</button></form></section>
    <section><form class="topline"><input name="q" value="{{q}}" placeholder="Search title, author or ISBN"><select name="category"><option value="">All categories</option>{% for c in categories %}<option value="{{c.category}}" {% if selected==c.category %}selected{% endif %}>{{c.category}}</option>{% endfor %}</select><button>Filter</button></form>
    <div class="table-wrap"><table><tr><th>Book</th><th>Category</th><th>Total</th><th>Available</th><th>Actions</th></tr>{% for b in rows %}<tr><td><b>{{b.title}}</b><br><span class="muted">{{b.author}}{% if b.isbn %} · ISBN {{b.isbn}}{% endif %}</span></td><td>{{b.category}}</td><td>{{b.quantity}}</td><td>{{b.available}}</td><td class="actions"><a class="btn secondary" href="/books/{{b.id}}/edit">Edit</a><form method="post" action="/books/{{b.id}}/delete" onsubmit="return confirm('Delete this book?')"><button class="btn danger">Delete</button></form></td></tr>{% else %}<tr><td colspan="5">No books found.</td></tr>{% endfor %}</table></div></section>"""
    return page("Books", body, rows=rows, q=q, categories=categories, selected=category)

@app.route("/books/<int:book_id>/edit", methods=["GET", "POST"])
@login_required
def edit_book(book_id):
    with get_db() as db:
        book = db.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
        if not book:
            abort(404)
        if request.method == "POST":
            try:
                quantity = int(request.form.get("quantity", "0"))
                borrowed = book["quantity"] - book["available"]
                title = request.form.get("title", "").strip()
                author = request.form.get("author", "").strip()
                if quantity < borrowed or not title or not author:
                    raise ValueError
                db.execute("""UPDATE books SET isbn=?,title=?,author=?,category=?,quantity=?,available=?
                    WHERE id=?""", (request.form.get("isbn", "").strip() or None, title, author,
                    request.form.get("category", "").strip(), quantity, quantity-borrowed, book_id))
                flash("Book details updated.")
                return redirect(url_for("books"))
            except sqlite3.IntegrityError:
                flash("That ISBN is already assigned to another book.", "error")
            except ValueError:
                flash("Quantity cannot be below the number of copies currently on loan.", "error")
    return page("Edit book", """<div class="topline"><h1>Edit book</h1><a class="btn secondary" href="/books">Back</a></div><section><form method="post" class="form-grid"><div class="field"><label>ISBN</label><input name="isbn" value="{{b.isbn or ''}}"></div><div class="field"><label>Title</label><input name="title" value="{{b.title}}" required></div><div class="field"><label>Author</label><input name="author" value="{{b.author}}" required></div><div class="field"><label>Category</label><input name="category" value="{{b.category or ''}}"></div><div class="field"><label>Total quantity</label><input type="number" min="0" name="quantity" value="{{b.quantity}}" required></div><button>Save changes</button></form></section>""", b=book)

@app.route("/books/<int:book_id>/delete", methods=["POST"])
@login_required
def delete_book(book_id):
    with get_db() as db:
        active = db.execute("SELECT COUNT(*) FROM loans WHERE book_id=? AND return_date IS NULL", (book_id,)).fetchone()[0]
        if active:
            flash("Return all issued copies before deleting this book.", "error")
        else:
            db.execute("DELETE FROM books WHERE id=?", (book_id,))
            flash("Book removed.")
    return redirect(url_for("books"))

@app.route("/students", methods=["GET", "POST"])
@login_required
def students():
    with get_db() as db:
        if request.method == "POST":
            try:
                student_no = request.form.get("student_no", "").strip()
                name = request.form.get("name", "").strip()
                if not student_no or not name:
                    raise ValueError
                db.execute("INSERT INTO students(student_no,name,email,phone) VALUES(?,?,?,?)",
                    (student_no, name, request.form.get("email", "").strip(), request.form.get("phone", "").strip()))
                flash("Student registered.")
            except sqlite3.IntegrityError:
                flash("This student ID is already registered.", "error")
            except ValueError:
                flash("Student ID and full name are required.", "error")
            return redirect(url_for("students"))
        q = request.args.get("q", "").strip()
        rows = db.execute("""SELECT s.*, (SELECT COUNT(*) FROM loans l
            WHERE l.student_id=s.id AND l.return_date IS NULL) active_loans
            FROM students s WHERE s.name LIKE ? OR s.student_no LIKE ? OR s.email LIKE ? ORDER BY s.name""",
            (f"%{q}%", f"%{q}%", f"%{q}%")).fetchall()
    body = """<div class="topline"><div><span class="eyebrow">MEMBERS</span><h1>Students</h1><p class="muted">Register and manage library members.</p></div><a class="btn secondary" href="/export/students.csv">Export CSV</a></div>
    <section><h2>Register a student</h2><form method="post" class="form-grid"><div class="field"><label>Student ID</label><input name="student_no" required></div><div class="field"><label>Full name</label><input name="name" required></div><div class="field"><label>Email</label><input name="email" type="email"></div><div class="field"><label>Phone</label><input name="phone"></div><button>Register</button></form></section>
    <section><form class="topline"><input name="q" value="{{q}}" placeholder="Search name, ID or email"><button>Search</button></form><div class="table-wrap"><table><tr><th>Student</th><th>Contact</th><th>Active loans</th><th>Actions</th></tr>{% for s in rows %}<tr><td><b>{{s.name}}</b><br>{{s.student_no}}</td><td>{{s.email}}<br>{{s.phone}}</td><td>{{s.active_loans}}</td><td class="actions"><a class="btn secondary" href="/students/{{s.id}}/edit">Edit</a><form method="post" action="/students/{{s.id}}/delete" onsubmit="return confirm('Remove this student?')"><button class="btn danger">Delete</button></form></td></tr>{% else %}<tr><td colspan="4">No students found.</td></tr>{% endfor %}</table></div></section>"""
    return page("Students", body, rows=rows, q=q)

@app.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
@login_required
def edit_student(student_id):
    with get_db() as db:
        student = db.execute("SELECT * FROM students WHERE id=?", (student_id,)).fetchone()
        if not student:
            abort(404)
        if request.method == "POST":
            try:
                db.execute("""UPDATE students SET student_no=?,name=?,email=?,phone=? WHERE id=?""",
                    (request.form.get("student_no", "").strip(), request.form.get("name", "").strip(),
                    request.form.get("email", "").strip(), request.form.get("phone", "").strip(), student_id))
                flash("Student details updated.")
                return redirect(url_for("students"))
            except sqlite3.IntegrityError:
                flash("That student ID is already in use.", "error")
    return page("Edit student", """<div class="topline"><h1>Edit student</h1><a class="btn secondary" href="/students">Back</a></div><section><form method="post" class="form-grid"><div class="field"><label>Student ID</label><input name="student_no" value="{{s.student_no}}" required></div><div class="field"><label>Full name</label><input name="name" value="{{s.name}}" required></div><div class="field"><label>Email</label><input name="email" type="email" value="{{s.email or ''}}"></div><div class="field"><label>Phone</label><input name="phone" value="{{s.phone or ''}}"></div><button>Save changes</button></form></section>""", s=student)

@app.route("/students/<int:student_id>/delete", methods=["POST"])
@login_required
def delete_student(student_id):
    with get_db() as db:
        active = db.execute("SELECT COUNT(*) FROM loans WHERE student_id=? AND return_date IS NULL", (student_id,)).fetchone()[0]
        if active:
            flash("Return the student's active loans before removing the record.", "error")
        else:
            db.execute("DELETE FROM students WHERE id=?", (student_id,))
            flash("Student removed.")
    return redirect(url_for("students"))

@app.route("/issue", methods=["GET", "POST"])
@login_required
def issue():
    with get_db() as db:
        if request.method == "POST":
            try:
                book_id = int(request.form["book_id"])
                student_id = int(request.form["student_id"])
                book = db.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
                student = db.execute("SELECT * FROM students WHERE id=?", (student_id,)).fetchone()
                active_count = db.execute("SELECT COUNT(*) FROM loans WHERE student_id=? AND return_date IS NULL", (student_id,)).fetchone()[0]
                duplicate = db.execute("SELECT COUNT(*) FROM loans WHERE student_id=? AND book_id=? AND return_date IS NULL", (student_id, book_id)).fetchone()[0]
                if not book or not student:
                    raise ValueError
                if book["available"] < 1:
                    flash("No copies of this title are available.", "error")
                elif active_count >= MAX_ACTIVE_LOANS:
                    flash("A student can have up to 3 active books at a time.", "error")
                elif duplicate:
                    flash("This student already has an active copy of this title.", "error")
                else:
                    issued = date.today()
                    due = issued + timedelta(days=LOAN_DAYS)
                    db.execute("INSERT INTO loans(book_id,student_id,issue_date,due_date) VALUES(?,?,?,?)",
                        (book_id, student_id, issued.isoformat(), due.isoformat()))
                    db.execute("UPDATE books SET available=available-1 WHERE id=?", (book_id,))
                    flash("Book issued. Return by " + due.strftime("%d %b %Y") + ".")
            except (ValueError, KeyError):
                flash("Select a valid book and student.", "error")
            return redirect(url_for("loans"))
        book_rows = db.execute("SELECT * FROM books WHERE available>0 ORDER BY title").fetchall()
        student_rows = db.execute("SELECT * FROM students ORDER BY name").fetchall()
    return page("Issue book", """<div class="topline"><div><span class="eyebrow">CIRCULATION</span><h1>Issue a book</h1><p class="muted">Select a title and a registered student.</p></div></div><section><form method="post"><p><label>Book</label><br><select name="book_id" required>{% for b in books %}<option value="{{b.id}}">{{b.title}} — {{b.available}} available</option>{% endfor %}</select></p><p><label>Student</label><br><select name="student_id" required>{% for s in students %}<option value="{{s.id}}">{{s.name}} — {{s.student_no}}</option>{% endfor %}</select></p><button>Confirm issue</button></form><p class="muted">14-day loan period · ₹5/day overdue fine · Maximum 3 active loans per student.</p></section>""", books=book_rows, students=student_rows)

@app.route("/loans")
@login_required
def loans():
    status = request.args.get("status", "active")
    if status not in ("active", "returned", "all", "overdue"):
        status = "active"
    q = request.args.get("q", "").strip()
    clauses, params = [], []
    if status == "active":
        clauses.append("l.return_date IS NULL")
    elif status == "returned":
        clauses.append("l.return_date IS NOT NULL")
    elif status == "overdue":
        clauses.append("l.return_date IS NULL AND l.due_date < ?")
        params.append(today())
    if q:
        clauses.append("(b.title LIKE ? OR s.name LIKE ? OR s.student_no LIKE ?)")
        params.extend([f"%{q}%"] * 3)
    where = "WHERE " + " AND ".join(clauses) if clauses else ""
    with get_db() as db:
        rows = db.execute("""SELECT l.*,b.title,s.name,s.student_no,
            CASE WHEN l.return_date IS NULL AND l.due_date < ?
            THEN CAST(julianday(?) - julianday(l.due_date) AS INTEGER) * ?
            ELSE l.fine END AS current_fine
            FROM loans l JOIN books b ON b.id=l.book_id JOIN students s ON s.id=l.student_id
            """ + where + " ORDER BY l.id DESC",
            [today(), today(), FINE_PER_DAY] + params).fetchall()
    body = """<div class="topline"><div><span class="eyebrow">CIRCULATION RECORDS</span><h1>Transactions</h1><p class="muted">Track current loans, overdue books and returns.</p></div><a class="btn secondary" href="/export/loans.csv">Export CSV</a></div>
    <section><div class="actions">{% for k,label in [('active','Active'),('overdue','Overdue'),('returned','Returned'),('all','All records')] %}<a class="btn {% if status!=k %}secondary{% endif %}" href="/loans?status={{k}}">{{label}}</a>{% endfor %}</div><form class="topline" style="margin-top:14px"><input type="hidden" name="status" value="{{status}}"><input name="q" value="{{q}}" placeholder="Search book, student or ID"><button>Search</button></form>
    <div class="table-wrap"><table><tr><th>Book / student</th><th>Issued</th><th>Due</th><th>Status / fine</th><th>Action</th></tr>{% for l in rows %}<tr><td><b>{{l.title}}</b><br>{{l.name}} · {{l.student_no}}</td><td>{{l.issue_date}}</td><td>{{l.due_date}}</td><td>{% if l.return_date %}<span class="pill blue">Returned</span><br>₹{{'%.2f'|format(l.fine)}}{% elif l.current_fine>0 %}<span class="pill red">Overdue</span><br>₹{{'%.2f'|format(l.current_fine)}}{% else %}<span class="pill">On loan</span>{% endif %}</td><td>{% if not l.return_date %}<form method="post" action="/loans/{{l.id}}/return"><button>Mark returned</button></form>{% else %}—{% endif %}</td></tr>{% else %}<tr><td colspan="5">No transactions found.</td></tr>{% endfor %}</table></div></section>"""
    return page("Transactions", body, rows=rows, status=status, q=q)

@app.route("/loans/<int:loan_id>/return", methods=["POST"])
@login_required
def return_book(loan_id):
    with get_db() as db:
        loan = db.execute("SELECT * FROM loans WHERE id=? AND return_date IS NULL", (loan_id,)).fetchone()
        if not loan:
            flash("Transaction not found or already returned.", "error")
        else:
            returned = date.today()
            due = date.fromisoformat(loan["due_date"])
            fine = max(0, (returned - due).days) * FINE_PER_DAY
            db.execute("UPDATE loans SET return_date=?,fine=? WHERE id=?", (returned.isoformat(), fine, loan_id))
            db.execute("UPDATE books SET available=available+1 WHERE id=?", (loan["book_id"],))
            flash("Book returned. Fine recorded: ₹%.2f." % fine)
    return redirect(url_for("loans"))

@app.route("/export/<kind>.csv")
@login_required
def export_csv(kind):
    output = io.StringIO()
    writer = csv.writer(output)
    with get_db() as db:
        if kind == "books":
            writer.writerow(["ISBN", "Title", "Author", "Category", "Total copies", "Available copies"])
            rows = db.execute("SELECT isbn,title,author,category,quantity,available FROM books ORDER BY title").fetchall()
            filename = "library-books.csv"
        elif kind == "students":
            writer.writerow(["Student ID", "Name", "Email", "Phone"])
            rows = db.execute("SELECT student_no,name,email,phone FROM students ORDER BY name").fetchall()
            filename = "library-students.csv"
        elif kind == "loans":
            writer.writerow(["Book", "Student", "Student ID", "Issue date", "Due date", "Return date", "Fine"])
            rows = db.execute("""SELECT b.title,s.name,s.student_no,l.issue_date,l.due_date,l.return_date,l.fine
                FROM loans l JOIN books b ON b.id=l.book_id JOIN students s ON s.id=l.student_id ORDER BY l.id DESC""").fetchall()
            filename = "library-transactions.csv"
        else:
            abort(404)
        writer.writerows([tuple(row) for row in rows])
    response = make_response("\ufeff" + output.getvalue())
    response.headers["Content-Type"] = "text/csv; charset=utf-8"
    response.headers["Content-Disposition"] = "attachment; filename=" + filename
    return response

@app.errorhandler(404)
def not_found(_):
    return "<h1>404</h1><p>Page not found.</p><a href='/'>Return to dashboard</a>", 404

# Initialise database schema for local runs and Gunicorn workers.
init_db()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG", "1") == "1",
    )
