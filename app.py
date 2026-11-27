import io
from datetime import date

import mysql.connector
import qrcode
from flask import Flask, render_template, request, redirect, url_for, send_file, flash

app = Flask(__name__)
app.secret_key = "smart-library-secret"

# ---- MySQL settings: change the password to your own ----
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "Gowsi123",
    "database": "smart_library",
}

MAX_BOOKS = 3  # maximum books one student can borrow at a time


def query(sql, params=(), one=False, commit=False):
    conn = mysql.connector.connect(**DB_CONFIG)
    cur = conn.cursor(dictionary=True)
    cur.execute(sql, params)
    result = None
    if commit:
        conn.commit()
    else:
        result = cur.fetchone() if one else cur.fetchall()
    cur.close()
    conn.close()
    return result


@app.route("/")
def index():
    students = query("SELECT * FROM students ORDER BY student_id")
    books = query("SELECT * FROM books ORDER BY book_id")
    return render_template("index.html", students=students, books=books)


@app.route("/student/<student_id>")
def student(student_id):
    s = query("SELECT * FROM students WHERE student_id=%s", (student_id,), one=True)
    if not s:
        flash("Student not found: " + student_id)
        return redirect(url_for("index"))
    borrowed = query(
        """SELECT t.id, t.borrow_date, b.book_id, b.title, b.author
           FROM transactions t JOIN books b ON b.book_id = t.book_id
           WHERE t.student_id=%s AND t.return_date IS NULL
           ORDER BY t.borrow_date DESC""",
        (student_id,),
    )
    history = query(
        """SELECT t.borrow_date, t.return_date, b.book_id, b.title
           FROM transactions t JOIN books b ON b.book_id = t.book_id
           WHERE t.student_id=%s ORDER BY t.id DESC""",
        (student_id,),
    )
    return render_template(
        "student.html", s=s, borrowed=borrowed, history=history, max_books=MAX_BOOKS
    )


@app.route("/book/<book_id>")
def book(book_id):
    b = query("SELECT * FROM books WHERE book_id=%s", (book_id,), one=True)
    if not b:
        flash("Book not found: " + book_id)
        return redirect(url_for("index"))
    current = query(
        """SELECT t.borrow_date, s.student_id, s.name
           FROM transactions t JOIN students s ON s.student_id = t.student_id
           WHERE t.book_id=%s AND t.return_date IS NULL""",
        (book_id,),
        one=True,
    )
    history = query(
        """SELECT t.borrow_date, t.return_date, s.student_id, s.name
           FROM transactions t JOIN students s ON s.student_id = t.student_id
           WHERE t.book_id=%s ORDER BY t.id DESC""",
        (book_id,),
    )
    return render_template("book.html", b=b, current=current, history=history)


@app.route("/borrow", methods=["POST"])
def borrow():
    book_id = request.form["book_id"].strip()
    student_id = request.form["student_id"].strip().upper()

    s = query("SELECT * FROM students WHERE student_id=%s", (student_id,), one=True)
    b = query("SELECT * FROM books WHERE book_id=%s", (book_id,), one=True)

    if not s:
        flash("Student ID not found: " + student_id)
    elif not b or not b["available"]:
        flash("This book is not available.")
    else:
        count = query(
            "SELECT COUNT(*) AS c FROM transactions WHERE student_id=%s AND return_date IS NULL",
            (student_id,),
            one=True,
        )["c"]
        if count >= MAX_BOOKS:
            flash("Limit reached: %s already has %d books." % (s["name"], count))
        else:
            query(
                "INSERT INTO transactions (student_id, book_id, borrow_date) VALUES (%s, %s, %s)",
                (student_id, book_id, date.today()),
                commit=True,
            )
            query("UPDATE books SET available=0 WHERE book_id=%s", (book_id,), commit=True)
            flash("Book borrowed by %s." % s["name"])
    return redirect(url_for("book", book_id=book_id))


@app.route("/return", methods=["POST"])
def return_book():
    book_id = request.form["book_id"].strip()
    t = query(
        "SELECT id FROM transactions WHERE book_id=%s AND return_date IS NULL",
        (book_id,),
        one=True,
    )
    if t:
        query(
            "UPDATE transactions SET return_date=%s WHERE id=%s",
            (date.today(), t["id"]),
            commit=True,
        )
        query("UPDATE books SET available=1 WHERE book_id=%s", (book_id,), commit=True)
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

if __name__ == "__main__":
    app.run(debug=True)
    