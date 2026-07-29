import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, abort, flash, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

from book_api_service import get_bestsellers, get_book, get_books
from gemini_service import make_book_preview, make_easy_text
from flux_service import generate_mood_image


app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-only-change-this-secret")
app.config["DATABASE"] = BASE_DIR / "dippingbook.db"


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript((BASE_DIR / "schema.sql").read_text(encoding="utf-8"))
    db.commit()


@app.context_processor
def common_data():
    return {"logged_in_user": session.get("username")}


@app.route("/")
def home():
    return render_template(
        "index.html",
        page="home",
        bestsellers=get_bestsellers(10),
    )


@app.route("/about")
def about():
    return render_template("about.html", page="about")


@app.route("/books")
def books():
    genre = request.args.get("genre", "전체").strip() or "전체"
    query = request.args.get("q", "").strip()
    page_number = max(request.args.get("page", 1, type=int), 1)
    book_list = get_books(genre=genre, query=query, page=page_number, max_results=12)
    heading = f"‘{query}’ 검색 결과" if query else f"{genre} 도서 목록"
    return render_template(
        "books.html",
        page="books",
        books=book_list,
        genre=genre,
        query=query,
        heading=heading,
        page_number=page_number,
        has_next=len(book_list) == 12,
    )


@app.route("/book/<book_id>")
def book_detail(book_id):
    book = get_book(book_id)
    if not book:
        abort(404)
    db = get_db()
    comments = db.execute(
        "SELECT * FROM book_comments WHERE book_key=? ORDER BY id DESC", (book_id,)
    ).fetchall()
    like_count = db.execute(
        "SELECT COUNT(*) FROM book_likes WHERE book_key=?", (book_id,)
    ).fetchone()[0]
    liked = False
    if session.get("user_id"):
        liked = db.execute(
            "SELECT 1 FROM book_likes WHERE book_key=? AND user_id=?",
            (book_id, session["user_id"]),
        ).fetchone() is not None
    return render_template(
        "detail.html",
        page="books",
        book=book,
        comments=comments,
        like_count=like_count,
        liked=liked,
    )


@app.post("/book/<book_id>/like")
def book_like(book_id):
    if not session.get("user_id"):
        flash("좋아요를 누르려면 먼저 로그인해 주세요.")
        return redirect(url_for("login"))
    db = get_db()
    exists = db.execute(
        "SELECT 1 FROM book_likes WHERE book_key=? AND user_id=?",
        (book_id, session["user_id"]),
    ).fetchone()
    if exists:
        db.execute(
            "DELETE FROM book_likes WHERE book_key=? AND user_id=?",
            (book_id, session["user_id"]),
        )
    else:
        db.execute(
            "INSERT INTO book_likes(book_key, user_id) VALUES (?, ?)",
            (book_id, session["user_id"]),
        )
    db.commit()
    return redirect(url_for("book_detail", book_id=book_id))


@app.post("/book/<book_id>/comment")
def book_comment(book_id):
    if not session.get("user_id"):
        flash("댓글을 쓰려면 먼저 로그인해 주세요.")
        return redirect(url_for("login"))
    content = request.form.get("content", "").strip()
    if content:
        db = get_db()
        db.execute(
            "INSERT INTO book_comments(book_key, user_id, nickname, content) VALUES (?, ?, ?, ?)",
            (book_id, session["user_id"], session["username"], content),
        )
        db.commit()
    return redirect(url_for("book_detail", book_id=book_id))


@app.post("/api/easy-text")
def easy_text():
    description = request.get_json(silent=True) or {}
    text = str(description.get("text", "")).strip()
    if not text:
        return jsonify(ok=False, message="바꿀 책 소개가 없습니다."), 400
    result, used_api = make_easy_text(text)
    return jsonify(ok=True, result=result, used_api=used_api)


