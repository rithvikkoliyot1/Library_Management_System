"""Process 1.0 - User Management: registration, login, sessions, role-based access."""
import functools
import sqlite3
from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from database import get_db

bp = Blueprint("auth", __name__)
MIN_PASSWORD_LENGTH = 8


@bp.before_app_request
def load_logged_in_user():
    user_id = session.get("user_id")
    g.user = None
    if user_id is not None:
        g.user = get_db().execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()


def login_required(view):
    @functools.wraps(view)
    def wrapped(**kwargs):
        if g.user is None:
            flash("Please log in to continue.", "error")
            return redirect(url_for("auth.login"))
        return view(**kwargs)
    return wrapped


def roles_required(*roles):
    """Role-based access control (security requirement)."""
    def decorator(view):
        @functools.wraps(view)
        @login_required
        def wrapped(**kwargs):
            if g.user["role"] not in roles:
                flash("You do not have permission to open that page.", "error")
                return redirect(url_for("index"))
            return view(**kwargs)
        return wrapped
    return decorator


def create_user(db, name, email, password, role="student"):
    """Validate and insert a user. Returns (ok, message)."""
    name, email = (name or "").strip(), (email or "").strip().lower()
    if not name or not email or "@" not in email:
        return False, "Enter a name and a valid email address."
    if len(password or "") < MIN_PASSWORD_LENGTH:
        return False, f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
    try:
        db.execute("INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
                   (name, email, generate_password_hash(password), role))
        db.commit()
    except sqlite3.IntegrityError:
        return False, "An account with that email already exists."
    return True, "Account created."


@bp.route("/register", methods=("GET", "POST"))
def register():
    if request.method == "POST":
        if request.form.get("password") != request.form.get("confirm"):
            flash("Passwords do not match.", "error")
        else:
            ok, msg = create_user(get_db(), request.form.get("name"), request.form.get("email"),
                                  request.form.get("password"), "student")
            flash(msg + (" You can log in now." if ok else ""), "success" if ok else "error")
            if ok:
                return redirect(url_for("auth.login"))
    return render_template("register.html")


@bp.route("/login", methods=("GET", "POST"))
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user is None or not check_password_hash(user["password_hash"], request.form.get("password") or ""):
            flash("Invalid email or password.", "error")  # same message for both cases
        else:
            session.clear()
            session["user_id"] = user["user_id"]
            return redirect(url_for("index"))
    return render_template("login.html")


@bp.route("/logout", methods=("POST",))
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
