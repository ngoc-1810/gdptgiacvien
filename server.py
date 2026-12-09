"""
Máy chủ HTTP & API SQLite cho Gia Đình Phật Tử Giác Viên
Đặt tại Chùa Viên Giác, số 417 Phạm Văn Thuận, KP3, phường Tam Hiệp, tỉnh Đồng Nai.
"""

from __future__ import annotations

import datetime as dt
import base64
import errno
import hashlib
import hmac
import json
import mimetypes
import os
import re
import secrets
import socket
import sqlite3
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Condition
from urllib.parse import parse_qs, urlencode, urlparse

from member_features import MemberFeatures, local_today

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "gdpt_giacvien.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"
SESSION_COOKIE = "gdpt_session"
SESSION_SECONDS = 3600
CALENDAR_CHANGED = Condition()
CALENDAR_REVISION = secrets.token_hex(12)
PBKDF2_ITERATIONS = 120_000
MAX_BODY_BYTES = 65_536
MAX_PROFILE_PHOTO_BYTES = 262_144
MAX_LETTER_BODY_BYTES = 700_000
MAX_LETTER_IMAGE_CHARS = 480_000


def clean_letter_image(value) -> str | None:
    """Ảnh đính kèm tin nhắn: chuỗi data URL jpeg/png/webp hợp lệ, '' nếu không có ảnh, None nếu sai."""
    if value in (None, ""):
        return ""
    if not isinstance(value, str) or len(value) > MAX_LETTER_IMAGE_CHARS:
        return None
    match = re.fullmatch(r"data:image/(jpeg|png|webp);base64,([A-Za-z0-9+/]+={0,2})", value)
    if not match:
        return None
    try:
        raw = base64.b64decode(match.group(2), validate=True)
    except ValueError:
        return None
    magic = {"jpeg": raw[:3] == b"\xff\xd8\xff", "png": raw[:8] == b"\x89PNG\r\n\x1a\n",
             "webp": raw[:4] == b"RIFF" and raw[8:12] == b"WEBP"}
    return value if magic[match.group(1)] else None

BLOCKED_EXTENSIONS = {".py", ".sql", ".db", ".sqlite", ".db-journal", ".db-wal", ".db-shm"}

INITIAL_BRANCHES = [
    (
        "dong",
        "6 – 12 tuổi",
        "Ngành Đồng (Oanh Vũ)",
        "Châm ngôn: HÒA – TIN – VUI",
        "Đoàn Oanh Vũ Nam / Nữ",
        "Ngành Đồng — Bầy chim Oanh hồn nhiên trong vườn Lam",
        (
            "Dành cho các em nhỏ từ 6 đến 12 tuổi tại GĐPT Giác Viên (Chùa Viên Giác). "
            "Các em sinh hoạt qua kể chuyện tiền thân Đức Phật, học lễ phép với ông bà cha mẹ, "
            "tập hát múa vòng tròn, gấp hoa sen giấy và gieo thói quen yêu thương thiên nhiên."
        ),
        "Bốn bậc tu học Ngành Đồng",
        json.dumps(
            [
                {
                    "title": "Mở Mắt",
                },
                {
                    "title": "Cánh Mềm",
                },
                {
                    "title": "Chân Cứng",
                },
                {
                    "title": "Tung Bay",
                },
            ],
            ensure_ascii=False,
        ),
        "assets/nganh-dong.jpg",
        "Các em Oanh Vũ gấp hoa sen giấy và học đạo dưới mái chùa",
        1,
    ),
    (
        "thieu",
        "12 – 18 tuổi",
        "Ngành Thiếu",
        "Châm ngôn: BI – TRÍ – DŨNG",
        "Thiếu Nam / Thiếu Nữ",
        "Ngành Thiếu — Rèn luyện bản lĩnh và tình huynh đệ",
        (
            "Lứa tuổi thiếu niên từ 12 đến 18 tuổi sinh hoạt theo Đội – Chúng, vừa học Phật pháp căn bản "
            "(Tam Bảo, Ngũ Giới, Tứ Diệu Đế, Bát Chánh Đế/Đạo), vừa thực hành kỹ năng thanh niên như nút dây, "
            "mật thư, semaphore, Morse và dựng trại dã ngoại."
        ),
        "Bốn bậc tu học Ngành Thiếu",
        json.dumps(
            [
                {
                    "title": "Hướng Thiện",
                },
                {
                    "title": "Sơ Thiện",
                },
                {
                    "title": "Trung Thiện",
                },
                {
                    "title": "Chánh Thiện",
                },
            ],
            ensure_ascii=False,
        ),
        "assets/nganh-thieu.jpg",
        "Đoàn sinh Ngành Thiếu sinh hoạt trại hè và tập semaphore trên thảm cỏ xanh lá mạ",
        2,
    ),
    (
        "thanh",
        "Từ 18 tuổi",
        "Ngành Thanh",
        "Châm ngôn: BI – TRÍ – DŨNG",
        "Thanh Nam / Thanh Nữ",
        "Ngành Thanh — Tuổi trẻ dấn thân và lý tưởng phụng sự",
        (
            "Dành cho các bạn từ 18 tuổi trở lên. Đây là giai đoạn chín muồi để nghiên cứu sâu Phật học ứng dụng "
            "vào đời sống sinh viên – nghề nghiệp, tổ chức các chương trình thiện nguyện tại Tam Hiệp – Đồng Nai "
            "và tập sự làm anh chị dẫn dắt đàn em."
        ),
        "Hai bậc học trường kỳ Ngành Thanh",
        json.dumps(
            [
                {
                    "title": "Bậc Hòa",
                },
                {
                    "title": "Bậc Trực",
                },
            ],
            ensure_ascii=False,
        ),
        "assets/nganh-thanh.jpg",
        "Ngành Thanh kết nối vòng Dây Thân Ái và hoạt động thiện nguyện",
        3,
    ),
    (
        "huynh-truong",
        "Dấn thân",
        "Huynh Trưởng",
        "Tâm nguyện: Bi – Trí – Dũng",
        "Trại huấn luyện: Lộc Uyển · A Dục · Huyền Trang · Vạn Hạnh",
        "Hàng ngũ Huynh Trưởng — Người anh, người chị áo Lam",
        (
            "Huynh trưởng GĐPT Giác Viên là những Phật tử tự nguyện dành thời gian tu học và hướng dẫn các em đoàn sinh "
            "tại Chùa Viên Giác bằng tình thương vô điều kiện, lấy thân giáo làm bài học sống động nhất."
        ),
        "Bốn bậc học Huynh Trưởng (11 năm tu học)",
        json.dumps(
            [
                {
                    "title": "Bậc Kiên (1 năm)",
                },
                {
                    "title": "Bậc Trì (2 năm)",
                },
                {
                    "title": "Bậc Định (3 năm)",
                },
                {
                    "title": "Bậc Lực (5 năm)",
                },
            ],
            ensure_ascii=False,
        ),
        "assets/huynh-truong.jpg",
        "Anh chị Huynh trưởng hướng dẫn các em đoàn sinh tại sân Chùa Viên Giác",
        4,
    ),
]

