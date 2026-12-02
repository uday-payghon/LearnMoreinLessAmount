"""Local course catalog and admin server; Python 3.10+, standard library only."""

import getpass
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from http.cookies import SimpleCookie

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / "public"
DB = ROOT / "data.sqlite3"
SESSIONS = {}
TTL = 8 * 3600
PASSWORD = ""
SALT = secrets.token_bytes(32)
DEFAULT = {
    "price": "",
    "form_url": "",
    "contact_email": "",
    "announcement": "One pack. Many possibilities.",
    "description": (
        "Build real skills with a thoughtfully organized collection of learning resources, "
        "recorded lessons and practical projects."
    ),
    "payment_note": (
        "Complete the enrollment form to receive payment instructions and access details."
    ),
}
SEED = [
    (
        "Web Development",
        "Development",
        "Build modern, responsive websites and learn the foundations of frontend and backend "
        "development.",
        "HTML, CSS, JavaScript",
        "beginner",
        "code",
    ),
    (
        "Data Structures & Algorithms",
        "Programming",
        "Strengthen problem-solving skills and prepare for technical interviews.",
        "DSA, problem solving, practice",
        "all levels",
        "layers",
    ),
    (
        "Python & AI Foundations",
        "Technology",
        "Learn Python fundamentals and explore practical artificial intelligence concepts.",
        "Python, AI, mini projects",
        "beginner",
        "spark",
    ),
    (
        "Cybersecurity Essentials",
        "Security",
        "Explore networking, security fundamentals and safe, authorized practice labs.",
        "Networking, security, labs",
        "beginner",
        "shield",
    ),
    (
        "Cloud & DevOps",
        "Technology",
        "Understand deployment, cloud fundamentals and modern development workflows.",
        "Cloud, Git, Docker",
        "all levels",
        "cloud",
    ),
    (
        "Career & Interview Prep",
        "Career",
        "Practice interview skills, improve your resume and plan your learning journey.",
        "Resume, interviews, guidance",
        "all levels",
        "target",
    ),
]


def connect():
    connection = sqlite3.connect(DB, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def init():
    with connect() as connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS settings "
            "(key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        connection.execute(
            'CREATE TABLE IF NOT EXISTS courses (id INTEGER PRIMARY KEY AUTOINCREMENT, '
            'title TEXT NOT NULL, category TEXT NOT NULL, description TEXT NOT NULL, '
            'topics TEXT NOT NULL, level TEXT NOT NULL, icon TEXT NOT NULL, '
            'form_url TEXT NOT NULL DEFAULT "", published INTEGER NOT NULL DEFAULT 1)'
        )
        fresh = connection.execute("SELECT COUNT(*) FROM settings").fetchone()[0] == 0
        connection.executemany(
            "INSERT OR IGNORE INTO settings VALUES (?,?)", DEFAULT.items()
        )
        if fresh:
            connection.executemany(
                "INSERT INTO courses(title,category,description,topics,level,icon,published) "
                "VALUES (?,?,?,?,?,?,?)",
                [(*seed, 0) for seed in SEED],
            )


def data(admin=False):
    with connect() as connection:
        settings = {
            row["key"]: row["value"] for row in connection.execute("SELECT * FROM settings")
        }
        query = "SELECT * FROM courses "
        if not admin:
            query += "WHERE published=1 "
        query += "ORDER BY id"
        courses = [dict(row) for row in connection.execute(query)]
    return {"settings": settings, "courses": courses}


def form_url(v):
    value = str(v or "").strip()
    if not value:
        return ""
    url = urlparse(value)
    if (
        url.scheme != "https"
        or url.netloc not in ("forms.gle", "docs.google.com")
        or (url.netloc == "docs.google.com" and not url.path.startswith("/forms/"))
    ):
        raise ValueError(
            "Use an HTTPS Google Forms link (forms.gle or docs.google.com/forms/)."
        )
    return value


def pwd_hash(v):
    return hashlib.pbkdf2_hmac("sha256", v.encode(), SALT, 240000)


