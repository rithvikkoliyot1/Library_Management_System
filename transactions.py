"""Processes 3.0 Issue/Return Management and 4.0 Borrowing History."""
from datetime import date, timedelta
from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from authentication import login_required, roles_required
from database import get_db

bp = Blueprint("transactions", __name__)
STAFF = ("admin", "librarian")
LOAN_DAYS = 14  # assumption: standard loan period, documented in requirements


def issue_book(db, user_id, book_id, today=None):
    """Book Issue (DFD 3.1-3.6). Returns (ok, message). No transaction is created on failure."""
    today = today or date.today()
    student = db.execute("SELECT * FROM users WHERE user_id = ? AND role = 'student'", (user_id,)).fetchone()
    if student is None:                                                    # 3.2 verify membership
        return False, "Student not found. Check the student ID."
    book = db.execute("SELECT * FROM books WHERE book_id = ?", (book_id,)).fetchone()
    if book is None:
        return False, "Book not found. Check the book ID."
    if db.execute("SELECT 1 FROM transactions WHERE user_id=? AND book_id=? AND return_date IS NULL",
                  (user_id, book_id)).fetchone():
        return False, f"{student['name']} already has '{book['title']}' issued."
    # 3.3 check availability + 3.5 update availability in one atomic statement
    cur = db.execute("UPDATE books SET available_copies = available_copies - 1 "
                     "WHERE book_id = ? AND available_copies > 0", (book_id,))
    if cur.rowcount == 0:
        db.rollback()
        return False, f"Book Not Available: '{book['title']}' has no copies left."
    due = today + timedelta(days=LOAN_DAYS)
    db.execute("INSERT INTO transactions (user_id, book_id, issue_date, due_date) VALUES (?, ?, ?, ?)",
               (user_id, book_id, today.isoformat(), due.isoformat()))        # 3.4 record transaction
    db.commit()
    return True, f"Issued '{book['title']}' to {student['name']}. Due on {due.isoformat()}."  # 3.6


def return_book(db, user_id, book_id, today=None):
    """Book Return (DFD 3.7-3.12). Returns (ok, message)."""
    today = today or date.today()
    tx = db.execute("SELECT t.*, b.title FROM transactions t JOIN books b ON b.book_id = t.book_id "
                    "WHERE t.user_id=? AND t.book_id=? AND t.return_date IS NULL",
                    (user_id, book_id)).fetchone()
    if tx is None:                                                         # 3.8 / 3.9 verify
        return False, "No active issue found for this student and book."
    db.execute("UPDATE transactions SET return_date = ? WHERE transaction_id = ?",
               (today.isoformat(), tx["transaction_id"]))                    # 3.10 update transaction
    db.execute("UPDATE books SET available_copies = available_copies + 1 WHERE book_id = ?", (book_id,))  # 3.11
    db.commit()
    return True, f"Return recorded for '{tx['title']}'."                     # 3.12


def _ids(form):
    try:
        return int(form.get("student_id", "")), int(form.get("book_id", ""))
    except ValueError:
        return None, None


@bp.route("/transactions/issue", methods=("GET", "POST"))
@roles_required(*STAFF)
def issue():
    if request.method == "POST":
        student_id, book_id = _ids(request.form)
        if student_id is None:
            flash("Enter numeric student and book IDs.", "error")
        else:
            ok, msg = issue_book(get_db(), student_id, book_id)
            flash(msg, "success" if ok else "error")
        return redirect(url_for("transactions.issue"))
    return render_template("issue_return.html", loans=_records(get_db(), "active"))


@bp.route("/transactions/return", methods=("POST",))
@roles_required(*STAFF)
def return_():
    student_id, book_id = _ids(request.form)
    if student_id is None:
        flash("Enter numeric student and book IDs.", "error")
    else:
        ok, msg = return_book(get_db(), student_id, book_id)
        flash(msg, "success" if ok else "error")
    return redirect(url_for("transactions.issue"))


def _records(db, status="all", user_id=None):
    sql = ("SELECT t.*, u.name AS student, b.title, b.author, b.category, b.isbn, "
           "CAST(julianday(t.due_date) - julianday(date('now')) AS INTEGER) AS days_left, "
           "CASE WHEN t.return_date IS NULL AND t.due_date < date('now') THEN 1 ELSE 0 END AS overdue "
           "FROM transactions t JOIN users u ON u.user_id=t.user_id JOIN books b ON b.book_id=t.book_id WHERE 1=1")
    args = []
    if user_id is not None:
        sql += " AND t.user_id = ?"; args.append(user_id)
    if status == "active":
        sql += " AND t.return_date IS NULL"
    elif status == "returned":
        sql += " AND t.return_date IS NOT NULL"
    elif status == "overdue":
        sql += " AND t.return_date IS NULL AND t.due_date < date('now')"
    return db.execute(sql + " ORDER BY t.transaction_id DESC", args).fetchall()


@bp.route("/transactions/records")
@roles_required(*STAFF)
def records():
    status = request.args.get("status", "all")
    return render_template("records.html", records=_records(get_db(), status), status=status)


@bp.route("/history")
@login_required
def history():
    return render_template("history.html", records=_records(get_db(), "all", g.user["user_id"]))