INITIAL_CALENDAR_EVENTS = [
    (
        "2026-12-06",
        "28/10 ÂL",
        "Sinh hoạt Chủ nhật thường kỳ — Tuần 1",
        "sinh-hoat",
        "13:30 – 16:30",
        "Lễ Phật, chào cờ Sen Trắng, học giáo lý theo Ngành và sinh hoạt vòng tròn tại sân Chùa Viên Giác.",
    ),
    (
        "2026-12-13",
        "05/11 ÂL",
        "Sinh hoạt Chủ nhật — Rèn luyện Kỹ năng & Nút dây",
        "trai",
        "13:30 – 16:30",
        "Ôn tập bài hát truyền thống, thực hành nút dây – mật thư (Ngành Thiếu/Thanh) và thủ công hoa sen (Oanh Vũ).",
    ),
    (
        "2026-12-20",
        "12/11 ÂL",
        "Sinh hoạt Chủ nhật — Ôn tập Bậc học",
        "sinh-hoat",
        "13:30 – 16:30",
        "Thảo luận bài học giáo lý cuối tháng và sinh hoạt Đội/Chúng chuẩn bị cho tuần thiện nguyện.",
    ),
    (
        "2026-12-27",
        "19/11 ÂL",
        "Chủ Nhật Xanh & Sẻ Chia Yêu Thương",
        "phung-su",
        "13:30 – 16:30",
        "Sinh hoạt thường kỳ kết hợp dọn vệ sinh khuôn viên Chùa Viên Giác, chăm sóc mảng xanh và trao quà thiện nguyện.",
    ),
    (
        "2027-01-03",
        "Chủ nhật",
        "Sinh hoạt Chủ nhật đầu năm 2027",
        "sinh-hoat",
        "13:30 – 16:30",
        "Chào cờ Sen Trắng đầu năm mới, phát nguyện tu học tinh tấn trong năm mới tại Chùa Viên Giác.",
    ),
    (
        "2027-01-10",
        "Chủ nhật",
        "Sinh hoạt Chủ nhật — Chuyên môn Thanh niên",
        "trai",
        "13:30 – 16:30",
        "Thực hành truyền tin Semaphore, Morse và trò chơi trí tuệ Phật pháp theo Đội/Chúng.",
    ),
    (
        "2027-01-17",
        "Chủ nhật",
        "Sinh hoạt Chủ nhật — Văn nghệ & Đồng ca Lam",
        "sinh-hoat",
        "13:30 – 16:30",
        "Tập hợp xướng các bài ca GĐPT và chuẩn bị chương trình mừng Xuân Di Lặc.",
    ),
    (
        "2027-01-24",
        "Chủ nhật",
        "Sinh hoạt Chủ nhật — Tổng kết học tập tháng",
        "sinh-hoat",
        "13:30 – 16:30",
        "Đánh giá thi đua Đội/Đàn và sinh hoạt câu chuyện đạo đức đầu xuân.",
    ),
    (
        "2027-01-31",
        "Chủ nhật",
        "Chủ Nhật Xanh — Phụng sự Tam Bảo cuối tháng",
        "phung-su",
        "13:30 – 16:30",
        "Tổng vệ sinh Vườn Lam và kết vòng Dây Thân Ái cuối tháng tại Chùa Viên Giác.",
    ),
]


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_db() as conn:
        conn.executescript(schema_sql)
        for table, additions in {
            "users": {"birth_date": "TEXT NOT NULL DEFAULT ''", "requested_role": "TEXT NOT NULL DEFAULT 'doan_sinh'", "google_subject": "TEXT", "google_email": "TEXT NOT NULL DEFAULT ''", "password_set": "INTEGER NOT NULL DEFAULT 1", "gender": "TEXT NOT NULL DEFAULT ''", "password_plain": "TEXT NOT NULL DEFAULT ''", "is_locked": "INTEGER NOT NULL DEFAULT 0", "privacy_json": "TEXT NOT NULL DEFAULT ''"},
            "sessions": {"client_ip": "TEXT NOT NULL DEFAULT ''"},
            "calendar_events": {"location": "TEXT NOT NULL DEFAULT 'Chùa Viên Giác'"},
            "notices": {"kind": "TEXT NOT NULL DEFAULT 'staff'"},
        }.items():
            columns = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
            for name, definition in additions.items():
                if name not in columns:
                    conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")
                    if table == "notices":
                        # Thông báo hệ thống cũ (xin duyệt Huynh trưởng, thư từ) không phải thông báo của Admin/HT
                        conn.execute("UPDATE notices SET kind = 'system' WHERE title LIKE 'Yêu cầu cấp quyền Huynh trưởng:%' OR title LIKE 'Thư từ %'")
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_google_subject ON users(google_subject)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS letters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender_id INTEGER NOT NULL,
                sender_name TEXT NOT NULL,
                sender_contact TEXT NOT NULL DEFAULT '',
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                sender_role TEXT NOT NULL DEFAULT 'doan_sinh',
                is_seen INTEGER NOT NULL DEFAULT 0,
                ds_unread INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (datetime('now', '+7 hours'))
            )
        """)
        letter_cols = {r[1] for r in conn.execute("PRAGMA table_info(letters)")}
        if "is_seen" not in letter_cols:
            conn.execute("ALTER TABLE letters ADD COLUMN is_seen INTEGER NOT NULL DEFAULT 0")
        if "ds_unread" not in letter_cols:
            conn.execute("ALTER TABLE letters ADD COLUMN ds_unread INTEGER NOT NULL DEFAULT 0")
        if "sender_role" not in letter_cols:
            conn.execute("ALTER TABLE letters ADD COLUMN sender_role TEXT NOT NULL DEFAULT 'doan_sinh'")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS letter_replies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                letter_id INTEGER NOT NULL REFERENCES letters(id) ON DELETE CASCADE,
                sender_id INTEGER NOT NULL,
                sender_name TEXT NOT NULL,
                body TEXT NOT NULL,
                sender_role TEXT NOT NULL DEFAULT 'doan_sinh',
                is_seen INTEGER NOT NULL DEFAULT 0,
                ds_unread INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (datetime('now', '+7 hours'))
            )
        """)
        for table in ("letters", "letter_replies"):
            cols = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
            if "recalled" not in cols:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN recalled INTEGER NOT NULL DEFAULT 0")
            if "image" not in cols:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN image TEXT NOT NULL DEFAULT ''")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS calendar_hidden_auto (
                event_date TEXT NOT NULL,
                kind TEXT NOT NULL,
                PRIMARY KEY (event_date, kind)
            )
        """)
        conn.execute("DELETE FROM sessions WHERE client_ip = ''")
        # Seed branches curriculum table if empty
        branch_count = conn.execute("SELECT COUNT(*) FROM branches").fetchone()[0]
        if branch_count == 0:
            conn.executemany(
                """
                INSERT INTO branches (
                    slug, tab_age, tab_label, motto_badge, team_badge, title,
                    description, track_title, steps_json, image_path, image_alt, sort_order
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                INITIAL_BRANCHES,
            )

        # Seed calendar events if empty
        cal_count = conn.execute("SELECT COUNT(*) FROM calendar_events").fetchone()[0]
        if cal_count == 0:
            conn.executemany(
                """
                INSERT INTO calendar_events (
                    event_date, lunar_label, title, category, time_range, summary
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                INITIAL_CALENDAR_EVENTS,
            )

        else:
            conn.executemany(
                """
                UPDATE calendar_events SET time_range = ?
                WHERE event_date = ? AND title = ?
                  AND time_range IN ('07:45 – 11:00', '07:45 – 11:30')
                """,
                ((time_range, event_date, title)
                 for event_date, _, title, _, time_range, _ in INITIAL_CALENDAR_EVENTS
                 if time_range == "13:30 – 16:30"),
            )

        # Seed default 3-tier accounts if users table is empty
        user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if user_count == 0:
            seed_users = [
                ("Quản Trị Viên GĐPT", "Quảng Tâm", 28, "Huynh Trưởng", "0900000001", "admin123", "admin"),
                ("Huynh Trưởng Minh Đức", "Minh Đức", 24, "Huynh Trưởng", "0900000002", "huynhtruong123", "huynh_truong"),
                ("Nguyễn Minh An", "Thiện An", 10, "Ngành Đồng (Oanh Vũ)", "0911111101", "doansinh123", "doan_sinh"),
                ("Trần Bảo Ngọc", "Diệu Ngọc", 15, "Ngành Thiếu", "0911111102", "doansinh123", "doan_sinh"),
                ("Lê Hoàng Phúc", "Minh Phúc", 19, "Ngành Thanh", "0911111103", "doansinh123", "doan_sinh"),
            ]
            for full_name, phap_danh, age, branch, phone, raw_pw, role in seed_users:
                pw_hash, pw_salt = hash_password(raw_pw)
                conn.execute(
                    """
                    INSERT INTO users (
                        full_name, phap_danh, age, branch, phone, password_hash, password_salt, role
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (full_name, phap_danh, age, branch, phone, pw_hash, pw_salt, role),
                )
        admin_password = os.environ.get("GDPT_ADMIN_PASSWORD")
        if admin_password:
            if len(admin_password) < 12 or admin_password == "admin123":
                raise ValueError("GDPT_ADMIN_PASSWORD cần ít nhất 12 ký tự và khác mật khẩu mẫu.")
            admin = conn.execute(
                "SELECT id, password_hash, password_salt FROM users WHERE phone = '0900000001' AND role = 'admin'"
            ).fetchone()
            if admin and not verify_password(admin_password, admin["password_hash"], admin["password_salt"]):
                hashed, salt = hash_password(admin_password)
                conn.execute("UPDATE users SET password_hash = ?, password_salt = ? WHERE id = ?", (hashed, salt, admin["id"]))
                conn.execute("DELETE FROM sessions WHERE user_id = ?", (admin["id"],))
        conn.commit()


def normalize_phone(phone: str) -> str:
    cleaned = re.sub(r"[\s.\-()]", "", phone.strip())
    if cleaned.startswith("+84"):
        cleaned = "0" + cleaned[3:]
    elif cleaned.startswith("84") and len(cleaned) >= 10:
        cleaned = "0" + cleaned[2:]
    return cleaned


def age_at_birth_date(birth: dt.date) -> int:
    today = local_today()
    return today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))


def member_branch(age: int) -> str:
    if age < 12:
        return "Ngành Đồng (Oanh Vũ)"
    if age < 18:
        return "Ngành Thiếu"
    return "Ngành Thanh"


def hash_password(password: str, salt_hex: str | None = None) -> tuple[str, str]:
    salt = salt_hex or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    ).hex()
    return digest, salt


def verify_password(password: str, expected_hash: str, salt_hex: str) -> bool:
    computed, _ = hash_password(password, salt_hex)
    return hmac.compare_digest(computed, expected_hash)