@app.post("/api/ai-preview")
def ai_preview():
    payload = request.get_json(silent=True) or {}
    book_key = str(payload.get("book_key", "")).strip()
    text = str(payload.get("text", "")).strip()
    if not book_key or not text:
        return jsonify(ok=False, message="책 정보가 없습니다."), 400

    db = get_db()
    cached = db.execute(
        "SELECT * FROM ai_previews WHERE book_key=?", (book_key,)
    ).fetchone()
    old_fallback = (
        cached
        and (
            cached["easy_text"].startswith("쉽게 말하면,")
            or "no text, no letters, no book cover" in cached["visual_prompt"]
        )
    )
    if cached and cached["image_path"] and not old_fallback:
        return jsonify(
            ok=True,
            easy_text=cached["easy_text"],
            visual_prompt=cached["visual_prompt"],
            image_url=cached["image_path"],
            cached=True,
        )

    preview = make_book_preview(text)
    if not preview["used_api"]:
        return jsonify(
            ok=False,
            message="Gemini 쉬운 글 생성에 실패했습니다. 잠시 후 다시 시도해 주세요.",
            easy_text=preview["easy_text"],
            image_url=None,
            used_gemini=False,
            cached=False,
        ), 502
    image_url, image_error = generate_mood_image(
        book_key, preview["visual_prompt"]
    )

    if image_url and preview["used_api"]:
        db.execute(
            """INSERT INTO ai_previews(book_key, easy_text, visual_prompt, image_path)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(book_key) DO UPDATE SET
                 easy_text=excluded.easy_text,
                 visual_prompt=excluded.visual_prompt,
                 image_path=excluded.image_path""",
            (
                book_key,
                preview["easy_text"],
                preview["visual_prompt"],
                image_url,
            ),
        )
        db.commit()

    return jsonify(
        ok=True,
        easy_text=preview["easy_text"],
        visual_prompt=preview["visual_prompt"],
        image_url=image_url,
        image_error=image_error,
        gemini_error=None,
        used_gemini=preview["used_api"],
        cached=False,
    )


@app.route("/nearby")
def nearby():
    return render_template("nearby.html", page="nearby")


@app.route("/mypage")
def mypage():
    if not session.get("user_id"):
        flash("마이페이지를 보려면 먼저 로그인해 주세요.")
        return redirect(url_for("login"))
    db = get_db()
    user = db.execute(
        "SELECT id, username, name, birth FROM users WHERE id=?",
        (session["user_id"],),
    ).fetchone()
    if not user:
        session.clear()
        return redirect(url_for("login"))
    stats = {
        "posts": db.execute(
            "SELECT COUNT(*) FROM community_posts WHERE user_id=?", (user["id"],)
        ).fetchone()[0],
        "community_comments": db.execute(
            "SELECT COUNT(*) FROM community_comments WHERE user_id=?", (user["id"],)
        ).fetchone()[0],
        "book_comments": db.execute(
            "SELECT COUNT(*) FROM book_comments WHERE user_id=?", (user["id"],)
        ).fetchone()[0],
        "likes": (
            db.execute(
                "SELECT COUNT(*) FROM community_likes WHERE user_id=?", (user["id"],)
            ).fetchone()[0]
            + db.execute(
                "SELECT COUNT(*) FROM book_likes WHERE user_id=?", (user["id"],)
            ).fetchone()[0]
        ),
    }
    recent_posts = db.execute(
        """SELECT id, category, title, created_at
           FROM community_posts WHERE user_id=?
           ORDER BY id DESC LIMIT 5""",
        (user["id"],),
    ).fetchall()
    return render_template(
        "mypage.html", page="mypage", user=user, stats=stats, recent_posts=recent_posts
    )


@app.route("/community")
def community():
    category = request.args.get("category", "전체")
    db = get_db()
    if category == "전체":
        posts = db.execute("SELECT * FROM community_posts ORDER BY id DESC").fetchall()
    else:
        posts = db.execute(
            "SELECT * FROM community_posts WHERE category=? ORDER BY id DESC", (category,)
        ).fetchall()
    comments = db.execute(
        "SELECT * FROM community_comments ORDER BY id"
    ).fetchall()
    comment_map = {}
    for comment in comments:
        comment_map.setdefault(comment["post_id"], []).append(comment)
    like_rows = db.execute(
        "SELECT post_id, COUNT(*) AS count FROM community_likes GROUP BY post_id"
    ).fetchall()
    like_map = {row["post_id"]: row["count"] for row in like_rows}
    liked_posts = set()
    if session.get("user_id"):
        liked_posts = {
            row["post_id"]
            for row in db.execute(
                "SELECT post_id FROM community_likes WHERE user_id=?",
                (session["user_id"],),
            ).fetchall()
        }
    return render_template(
        "community.html",
        page="community",
        posts=posts,
        category=category,
        comment_map=comment_map,
        like_map=like_map,
        liked_posts=liked_posts,
    )


