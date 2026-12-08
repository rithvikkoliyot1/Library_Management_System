"""Application entry point (Application Layer). Run: python src/app.py"""
import os
import secrets
from zlib import crc32
from flask import Flask, abort, flash, g, render_template, request, session
import authentication, books, database, recommendations, transactions
from authentication import login_required, roles_required


def create_app(config=None):
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-me"),
        DATABASE=os.path.join(os.path.dirname(__file__), "..", "library.db"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if config:
        app.config.update(config)
    database.init_app(app)
    # stable colour per category for the 'book spine' accents (10 colours, defined in style.css)
    app.jinja_env.filters["spine"] = lambda c: f"s{crc32(str(c).lower().encode()) % 10}"
    for module in (authentication, books, transactions, recommendations):
        app.register_blueprint(module.bp)

    @app.before_request
    def csrf_protect():
        if request.method == "POST" and (not session.get("_csrf") or session["_csrf"] != request.form.get("_csrf")):
            abort(400, "Invalid or missing form token. Reload the page and try again.")

    @app.context_processor
    def inject_csrf():
        session.setdefault("_csrf", secrets.token_hex(16))
        return {"csrf_token": session["_csrf"]}

    @app.route("/")
    @login_required
    def index():
        db = database.get_db()
        if g.user["role"] == "student":
            loans = transactions._records(db, "active", g.user["user_id"])
            return render_template("dashboard.html", loans=loans,
                                   recs=recommendations.recommend(db, g.user["user_id"], limit=3))
        one = lambda sql: db.execute(sql).fetchone()[0]
        stats = {
            "Book titles": one("SELECT COUNT(*) FROM books"),
            "Copies available": one("SELECT COALESCE(SUM(available_copies),0) FROM books"),
            "Active loans": one("SELECT COUNT(*) FROM transactions WHERE return_date IS NULL"),
            "Overdue loans": one("SELECT COUNT(*) FROM transactions WHERE return_date IS NULL AND due_date < date('now')"),
            "Students": one("SELECT COUNT(*) FROM users WHERE role = 'student'"),
        }
        return render_template("dashboard.html", stats=stats)

    @app.route("/users", methods=("GET", "POST"))
    @roles_required("admin")
    def users():
        db = database.get_db()
        if request.method == "POST":
            role = request.form.get("role") if request.form.get("role") in ("student", "librarian") else "student"
            ok, msg = authentication.create_user(db, request.form.get("name"), request.form.get("email"),
                                                 request.form.get("password"), role)
            flash(msg, "success" if ok else "error")
        rows = db.execute("SELECT user_id, name, email, role, created_at FROM users ORDER BY user_id").fetchall()
        return render_template("users.html", users=rows)

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