class Handler(BaseHTTPRequestHandler):
    def send_json(self, obj, status=200, cookie=None):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body)

    def session(self):
        try:
            cookies = SimpleCookie(self.headers.get("Cookie", ""))
            token = cookies["lm_session"].value
            record = SESSIONS.get(token)
            if record and record["expiry"] > time.time():
                return token, record
        except (KeyError, ValueError):
            pass
        return None, None

    def authorized(self, write=False):
        token, record = self.session()
        if not record:
            self.send_json({"error": "Please sign in."}, 401)
            return False
        if write and not hmac.compare_digest(
            self.headers.get("X-CSRF-Token", ""), record["csrf"]
        ):
            self.send_json(
                {"error": "Invalid security token. Reload and sign in."}, 403
            )
            return False
        return True

    def body(self):
        if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            raise ValueError("Expected JSON.")
        size = int(self.headers.get("Content-Length", "0"))
        if not 0 < size <= 65536:
            raise ValueError("Invalid request size.")
        value = json.loads(self.rfile.read(size))
        if not isinstance(value, dict):
            raise ValueError("Expected an object.")
        return value

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/catalog":
            return self.send_json(data())
        if path == "/api/admin":
            if not self.authorized():
                return
            payload = data(True)
            payload["csrf"] = self.session()[1]["csrf"]
            return self.send_json(payload)
        files = {
            "/": ("index.html", "text/html"),
            "/admin": ("admin.html", "text/html"),
            "/style.css": ("style.css", "text/css"),
            "/app.js": ("app.js", "text/javascript"),
            "/admin.js": ("admin.js", "text/javascript"),
        }
        if path not in files:
            return self.send_json({"error": "Not found"}, 404)
        filename, mime_type = files[path]
        body = (PUBLIC / filename).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' "
            "data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
        )
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        self.mutate()

    def do_PUT(self):
        self.mutate()

    def do_DELETE(self):
        self.mutate()

    def mutate(self):
        path = urlparse(self.path).path
        try:
            if path == "/api/login" and self.command == "POST":
                value = self.body()
                supplied = str(value.get("password", ""))[:1024]
                if not hmac.compare_digest(pwd_hash(supplied), PASSWORD):
                    time.sleep(0.35)
                    return self.send_json({"error": "Incorrect password."}, 401)
                now = time.time()
                for key, record in list(SESSIONS.items()):
                    if record["expiry"] < now:
                        SESSIONS.pop(key, None)
                token = secrets.token_urlsafe(32)
                csrf = secrets.token_urlsafe(32)
                SESSIONS[token] = {"csrf": csrf, "expiry": now + TTL}
                cookie = (
                    f"lm_session={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age={TTL}"
                    + ("; Secure" if os.environ.get("SECURE_COOKIE") == "1" else "")
                )
                return self.send_json({"ok": True}, cookie=cookie)
            if not self.authorized(True):
                return
            if path == "/api/logout" and self.command == "POST":
                SESSIONS.pop(self.session()[0], None)
                return self.send_json(
                    {"ok": True},
                    cookie="lm_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0",
                )
            if path == "/api/settings" and self.command == "PUT":
                value = self.body()
                output = {
                    key: str(value.get(key, DEFAULT[key])).strip() for key in DEFAULT
                }
                output["form_url"] = form_url(output["form_url"])
                if output["price"] and not re.fullmatch(
                    r"\d{1,8}(\.\d{1,2})?", output["price"]
                ):
                    raise ValueError("Enter a valid INR price or leave it blank.")
                if any(len(item) > 2000 for item in output.values()):
                    raise ValueError("Settings text is too long.")
                if output["contact_email"] and not re.fullmatch(
                    r"[^\s@]+@[^\s@]+\.[^\s@]+", output["contact_email"]
                ):
                    raise ValueError("Enter a valid email address.")
                with connect() as connection:
                    connection.executemany(
                        "UPDATE settings SET value=? WHERE key=?",
                        [(item, key) for key, item in output.items()],
                    )
                return self.send_json({"ok": True})
            match = re.fullmatch(r"/api/courses(?:/(\d+))?", path)
            if match:
                course_id = match.group(1)
                if self.command == "DELETE" and course_id:
                    with connect() as connection:
                        connection.execute(
                            "DELETE FROM courses WHERE id=?", (course_id,)
                        )
                    return self.send_json({"ok": True})
                if (self.command == "POST" and not course_id) or (
                    self.command == "PUT" and course_id
                ):
                    value = self.body()
                    fields = [
                        "title",
                        "category",
                        "description",
                        "topics",
                        "level",
                        "icon",
                        "form_url",
                    ]
                    values = [
                        str(value.get(key, "")).strip() for key in fields
                    ]
                    values[-1] = form_url(values[-1])
                    if not all(values[:3]):
                        raise ValueError(
                            "Title, category and description are required."
                        )
                    if any(len(item) > 2000 for item in values):
                        raise ValueError("Course text is too long.")
                    if values[5] not in [
                        "code",
                        "layers",
                        "spark",
                        "shield",
                        "cloud",
                        "target",
                        "book",
                    ]:
                        values[5] = "book"
                    values.append(1 if value.get("published") else 0)
                    with connect() as connection:
                        if course_id:
                            connection.execute(
                                "UPDATE courses SET title=?,category=?,description=?,"
                                "topics=?,level=?,icon=?,form_url=?,published=? WHERE id=?",
                                (*values, course_id),
                            )
                        else:
                            connection.execute(
                                "INSERT INTO courses(title,category,description,topics,"
                                "level,icon,form_url,published) VALUES (?,?,?,?,?,?,?,?)",
                                values,
                            )
                    return self.send_json({"ok": True})
            self.send_json({"error": "Not found"}, 404)
        except (ValueError, TypeError) as error:
            self.send_json({"error": str(error)}, 400)
        except Exception as error:
            print("Server error:", repr(error))
            self.send_json({"error": "Server error."}, 500)

if __name__ == "__main__":
    raw = os.environ.get("ADMIN_PASSWORD") or getpass.getpass(
        "Choose admin password for this server session (at least 10 characters): "
    )
    if len(raw) < 10:
        raise SystemExit("Admin password must be at least 10 characters.")
    PASSWORD=pwd_hash(raw)
    del raw
    init()
    port = int(os.environ.get("PORT", "8000"))
    host = os.environ.get("HOST", "127.0.0.1")
    print(
        f"Website: http://{host}:{port}/\n"
        f"Admin: http://{host}:{port}/admin\n"
        "Press Ctrl+C to stop.",
        flush=True,
    )
    try:
        ThreadingHTTPServer((host, port), Handler).serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
