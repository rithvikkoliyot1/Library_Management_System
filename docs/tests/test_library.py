"""Run all tests:  python -m unittest discover -s tests -v   (from the project root)"""
import os, re, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from werkzeug.security import generate_password_hash
from app import create_app
from database import get_db
from recommendations import recommend
from transactions import issue_book, return_book

# IDs after setUp: users 1 admin, 2 librarian, 3 Rahul, 4 Priya
# books 1 Python Programming(2) 2 Java Fundamentals(1) 3 Advanced Python(1) 4 Data Structures(1)
#       5 Algorithms(1) 6 Poetry(1) 7 Compiler Design(1)
USERS = [("Admin", "admin@t.test", "admin"), ("Lib", "lib@t.test", "librarian"),
         ("Rahul", "rahul@t.test", "student"), ("Priya", "priya@t.test", "student")]
BOOKS = [("Python Programming", "A", "Programming", 2), ("Java Fundamentals", "B", "Programming", 1),
         ("Advanced Python", "A", "Programming", 1), ("Data Structures", "C", "Computer Science", 1),
         ("Algorithms", "C", "Computer Science", 1), ("Poetry", "D", "Literature", 1),
         ("Compiler Design", "E", "Computer Science", 1)]


class Browser:
    """Test client that submits the CSRF token the way a real browser form would."""
    def __init__(self, app):
        self.c = app.test_client()

    def _token(self, page):
        html = self.c.get(page).get_data(as_text=True)
        return re.search(r'name="_csrf" value="([^"]+)"', html).group(1)

    def post(self, url, data=None, page="/login"):
        data = dict(data or {}, _csrf=self._token(page))
        return self.c.post(url, data=data, follow_redirects=True).get_data(as_text=True)

    def get(self, url):
        return self.c.get(url, follow_redirects=True).get_data(as_text=True)

    def login(self, email, password="Password1"):
        return self.post("/login", {"email": email, "password": password})