def serialize_user(row: sqlite3.Row, include_password: bool = False) -> dict:
    data = {
        "id": row["id"],
        "fullName": row["full_name"],
        "phapDanh": row["phap_danh"],
        "age": row["age"],
        "branch": row["branch"],
        "phone": "" if row["phone"].startswith(("google:", "email:")) else row["phone"],
        "email": row["email"],
        "role": row["role"],
        "createdAt": row["created_at"],
        "birthDate": row["birth_date"],
        "gender": row["gender"],
        "requestedRole": row["requested_role"],
        "passwordSet": bool(row["password_set"]),
    }
    if include_password:
        data["passwordPlain"] = row["password_plain"] if "password_plain" in row.keys() else ""
    return data


def cap_first(text: str) -> str:
    """Viết hoa chữ cái đầu tiên của nội dung (giữ nguyên phần còn lại)."""
    text = text.strip()
    for index, char in enumerate(text):
        if char.isalpha():
            return text[:index] + char.upper() + text[index + 1:]
    return text


PRIVACY_FIELDS = {
    "phapDanh": "Pháp danh",
    "birthDate": "Ngày sinh",
    "age": "Tuổi",
    "gender": "Giới tính",
    "branch": "Ngành",
    "phone": "Số điện thoại",
    "email": "Email",
}
PRIVACY_DEFAULTS = {"phapDanh": True, "birthDate": False, "age": True, "gender": True,
                    "branch": True, "phone": False, "email": False}


def user_privacy(row: sqlite3.Row) -> dict:
    settings = dict(PRIVACY_DEFAULTS)
    try:
        stored = json.loads(row["privacy_json"] or "{}")
    except (ValueError, TypeError, IndexError, KeyError):
        stored = {}
    if isinstance(stored, dict):
        for key in PRIVACY_FIELDS:
            if isinstance(stored.get(key), bool):
                settings[key] = stored[key]
    return settings