@app.post("/community/new")
def community_new():
    if not session.get("user_id"):
        flash("글을 쓰려면 먼저 로그인해 주세요.")
        return redirect(url_for("login"))
    category = request.form.get("category", "감상 나눔")
    title = request.form.get("title", "").strip()
    content = request.form.get("content", "").strip()
    book_title = request.form.get("book_title", "").strip()
    if title and content:
        db = get_db()
        db.execute(
            """INSERT INTO community_posts
               (category, title, content, book_title, user_id, nickname)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (category, title, content, book_title, session["user_id"], session["username"]),
        )
        db.commit()
    return redirect(url_for("community"))


@app.post("/community/<int:post_id>/comment")
def community_comment(post_id):
    if not session.get("user_id"):
        flash("댓글을 쓰려면 먼저 로그인해 주세요.")
        return redirect(url_for("login"))
    content = request.form.get("content", "").strip()
    if content:
        db = get_db()
        db.execute(
            """INSERT INTO community_comments(post_id, user_id, nickname, content)
               VALUES (?, ?, ?, ?)""",
            (post_id, session["user_id"], session["username"], content),
        )
        db.commit()
    return redirect(url_for("community"))


@app.post("/community/<int:post_id>/like")
def community_like(post_id):
    if not session.get("user_id"):
        flash("좋아요를 누르려면 먼저 로그인해 주세요.")
        return redirect(url_for("login"))
    db = get_db()
    exists = db.execute(
        "SELECT 1 FROM community_likes WHERE post_id=? AND user_id=?",
        (post_id, session["user_id"]),
    ).fetchone()
    if exists:
        db.execute(
            "DELETE FROM community_likes WHERE post_id=? AND user_id=?",
            (post_id, session["user_id"]),
        )
    elif db.execute("SELECT 1 FROM community_posts WHERE id=?", (post_id,)).fetchone():
        db.execute(
            "INSERT INTO community_likes(post_id, user_id) VALUES (?, ?)",
            (post_id, session["user_id"]),
        )
    db.commit()
    return redirect(url_for("community"))


@app.route("/signup", methods=["GET", "POST"])
def signup():
    message = ""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        password_check = request.form.get("password_check", "")
        name = request.form.get("name", "").strip()
        birth_year = request.form.get("birth_year", "").strip()
        birth_month = request.form.get("birth_month", "").strip()
        birth_day = request.form.get("birth_day", "").strip()
        birth_parts = (birth_year, birth_month, birth_day)
        birth = "-".join(birth_parts) if all(birth_parts) else ""
        agreed = request.form.get("agreed")

        if len(username) < 3:
            message = "아이디는 3자 이상 입력해 주세요."
        elif len(password) < 4:
            message = "비밀번호는 4자 이상 입력해 주세요."
        elif password != password_check:
            message = "비밀번호 확인이 일치하지 않습니다."
        elif not name:
            message = "이름을 입력해 주세요."
        elif not agreed:
            message = "개인정보 수집 안내에 동의해 주세요."
        else:
            try:
                db = get_db()
                db.execute(
                    "INSERT INTO users(username, password, name, birth) VALUES (?, ?, ?, ?)",
                    (username, generate_password_hash(password), name, birth),
                )
                db.commit()
                return redirect(url_for("signup_complete"))
            except sqlite3.IntegrityError:
                message = "이미 사용 중인 아이디입니다."
    return render_template("signup.html", page="signup", message=message)


@app.route("/signup/complete")
def signup_complete():
    return render_template("signup_complete.html", page="signup")


@app.route("/login", methods=["GET", "POST"])
def login():
    message = ""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT * FROM users WHERE username=?", (username,)
        ).fetchone()
        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("home"))
        message = "아이디 또는 비밀번호를 확인해 주세요."
    return render_template("login.html", page="login", message=message)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


with app.app_context():
    init_db()


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "0") == "1")