class LibraryTestCase(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db"); os.close(fd)
        self.app = create_app({"DATABASE": self.path, "TESTING": True, "SECRET_KEY": "test"})
        with self.app.app_context():
            db = get_db()
            for n, e, r in USERS:
                db.execute("INSERT INTO users (name,email,password_hash,role) VALUES (?,?,?,?)",
                           (n, e, generate_password_hash("Password1"), r))
            for t, a, c, k in BOOKS:
                db.execute("INSERT INTO books (title,author,category,total_copies,available_copies) VALUES (?,?,?,?,?)", (t, a, c, k, k))
            db.commit()

    def tearDown(self):
        os.unlink(self.path)

    def as_user(self, email):
        b = Browser(self.app); b.login(email); return b

    def q(self, sql, *args):
        with self.app.app_context():
            return get_db().execute(sql, args).fetchone()[0]


class PlannedTestCases(LibraryTestCase):
    """The nine test cases from the project plan."""
    def test_valid_login(self):
        self.assertIn("Welcome, Rahul", Browser(self.app).login("rahul@t.test"))

    def test_invalid_password(self):
        self.assertIn("Invalid email or password.", Browser(self.app).login("rahul@t.test", "wrong"))

    def test_search_existing_book(self):
        html = self.as_user("rahul@t.test").get("/books/?q=python")
        self.assertIn("Python Programming", html); self.assertNotIn("Poetry", html)

    def test_search_unavailable_book_shows_zero(self):
        with self.app.app_context():
            issue_book(get_db(), 3, 2)
        self.assertIn("0 of 1 available", self.as_user("rahul@t.test").get("/books/?q=java"))

    def test_issue_available_book(self):
        with self.app.app_context():
            ok, _ = issue_book(get_db(), 3, 1)
        self.assertTrue(ok)
        self.assertEqual(self.q("SELECT available_copies FROM books WHERE book_id=1"), 1)
        self.assertEqual(self.q("SELECT COUNT(*) FROM transactions"), 1)

    def test_issue_unavailable_book_rejected(self):
        with self.app.app_context():
            db = get_db(); issue_book(db, 3, 2)
            ok, msg = issue_book(db, 4, 2)
        self.assertFalse(ok); self.assertIn("Book Not Available", msg)
        self.assertEqual(self.q("SELECT COUNT(*) FROM transactions"), 1)   # no transaction created

    def test_return_issued_book(self):
        with self.app.app_context():
            db = get_db(); issue_book(db, 3, 1); ok, _ = return_book(db, 3, 1)
        self.assertTrue(ok)
        self.assertEqual(self.q("SELECT available_copies FROM books WHERE book_id=1"), 2)
        self.assertIsNotNone(self.q("SELECT return_date FROM transactions"))

    def test_return_unissued_book_error(self):
        with self.app.app_context():
            ok, msg = return_book(get_db(), 3, 1)
        self.assertFalse(ok); self.assertIn("No active issue", msg)

    def test_recommendation_request(self):
        with self.app.app_context():
            db = get_db(); issue_book(db, 3, 1); return_book(db, 3, 1)
            titles = [r["book"]["title"] for r in recommend(db, 3)]
        self.assertIn("Advanced Python", titles)


class Recommendations(LibraryTestCase):
    def test_excludes_borrowed_unavailable_and_unrelated(self):
        with self.app.app_context():
            db = get_db()
            issue_book(db, 3, 1); return_book(db, 3, 1)   # Programming
            issue_book(db, 3, 4)                           # Computer Science
            issue_book(db, 4, 5)                           # Priya takes the only Algorithms copy
            titles = [r["book"]["title"] for r in recommend(db, 3)]
        self.assertNotIn("Python Programming", titles); self.assertNotIn("Data Structures", titles)
        self.assertNotIn("Algorithms", titles); self.assertNotIn("Poetry", titles)
        self.assertTrue({"Advanced Python", "Compiler Design"} <= set(titles))

    def test_diverse_across_categories(self):
        with self.app.app_context():
            db = get_db(); issue_book(db, 3, 1); issue_book(db, 3, 2); issue_book(db, 3, 4)
            cats = {r["book"]["category"] for r in recommend(db, 3, limit=2)}
        self.assertEqual(cats, {"Programming", "Computer Science"})

    def test_no_history_no_recommendations(self):
        with self.app.app_context():
            self.assertEqual(recommend(get_db(), 3), [])

    def test_dashboard_shows_recommendations(self):
        with self.app.app_context():
            issue_book(get_db(), 3, 1)
        self.assertIn("Advanced Python", self.as_user("rahul@t.test").get("/"))


class IssueReturnRules(LibraryTestCase):
    def test_same_book_twice_to_same_student(self):
        with self.app.app_context():
            db = get_db(); issue_book(db, 3, 1); ok, msg = issue_book(db, 3, 1)
        self.assertFalse(ok); self.assertIn("already has", msg)

    def test_unknown_student_book_and_non_student(self):
        with self.app.app_context():
            db = get_db()
            self.assertFalse(issue_book(db, 999, 1)[0])
            self.assertFalse(issue_book(db, 3, 999)[0])
            self.assertFalse(issue_book(db, 2, 1)[0])      # a librarian is not a member

    def test_librarian_issue_and_return_via_web(self):
        b = self.as_user("lib@t.test")
        self.assertIn("to Rahul", b.post("/transactions/issue", {"student_id": 3, "book_id": 1}, page="/transactions/issue"))
        self.assertIn("Return recorded", b.post("/transactions/return", {"student_id": 3, "book_id": 1}, page="/transactions/issue"))


class BookManagement(LibraryTestCase):
    def test_add_edit_delete(self):
        b = self.as_user("admin@t.test")
        self.assertIn("Book added", b.post("/books/add", {"title": "New Book", "author": "Z", "category": "Art", "total_copies": 2}, page="/books/add"))
        bid = self.q("SELECT book_id FROM books WHERE title='New Book'")
        self.assertIn("Book updated", b.post(f"/books/{bid}/edit", {"title": "New 2", "author": "Z", "category": "Art", "total_copies": 3}, page=f"/books/{bid}/edit"))
        self.assertIn("Book deleted", b.post(f"/books/{bid}/delete", {}, page="/books/"))

    def test_cannot_delete_book_with_history(self):
        with self.app.app_context():
            issue_book(get_db(), 3, 1)
        self.assertIn("cannot be deleted", self.as_user("admin@t.test").post("/books/1/delete", {}, page="/books/"))

    def test_cannot_reduce_copies_below_issued(self):
        with self.app.app_context():
            issue_book(get_db(), 3, 1); issue_book(get_db(), 4, 1)
        html = self.as_user("admin@t.test").post("/books/1/edit", {"title": "Python Programming", "author": "A", "category": "Programming", "total_copies": 1}, page="/books/1/edit")
        self.assertIn("currently issued", html)


class SecurityAndAccounts(LibraryTestCase):
    def test_register_and_duplicate_email(self):
        form = {"name": "New", "email": "new@t.test", "password": "Password1", "confirm": "Password1"}
        b = Browser(self.app)
        self.assertIn("Account created", b.post("/register", form, page="/register"))
        self.assertIn("already exists", b.post("/register", form, page="/register"))

    def test_short_password_rejected(self):
        form = {"name": "X", "email": "x@t.test", "password": "short", "confirm": "short"}
        self.assertIn("at least 8", Browser(self.app).post("/register", form, page="/register"))

    def test_passwords_are_hashed(self):
        self.assertNotIn("Password1", self.q("SELECT password_hash FROM users WHERE user_id=3"))

    def test_login_required(self):
        self.assertIn("Please log in", Browser(self.app).get("/books/"))

    def test_student_blocked_from_staff_pages(self):
        b = self.as_user("rahul@t.test")
        for url in ("/books/add", "/transactions/issue", "/transactions/records", "/users"):
            self.assertIn("do not have permission", b.get(url), url)

    def test_librarian_blocked_from_user_admin(self):
        self.assertIn("do not have permission", self.as_user("lib@t.test").get("/users"))

    def test_post_without_csrf_token_rejected(self):
        r = self.app.test_client().post("/login", data={"email": "rahul@t.test", "password": "Password1"})
        self.assertEqual(r.status_code, 400)


class Covers(LibraryTestCase):
    def test_invalid_isbn_rejected_and_valid_isbn_normalised(self):
        b = self.as_user("admin@t.test")
        bad = b.post("/books/add", {"title": "T", "author": "A", "category": "C", "total_copies": 1, "isbn": "12345"}, page="/books/add")
        self.assertIn("ISBN must be 10 or 13 digits", bad)
        b.post("/books/add", {"title": "T", "author": "A", "category": "C", "total_copies": 1, "isbn": "978-0-13-235088-4"}, page="/books/add")
        self.assertEqual(self.q("SELECT isbn FROM books WHERE title='T'"), "9780132350884")

    def test_shelf_view_shows_cover_image_for_isbn_and_generated_cover_otherwise(self):
        with self.app.app_context():
            get_db().execute("UPDATE books SET isbn='9780132350884' WHERE book_id=1"); get_db().commit()
        html = self.as_user("rahul@t.test").get("/books/")
        self.assertIn("shelf-grid", html)
        self.assertIn("covers.openlibrary.org/b/isbn/9780132350884-M.jpg", html)
        self.assertEqual(html.count("covers.openlibrary.org"), 1)          # others use the generated cover
        self.assertIn('class="ct">Poetry</span>', html)

    def test_list_view_still_available_with_staff_actions(self):
        html = self.as_user("lib@t.test").get("/books/?view=list")
        self.assertIn("<table>", html); self.assertIn("Delete", html)

    def test_existing_database_without_isbn_column_is_migrated(self):
        import sqlite3
        fd, old = tempfile.mkstemp(suffix=".db"); os.close(fd)
        con = sqlite3.connect(old)
        con.executescript("CREATE TABLE books (book_id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, author TEXT NOT NULL, "
                          "category TEXT NOT NULL, total_copies INTEGER NOT NULL, available_copies INTEGER NOT NULL);"
                          "INSERT INTO books (title,author,category,total_copies,available_copies) VALUES ('Old Book','X','Y',1,1);")
        con.commit(); con.close()
        app = create_app({"DATABASE": old, "TESTING": True})
        with app.app_context():
            cols = {r["name"] for r in get_db().execute("PRAGMA table_info(books)")}
            self.assertIn("isbn", cols)
            self.assertEqual(get_db().execute("SELECT title FROM books").fetchone()[0], "Old Book")
        os.unlink(old)


if __name__ == "__main__":
    unittest.main()
