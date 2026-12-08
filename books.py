"""Process 2.0 - Book Management: catalogue, search, add / update / delete."""
import re
from flask import Blueprint, flash, redirect, render_template, request, url_for
from authentication import login_required, roles_required
from database import get_db

bp = Blueprint("books", __name__, url_prefix="/books")
STAFF = ("admin", "librarian")


def _parse_book_form(form):
    title, author, category = (form.get(k, "").strip() for k in ("title", "author", "category"))
    try:
        copies = int(form.get("total_copies", ""))
    except ValueError:
        copies = -1
    if not (title and author and category) or copies < 1:
        return None, "Title, author, category and at least 1 copy are required."
    isbn = re.sub(r"[\s-]", "", form.get("isbn", "")).upper()
    if isbn and not re.fullmatch(r"\d{9}[\dX]|\d{13}", isbn):
        return None, "ISBN must be 10 or 13 digits (hyphens are fine). Leave it blank if you don't have one."
    return (title, author, category, copies, isbn or None), None


@bp.route("/")
@login_required
def catalogue():
    q = request.args.get("q", "").strip()
    like = f"%{q}%"
    books = get_db().execute(
        "SELECT * FROM books WHERE title LIKE ? OR author LIKE ? OR category LIKE ? ORDER BY title",
        (like, like, like)).fetchall()
    view = "list" if request.args.get("view") == "list" else "shelf"
    return render_template("books.html", books=books, q=q, view=view)


@bp.route("/add", methods=("GET", "POST"))
@roles_required(*STAFF)
def add():
    if request.method == "POST":
        data, error = _parse_book_form(request.form)
        if error:
            flash(error, "error")
        else:
            db = get_db()
            db.execute("INSERT INTO books (title, author, category, total_copies, available_copies, isbn) "
                       "VALUES (?, ?, ?, ?, ?, ?)", (*data[:4], data[3], data[4]))
            db.commit()
            flash("Book added.", "success")
            return redirect(url_for("books.catalogue"))
    return render_template("book_form.html", book=None)


@bp.route("/<int:book_id>/edit", methods=("GET", "POST"))
@roles_required(*STAFF)
def edit(book_id):
    db = get_db()
    book = db.execute("SELECT * FROM books WHERE book_id = ?", (book_id,)).fetchone()
    if book is None:
        flash("Book not found.", "error")
        return redirect(url_for("books.catalogue"))
    if request.method == "POST":
        data, error = _parse_book_form(request.form)
        issued = book["total_copies"] - book["available_copies"]
        if error:
            flash(error, "error")
        elif data[3] < issued:
            flash(f"{issued} copies are currently issued, so total copies cannot be below {issued}.", "error")
        else:
            db.execute("UPDATE books SET title=?, author=?, category=?, total_copies=?, available_copies=?, isbn=? "
                       "WHERE book_id=?", (*data[:4], data[3] - issued, data[4], book_id))
            db.commit()
            flash("Book updated.", "success")
            return redirect(url_for("books.catalogue"))
    return render_template("book_form.html", book=book)


@bp.route("/<int:book_id>/delete", methods=("POST",))
@roles_required(*STAFF)
def delete(book_id):
    db = get_db()
    if db.execute("SELECT 1 FROM transactions WHERE book_id = ? LIMIT 1", (book_id,)).fetchone():
        flash("This book has borrowing records and cannot be deleted.", "error")
    else:
        db.execute("DELETE FROM books WHERE book_id = ?", (book_id,))
        db.commit()
        flash("Book deleted.", "success")
    return redirect(url_for("books.catalogue"))
