from flask import Flask, render_template, request, redirect, url_for, session, jsonify, g
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__)
app.secret_key = "dippingbook-team-project"
app.config["DATABASE"] = BASE_DIR / "dippingbook.db"


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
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


@app.route("/")
def home():
    books = get_db().execute("SELECT * FROM books ORDER BY id LIMIT 8").fetchall()
    return render_template("index.html", page="home", books=books)


@app.route("/books")
def books():
    genre = request.args.get("genre", "전체")
    db = get_db()
    if genre == "전체":
        rows = db.execute("SELECT * FROM books ORDER BY id").fetchall()
    else:
        rows = db.execute("SELECT * FROM books WHERE genre=? ORDER BY id", (genre,)).fetchall()
    return render_template("books.html", page="books", books=rows, genre=genre)


@app.route("/book/<int:book_id>")
def book_detail(book_id):
    db = get_db()
    book = db.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
    comments = db.execute("SELECT * FROM comments WHERE book_id=? ORDER BY id DESC", (book_id,)).fetchall()
    liked = False
    if session.get("user_id"):
        liked = db.execute("SELECT 1 FROM likes WHERE user_id=? AND book_id=?", (session["user_id"], book_id)).fetchone() is not None
    return render_template("detail.html", page="books", book=book, comments=comments, liked=liked)


@app.post("/book/<int:book_id>/like")
def like(book_id):
    if not session.get("user_id"):
        return jsonify(ok=False, message="로그인이 필요해요."), 401
    db = get_db()
    found = db.execute("SELECT id FROM likes WHERE user_id=? AND book_id=?", (session["user_id"], book_id)).fetchone()
    if found:
        db.execute("DELETE FROM likes WHERE id=?", (found["id"],))
        liked = False
    else:
        db.execute("INSERT INTO likes(user_id, book_id) VALUES (?, ?)", (session["user_id"], book_id))
        liked = True
    db.commit()
    count = db.execute("SELECT COUNT(*) count FROM likes WHERE book_id=?", (book_id,)).fetchone()["count"]
    return jsonify(ok=True, liked=liked, count=count)


@app.post("/book/<int:book_id>/comment")
def comment(book_id):
    if not session.get("user_id"):
        return redirect(url_for("login"))
    content = request.form.get("content", "").strip()
    if content:
        db = get_db()
        db.execute("INSERT INTO comments(book_id, user_id, nickname, content) VALUES (?, ?, ?, ?)",
                   (book_id, session["user_id"], session["username"], content))
        db.commit()
    return redirect(url_for("book_detail", book_id=book_id))


@app.route("/nearby")
def nearby():
    return render_template("nearby.html", page="nearby")


@app.route("/community")
def community():
    return render_template("community.html", page="community")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    message = ""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if len(username) < 3 or len(password) < 4:
            message = "아이디 3자, 비밀번호 4자 이상 입력해주세요."
        else:
            try:
                db = get_db()
                db.execute("INSERT INTO users(username, password) VALUES (?, ?)",
                           (username, generate_password_hash(password)))
                db.commit()
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                message = "이미 사용 중인 아이디예요."
    return render_template("signup.html", page="signup", message=message)


@app.route("/login", methods=["GET", "POST"])
def login():
    message = ""
    if request.method == "POST":
        user = get_db().execute("SELECT * FROM users WHERE username=?", (request.form.get("username"),)).fetchone()
        if user and check_password_hash(user["password"], request.form.get("password", "")):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("home"))
        message = "아이디 또는 비밀번호를 확인해주세요."
    return render_template("login.html", page="login", message=message)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(debug=True)
