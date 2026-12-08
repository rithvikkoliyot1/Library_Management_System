"""Process 5.0 - Recommendation System: content/category-based, driven by borrowing history.

Pipeline (as designed): 1 borrowing history -> 2 category/author analysis -> 3 find similar books
-> 4 filter (already borrowed, unavailable) -> 5 display. No machine learning is used.
"""
from collections import Counter, defaultdict
from flask import Blueprint, g, render_template
from authentication import roles_required
from database import get_db

bp = Blueprint("recommendations", __name__)


def recommend(db, user_id, limit=5):
    history = db.execute("SELECT b.book_id, b.category, b.author FROM transactions t "
                         "JOIN books b ON b.book_id = t.book_id WHERE t.user_id = ?", (user_id,)).fetchall()
    if not history:
        return []
    categories = Counter(h["category"] for h in history)          # step 2
    authors = Counter(h["author"] for h in history)
    borrowed = {h["book_id"] for h in history}
    by_category = defaultdict(list)
    for b in db.execute("SELECT * FROM books WHERE available_copies > 0"):   # steps 3-4
        if b["book_id"] in borrowed or categories.get(b["category"], 0) == 0:
            continue
        n, a = categories[b["category"]], authors.get(b["author"], 0)
        reason = f"You borrowed {n} book{'s' if n > 1 else ''} in {b['category']}"
        if a:
            reason += f" and {a} by {b['author']}"
        by_category[b["category"]].append({"book": b, "score": 2 * n + a, "reason": reason})
    for items in by_category.values():
        items.sort(key=lambda r: (-r["score"], r["book"]["title"]))
    # Round-robin across the user's categories (most-borrowed first) so one category cannot
    # crowd out the others - the fairness/diversity mitigation from the ethics table.
    ordered = sorted(by_category, key=lambda c: -categories[c])
    result = []
    while len(result) < limit and any(by_category[c] for c in ordered):
        for c in ordered:
            if by_category[c] and len(result) < limit:
                result.append(by_category[c].pop(0))
    return result


@bp.route("/recommendations")
@roles_required("student")
def show():
    return render_template("recommendations.html", recs=recommend(get_db(), g.user["user_id"]))