class GdptRequestHandler(MemberFeatures, BaseHTTPRequestHandler):
    db = staticmethod(get_db)
    password_hash = staticmethod(hash_password)
    clean_phone = staticmethod(normalize_phone)
    server_version = "GDPTGiacVienHTTP/1.0"

    def log_message(self, format: str, *args) -> None:
        message = format % args
        if urlparse(self.path).path == "/api/auth/google/callback":
            message = "Google OAuth callback"
        print(f"[{self.log_date_time_string()}] {self.address_string()} - {message}")

    def send_json(
        self,
        status: int,
        payload: dict | list,
        extra_headers: list[tuple[str, str]] | None = None,
    ) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if extra_headers:
            for k, v in extra_headers:
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def read_json_body(self, max_bytes: int = MAX_BODY_BYTES) -> dict | None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Độ dài dữ liệu không hợp lệ."})
            return None

        if length <= 0 or length > max_bytes:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Dữ liệu gửi lên không hợp lệ hoặc quá lớn."})
            return None

        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Định dạng JSON không hợp lệ."})
            return None

        if not isinstance(data, dict):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Dữ liệu JSON phải là một đối tượng."})
            return None
        return data

    def get_session_token(self) -> str | None:
        cookie_header = self.headers.get("Cookie", "")
        if not cookie_header:
            return None
        cookie = SimpleCookie()
        try:
            cookie.load(cookie_header)
        except Exception:
            return None
        morsel = cookie.get(SESSION_COOKIE)
        return morsel.value if morsel else None

    def get_authenticated_user(self, conn: sqlite3.Connection) -> sqlite3.Row | None:
        token = self.get_session_token()
        if not token:
            return None

        now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
        row = conn.execute(
            """
            SELECT u.*
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token = ? AND s.expires_at > ? AND s.client_ip = ?
            """,
            (token, now_iso, self.client_address[0]),
        ).fetchone()
        if row and row["is_locked"]:
            return None
        return row

    def create_session_cookie(self, conn: sqlite3.Connection, user_id: int) -> tuple[str, str]:
        token = secrets.token_urlsafe(32)
        expires_at = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=SESSION_SECONDS)).isoformat()
        conn.execute("DELETE FROM sessions WHERE user_id = ? OR expires_at <= ?", (user_id, dt.datetime.now(dt.timezone.utc).isoformat()))
        conn.execute(
            "INSERT INTO sessions (token, user_id, expires_at, client_ip) VALUES (?, ?, ?, ?)",
            (token, user_id, expires_at, self.client_address[0]),
        )
        max_age = SESSION_SECONDS
        cookie_val = f"{SESSION_COOKIE}={token}; Path=/; Max-Age={max_age}; HttpOnly; SameSite=Lax"
        if os.environ.get("GDPT_SECURE_COOKIES") == "1":
            cookie_val += "; Secure"
        return ("Set-Cookie", cookie_val)

    def clear_session_cookie(self) -> tuple[str, str]:
        return ("Set-Cookie", f"{SESSION_COOKIE}=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax")

    # ------------------------------------------------------------------
    # GET Handlers
    # ------------------------------------------------------------------
    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        query = parse_qs(parsed.query)
        page_route = query.get("trang", [""])[0] if path in ("/", "/index.html") else path.strip("/")
        page = {
            "nganh-va-bac-hoc": ("branches", ()),
            "bac-hoc": ("study-level", ()),
            "hoat-dong-thanh-nien": ("youth", ()),
            "noi-dung-thanh-nien": ("youth-activity", ()),
            "thong-tin-ca-nhan": ("profile", ("admin", "huynh_truong", "doan_sinh")),
            "thong-bao-sinh-hoat": ("notices", ("admin", "huynh_truong", "doan_sinh")),
            "tong-quan": ("overview", ("admin", "huynh_truong")),
            "quan-ly-doan-sinh": ("management", ("admin",)),
        }.get(page_route)
        if page:
            page_name, roles = page
            if roles:
                with get_db() as conn:
                    user = self.get_authenticated_user(conn)
                if not user or user["role"] not in roles:
                    self.redirect_member("/")
                    return
            if path not in ("/", "/index.html"):
                params = {"trang": page_route}
                params.update({key: query[key][0] for key in ("nganh", "bac", "hoat-dong") if key in query})
                self.redirect_member(f"/?{urlencode(params)}")
            else:
                self.serve_static("/", page=page_name)
            return

        if self.member_get(path, query):
            return

        if path == "/api/health":
            with get_db() as conn:
                users_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
                reg_count = conn.execute("SELECT COUNT(*) FROM registrations").fetchone()[0]
                branch_count = conn.execute("SELECT COUNT(*) FROM branches").fetchone()[0]
            self.send_json(
                HTTPStatus.OK,
                {
                    "status": "ok",
                    "database": "sqlite3",
                    "usersCount": users_count,
                    "registrationsCount": reg_count,
                    "branchesCount": branch_count,
                },
            )
            return

        if path == "/api/auth/me":
            with get_db() as conn:
                user = self.get_authenticated_user(conn)
                if user:
                    profile = serialize_user(user)
                    photo = conn.execute("SELECT revision FROM profile_photos WHERE user_id = ?", (user["id"],)).fetchone()
                    profile["photoRevision"] = photo["revision"] if photo else None
            if not user:
                self.send_json(HTTPStatus.OK, {"authenticated": False, "user": None})
            else:
                self.send_json(HTTPStatus.OK, {"authenticated": True, "user": profile})
            return

        if path == "/api/auth/profile-photo":
            self.serve_profile_photo()
            return

        if path == "/api/branches":
            with get_db() as conn:
                rows = conn.execute(
                    "SELECT * FROM branches ORDER BY sort_order ASC"
                ).fetchall()
                branches = [
                    {
                        "slug": r["slug"],
                        "tabAge": r["tab_age"],
                        "tabLabel": r["tab_label"],
                        "mottoBadge": r["motto_badge"],
                        "teamBadge": r["team_badge"],
                        "title": r["title"],
                        "description": r["description"],
                        "trackTitle": r["track_title"],
                        "steps": [{"title": step["title"]} for step in json.loads(r["steps_json"])],
                        "imagePath": r["image_path"],
                        "imageAlt": r["image_alt"],
                    }
                    for r in rows
                ]
            self.send_json(
                HTTPStatus.OK,
                {
                    "branches": branches,
                },
            )
            return

        if path == "/api/calendar/updates":
            self.stream_calendar_update()
            return

        if path == "/api/calendar":
            qs = parse_qs(parsed.query)
            today = local_today()
            year_str = qs.get("year", [str(today.year)])[0]
            month_str = qs.get("month", [str(today.month)])[0]
            try:
                year = int(year_str)
                month = int(month_str)
                if not (2024 <= year <= 2030 and 1 <= month <= 12):
                    raise ValueError
            except ValueError:
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Tham số năm/tháng không hợp lệ."})
                return

            prefix = f"{year:04d}-{month:02d}-%"
            with get_db() as conn:
                rows = conn.execute(
                    """
                    SELECT id, event_date, title, category, time_range, location, summary,
                           CASE WHEN event_date = '2026-12-06'
                                     AND title = 'Sinh hoạt Chủ nhật thường kỳ — Tuần 1'
                                     AND lunar_label = '27/10 ÂL'
                                THEN '28/10 ÂL'
                                ELSE lunar_label END AS lunar_label
                    FROM calendar_events
                    WHERE event_date LIKE ?
                      AND (event_date, title) NOT IN ((?, ?), (?, ?))
                    ORDER BY event_date ASC, id ASC
                    """,
                    (prefix, "2026-12-09", "Ngày Sóc Vọng — Sám hối & Ăn chay niệm Phật",
                     "2026-12-23", "Ngày Rằm tháng 11 Âm lịch — Lễ Sám Hối"),
                ).fetchall()
                hidden_auto = [
                    {"date": h["event_date"], "kind": h["kind"]}
                    for h in conn.execute(
                        "SELECT event_date, kind FROM calendar_hidden_auto WHERE event_date LIKE ?", (prefix,)
                    )
                ]
            events = [
                {
                    "id": r["id"],
                    "eventDate": r["event_date"],
                    "lunarLabel": r["lunar_label"],
                    "title": r["title"],
                    "category": r["category"],
                    "timeRange": r["time_range"],
                    "location": r["location"],
                    "summary": r["summary"],
                }
                for r in rows
            ]
            self.send_json(HTTPStatus.OK, {"year": year, "month": month, "events": events, "hiddenAuto": hidden_auto})
            return

        if path == "/api/letters":
            self.handle_get_letters()
            return

        if path == "/api/privacy":
            with get_db() as conn:
                user = self.get_authenticated_user(conn)
                if not user:
                    self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Vui lòng đăng nhập."})
                    return
                settings = user_privacy(user)
            self.send_json(HTTPStatus.OK, {"fields": PRIVACY_FIELDS, "settings": settings})
            return

        if path == "/api/directory":
            with get_db() as conn:
                user = self.get_authenticated_user(conn)
                if not user:
                    self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Vui lòng đăng nhập."})
                    return
                is_admin = user["role"] == "admin"
                rows = conn.execute(
                    "SELECT * FROM users WHERE is_locked = 0 ORDER BY full_name COLLATE NOCASE, id"
                ).fetchall()
                people = []
                for r in rows:
                    full = serialize_user(r)
                    settings = user_privacy(r)
                    entry = {"id": r["id"], "fullName": r["full_name"], "role": r["role"],
                             "requestedRole": r["requested_role"], "isSelf": r["id"] == user["id"]}
                    for key in PRIVACY_FIELDS:
                        if is_admin or r["id"] == user["id"] or settings.get(key):
                            entry[key] = full.get(key, "")
                    people.append(entry)
            self.send_json(HTTPStatus.OK, {"fields": PRIVACY_FIELDS, "members": people, "seeAll": is_admin})
            return

        if path == "/api/admin/calendar":
            with get_db() as conn:
                user = self.get_authenticated_user(conn)
                if not user or user["role"] not in ("admin", "huynh_truong"):
                    self.send_json(HTTPStatus.FORBIDDEN, {"error": "Chức năng dành cho Huynh trưởng và Admin."})
                    return
                rows = conn.execute(
                    "SELECT id, event_date, title, time_range, location, summary FROM calendar_events "
                    "ORDER BY event_date DESC, id DESC LIMIT 300"
                ).fetchall()
            self.send_json(HTTPStatus.OK, {"events": [
                {"id": r["id"], "eventDate": r["event_date"], "title": r["title"], "timeRange": r["time_range"],
                 "location": r["location"], "summary": r["summary"]} for r in rows
            ]})
            return

        if path == "/api/members":
            with get_db() as conn:
                user = self.get_authenticated_user(conn)
                if not user:
                    self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Vui lòng đăng nhập."})
                    return
                if user["role"] != "admin":
                    self.send_json(
                        HTTPStatus.FORBIDDEN,
                        {"error": "Chỉ Admin mới có quyền xem danh sách quản trị đoàn sinh."},
                    )
                    return

                rows = conn.execute("SELECT * FROM users ORDER BY id ASC").fetchall()

                members = [
                    {
                        "id": r["id"],
                        "fullName": r["full_name"],
                        "phapDanh": r["phap_danh"],
                        "age": r["age"],
                        "branch": r["branch"],
                        "phone": "" if r["phone"].startswith(("google:", "email:")) else r["phone"],
                        "birthDate": r["birth_date"],
                        "gender": r["gender"],
                        "email": r["email"],
                        "role": r["role"],
                        "requestedRole": r["requested_role"],
                        "passwordPlain": r["password_plain"] if "password_plain" in r.keys() else "",
                        "isLocked": bool(r["is_locked"]) if "is_locked" in r.keys() else False,
                        "createdAt": r["created_at"],
                    }
                    for r in rows
                ]
            self.send_json(HTTPStatus.OK, {"role": user["role"], "members": members})
            return

        # Serve static files
        self.serve_static(path)

    # ------------------------------------------------------------------
    # POST Handlers
    # ------------------------------------------------------------------
    def do_POST(self) -> None:
        path = urlparse(self.path).path

        if self.member_post(path):
            return

        if path == "/api/auth/register":
            self.handle_register()
            return

        if path == "/api/auth/login":
            self.handle_login()
            return

        if path == "/api/auth/logout":
            self.handle_logout()
            return

        if path == "/api/auth/profile-photo":
            self.save_profile_photo()
            return

        if path == "/api/registrations":
            self.handle_create_registration()
            return

        if path == "/api/admin/role":
            self.handle_admin_role()
            return

        if path == "/api/admin/lock":
            self.handle_admin_lock()
            return

        if path == "/api/request-huynh-truong-access":
            self.handle_request_huynh_truong_access()
            return

        if path == "/api/send-letter":
            self.handle_send_letter()
            return

        if path == "/api/letters/reply":
            self.handle_reply_letter()
            return

        if path == "/api/letters/recall":
            self.handle_recall_letter()
            return

        if path == "/api/privacy":
            data = self.read_json_body()
            if data is None:
                return
            settings = data.get("settings")
            if not isinstance(settings, dict):
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Dữ liệu cài đặt không hợp lệ."})
                return
            clean = {key: bool(settings.get(key)) for key in PRIVACY_FIELDS}
            with get_db() as conn:
                user = self.get_authenticated_user(conn)
                if not user:
                    self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Vui lòng đăng nhập."})
                    return
                conn.execute("UPDATE users SET privacy_json = ? WHERE id = ?",
                             (json.dumps(clean), user["id"]))
                conn.commit()
            self.send_json(HTTPStatus.OK, {"message": "Đã lưu cài đặt quyền riêng tư.", "settings": clean})
            return

        if path in ("/api/member-profile", "/api/admin/member-profile"):
            self.handle_member_profile(admin_only=path == "/api/admin/member-profile")
            return

        if path == "/api/admin/calendar":
            self.handle_admin_calendar()
            return

        self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy đường dẫn API."})

    def do_DELETE(self) -> None:
        global CALENDAR_REVISION
        parsed = urlparse(self.path)
        if parsed.path == "/api/admin/calendar/auto":
            qs = parse_qs(parsed.query)
            event_date = qs.get("date", [""])[0]
            kind = qs.get("kind", [""])[0]
            try:
                if dt.date.fromisoformat(event_date).isoformat() != event_date or kind not in ("sunday", "samhoi"):
                    raise ValueError
            except ValueError:
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Ngày hoặc loại lịch không hợp lệ."})
                return
            with get_db() as conn:
                user = self.get_authenticated_user(conn)
                if not user or user["role"] not in ("admin", "huynh_truong"):
                    self.send_json(HTTPStatus.FORBIDDEN, {"error": "Chỉ Huynh trưởng và Admin mới có quyền xóa."})
                    return
                conn.execute("INSERT OR IGNORE INTO calendar_hidden_auto (event_date, kind) VALUES (?, ?)",
                             (event_date, kind))
                conn.commit()
            with CALENDAR_CHANGED:
                CALENDAR_REVISION = secrets.token_hex(12)
                CALENDAR_CHANGED.notify_all()
            self.send_json(HTTPStatus.OK, {"message": "Đã xóa lịch khỏi ngày này."})
            return

        staff_delete = {"/api/letters", "/api/letters/reply", "/api/admin/calendar", "/api/notices"}
        if parsed.path in staff_delete:
            qs = parse_qs(parsed.query)
            try:
                item_id = int(qs.get("id", ["0"])[0])
            except ValueError:
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": "ID không hợp lệ."})
                return
            with get_db() as conn:
                user = self.get_authenticated_user(conn)
                if not user:
                    self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Vui lòng đăng nhập."})
                    return
                if user["role"] not in ("admin", "huynh_truong"):
                    self.send_json(HTTPStatus.FORBIDDEN, {"error": "Chỉ Huynh trưởng và Admin mới có quyền xóa."})
                    return
                is_admin = user["role"] == "admin"
                if parsed.path == "/api/letters":
                    letter = conn.execute("SELECT * FROM letters WHERE id = ?", (item_id,)).fetchone()
                    if not letter:
                        self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy cuộc trò chuyện."})
                        return
                    if not is_admin and (letter["sender_role"] or "doan_sinh") != "doan_sinh":
                        self.send_json(HTTPStatus.FORBIDDEN, {"error": "Huynh trưởng chỉ xóa được cuộc trò chuyện của Đoàn sinh."})
                        return
                    conn.execute("DELETE FROM letter_replies WHERE letter_id = ?", (item_id,))
                    conn.execute("DELETE FROM letters WHERE id = ?", (item_id,))
                    message = "Đã xóa cuộc trò chuyện."
                elif parsed.path == "/api/letters/reply":
                    reply = conn.execute(
                        "SELECT r.*, l.sender_role AS letter_role FROM letter_replies r "
                        "JOIN letters l ON l.id = r.letter_id WHERE r.id = ?", (item_id,)
                    ).fetchone()
                    if not reply:
                        self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy tin nhắn."})
                        return
                    if not is_admin and (reply["letter_role"] or "doan_sinh") != "doan_sinh":
                        self.send_json(HTTPStatus.FORBIDDEN, {"error": "Huynh trưởng chỉ xóa được tin nhắn trong cuộc trò chuyện của Đoàn sinh."})
                        return
                    conn.execute("DELETE FROM letter_replies WHERE id = ?", (item_id,))
                    message = "Đã xóa tin nhắn."
                elif parsed.path == "/api/admin/calendar":
                    changed = conn.execute("DELETE FROM calendar_events WHERE id = ?", (item_id,)).rowcount
                    if not changed:
                        self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy sự kiện."})
                        return
                    message = "Đã xóa sự kiện khỏi lịch."
                else:
                    changed = conn.execute("DELETE FROM notices WHERE id = ?", (item_id,)).rowcount
                    if not changed:
                        self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy thông báo."})
                        return
                    message = "Đã xóa thông báo."
                conn.commit()
            if parsed.path == "/api/admin/calendar":
                with CALENDAR_CHANGED:
                    CALENDAR_REVISION = secrets.token_hex(12)
                    CALENDAR_CHANGED.notify_all()
            self.send_json(HTTPStatus.OK, {"message": message})
            return

        if parsed.path == "/api/admin/user":
            qs = parse_qs(parsed.query)
            try:
                target_id = int(qs.get("id", ["0"])[0])
            except ValueError:
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": "ID không hợp lệ."})
                return
            with get_db() as conn:
                user = self.get_authenticated_user(conn)
                if not user:
                    self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Vui lòng đăng nhập."})
                    return
                if user["role"] != "admin":
                    self.send_json(HTTPStatus.FORBIDDEN, {"error": "Chỉ Admin mới có quyền xóa tài khoản."})
                    return
                if user["id"] == target_id:
                    self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Không thể tự xóa tài khoản Admin đang đăng nhập."})
                    return
                conn.execute("DELETE FROM users WHERE id = ?", (target_id,))
                conn.commit()
            self.send_json(HTTPStatus.OK, {"message": "Đã xóa tài khoản."})
            return
        self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy đường dẫn API."})

    def serve_profile_photo(self) -> None:
        with get_db() as conn:
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(401, {"error": "Vui lòng đăng nhập."})
                return
            photo = conn.execute("SELECT jpeg FROM profile_photos WHERE user_id = ?", (user["id"],)).fetchone()
        if not photo:
            self.send_json(404, {"error": "Chưa có ảnh đại diện."})
            return
        jpeg = photo["jpeg"]
        self.send_response(200)
        self.send_header("Content-Type", "image/jpeg")
        self.send_header("Content-Length", str(len(jpeg)))
        self.send_header("Cache-Control", "private, no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(jpeg)

    def save_profile_photo(self) -> None:
        with get_db() as conn:
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(401, {"error": "Vui lòng đăng nhập."})
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                size = 0
            if self.headers.get_content_type() != "image/jpeg" or not 4 < size <= MAX_PROFILE_PHOTO_BYTES:
                self.send_json(400, {"error": "Ảnh đại diện phải là ảnh JPEG và không quá 256 KB sau khi thu nhỏ."})
                return
            jpeg = self.rfile.read(size)
            if len(jpeg) != size or not jpeg.startswith(b"\xff\xd8\xff") or not jpeg.endswith(b"\xff\xd9"):
                self.send_json(400, {"error": "Ảnh JPEG không hợp lệ."})
                return
            conn.execute(
                """INSERT INTO profile_photos (user_id, jpeg, revision) VALUES (?, ?, ?)
                   ON CONFLICT(user_id) DO UPDATE SET jpeg = excluded.jpeg, revision = excluded.revision""",
                (user["id"], jpeg, secrets.token_hex(8)),
            )
        self.send_json(200, {"message": "Đã cập nhật ảnh đại diện."})

    def handle_member_profile(self, *, admin_only: bool = False) -> None:
        data = self.read_json_body()
        if data is None:
            return
        try:
            with get_db() as conn:
                conn.execute("BEGIN IMMEDIATE")
                user = self.get_authenticated_user(conn)
                if not user:
                    self.send_json(401, {"error": "Vui lòng đăng nhập."})
                    return
                is_admin = user["role"] == "admin"
                if admin_only and not is_admin:
                    self.send_json(403, {"error": "Tài khoản của bạn không có quyền chỉnh sửa hồ sơ này."})
                    return
                target_id = data.get("userId")
                if type(target_id) is not int or not 0 < target_id <= 2**63 - 1:
                    self.send_json(400, {"error": "Tài khoản không hợp lệ."})
                    return
                own_profile = user["id"] == target_id
                if not own_profile and user["role"] not in ("admin", "huynh_truong"):
                    self.send_json(403, {"error": "Bạn chỉ có thể chỉnh sửa hồ sơ của mình."})
                    return
                target = user if own_profile else conn.execute(
                    "SELECT * FROM users WHERE id = ?" if is_admin else "SELECT * FROM users WHERE id = ? AND role IN ('doan_sinh', 'huynh_truong')", (target_id,)
                ).fetchone()
                if not target:
                    self.send_json(404, {"error": "Không tìm thấy tài khoản Đoàn sinh hoặc Huynh trưởng."})
                    return
                if not is_admin and not own_profile and target["role"] != "doan_sinh":
                    self.send_json(403, {"error": "Huynh trưởng chỉ được sửa hồ sơ của mình và của Đoàn sinh."})
                    return

                role = data.get("role", target["role"])
                if role not in ("doan_sinh", "huynh_truong", "admin"):
                    self.send_json(400, {"error": "Vai trò không hợp lệ."})
                    return
                if (own_profile and role != target["role"]) or (not is_admin and role == "admin"):
                    self.send_json(403, {"error": "Bạn không có quyền thay đổi vai trò này."})
                    return
                requested_role = target["requested_role"] if role == target["role"] else role

                full_name, phap_danh, birth_date, phone = (
                    data.get(field, "") for field in ("fullName", "phapDanh", "birthDate", "phone")
                )
                if not all(isinstance(value, str) for value in (full_name, phap_danh, birth_date, phone)):
                    self.send_json(400, {"error": "Thông tin hồ sơ không hợp lệ."})
                    return
                full_name, phap_danh, birth_date, phone = (value.strip() for value in (full_name, phap_danh, birth_date, phone))
                if is_admin and not full_name:
                    full_name = target["full_name"]
                min_name_len = 1 if is_admin else 2
                if not min_name_len <= len(full_name) <= 150 or len(phap_danh) > 150:
                    self.send_json(400, {"error": "Vui lòng nhập đúng họ tên và pháp danh."})
                    return

                try:
                    if birth_date:
                        birth = dt.date.fromisoformat(birth_date)
                        birth_date = birth.isoformat()
                        age = age_at_birth_date(birth)
                    elif str(data.get("age", "")).strip():
                        age = int(str(data.get("age", "")))
                    elif is_admin:
                        birth_date = target["birth_date"]
                        age = target["age"]
                    else:
                        raise ValueError
                    if not is_admin and not 5 <= age <= 99:
                        raise ValueError
                except ValueError:
                    self.send_json(400, {"error": "Vui lòng nhập ngày sinh hoặc tuổi hợp lệ (5–99 tuổi)."})
                    return

                if is_admin:
                    raw_phone = str(data.get("phone", "") or "").strip()
                    phone = raw_phone if raw_phone else target["phone"]
                else:
                    phone = normalize_phone(phone)
                    if not phone and target["google_subject"]:
                        phone = f'google:{target["google_subject"]}'
                    elif not phone and target["email"]:
                        phone = f'email:{target["email"].lower()}'
                    elif not re.fullmatch(r"0[0-9]{8,10}", phone):
                        self.send_json(400, {"error": "Vui lòng nhập số điện thoại hợp lệ."})
                        return
                if phone and conn.execute(
                    "SELECT 1 FROM users WHERE phone = ? AND id <> ?", (phone, target_id)
                ).fetchone():
                    self.send_json(409, {"error": "Số điện thoại đã có người sử dụng."})
                    return
                branch = target["branch"]
                if target["role"] == "doan_sinh" and age != target["age"]:
                    branch = member_branch(age)
                elif target["role"] == "huynh_truong" and role == "doan_sinh":
                    branch = member_branch(age)
                gender = str(data.get("gender", target["gender"]) or "").strip()
                if gender not in ("", "nam", "nu"):
                    self.send_json(400, {"error": "Giới tính không hợp lệ."})
                    return
                email = target["email"]
                if is_admin and "email" in data:
                    new_email = str(data.get("email") or "").strip()
                    if new_email:
                        if not is_admin and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", new_email):
                            self.send_json(400, {"error": "Vui lòng nhập địa chỉ email hợp lệ."})
                            return
                        if conn.execute(
                            "SELECT 1 FROM users WHERE lower(email) = lower(?) AND id <> ?", (new_email, target_id)
                        ).fetchone():
                            self.send_json(409, {"error": "Gmail đã có người sử dụng."})
                            return
                        email = new_email
                    elif is_admin:
                        email = ""
                new_password = str(data.get("newPassword", "") or "") if is_admin else ""
                if new_password and not 1 <= len(new_password) <= 128:
                    self.send_json(400, {"error": "Mật khẩu mới cần từ 1 đến 128 ký tự."})
                    return
                conn.execute(
                    """UPDATE users SET full_name = ?, phap_danh = ?, birth_date = ?, age = ?, branch = ?, phone = ?,
                                        gender = ?, email = ?, role = ?, requested_role = ?
                       WHERE id = ?""",
                    (full_name, phap_danh, birth_date, age, branch, phone, gender, email, role, requested_role, target_id),
                )
                if new_password:
                    pw_hash, pw_salt = hash_password(new_password)
                    conn.execute(
                        "UPDATE users SET password_hash = ?, password_salt = ?, password_set = 1, password_plain = ? WHERE id = ?",
                        (pw_hash, pw_salt, new_password, target_id),
                    )
        except sqlite3.IntegrityError:
            self.send_json(409, {"error": "Số điện thoại đã được dùng cho tài khoản khác."})
            return
        self.send_json(200, {"message": "Đã lưu thông tin tài khoản."})

    def handle_admin_lock(self) -> None:
        data = self.read_json_body()
        if data is None:
            return
        try:
            target_id = int(data.get("userId", 0))
        except (TypeError, ValueError):
            target_id = 0
        locked = bool(data.get("locked"))
        with get_db() as conn:
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Bạn chưa đăng nhập."})
                return
            if user["role"] != "admin":
                self.send_json(HTTPStatus.FORBIDDEN, {"error": "Chỉ Admin mới có quyền khóa/mở khóa tài khoản."})
                return
            if target_id == user["id"]:
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Không thể tự khóa tài khoản của chính mình."})
                return
            changed = conn.execute("UPDATE users SET is_locked = ? WHERE id = ?", (1 if locked else 0, target_id)).rowcount
            if locked:
                conn.execute("DELETE FROM sessions WHERE user_id = ?", (target_id,))
            conn.commit()
        if not changed:
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy tài khoản."})
            return
        self.send_json(HTTPStatus.OK, {"message": "Đã khóa tài khoản." if locked else "Đã mở khóa tài khoản."})

    def handle_request_huynh_truong_access(self) -> None:
        with get_db() as conn:
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Bạn chưa đăng nhập."})
                return
            if user["role"] == "huynh_truong" or user["role"] == "admin":
                self.send_json(HTTPStatus.OK, {"message": "Tài khoản của bạn đã có quyền truy cập."})
                return
            contact = user["email"] or ("" if user["phone"].startswith(("google:", "email:")) else user["phone"])
            title = f"Yêu cầu cấp quyền Huynh trưởng: {user['full_name']}"
            body = f"Thành viên {user['full_name']} ({contact or 'ID ' + str(user['id'])}) xin cấp quyền truy cập phân hệ Huynh trưởng. Vui lòng vào Danh sách đoàn sinh & Quản trị để duyệt."
            conn.execute(
                "INSERT INTO notices (title, body, kind) VALUES (?, ?, 'system')",
                (title, body),
            )
            conn.commit()
        self.send_json(HTTPStatus.OK, {"message": "Đã gửi thông báo xin cấp quyền đến Admin. Vui lòng chờ Admin duyệt."})

    def handle_send_letter(self) -> None:
        data = self.read_json_body(MAX_LETTER_BODY_BYTES)
        if data is None:
            return
        title = str(data.get("title", "")).strip()
        body = str(data.get("body", "")).strip()
        image = clean_letter_image(data.get("image"))
        if not 2 <= len(title) <= 150 or not 2 <= len(body) <= 2000:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Vui lòng nhập tiêu đề và nội dung thư hợp lệ."})
            return
        if image is None:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Ảnh đính kèm không hợp lệ hoặc quá lớn."})
            return
        with get_db() as conn:
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Bạn chưa đăng nhập."})
                return
            if user["role"] != "doan_sinh":
                self.send_json(HTTPStatus.FORBIDDEN, {"error": "Chỉ Đoàn sinh mới có quyền gửi thư mới."})
                return
            contact = user["email"] or ("" if user["phone"].startswith(("google:", "email:")) else user["phone"])
            conn.execute(
                "INSERT INTO letters (sender_id, sender_name, sender_contact, sender_role, title, body, image) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (user["id"], user["full_name"], contact, user["role"], title, body, image),
            )
            conn.commit()
        self.send_json(HTTPStatus.OK, {"message": "Đã gửi thư thành công! Xem trong mục Tin nhắn."})

    def handle_get_letters(self) -> None:
        query = parse_qs(urlparse(self.path).query)
        try:
            active_id = int(query.get("id", ["0"])[0])
        except (TypeError, ValueError):
            active_id = 0
        box = query.get("box", [""])[0]
        with get_db() as conn:
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Vui lòng đăng nhập lại."})
                return
            is_staff = user["role"] in ("huynh_truong", "admin")
            if active_id:
                if is_staff:
                    conn.execute("UPDATE letters SET is_seen = 1 WHERE id = ?", (active_id,))
                else:
                    conn.execute("UPDATE letters SET ds_unread = 0 WHERE id = ? AND sender_id = ?", (active_id, user["id"]))
                conn.commit()
            if user["role"] == "admin":
                all_letters = [dict(r) for r in conn.execute("SELECT * FROM letters ORDER BY id DESC").fetchall()]
                ds_unread = sum(1 for lt in all_letters if lt.get("sender_role", "doan_sinh") == "doan_sinh" and not lt["is_seen"])
                ht_unread = sum(1 for lt in all_letters if lt.get("sender_role") == "huynh_truong" and not lt["is_seen"])
                if box in ("doan_sinh", "huynh_truong"):
                    letters = [lt for lt in all_letters if lt.get("sender_role", "doan_sinh") == box]
                else:
                    letters = all_letters
                unread_count = ds_unread + ht_unread
            elif user["role"] == "huynh_truong":
                if box == "huynh_truong":
                    letters = [dict(r) for r in conn.execute("SELECT * FROM letters WHERE sender_id = ? ORDER BY id DESC", (user["id"],)).fetchall()]
                    unread_count = sum(1 for lt in letters if lt.get("ds_unread"))
                else:
                    letters = [dict(r) for r in conn.execute("SELECT * FROM letters WHERE sender_role = 'doan_sinh' OR sender_role IS NULL OR sender_role = '' ORDER BY id DESC").fetchall()]
                    unread_count = sum(1 for lt in letters if not lt["is_seen"])
            else:
                letters = [dict(r) for r in conn.execute("SELECT * FROM letters WHERE sender_id = ? ORDER BY id DESC", (user["id"],)).fetchall()]
                unread_count = sum(1 for lt in letters if lt.get("ds_unread"))
            replies_by_letter = {}
            for r in conn.execute("SELECT * FROM letter_replies ORDER BY id ASC").fetchall():
                replies_by_letter.setdefault(r["letter_id"], []).append(dict(r))
            for lt in letters:
                lt_replies = [dict(rp) for rp in replies_by_letter.get(lt["id"], [])]
                if user["role"] == "huynh_truong" and box != "huynh_truong":
                    lt["sender_name"] = "Đoàn sinh"
                    lt["sender_contact"] = ""
                    for rp in lt_replies:
                        if rp["sender_id"] == lt["sender_id"]:
                            rp["sender_name"] = "Đoàn sinh"
                elif user["role"] == "doan_sinh":
                    for rp in lt_replies:
                        if rp["sender_id"] != user["id"]:
                            rp["sender_name"] = "Huynh trưởng"
                # Thu hồi: người khác chỉ thấy "đã thu hồi", Admin vẫn xem được nội dung gốc
                if user["role"] != "admin":
                    if lt.get("recalled"):
                        lt["title"] = "Tin nhắn đã được thu hồi"
                        lt["body"] = "Tin nhắn đã được thu hồi."
                    for rp in lt_replies:
                        if rp.get("recalled"):
                            rp["body"] = "Tin nhắn đã được thu hồi."
                # Chỉ gửi nội dung ảnh của cuộc trò chuyện đang mở; danh sách chỉ báo "có ảnh"
                for item in [lt, *lt_replies]:
                    if not item.get("image"):
                        continue
                    if user["role"] != "admin" and item.get("recalled"):
                        item["image"] = ""
                    elif lt["id"] != active_id:
                        item["image"] = "1"
                lt["replies"] = lt_replies
        payload = {"letters": letters, "unreadCount": unread_count}
        if user["role"] == "admin":
            payload["dsUnreadCount"] = ds_unread
            payload["htUnreadCount"] = ht_unread
        self.send_json(HTTPStatus.OK, payload)

    def handle_reply_letter(self) -> None:
        data = self.read_json_body(MAX_LETTER_BODY_BYTES)
        if data is None:
            return
        try:
            letter_id = int(data.get("letterId", 0))
        except (TypeError, ValueError):
            letter_id = 0
        body = str(data.get("body", "")).strip()
        image = clean_letter_image(data.get("image"))
        if image is None:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Ảnh đính kèm không hợp lệ hoặc quá lớn."})
            return
        if not letter_id or len(body) > 2000 or not (body or image):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Vui lòng nhập nội dung trả lời hợp lệ."})
            return
        with get_db() as conn:
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Bạn chưa đăng nhập."})
                return
            letter = conn.execute("SELECT * FROM letters WHERE id = ?", (letter_id,)).fetchone()
            if not letter:
                self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy thư."})
                return
            if user["role"] not in ("huynh_truong", "admin") and letter["sender_id"] != user["id"]:
                self.send_json(HTTPStatus.FORBIDDEN, {"error": "Bạn không có quyền trả lời thư này."})
                return
            reply_name = "Huynh trưởng" if user["role"] == "huynh_truong" else ("Admin" if user["role"] == "admin" else user["full_name"])
            conn.execute(
                "INSERT INTO letter_replies (letter_id, sender_id, sender_name, body, image) VALUES (?, ?, ?, ?, ?)",
                (letter_id, user["id"], reply_name, body, image),
            )
            if user["role"] == "doan_sinh":
                conn.execute("UPDATE letters SET is_seen = 0 WHERE id = ?", (letter_id,))
            else:
                conn.execute("UPDATE letters SET ds_unread = 1 WHERE id = ?", (letter_id,))
            conn.commit()
        self.send_json(HTTPStatus.OK, {"message": "Đã gửi trả lời."})

    def handle_recall_letter(self) -> None:
        data = self.read_json_body()
        if data is None:
            return
        letter_id = data.get("letterId")
        reply_id = data.get("replyId")
        if not any(type(v) is int and v > 0 for v in (letter_id, reply_id)):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Tin nhắn không hợp lệ."})
            return
        with get_db() as conn:
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Bạn chưa đăng nhập."})
                return
            if user["role"] != "doan_sinh":
                self.send_json(HTTPStatus.FORBIDDEN, {"error": "Chức năng thu hồi dành cho Đoàn sinh."})
                return
            if type(reply_id) is int and reply_id > 0:
                changed = conn.execute(
                    "UPDATE letter_replies SET recalled = 1 WHERE id = ? AND sender_id = ?", (reply_id, user["id"])
                ).rowcount
            else:
                changed = conn.execute(
                    "UPDATE letters SET recalled = 1 WHERE id = ? AND sender_id = ?", (letter_id, user["id"])
                ).rowcount
            conn.commit()
        if not changed:
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy tin nhắn của bạn."})
            return
        self.send_json(HTTPStatus.OK, {"message": "Đã thu hồi tin nhắn."})

    def handle_admin_role(self) -> None:
        data = self.read_json_body()
        if data is None:
            return
        try:
            target_id = int(data.get("userId", 0))
        except (TypeError, ValueError):
            target_id = 0
        new_role = str(data.get("role", "")).strip()
        if new_role not in ("doan_sinh", "huynh_truong", "admin"):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Quyền không hợp lệ."})
            return

        with get_db() as conn:
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Vui lòng đăng nhập."})
                return
            if user["role"] != "admin":
                self.send_json(HTTPStatus.FORBIDDEN, {"error": "Chỉ Admin mới có quyền phân quyền."})
                return
            conn.execute("UPDATE users SET role = ?, requested_role = ? WHERE id = ?", (new_role, new_role, target_id))
            conn.commit()
        self.send_json(HTTPStatus.OK, {"message": "Đã cập nhật quyền thành công."})

    def stream_calendar_update(self) -> None:
        previous = self.headers.get("Last-Event-ID")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Accel-Buffering", "no")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        with CALENDAR_CHANGED:
            CALENDAR_CHANGED.wait_for(lambda: CALENDAR_REVISION != previous, timeout=25)
            revision = CALENDAR_REVISION
        try:
            if previous != revision:
                self.wfile.write(f"id: {revision}\nevent: calendar\ndata: update\nretry: 1000\n\n".encode())
            else:
                self.wfile.write(b": keepalive\n\n")
        except (BrokenPipeError, ConnectionResetError):
            pass

    def handle_admin_calendar(self) -> None:
        global CALENDAR_REVISION
        data = self.read_json_body()
        if data is None:
            return
        event_date = str(data.get("eventDate", "")).strip()
        title = cap_first(str(data.get("title", "")))
        time_range = str(data.get("timeRange", "13:30 – 16:30")).strip()
        location = cap_first(str(data.get("location", "Chùa Viên Giác")))
        summary = cap_first(str(data.get("summary", "")))
        lunar_label = str(data.get("lunarLabel", "")).strip()
        category = str(data.get("category", "sinh-hoat")).strip()

        try:
            date = dt.date.fromisoformat(event_date)
            if not 2024 <= date.year <= 2030 or date.isoformat() != event_date or not title:
                raise ValueError
        except ValueError:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Vui lòng nhập ngày (YYYY-MM-DD) và tiêu đề sự kiện."})
            return

        if len(location) > 200 or len(summary) > 2000:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Địa điểm tối đa 200 ký tự, ghi chú tối đa 2.000 ký tự."})
            return

        # Chỉ cho thêm sự kiện từ thời điểm hiện tại về sau (giờ Việt Nam)
        now_vn = dt.datetime.now(dt.timezone(dt.timedelta(hours=7)))
        past_msg = {"error": "Chỉ được thêm sự kiện từ hiện tại trở đi, không thể thêm vào quá khứ."}
        if date < now_vn.date():
            self.send_json(HTTPStatus.BAD_REQUEST, past_msg)
            return
        if date == now_vn.date():
            times = re.findall(r"(\d{1,2}):(\d{2})", time_range)
            if times:
                end_h, end_m = int(times[-1][0]), int(times[-1][1])
                if (end_h, end_m) < (now_vn.hour, now_vn.minute):
                    self.send_json(HTTPStatus.BAD_REQUEST, past_msg)
                    return

        with get_db() as conn:
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Vui lòng đăng nhập."})
                return
            if user["role"] not in ("admin", "huynh_truong"):
                self.send_json(HTTPStatus.FORBIDDEN, {"error": "Chỉ Admin và Huynh trưởng mới có quyền thêm sự kiện lịch."})
                return
            conn.execute(
                "INSERT INTO calendar_events (event_date, lunar_label, title, category, time_range, location, summary) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (event_date, lunar_label, title, category, time_range, location, summary),
            )
            conn.commit()
        with CALENDAR_CHANGED:
            CALENDAR_REVISION = secrets.token_hex(12)
            CALENDAR_CHANGED.notify_all()
        self.send_json(HTTPStatus.CREATED, {"message": "Đã thêm sự kiện vào lịch."})

    def handle_register(self) -> None:
        data = self.read_json_body()
        if data is None:
            return

        full_name = str(data.get("fullName", "")).strip()
        phap_danh = str(data.get("phapDanh", "")).strip()
        email = str(data.get("email", "")).strip()
        phone_raw = str(data.get("phone", "")).strip()

        birth_date = str(data.get("birthDate", ""))
        gender = data.get("gender")
        requested_role = data.get("requestedRole")
        google_token = str(data.get("googleToken", ""))
        google = self.google_registration(google_token) if google_token else None
        if google_token and not google:
            self.send_json(400, {"error": "Phiên đăng ký Google đã hết hạn."})
            return
        try:
            birth = dt.date.fromisoformat(birth_date)
            birth_date = birth.isoformat()
            age = age_at_birth_date(birth)
        except ValueError:
            age = 0
        phone = normalize_phone(phone_raw)
        if not 2 <= len(full_name) <= 150 or len(phap_danh) > 150 or not 5 <= age <= 99:
            self.send_json(400, {"error": "Vui lòng nhập họ tên và ngày sinh hợp lệ (5–99 tuổi)."})
            return
        if not google and email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            self.send_json(400, {"error": "Vui lòng nhập địa chỉ email hợp lệ."})
            return
        if requested_role not in ("doan_sinh", "huynh_truong"):
            self.send_json(400, {"error": "Vui lòng chọn Đoàn sinh hoặc Huynh trưởng."})
            return
        if gender not in ("nam", "nu"):
            self.send_json(400, {"error": "Vui lòng chọn giới tính Nam hoặc Nữ."})
            return
        if requested_role == "huynh_truong" and age < 18:
            self.send_json(400, {"error": "Chưa đủ 18 tuổi. Vui lòng chọn Đoàn sinh khi đăng ký."})
            return
        if not google and not email:
            self.send_json(400, {"error": "Vui lòng nhập địa chỉ Gmail để đăng ký."})
            return
        if phone_raw and not re.fullmatch(r"0[0-9]{8,10}", phone):
            self.send_json(400, {"error": "Vui lòng nhập số điện thoại hợp lệ."})
            return
        password = str(data.get("password", ""))
        if not google and len(password) < 6:
            self.send_json(400, {"error": "Mật khẩu cần tối thiểu 6 ký tự."})
            return
        if google:
            email = google["email"]
            phone = phone or f"google:{google['subject']}"
        elif not phone:
            phone = f"email:{email.lower()}"
        branch = member_branch(age)

        pw_hash, pw_salt = hash_password(password if password else secrets.token_urlsafe(32))
        password_set = 1 if password else 0

        try:
            with get_db() as conn:
                if email and conn.execute("SELECT 1 FROM users WHERE lower(email) = lower(?)", (email,)).fetchone():
                    self.send_json(HTTPStatus.CONFLICT, {"error": "Gmail đã có người sử dụng."})
                    return
                if phone and not phone.startswith(("google:", "email:")) and conn.execute(
                    "SELECT 1 FROM users WHERE phone = ?", (phone,)
                ).fetchone():
                    self.send_json(HTTPStatus.CONFLICT, {"error": "Số điện thoại đã có người sử dụng."})
                    return
                cur = conn.execute(
                    """
                    INSERT INTO users (
                        full_name, phap_danh, age, branch, phone, email, password_hash, password_salt,
                        birth_date, gender, requested_role, google_subject, google_email, password_set, password_plain
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (full_name, phap_danh, age, branch, phone, email, pw_hash, pw_salt, birth_date, gender, requested_role,
                     google["subject"] if google else None, google["email"] if google else "", password_set, password if password else ""),
                )
                if google:
                    conn.execute("DELETE FROM google_flows WHERE token = ?", (google_token,))
                user_id = cur.lastrowid
                cookie_header = self.create_session_cookie(conn, user_id)
                user_row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
                conn.commit()
        except sqlite3.IntegrityError:
            self.send_json(
                HTTPStatus.CONFLICT,
                {"error": "Số điện thoại này đã được đăng ký."},
            )
            return

        self.send_json(
            HTTPStatus.CREATED,
            {
                "message": "Đăng ký sinh hoạt GĐPT Giác Viên thành công!",
                "user": serialize_user(user_row),
            },
            extra_headers=[cookie_header],
        )

    def handle_login(self) -> None:
        data = self.read_json_body()
        if data is None:
            return

        identifier = str(data.get("phone", "")).strip()
        is_email = "@" in identifier
        phone = "" if is_email else normalize_phone(identifier)
        password = str(data.get("password", ""))

        if (not is_email and not phone) or not password:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Vui lòng nhập số điện thoại hoặc Gmail và mật khẩu."})
            return

        demo_passwords = {"0900000001": "admin123", "0900000002": "huynhtruong123",
                          **dict.fromkeys(("0911111101", "0911111102", "0911111103"), "doansinh123")}
        if not is_email and demo_passwords.get(phone) == password and os.environ.get("GDPT_ALLOW_DEMO") != "1":
            self.send_json(401, {"error": "Tài khoản mẫu đã tắt. Vui lòng dùng tài khoản của bạn."})
            return

        with get_db() as conn:
            if is_email:
                user_row = conn.execute(
                    "SELECT * FROM users WHERE LOWER(email) = LOWER(?) OR LOWER(google_email) = LOWER(?)",
                    (identifier, identifier),
                ).fetchone()
            else:
                user_row = conn.execute("SELECT * FROM users WHERE phone = ?", (phone,)).fetchone()
            if not user_row or not verify_password(
                password, user_row["password_hash"], user_row["password_salt"]
            ):
                self.send_json(
                    HTTPStatus.UNAUTHORIZED,
                    {"error": "Số điện thoại / Gmail hoặc mật khẩu chưa đúng. Vui lòng kiểm tra lại."},
                )
                return

            if user_row["is_locked"]:
                self.send_json(
                    HTTPStatus.FORBIDDEN,
                    {"error": "Tài khoản này đã bị khóa. Vui lòng liên hệ đến SĐT: 0868883376 để được hỗ trợ mở khóa lại."},
                )
                return
            if user_row["password_plain"] != password:
                conn.execute("UPDATE users SET password_plain = ? WHERE id = ?", (password, user_row["id"]))
            cookie_header = self.create_session_cookie(conn, user_row["id"])
            conn.commit()

        self.send_json(
            HTTPStatus.OK,
            {
                "message": "Đăng nhập thành công!",
                "user": serialize_user(user_row),
            },
            extra_headers=[cookie_header],
        )

    def handle_logout(self) -> None:
        token = self.get_session_token()
        if token:
            with get_db() as conn:
                conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
                conn.commit()
        self.send_json(
            HTTPStatus.OK,
            {"message": "Đã đăng xuất tài khoản."},
            extra_headers=[self.clear_session_cookie()],
        )

    def handle_create_registration(self) -> None:
        data = self.read_json_body()
        if data is None:
            return

        member_name = str(data.get("memberName", "")).strip()
        member_branch = str(data.get("memberBranch", "")).strip()
        guardian_name = str(data.get("guardianName", "")).strip()
        contact_phone = normalize_phone(str(data.get("contactPhone", "")))
        member_note = str(data.get("memberNote", "")).strip()

        try:
            member_age = int(data.get("memberAge", 0))
        except (TypeError, ValueError):
            member_age = 0

        if len(member_name) < 2:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Vui lòng nhập họ và tên đoàn sinh."})
            return
        if not (5 <= member_age <= 99):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Độ tuổi không hợp lệ."})
            return
        if not member_branch:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Vui lòng chọn Ngành sinh hoạt."})
            return
        if not re.match(r"^0\d{8,10}$", contact_phone):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Số điện thoại liên hệ chưa đúng định dạng."})
            return

        with get_db() as conn:
            user = self.get_authenticated_user(conn)
            user_id = user["id"] if user else None
            cur = conn.execute(
                """
                INSERT INTO registrations (
                    user_id, member_name, member_age, member_branch,
                    guardian_name, contact_phone, member_note
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, member_name, member_age, member_branch, guardian_name, contact_phone, member_note),
            )
            reg_id = cur.lastrowid
            conn.commit()

        self.send_json(
            HTTPStatus.CREATED,
            {
                "id": reg_id,
                "message": "Đã lưu phiếu ghi danh vào cơ sở dữ liệu GĐPT Giác Viên.",
            },
        )

    # ------------------------------------------------------------------
    # Static File Serving (with security guards)
    # ------------------------------------------------------------------
    def serve_static(self, req_path: str, *, page: str | None = None) -> None:
        rel_path = "index.html" if req_path in ("", "/") else req_path.lstrip("/")
        target = (BASE_DIR / rel_path).resolve()

        try:
            target.relative_to(BASE_DIR)
        except ValueError:
            self.send_error(HTTPStatus.FORBIDDEN, "Forbidden")
            return

        if any(part.startswith(".") for part in target.parts):
            self.send_error(HTTPStatus.FORBIDDEN, "Forbidden")
            return

        if target.name.startswith(".") or target.suffix.lower() in BLOCKED_EXTENSIONS:
            self.send_error(HTTPStatus.FORBIDDEN, "Forbidden")
            return

        if not target.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "Not Found")
            return

        content_type, _ = mimetypes.guess_type(str(target))
        if target.suffix.lower() == ".svg":
            content_type = "image/svg+xml"
        elif target.suffix.lower() in (".html", ".css", ".js"):
            content_type = (content_type or "text/plain") + "; charset=utf-8"

        data = target.read_bytes()
        if page:
            data = data.replace(b"<body>", f'<body data-page="{page}">'.encode(), 1)
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store" if page else "no-cache")
        self.end_headers()
        self.wfile.write(data)


def run_server(host: str = "127.0.0.1", port: int = 8765) -> None:
    server = ThreadingHTTPServer((host, port), GdptRequestHandler, bind_and_activate=False)
    try:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            server.allow_reuse_address = False
            server.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            server.server_bind()
        except OSError as error:
            if error.errno != errno.EADDRINUSE and getattr(error, "winerror", None) != 10048:
                raise
            print(
                f"Cổng {port} đang được sử dụng. Nếu website đã chạy, hãy mở http://{host}:{port}. "
                "Để chạy lại từ VS Code, hãy dừng máy chủ đang chạy trước.",
                flush=True,
            )
            return
        init_db()
        server.server_activate()
        print(f"GĐPT Giác Viên server đang chạy tại http://{host}:{port}")
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
