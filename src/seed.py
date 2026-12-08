"""Load demo data. Run once: python src/seed.py   (demo passwords are for local testing only)"""
from datetime import date, timedelta
from werkzeug.security import generate_password_hash
from app import create_app
from database import get_db

USERS = [("Admin User", "admin@library.test", "Admin@123", "admin"),
         ("Lina Librarian", "librarian@library.test", "Librarian@123", "librarian"),
         ("Rahul Verma", "rahul@student.test", "Student@123", "student"),
         ("Priya Nair", "priya@student.test", "Student@123", "student")]

BOOKS = [  # (title, author, category, copies) - sample data with placeholder author names
    ("Python Programming", "A. Sharma", "Programming", 3), ("Java Fundamentals", "R. Menon", "Programming", 2),
    ("Advanced Python Programming", "A. Sharma", "Programming", 2), ("C Programming", "K. Iyer", "Programming", 3),
    ("Web Development Basics", "S. Rao", "Programming", 2),
    ("Data Structures", "M. Gupta", "Computer Science", 3), ("Algorithms and Data Structures", "M. Gupta", "Computer Science", 2),
    ("Introduction to Machine Learning", "T. Das", "Computer Science", 2), ("Operating System Concepts", "P. Joshi", "Computer Science", 2),
    ("Database Systems", "N. Kapoor", "Computer Science", 2), ("Compiler Design", "V. Bose", "Computer Science", 1),
    ("Discrete Mathematics", "L. Pillai", "Mathematics", 2), ("Linear Algebra", "H. Khan", "Mathematics", 2),
    ("Probability and Statistics", "D. Reddy", "Mathematics", 2), ("Classical Mechanics", "J. Thomas", "Physics", 2),
    ("Modern Physics", "B. Singh", "Physics", 2), ("Short Stories Collection", "E. Fernandes", "Literature", 2),
    ("Poetry for Beginners", "C. Dutta", "Literature", 1),
    # real titles: their covers load from Open Library (needs internet) because an ISBN is set
    ("Clean Code", "Robert C. Martin", "Programming", 2, "9780132350884"),
    ("Python Crash Course", "Eric Matthes", "Programming", 2, "9781593279288"),
    ("Introduction to Algorithms", "Cormen, Leiserson, Rivest, Stein", "Computer Science", 2, "9780262033848"),
    ("A Brief History of Time", "Stephen Hawking", "Physics", 2, "9780553380163"),
    ("The Hobbit", "J.R.R. Tolkien", "Literature", 2, "9780547928227")]

if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        db = get_db()
        if db.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
            raise SystemExit("Database already has data - delete library.db to reseed.")
        for n, e, p, r in USERS:
            db.execute("INSERT INTO users (name,email,password_hash,role) VALUES (?,?,?,?)", (n, e, generate_password_hash(p), r))
        for t, a, c, k, *rest in BOOKS:
            db.execute("INSERT INTO books (title,author,category,total_copies,available_copies,isbn) VALUES (?,?,?,?,?,?)", (t, a, c, k, k, rest[0] if rest else None))
        ids = {t: i for i, t in db.execute("SELECT book_id, title FROM books")}
        today = date.today()
        # Rahul: two returned Programming/CS loans + one active; Priya holds the only Compiler Design copy
        loans = [(3, "Python Programming", 40, 28), (3, "Java Fundamentals", 30, 18), (3, "Data Structures", 5, None),
                 (4, "Compiler Design", 3, None)]
        for uid, title, issued_ago, returned_ago in loans:
            issue = today - timedelta(days=issued_ago)
            db.execute("INSERT INTO transactions (user_id,book_id,issue_date,due_date,return_date) VALUES (?,?,?,?,?)",
                       (uid, ids[title], issue.isoformat(), (issue + timedelta(days=14)).isoformat(),
                        (today - timedelta(days=returned_ago)).isoformat() if returned_ago else None))
            if not returned_ago:
                db.execute("UPDATE books SET available_copies = available_copies - 1 WHERE book_id = ?", (ids[title],))
        db.commit()
        print("Seeded. Logins: admin@library.test / Admin@123, librarian@library.test / Librarian@123, rahul@student.test / Student@123")
