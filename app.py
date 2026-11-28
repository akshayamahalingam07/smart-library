import io
import os
import sqlite3
from datetime import date

import qrcode
from flask import Flask, render_template, request, redirect, url_for, send_file, flash
from werkzeug.middleware.proxy_fix import ProxyFix

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "smart-library-secret")
# Render runs behind a proxy; this makes QR links use https and the real domain
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library.db")

MAX_BOOKS = 3  # maximum books one student can borrow at a time


def get_conn():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def query(sql, params=(), one=False, commit=False):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(sql, params)
    result = None
    if commit:
        conn.commit()
    else:
        rows = cur.fetchone() if one else cur.fetchall()
        if one:
            result = dict(rows) if rows else None
        else:
            result = [dict(r) for r in rows]
    cur.close()
    conn.close()
    return result


def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS students (
            student_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            department TEXT,
            year INTEGER
        );
        CREATE TABLE IF NOT EXISTS books (
            book_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            author TEXT,
            available INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            book_id TEXT NOT NULL,
            borrow_date TEXT NOT NULL,
            return_date TEXT
        );
        """
    )
    if cur.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO students (student_id, name, department, year) VALUES (?,?,?,?)",
            [
                ("STU001", "Akshaya", "BCA AI & DS", 3),
                ("STU002", "Chandrakumar", "BCA AI & DS", 3),
                ("STU003", "Abigail", "BCA AI & DS", 3),
                ("STU004", "Abishek", "BCA AI & DS", 3),
                ("STU005", "Asfaq", "BCA AI & DS", 3),
            ],
        )
    if cur.execute("SELECT COUNT(*) FROM books").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO books (book_id, title, author, available) VALUES (?,?,?,1)",
            [
                ("BK001", "Python Crash Course", "Eric Matthes"),
                ("BK002", "Introduction to Algorithms", "Thomas H. Cormen"),
                ("BK003", "Hands-On Machine Learning", "Aurelien Geron"),
                ("BK004", "Database System Concepts", "Silberschatz"),
                ("BK005", "Artificial Intelligence: A Modern Approach", "Stuart Russell"),
            ],
        )
    conn.commit()
    cur.close()
    conn.close()


init_db()


@app.route("/")
def index():
    students = query("SELECT * FROM students ORDER BY student_id")
    books = query("SELECT * FROM books ORDER BY book_id")
    return render_template("index.html", students=students, books=books)


@app.route("/student/<student_id>")
def student(student_id):
    s = query("SELECT * FROM students WHERE student_id=?", (student_id,), one=True)
    if not s:
        flash("Student not found: " + student_id)
        return redirect(url_for("index"))
    borrowed = query(
        """SELECT t.id, t.borrow_date, b.book_id, b.title, b.author
           FROM transactions t JOIN books b ON b.book_id = t.book_id
           WHERE t.student_id=? AND t.return_date IS NULL
           ORDER BY t.borrow_date DESC""",
        (student_id,),
    )
    history = query(
        """SELECT t.borrow_date, t.return_date, b.book_id, b.title
           FROM transactions t JOIN books b ON b.book_id = t.book_id
           WHERE t.student_id=? ORDER BY t.id DESC""",
        (student_id,),
    )
    return render_template(
        "student.html", s=s, borrowed=borrowed, history=history, max_books=MAX_BOOKS
    )


@app.route("/book/<book_id>")
def book(book_id):
    b = query("SELECT * FROM books WHERE book_id=?", (book_id,), one=True)
    if not b:
        flash("Book not found: " + book_id)
        return redirect(url_for("index"))
    current = query(
        """SELECT t.borrow_date, s.student_id, s.name
           FROM transactions t JOIN students s ON s.student_id = t.student_id
           WHERE t.book_id=? AND t.return_date IS NULL""",
        (book_id,),
        one=True,
    )
    history = query(
        """SELECT t.borrow_date, t.return_date, s.student_id, s.name
           FROM transactions t JOIN students s ON s.student_id = t.student_id
           WHERE t.book_id=? ORDER BY t.id DESC""",
        (book_id,),
    )
    return render_template("book.html", b=b, current=current, history=history)


@app.route("/borrow", methods=["POST"])
def borrow():
    book_id = request.form["book_id"].strip()
    student_id = request.form["student_id"].strip().upper()

    s = query("SELECT * FROM students WHERE student_id=?", (student_id,), one=True)
    b = query("SELECT * FROM books WHERE book_id=?", (book_id,), one=True)

    if not s:
        flash("Student ID not found: " + student_id)
    elif not b or not b["available"]:
        flash("This book is not available.")
    else:
        count = query(
            "SELECT COUNT(*) AS c FROM transactions WHERE student_id=? AND return_date IS NULL",
            (student_id,),
            one=True,
        )["c"]
        if count >= MAX_BOOKS:
            flash("Limit reached: %s already has %d books." % (s["name"], count))
        else:
            query(
                "INSERT INTO transactions (student_id, book_id, borrow_date) VALUES (?, ?, ?)",
                (student_id, book_id, date.today().isoformat()),
                commit=True,
            )
            query("UPDATE books SET available=0 WHERE book_id=?", (book_id,), commit=True)
            flash("Book borrowed by %s." % s["name"])
    return redirect(url_for("book", book_id=book_id))


@app.route("/return", methods=["POST"])
def return_book():
    book_id = request.form["book_id"].strip()
    t = query(
        "SELECT id FROM transactions WHERE book_id=? AND return_date IS NULL",
        (book_id,),
        one=True,
    )
    if t:
        query(
            "UPDATE transactions SET return_date=? WHERE id=?",
            (date.today().isoformat(), t["id"]),
            commit=True,
        )
        query("UPDATE books SET available=1 WHERE book_id=?", (book_id,), commit=True)
        flash("Book returned successfully.")
    else:
        flash("This book was not borrowed.")
    return redirect(url_for("book", book_id=book_id))


@app.route("/qr/<kind>/<item_id>.png")
def qr(kind, item_id):
    if kind not in ("student", "book"):
        return "Invalid", 404
    url = request.host_url + kind + "/" + item_id
    img = qrcode.make(url)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return send_file(buf, mimetype="image/png")

    
@app.route("/sw.js")
def service_worker():
    resp = send_file("static/sw.js", mimetype="application/javascript")
    resp.headers["Service-Worker-Allowed"] = "/"
    resp.headers["Cache-Control"] = "no-cache"
    return resp

if __name__ == "__main__":
    app.run(debug=True, port=5000)