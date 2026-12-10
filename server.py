"""
Máy chủ HTTP & API SQLite cho Gia Đình Phật Tử Giác Viên
Đặt tại Chùa Viên Giác, số 417 Phạm Văn Thuận, KP3, phường Tam Hiệp, tỉnh Đồng Nai.
"""

from __future__ import annotations

import datetime as dt
import base64
import errno
import gzip
import hashlib
import hmac
import json
import mimetypes
import os
import re
import secrets
import socket
import sqlite3
import time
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
ADMIN_BACK_COOKIE = "gdpt_admin_back"
SESSION_SECONDS = 3600
CALENDAR_CHANGED = Condition()
# File tĩnh đã đọc + nén sẵn, theo (đường dẫn, thời điểm sửa, kích thước, trang): không đọc/nén lại mỗi lượt
STATIC_CACHE: dict[tuple, tuple[bytes, bytes | None, str]] = {}
GZIP_TYPES = (".html", ".css", ".js", ".svg", ".json", ".txt")
GZIP_MIN_BYTES = 1024
CALENDAR_REVISION = secrets.token_hex(12)
PBKDF2_ITERATIONS = 120_000
MAX_BODY_BYTES = 65_536
MAX_PROFILE_PHOTO_BYTES = 524_288
MAX_LETTER_BODY_BYTES = 700_000  # ảnh/video/file mới gửi qua /api/attachments
MAX_LETTER_IMAGE_CHARS = 480_000


ATTACH_DIR = BASE_DIR / "uploads"
MAX_ATTACHMENT_BYTES = 20 * 1024 * 1024
MEDIA_MAGIC = {
    "image/jpeg": lambda h: h[:3] == b"\xff\xd8\xff",
    "image/png": lambda h: h[:8] == b"\x89PNG\r\n\x1a\n",
    "image/gif": lambda h: h[:6] in (b"GIF87a", b"GIF89a"),
    "image/webp": lambda h: h[:4] == b"RIFF" and h[8:12] == b"WEBP",
    "video/mp4": lambda h: h[4:8] == b"ftyp",
    "video/quicktime": lambda h: h[4:8] in (b"ftyp", b"moov", b"wide", b"mdat", b"free"),
    "video/webm": lambda h: h[:4] == b"\x1a\x45\xdf\xa3",
}


MAIL_CONFIG_PATH = BASE_DIR / "gdpt_mail.env"
EMAIL_CODE_SECONDS = 300
EMAIL_CODE_MAX_TRIES = 5


def mail_config() -> dict:
    """Tài khoản Gmail dùng để gửi mã: lấy từ biến môi trường hoặc file gdpt_mail.env (KEY=VALUE)."""
    config = {}
    if MAIL_CONFIG_PATH.is_file():
        for line in MAIL_CONFIG_PATH.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                config[key.strip()] = value.strip().strip('"')
    for key in ("GDPT_SMTP_USER", "GDPT_SMTP_PASSWORD"):
        if os.environ.get(key):
            config[key] = os.environ[key]
    return config if config.get("GDPT_SMTP_USER") and config.get("GDPT_SMTP_PASSWORD") else {}


def send_code_email(to_email: str, code: str, purpose: str) -> None:
    import smtplib
    from email.message import EmailMessage
    config = mail_config()
    if not config:
        raise RuntimeError("Chưa cấu hình Gmail gửi mã")
    action = "đăng nhập" if purpose == "login" else "đặt lại mật khẩu"
    msg = EmailMessage()
    msg["Subject"] = f"Mã xác thực GĐPT Giác Viên: {code}"
    msg["From"] = f"GĐPT Giác Viên <{config['GDPT_SMTP_USER']}>"
    msg["To"] = to_email
    msg.set_content(
        f"Mã xác thực để {action} trên trang GĐPT Giác Viên là:\n\n    {code}\n\n"
        f"Mã có hiệu lực trong {EMAIL_CODE_SECONDS // 60} phút. Không đưa mã này cho bất kỳ ai.\n"
        "Nếu bạn không yêu cầu mã này, hãy bỏ qua email.\n"
    )
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as smtp:
        smtp.login(config["GDPT_SMTP_USER"], config["GDPT_SMTP_PASSWORD"].replace(" ", ""))
        smtp.send_message(msg)


def attachment_json(row) -> dict | None:
    if not row:
        return None
    return {"id": row["id"], "name": row["name"], "size": row["size"], "kind": row["kind"],
            "mime": row["mime"], "url": f"/api/attachments?id={row['id']}"}


def attachment_label(row) -> str:
    if not row:
        return ""
    return {"image": "🖼 Ảnh", "video": "🎬 Video"}.get(row["kind"], f"📎 {row['name']}")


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

BLOCKED_EXTENSIONS = {".py", ".sql", ".db", ".sqlite", ".db-journal", ".db-wal", ".db-shm", ".bat", ".cmd", ".ps1", ".md", ".log", ".env", ".txt", ".json", ".bak"}
LOGIN_FAILS: dict[str, list[float]] = {}
LOGIN_MAX_FAILS = 8
LOGIN_WINDOW_SECONDS = 900
EMAIL_SENDS: dict[str, list[float]] = {}

INITIAL_BRANCHES = [
    (
        "dong",
        "6 – 12 tuổi",
        "Ngành Đồng (Oanh Vũ)",
        "Châm ngôn: HÒA – TIN – VUI",
        "Đoàn Oanh Vũ Nam / Nữ",
        "Ngành Đồng — Bầy chim Oanh hồn nhiên trong vườn Lam",
        (
            "Dành cho các em nhỏ từ 6 đến 12 tuổi. "
            "Các em sinh hoạt qua kể chuyện tiền thân Đức Phật, học lễ phép với ông bà cha mẹ, "
            "tập hát múa vòng tròn."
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
            "(Tam Bảo, Tam Quy Ngũ Giới, Tứ Diệu Đế, Bát Chánh Đạo), vừa thực hành kỹ năng thanh niên như nút dây, "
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
            "vào đời sống."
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
            "Huynh trưởng là những Phật tử tự nguyện dành thời gian tu học và hướng dẫn các em đoàn sinh "
            "bằng tình thương vô điều kiện, lấy thân giáo làm bài học sống động nhất."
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


class ClosingConnection(sqlite3.Connection):
    """`with get_db() as conn` commits/rolls back, then always closes the connection."""

    def __exit__(self, exc_type, exc, tb):
        try:
            return super().__exit__(exc_type, exc, tb)
        finally:
            self.close()


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=30, factory=ClosingConnection)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA busy_timeout = 30000;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_db() as conn:
        conn.executescript(schema_sql)
        for table, additions in {
            "users": {"birth_date": "TEXT NOT NULL DEFAULT ''", "requested_role": "TEXT NOT NULL DEFAULT 'doan_sinh'", "google_subject": "TEXT", "google_email": "TEXT NOT NULL DEFAULT ''", "password_set": "INTEGER NOT NULL DEFAULT 1", "gender": "TEXT NOT NULL DEFAULT ''", "password_plain": "TEXT NOT NULL DEFAULT ''", "is_locked": "INTEGER NOT NULL DEFAULT 0", "privacy_json": "TEXT NOT NULL DEFAULT ''"},
            "sessions": {"client_ip": "TEXT NOT NULL DEFAULT ''"},
            "calendar_events": {"location": "TEXT NOT NULL DEFAULT 'Chùa Viên Giác'", "has_attendance": "INTEGER NOT NULL DEFAULT 1"},
            "notices": {"kind": "TEXT NOT NULL DEFAULT 'staff'"},
        }.items():
            columns = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
            for name, definition in additions.items():
                if name not in columns:
                    conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")
                    if table == "notices":
                        # Thông báo hệ thống cũ (xin duyệt Huynh trưởng, thư từ) không phải thông báo của Admin/HT
                        conn.execute("UPDATE notices SET kind = 'system' WHERE title LIKE 'Yêu cầu cấp quyền Huynh trưởng:%' OR title LIKE 'Thư từ %'")
        # Không lưu mật khẩu dạng chữ rõ: xóa trắng dữ liệu cũ (đăng nhập vẫn dùng password_hash)
        conn.execute("UPDATE users SET password_plain = '' WHERE password_plain != ''")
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
        conn.execute("""
            CREATE TABLE IF NOT EXISTS chat_groups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                created_by INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now', '+7 hours'))
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS chat_group_members (
                group_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                last_read_id INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (group_id, user_id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS chat_group_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id INTEGER NOT NULL,
                sender_id INTEGER NOT NULL,
                body TEXT NOT NULL DEFAULT '',
                attachment_id INTEGER,
                recalled INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (datetime('now', '+7 hours'))
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS direct_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender_id INTEGER NOT NULL,
                recipient_id INTEGER NOT NULL,
                body TEXT NOT NULL DEFAULT '',
                image TEXT NOT NULL DEFAULT '',
                is_read INTEGER NOT NULL DEFAULT 0,
                recalled INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (datetime('now', '+7 hours'))
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS email_codes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                purpose TEXT NOT NULL,
                code_hash TEXT NOT NULL,
                expires_at INTEGER NOT NULL,
                tries INTEGER NOT NULL DEFAULT 0,
                created_at INTEGER NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS attachments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                token TEXT NOT NULL UNIQUE,
                owner_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                mime TEXT NOT NULL,
                size INTEGER NOT NULL,
                kind TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now', '+7 hours'))
            )
        """)
        if "is_anonymous" not in {r[1] for r in conn.execute("PRAGMA table_info(letters)")}:
            conn.execute("ALTER TABLE letters ADD COLUMN is_anonymous INTEGER NOT NULL DEFAULT 1")
        for table in ("direct_messages", "letters", "letter_replies"):
            if "attachment_id" not in {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN attachment_id INTEGER")
        if "call_json" not in {r[1] for r in conn.execute("PRAGMA table_info(direct_messages)")}:
            # Nhật ký cuộc gọi hiện trong đoạn chat: {"status": "done"|"missed", "seconds": n}
            conn.execute("ALTER TABLE direct_messages ADD COLUMN call_json TEXT NOT NULL DEFAULT ''")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_dm_pair ON direct_messages(sender_id, recipient_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_dm_recipient ON direct_messages(recipient_id, is_read)")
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


def ensure_call_table(conn: sqlite3.Connection) -> None:
    """Tín hiệu gọi thoại trên web (WebRTC): chỉ giữ vài phút, đủ để hai bên kết nối."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS call_signals (
            id INTEGER PRIMARY KEY AUTOINCREMENT, call_id TEXT NOT NULL, from_id INTEGER NOT NULL,
            to_id INTEGER NOT NULL, kind TEXT NOT NULL, payload TEXT NOT NULL DEFAULT '', created_at INTEGER NOT NULL)
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_call_signals_to ON call_signals (to_id, id)")


def user_privacy(row: sqlite3.Row) -> dict:
    settings = dict(PRIVACY_DEFAULTS)
    try:
        stored = json.loads(row["privacy_json"] or "{}")
    except (ValueError, TypeError, IndexError, KeyError):
        stored = {}
    # Nhận cuộc gọi trên web: mặc định CHẶN, người dùng tự bật trong Cài đặt
    settings["allowCall"] = False
    if isinstance(stored, dict):
        for key in (*PRIVACY_FIELDS, "allowCall"):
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

    def client_ip(self) -> str:
        """IP thật của người dùng; khi đi qua cloudflared (kết nối từ máy nội bộ) thì lấy từ header Cloudflare."""
        ip = self.client_address[0]
        if ip in ("127.0.0.1", "::1"):
            ip = self.headers.get("CF-Connecting-IP", ip).strip() or ip
        return ip

    def end_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("Permissions-Policy", "geolocation=(), microphone=(self), camera=(self)")
        super().end_headers()

    def send_json(
        self,
        status: int,
        payload: dict | list,
        extra_headers: list[tuple[str, str]] | None = None,
    ) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        gzipped = len(body) >= GZIP_MIN_BYTES and self.accepts_gzip()
        if gzipped:
            body = gzip.compress(body, 5)
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        if gzipped:
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if extra_headers:
            for k, v in extra_headers:
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def accepts_gzip(self) -> bool:
        return "gzip" in self.headers.get("Accept-Encoding", "").lower()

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

    def admin_back_user(self, conn: sqlite3.Connection) -> sqlite3.Row | None:
        """Admin đang truy cập tài khoản người khác: phiên Admin gốc được giữ trong cookie gdpt_admin_back."""
        cookie = SimpleCookie(self.headers.get("Cookie", ""))
        morsel = cookie.get(ADMIN_BACK_COOKIE)
        if not morsel:
            return None
        row = conn.execute(
            "SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id "
            "WHERE s.token = ? AND s.expires_at > ? AND s.client_ip = ? AND u.role = 'admin' AND u.is_locked = 0",
            (morsel.value, dt.datetime.now(dt.timezone.utc).isoformat(), self.client_address[0])).fetchone()
        return row

    def handle_impersonate(self, path: str) -> None:
        data = self.read_json_body() or {}
        secure = "; Secure" if os.environ.get("GDPT_SECURE_COOKIES") == "1" else ""
        with get_db() as conn:
            if path == "/api/admin/impersonate/stop":
                admin = self.admin_back_user(conn)
                if not admin:
                    self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Không có phiên Admin để quay lại."})
                    return
                back_token = SimpleCookie(self.headers.get("Cookie", ""))[ADMIN_BACK_COOKIE].value
                current = self.get_session_token()
                if current and current != back_token:
                    conn.execute("DELETE FROM sessions WHERE token = ?", (current,))
                conn.commit()
                self.send_json(HTTPStatus.OK, {"message": "Đã quay lại tài khoản Admin."}, extra_headers=[
                    ("Set-Cookie", f"{SESSION_COOKIE}={back_token}; Path=/; Max-Age={SESSION_SECONDS}; HttpOnly; SameSite=Lax{secure}"),
                    ("Set-Cookie", f"{ADMIN_BACK_COOKIE}=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"),
                ])
                return
            user = self.get_authenticated_user(conn)
            # Đang ở trong tài khoản khác thì vẫn dùng phiên Admin gốc
            admin = user if user and user["role"] == "admin" else self.admin_back_user(conn)
            if not admin:
                self.send_json(HTTPStatus.FORBIDDEN, {"error": "Chỉ Admin được truy cập tài khoản khác."})
                return
            target_id = data.get("userId")
            target = conn.execute("SELECT * FROM users WHERE id = ?", (target_id if type(target_id) is int else 0,)).fetchone()
            if not target or target["id"] == admin["id"]:
                self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy tài khoản."})
                return
            back_token = self.get_session_token() if user and user["role"] == "admin" else \
                SimpleCookie(self.headers.get("Cookie", ""))[ADMIN_BACK_COOKIE].value
            # Tạo phiên mới cho tài khoản kia, KHÔNG đăng xuất người đó trên máy của họ
            token = secrets.token_urlsafe(32)
            expires_at = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=SESSION_SECONDS)).isoformat()
            conn.execute("INSERT INTO sessions (token, user_id, expires_at, client_ip) VALUES (?, ?, ?, ?)",
                         (token, target["id"], expires_at, self.client_address[0]))
            conn.commit()
        self.send_json(HTTPStatus.OK, {"message": f"Đang truy cập tài khoản {target['full_name']}."}, extra_headers=[
            ("Set-Cookie", f"{SESSION_COOKIE}={token}; Path=/; Max-Age={SESSION_SECONDS}; HttpOnly; SameSite=Lax{secure}"),
            ("Set-Cookie", f"{ADMIN_BACK_COOKIE}={back_token}; Path=/; Max-Age={SESSION_SECONDS}; HttpOnly; SameSite=Lax{secure}"),
        ])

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
                    admin_back = self.admin_back_user(conn)
                    if admin_back and admin_back["id"] != user["id"]:
                        profile["impersonatedBy"] = admin_back["full_name"]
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

        if path == "/api/dm/image":
            self.serve_dm_image()
            return

        if path == "/api/attachments":
            self.serve_attachment()
            return

        if path == "/api/auth/email-status":
            self.send_json(HTTPStatus.OK, {"enabled": bool(mail_config())})
            return

        if path in ("/api/dm/people", "/api/dm/threads", "/api/dm/messages", "/api/dm/profile", "/api/call/poll"):
            self.handle_dm_get(path)
            return

        if path in ("/api/group/list", "/api/group/messages"):
            self.handle_group_get(path, query)
            return

        if path == "/api/privacy":
            with get_db() as conn:
                user = self.get_authenticated_user(conn)
                if not user:
                    self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Vui lòng đăng nhập."})
                    return
                settings = user_privacy(user)
            self.send_json(HTTPStatus.OK, {"fields": {**PRIVACY_FIELDS, "allowCall": "Cuộc gọi"}, "settings": settings})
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

        if path == "/api/attachments":
            self.handle_upload_attachment()
            return

        if path == "/api/auth/email-code":
            self.handle_email_code()
            return

        if path in ("/api/auth/email-login", "/api/auth/email-reset"):
            self.handle_email_verify(path)
            return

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

        if path in ("/api/dm/send", "/api/dm/recall", "/api/call/signal"):
            self.handle_dm_post(path)
            return

        if path in ("/api/group/create", "/api/group/send", "/api/group/recall", "/api/group/leave"):
            self.handle_group_post(path)
            return

        if path == "/api/privacy":
            data = self.read_json_body()
            if data is None:
                return
            settings = data.get("settings")
            if not isinstance(settings, dict):
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Dữ liệu cài đặt không hợp lệ."})
                return
            clean = {key: bool(settings.get(key)) for key in (*PRIVACY_FIELDS, "allowCall")}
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

        if path in ("/api/admin/impersonate", "/api/admin/impersonate/stop"):
            self.handle_impersonate(path)
            return

        if path == "/api/admin/create-user":
            self.handle_admin_create_user()
            return

        self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy đường dẫn API."})

    def handle_admin_create_user(self) -> None:
        """Admin tạo tài khoản cho người khác: không ràng buộc (tên 1 chữ, không cần Gmail/SĐT...)."""
        data = self.read_json_body()
        if data is None:
            return
        full_name = str(data.get("fullName", "")).strip()[:150]
        if not full_name:
            self.send_json(400, {"error": "Vui lòng nhập tên."})
            return
        email = str(data.get("email", "")).strip()[:150]
        phone = normalize_phone(str(data.get("phone", "")).strip()) if str(data.get("phone", "")).strip() else ""
        birth_date = str(data.get("birthDate", "")).strip()
        try:
            age = age_at_birth_date(dt.date.fromisoformat(birth_date))
        except ValueError:
            birth_date, age = "", 0
        gender = data.get("gender") if data.get("gender") in ("nam", "nu") else ""
        role = data.get("role") if data.get("role") in ("doan_sinh", "huynh_truong", "admin") else "doan_sinh"
        password = str(data.get("password", ""))[:128]
        with get_db() as conn:
            user = self.get_authenticated_user(conn)
            if not user or user["role"] != "admin":
                self.send_json(HTTPStatus.FORBIDDEN, {"error": "Chỉ Admin được tạo tài khoản."})
                return
            if email and conn.execute("SELECT 1 FROM users WHERE lower(email) = lower(?)", (email,)).fetchone():
                self.send_json(HTTPStatus.CONFLICT, {"error": "Gmail đã có người sử dụng."})
                return
            if phone and conn.execute("SELECT 1 FROM users WHERE phone = ?", (phone,)).fetchone():
                self.send_json(HTTPStatus.CONFLICT, {"error": "Số điện thoại đã có người sử dụng."})
                return
            stored_phone = phone or (f"email:{email.lower()}" if email else f"email:none-{secrets.token_hex(8)}")
            pw_hash, pw_salt = hash_password(password or secrets.token_urlsafe(32))
            conn.execute(
                """INSERT INTO users (full_name, phap_danh, age, branch, phone, email, password_hash, password_salt,
                       role, birth_date, gender, requested_role, password_set, password_plain)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                # Database chỉ nhận tuổi 5–99: không có ngày sinh thì lưu 18, ngành để trống
                (full_name, str(data.get("phapDanh", "")).strip()[:150], min(99, max(5, age or 18)),
                 member_branch(age) if age else "",
                 stored_phone, email, pw_hash, pw_salt, role, birth_date, gender, role,
                 1 if password else 0, ""))
            conn.commit()
        self.send_json(HTTPStatus.CREATED, {"message": f"Đã tạo tài khoản cho {full_name}."})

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
            # ?user=ID: thành viên đã đăng nhập xem ảnh đại diện của người khác (dùng trong Tin nhắn)
            try:
                target_id = int(parse_qs(urlparse(self.path).query).get("user", [user["id"]])[0])
            except (TypeError, ValueError):
                target_id = user["id"]
            photo = conn.execute(
                "SELECT p.jpeg FROM profile_photos p JOIN users u ON u.id = p.user_id "
                "WHERE p.user_id = ? AND (u.id = ? OR u.is_locked = 0)",
                (target_id, user["id"]),
            ).fetchone()
        if not photo:
            self.send_json(404, {"error": "Chưa có ảnh đại diện."})
            return
        jpeg = photo["jpeg"]
        self.send_response(200)
        self.send_header("Content-Type", "image/jpeg")
        self.send_header("Content-Length", str(len(jpeg)))
        self.send_header("Cache-Control", "private, max-age=86400" if "v=" in self.path else "private, no-store")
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
                self.send_json(400, {"error": "Ảnh đại diện phải là ảnh JPEG và không quá 512 KB sau khi chỉnh."})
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
                if "email" in data:
                    new_email = str(data.get("email") or "").strip()
                    if new_email:
                        if len(new_email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", new_email):
                            self.send_json(400, {"error": "Vui lòng nhập địa chỉ email hợp lệ."})
                            return
                        if conn.execute(
                            "SELECT 1 FROM users WHERE lower(email) = lower(?) AND id <> ?", (new_email, target_id)
                        ).fetchone():
                            self.send_json(409, {"error": "Gmail đã có người sử dụng."})
                            return
                        email = new_email
                    elif is_admin or not phone.startswith("email:"):
                        email = ""
                if phone.startswith("email:") and email:
                    phone = f"email:{email.lower()}"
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
                        "UPDATE users SET password_hash = ?, password_salt = ?, password_set = 1, password_plain = '' WHERE id = ?",
                        (pw_hash, pw_salt, target_id),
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
        visibility = data.get("visibility")
        if visibility not in ("an_danh", "cong_khai"):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Vui lòng chọn Ẩn danh hoặc Công khai."})
            return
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
            attached = self.own_attachment(conn, user, data.get("attachmentId"))
            if attached is False:
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Tệp đính kèm không hợp lệ."})
                return
            contact = user["email"] or ("" if user["phone"].startswith(("google:", "email:")) else user["phone"])
            conn.execute(
                "INSERT INTO letters (sender_id, sender_name, sender_contact, sender_role, title, body, image, attachment_id, is_anonymous) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (user["id"], user["full_name"], contact, user["role"], title, body, image, attached[0], int(visibility == "an_danh")),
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
            att_rows = {r["id"]: r for r in conn.execute(
                "SELECT * FROM attachments WHERE id IN (SELECT attachment_id FROM letters UNION SELECT attachment_id FROM letter_replies)"
            )}
            for lt in letters:
                lt_replies = [dict(rp) for rp in replies_by_letter.get(lt["id"], [])]
                if user["role"] == "huynh_truong" and box != "huynh_truong" and lt.get("is_anonymous", 1):
                    lt["sender_name"] = "Đoàn sinh"
                    lt["sender_contact"] = ""
                    for rp in lt_replies:
                        if rp["sender_id"] == lt["sender_id"]:
                            rp["sender_name"] = "Đoàn sinh"
                elif user["role"] == "huynh_truong":
                    lt["sender_contact"] = ""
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
                    hidden = user["role"] != "admin" and item.get("recalled")
                    att = None if hidden else att_rows.get(item.get("attachment_id"))
                    item["attachment"] = attachment_json(att)
                    item["attachmentLabel"] = attachment_label(att)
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
        if not letter_id or len(body) > 2000:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Vui lòng nhập nội dung trả lời hợp lệ."})
            return
        with get_db() as conn:
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Bạn chưa đăng nhập."})
                return
            attached = self.own_attachment(conn, user, data.get("attachmentId"))
            if attached is False or not (body or image or attached[0]):
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Vui lòng nhập nội dung hoặc đính kèm tệp hợp lệ."})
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
                "INSERT INTO letter_replies (letter_id, sender_id, sender_name, body, image, attachment_id) VALUES (?, ?, ?, ?, ?, ?)",
                (letter_id, user["id"], reply_name, body, image, attached[0]),
            )
            if user["role"] == "doan_sinh":
                conn.execute("UPDATE letters SET is_seen = 0 WHERE id = ?", (letter_id,))
            else:
                conn.execute("UPDATE letters SET ds_unread = 1 WHERE id = ?", (letter_id,))
            conn.commit()
        self.send_json(HTTPStatus.OK, {"message": "Đã gửi trả lời."})

    # ------------------------------------------------------------------
    # Nhắn riêng 1-1 giữa các thành viên
    # ------------------------------------------------------------------
    def handle_dm_get(self, path: str) -> None:
        query = parse_qs(urlparse(self.path).query)
        with get_db() as conn:
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Vui lòng đăng nhập lại."})
                return
            me = user["id"]
            if path == "/api/call/poll":
                # Tín hiệu cuộc gọi gửi tới mình (lời mời, trả lời, ICE, kết thúc)
                ensure_call_table(conn)
                try:
                    after = int(query.get("after", ["0"])[0])
                except ValueError:
                    after = 0
                cutoff = int(time.time()) - 60
                rows = conn.execute(
                    "SELECT s.id, s.call_id, s.from_id, s.kind, s.payload, u.full_name, p.revision AS photo "
                    "FROM call_signals s JOIN users u ON u.id = s.from_id "
                    "LEFT JOIN profile_photos p ON p.user_id = u.id "
                    "WHERE s.to_id = ? AND s.id > ? AND s.created_at >= ? ORDER BY s.id LIMIT 200",
                    (me, after, cutoff),
                ).fetchall()
                last = conn.execute("SELECT COALESCE(MAX(id), 0) FROM call_signals").fetchone()[0]
                self.send_json(HTTPStatus.OK, {"last": last, "signals": [
                    {"id": r["id"], "callId": r["call_id"], "from": r["from_id"], "fromName": r["full_name"],
                     "photo": r["photo"], "kind": r["kind"], "payload": r["payload"]} for r in rows]})
                return
            if path == "/api/dm/profile":
                # Thông tin người đó đã để Công khai (Admin xem được tất cả, giống trang Mọi người)
                try:
                    target_id = int(query.get("id", ["0"])[0])
                except ValueError:
                    target_id = 0
                r = conn.execute("SELECT * FROM users WHERE id = ? AND is_locked = 0", (target_id,)).fetchone()
                if not r or (r["role"] == "admin" and user["role"] != "admin"):
                    self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy thành viên."})
                    return
                full = serialize_user(r)
                settings = user_privacy(r)
                # Từ mục "Tất cả đoàn sinh" (Tổng quan): Huynh trưởng/Admin xem đủ thông tin đoàn sinh, bỏ qua Riêng tư
                see_all = user["role"] == "admin" or (
                    query.get("full", [""])[0] == "1" and user["role"] == "huynh_truong" and r["role"] == "doan_sinh")
                fields = []
                for key, label in PRIVACY_FIELDS.items():
                    value = full.get(key, "")
                    if value not in ("", None) and (see_all or r["id"] == me or settings.get(key)):
                        fields.append({"key": key, "label": label, "value": value})
                photo = conn.execute("SELECT revision FROM profile_photos WHERE user_id = ?", (r["id"],)).fetchone()
                self.send_json(HTTPStatus.OK, {
                    "id": r["id"], "name": r["full_name"], "role": full.get("role"),
                    "photo": photo["revision"] if photo else None, "fields": fields})
                return
            if path == "/api/dm/people":
                rows = conn.execute(
                    "SELECT u.id, u.full_name, u.phap_danh, u.branch, p.revision AS photo, "
                    "CASE WHEN u.role = 'doan_sinh' AND u.requested_role = 'huynh_truong' THEN 'huynh_truong' ELSE u.role END AS role FROM users u "
                    "LEFT JOIN profile_photos p ON p.user_id = u.id "
                    "WHERE u.id != ? AND u.is_locked = 0 AND u.role IN ('doan_sinh', 'huynh_truong', 'admin') "
                    # Đoàn sinh và Huynh trưởng không thấy Admin trong mục "Mọi người"
                    + ("" if user["role"] == "admin" else "AND u.role != 'admin' ") +
                    "ORDER BY CASE role WHEN 'admin' THEN 0 WHEN 'huynh_truong' THEN 1 ELSE 2 END, u.full_name",
                    (me,),
                ).fetchall()
                people = [{"id": r["id"], "name": r["full_name"], "phapDanh": r["phap_danh"] or "",
                           "role": r["role"], "branch": r["branch"] or "", "photo": r["photo"]} for r in rows]
                self.send_json(HTTPStatus.OK, {"people": people})
                return
            if path == "/api/dm/threads":
                rows = conn.execute(
                    """
                    SELECT m.*, u.full_name AS other_name, u.role AS other_role,
                      a.kind AS att_kind, a.name AS att_name,
                      (SELECT revision FROM profile_photos WHERE user_id = u.id) AS other_photo,
                      (SELECT COUNT(*) FROM direct_messages x
                        WHERE x.sender_id = u.id AND x.recipient_id = ? AND x.is_read = 0) AS unread
                    FROM direct_messages m
                    JOIN users u ON u.id = CASE WHEN m.sender_id = ? THEN m.recipient_id ELSE m.sender_id END
                    LEFT JOIN attachments a ON a.id = m.attachment_id
                    WHERE m.id IN (
                      SELECT MAX(id) FROM direct_messages WHERE sender_id = ? OR recipient_id = ?
                      GROUP BY CASE WHEN sender_id = ? THEN recipient_id ELSE sender_id END
                    )
                    ORDER BY m.id DESC
                    """,
                    (me, me, me, me, me),
                ).fetchall()
                threads = []
                for r in rows:
                    att_text = attachment_label({"kind": r["att_kind"], "name": r["att_name"]}) if r["att_kind"] else ""
                    preview = "Tin nhắn đã được thu hồi." if r["recalled"] else (
                        r["body"] or att_text or ("🖼 Ảnh" if r["image"] else ""))
                    if r["call_json"]:
                        missed = json.loads(r["call_json"]).get("status") == "missed"
                        preview = "📞 " + ("Cuộc gọi nhỡ" if missed else "Cuộc gọi thoại")
                    threads.append({
                        "userId": r["recipient_id"] if r["sender_id"] == me else r["sender_id"],
                        "name": r["other_name"], "role": r["other_role"], "photo": r["other_photo"],
                        "preview": ("Bạn: " if r["sender_id"] == me else "") + preview,
                        "createdAt": r["created_at"], "unread": r["unread"],
                    })
                self.send_json(HTTPStatus.OK, {"threads": threads, "unreadCount": sum(t["unread"] for t in threads)})
                return
            try:
                other_id = int(query.get("with", ["0"])[0])
            except (TypeError, ValueError):
                other_id = 0
            other = conn.execute(
                "SELECT u.id, u.full_name, u.role, u.privacy_json, p.revision AS photo FROM users u "
                "LEFT JOIN profile_photos p ON p.user_id = u.id WHERE u.id = ? AND u.id != ?", (other_id, me)
            ).fetchone()
            if not other:
                self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy người này."})
                return
            conn.execute(
                "UPDATE direct_messages SET is_read = 1 WHERE sender_id = ? AND recipient_id = ? AND is_read = 0",
                (other_id, me),
            )
            conn.commit()
            rows = conn.execute(
                "SELECT * FROM direct_messages WHERE (sender_id = ? AND recipient_id = ?) "
                "OR (sender_id = ? AND recipient_id = ?) ORDER BY id DESC LIMIT 300",
                (me, other_id, other_id, me),
            ).fetchall()
            messages = []
            att_ids = [r["attachment_id"] for r in rows if r["attachment_id"]]
            att_rows = {a["id"]: a for a in conn.execute(
                f"SELECT * FROM attachments WHERE id IN ({','.join('?' * len(att_ids))})", att_ids
            )} if att_ids else {}
            for r in reversed(rows):
                recalled = bool(r["recalled"])
                messages.append({
                    "id": r["id"], "mine": r["sender_id"] == me, "createdAt": r["created_at"],
                    "body": "Tin nhắn đã được thu hồi." if recalled else r["body"],
                    "image": f"/api/dm/image?id={r['id']}" if r["image"] and not recalled else "",
                    "recalled": recalled,
                    "attachment": None if recalled else attachment_json(att_rows.get(r["attachment_id"])),
                    "isRead": bool(r["is_read"]),
                    "call": json.loads(r["call_json"]) if r["call_json"] else None,
                })
        self.send_json(HTTPStatus.OK, {
            "canDeleteCalls": user["role"] == "admin",
            "person": {"id": other["id"], "name": other["full_name"], "role": other["role"], "photo": other["photo"],
                       # Admin gọi được cho mọi người, kể cả người đang chặn gọi
                       # Người thường không gọi được Admin (server từ chối) → ẩn nút gọi
                       "allowCall": user["role"] == "admin" or (
                           other["role"] != "admin" and bool(user_privacy(other).get("allowCall")))},
            "messages": messages,
        })

    # ------------------------------------------------------------------
    # Tệp đính kèm (ảnh, video, file) tối đa 20 MB, lưu trong thư mục uploads
    # ------------------------------------------------------------------
    def handle_upload_attachment(self) -> None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Tệp trống hoặc không hợp lệ."})
            return
        if length > MAX_ATTACHMENT_BYTES:
            self.send_json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "Tệp lớn hơn 20 MB, vui lòng chọn tệp khác."})
            self.close_connection = True
            return
        with get_db() as conn:
            user = self.get_authenticated_user(conn)
        if not user:
            self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Vui lòng đăng nhập lại."})
            self.close_connection = True
            return
        from urllib.parse import unquote
        name = unquote(self.headers.get("X-File-Name", "")).replace("\\", "/").split("/")[-1].strip()
        name = re.sub(r"[\x00-\x1f\x7f]", "", name)[:180] or "tep-dinh-kem"
        mime = self.headers.get("Content-Type", "").split(";")[0].strip().lower()
        ATTACH_DIR.mkdir(exist_ok=True)
        token = secrets.token_hex(16)
        target = ATTACH_DIR / token
        remaining = length
        head = b""
        try:
            with open(target, "wb") as out:
                while remaining > 0:
                    chunk = self.rfile.read(min(1 << 20, remaining))
                    if not chunk:
                        raise OSError("Kết nối bị ngắt")
                    if len(head) < 16:
                        head += chunk[:16]
                    out.write(chunk)
                    remaining -= len(chunk)
        except OSError:
            target.unlink(missing_ok=True)
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Tải tệp lên bị gián đoạn, vui lòng thử lại."})
            return
        check = MEDIA_MAGIC.get(mime)
        if check and check(head):
            kind = mime.split("/")[0]
        else:
            kind, mime = "file", "application/octet-stream"
        with get_db() as conn:
            cur = conn.execute(
                "INSERT INTO attachments (token, owner_id, name, mime, size, kind) VALUES (?, ?, ?, ?, ?, ?)",
                (token, user["id"], name, mime, length, kind),
            )
            row = conn.execute("SELECT * FROM attachments WHERE id = ?", (cur.lastrowid,)).fetchone()
            conn.commit()
        self.send_json(HTTPStatus.OK, {"attachment": attachment_json(row)})

    def own_attachment(self, conn: sqlite3.Connection, user, value):
        """Trả về (id, row) nếu tệp thuộc người gửi; (None, None) nếu không đính kèm; False nếu sai."""
        if value in (None, "", 0):
            return None, None
        if type(value) is not int:
            return False
        row = conn.execute("SELECT * FROM attachments WHERE id = ? AND owner_id = ?", (value, user["id"])).fetchone()
        return (row["id"], row) if row else False

    def serve_attachment(self) -> None:
        try:
            att_id = int(parse_qs(urlparse(self.path).query).get("id", ["0"])[0])
        except (TypeError, ValueError):
            att_id = 0
        with get_db() as conn:
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Vui lòng đăng nhập lại."})
                return
            me, is_admin = user["id"], user["role"] == "admin"
            is_staff = user["role"] in ("huynh_truong", "admin")
            row = conn.execute("SELECT * FROM attachments WHERE id = ?", (att_id,)).fetchone()
            allowed = bool(row) and (row["owner_id"] == me or conn.execute(
                """
                SELECT 1 FROM direct_messages WHERE attachment_id = :a AND recalled = 0 AND :me IN (sender_id, recipient_id)
                UNION ALL
                SELECT 1 FROM chat_group_messages g JOIN chat_group_members gm ON gm.group_id = g.group_id
                  WHERE g.attachment_id = :a AND g.recalled = 0 AND gm.user_id = :me
                UNION ALL
                SELECT 1 FROM letters WHERE attachment_id = :a AND (sender_id = :me OR :staff) AND (recalled = 0 OR :admin)
                UNION ALL
                SELECT 1 FROM letter_replies r JOIN letters l ON l.id = r.letter_id
                  WHERE r.attachment_id = :a AND (l.sender_id = :me OR :staff) AND (r.recalled = 0 OR :admin)
                LIMIT 1
                """,
                {"a": att_id, "me": me, "staff": int(is_staff), "admin": int(is_admin)},
            ).fetchone() is not None)
        path = ATTACH_DIR / row["token"] if allowed else None
        if not path or not path.is_file():
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy tệp."})
            return
        size = path.stat().st_size
        start, end = 0, size - 1
        match = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", "").strip())
        partial = bool(match and (match.group(1) or match.group(2)))
        if partial:
            if match.group(1):
                start = int(match.group(1))
                end = min(int(match.group(2)), size - 1) if match.group(2) else size - 1
            else:
                start = max(0, size - int(match.group(2)))
            if start > end or start >= size:
                self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
        from urllib.parse import quote
        inline = row["kind"] in ("image", "video")
        self.send_response(HTTPStatus.PARTIAL_CONTENT if partial else HTTPStatus.OK)
        self.send_header("Content-Type", row["mime"])
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Accept-Ranges", "bytes")
        if partial:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Disposition",
                         f"{'inline' if inline else 'attachment'}; filename*=UTF-8''{quote(row['name'])}")
        self.send_header("Content-Security-Policy", "sandbox; default-src 'none'")
        self.send_header("Cache-Control", "private, max-age=86400")
        self.end_headers()
        try:
            with open(path, "rb") as src:
                src.seek(start)
                remaining = end - start + 1
                while remaining > 0:
                    chunk = src.read(min(1 << 20, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def serve_dm_image(self) -> None:
        try:
            msg_id = int(parse_qs(urlparse(self.path).query).get("id", ["0"])[0])
        except (TypeError, ValueError):
            msg_id = 0
        with get_db() as conn:
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Vui lòng đăng nhập lại."})
                return
            row = conn.execute(
                "SELECT image FROM direct_messages WHERE id = ? AND recalled = 0 AND (sender_id = ? OR recipient_id = ?)",
                (msg_id, user["id"], user["id"]),
            ).fetchone()
        match = re.fullmatch(r"data:(image/(?:jpeg|png|webp));base64,(.+)", row["image"] if row else "", re.S)
        if not match:
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy ảnh."})
            return
        data = base64.b64decode(match.group(2))
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", match.group(1))
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "private, max-age=86400")
        self.end_headers()
        self.wfile.write(data)

    @staticmethod
    def log_call(conn: sqlite3.Connection, call_id: str, now: int) -> None:
        """Ghi một dòng "Cuộc gọi thoại" / "Đã nhỡ cuộc gọi thoại" vào đoạn chat (mỗi cuộc gọi một lần)."""
        offer = conn.execute("SELECT from_id, to_id FROM call_signals WHERE call_id = ? AND kind = 'offer' ORDER BY id LIMIT 1",
                             (call_id,)).fetchone()
        if not offer:
            return
        tag = f'"callId": "{call_id}"'
        if conn.execute("SELECT 1 FROM direct_messages WHERE call_json LIKE ? LIMIT 1", (f"%{tag}%",)).fetchone():
            return
        answer = conn.execute("SELECT created_at FROM call_signals WHERE call_id = ? AND kind = 'answer' ORDER BY id LIMIT 1",
                              (call_id,)).fetchone()
        info = {"callId": call_id, "status": "done" if answer else "missed",
                "seconds": max(0, now - answer["created_at"]) if answer else 0}
        conn.execute(
            "INSERT INTO direct_messages (sender_id, recipient_id, body, image, call_json) VALUES (?, ?, '', '', ?)",
            (offer["from_id"], offer["to_id"], json.dumps(info)))

    def handle_dm_post(self, path: str) -> None:
        data = self.read_json_body(MAX_LETTER_BODY_BYTES)
        if data is None:
            return
        with get_db() as conn:
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Vui lòng đăng nhập lại."})
                return
            if path == "/api/call/signal":
                ensure_call_table(conn)
                to_id, call_id = data.get("to"), str(data.get("callId", ""))[:64]
                kind, payload = data.get("kind"), data.get("payload", "")
                if (type(to_id) is not int or to_id == user["id"] or not call_id
                        or kind not in ("offer", "answer", "ice", "end", "reject", "busy")
                        or not isinstance(payload, str) or len(payload) > 60000):
                    self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Tín hiệu cuộc gọi không hợp lệ."})
                    return
                target = conn.execute(
                    "SELECT * FROM users WHERE id = ? AND is_locked = 0 AND role IN ('doan_sinh', 'huynh_truong', 'admin')",
                    (to_id,)).fetchone()
                if not target or (target["role"] == "admin" and user["role"] != "admin" and kind == "offer"):
                    self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy người nhận."})
                    return
                if kind == "offer" and user["role"] != "admin" and not user_privacy(target).get("allowCall"):
                    self.send_json(HTTPStatus.FORBIDDEN, {"error": "Người này đang chặn cuộc gọi."})
                    return
                now = int(time.time())
                conn.execute("DELETE FROM call_signals WHERE created_at < ?", (now - 300,))
                conn.execute("INSERT INTO call_signals (call_id, from_id, to_id, kind, payload, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                             (call_id, user["id"], to_id, kind, payload, now))
                if kind in ("end", "reject", "busy"):
                    self.log_call(conn, call_id, now)
                conn.commit()
                self.send_json(HTTPStatus.OK, {"ok": True})
                return
            if path == "/api/dm/recall":
                msg_id = data.get("id")
                changed = 0
                call_row = conn.execute("SELECT call_json FROM direct_messages WHERE id = ?",
                                        (msg_id if type(msg_id) is int else 0,)).fetchone()
                if call_row and call_row["call_json"]:
                    # Nhật ký cuộc gọi: chỉ Admin được xoá, Huynh trưởng và Đoàn sinh không xoá/thu hồi được
                    if user["role"] != "admin":
                        self.send_json(HTTPStatus.FORBIDDEN, {"error": "Chỉ Admin mới xoá được nhật ký cuộc gọi."})
                        return
                    conn.execute("DELETE FROM direct_messages WHERE id = ?", (msg_id,))
                    conn.commit()
                    self.send_json(HTTPStatus.OK, {"message": "Đã xoá nhật ký cuộc gọi."})
                    return
                if type(msg_id) is int and msg_id > 0:
                    changed = conn.execute(
                        "UPDATE direct_messages SET recalled = 1 WHERE id = ? AND sender_id = ?", (msg_id, user["id"])
                    ).rowcount
                    conn.commit()
                if not changed:
                    self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy tin nhắn của bạn."})
                    return
                self.send_json(HTTPStatus.OK, {"message": "Đã thu hồi tin nhắn."})
                return
            to_id = data.get("to")
            body = str(data.get("body", "")).strip()
            image = clean_letter_image(data.get("image"))
            if image is None:
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Ảnh đính kèm không hợp lệ hoặc quá lớn."})
                return
            attached = self.own_attachment(conn, user, data.get("attachmentId"))
            if (attached is False or type(to_id) is not int or to_id == user["id"] or len(body) > 2000
                    or not (body or image or attached[0])):
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Vui lòng nhập nội dung tin nhắn hợp lệ."})
                return
            target = conn.execute(
                "SELECT id FROM users WHERE id = ? AND is_locked = 0 AND role IN ('doan_sinh', 'huynh_truong', 'admin')",
                (to_id,),
            ).fetchone()
            if not target:
                self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy người nhận."})
                return
            conn.execute(
                "INSERT INTO direct_messages (sender_id, recipient_id, body, image, attachment_id) VALUES (?, ?, ?, ?, ?)",
                (user["id"], to_id, body, image, attached[0]),
            )
            conn.commit()
        self.send_json(HTTPStatus.OK, {"message": "Đã gửi."})

    # ---------------- Nhóm chat ----------------
    def group_member(self, conn, group_id, user_id):
        return conn.execute(
            "SELECT g.* FROM chat_groups g JOIN chat_group_members m ON m.group_id = g.id WHERE g.id = ? AND m.user_id = ?",
            (group_id, user_id)).fetchone()

    def handle_group_get(self, path: str, query: dict) -> None:
        with get_db() as conn:
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Vui lòng đăng nhập lại."})
                return
            me = user["id"]
            if path == "/api/group/list":
                rows = conn.execute("""
                    SELECT g.id, g.name, g.created_at, m.last_read_id,
                      (SELECT COUNT(*) FROM chat_group_members x WHERE x.group_id = g.id) AS member_count,
                      (SELECT COUNT(*) FROM chat_group_messages c WHERE c.group_id = g.id AND c.id > m.last_read_id AND c.sender_id != ?) AS unread,
                      (SELECT id FROM chat_group_messages c WHERE c.group_id = g.id ORDER BY id DESC LIMIT 1) AS last_id
                    FROM chat_groups g JOIN chat_group_members m ON m.group_id = g.id AND m.user_id = ?
                """, (me, me)).fetchall()
                groups = []
                for r in rows:
                    last = conn.execute(
                        "SELECT c.*, u.full_name FROM chat_group_messages c JOIN users u ON u.id = c.sender_id WHERE c.id = ?",
                        (r["last_id"],)).fetchone() if r["last_id"] else None
                    if last:
                        text = "Tin nhắn đã được thu hồi." if last["recalled"] else (last["body"] or "📎 Tệp đính kèm")
                        who = "Bạn" if last["sender_id"] == me else last["full_name"].split()[-1]
                        preview = f"{who}: {text}"
                    else:
                        preview = f"{r['member_count']} thành viên"
                    groups.append({"id": r["id"], "name": r["name"], "preview": preview, "unread": r["unread"],
                                   "createdAt": last["created_at"] if last else r["created_at"]})
                self.send_json(HTTPStatus.OK, {"groups": groups, "unreadCount": sum(g["unread"] for g in groups)})
                return
            try:
                group_id = int(query.get("id", ["0"])[0])
            except (TypeError, ValueError):
                group_id = 0
            group = self.group_member(conn, group_id, me)
            if not group:
                self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy nhóm."})
                return
            members = [{"id": r["id"], "name": r["full_name"], "photo": r["photo"]} for r in conn.execute(
                "SELECT u.id, u.full_name, p.revision AS photo FROM chat_group_members m JOIN users u ON u.id = m.user_id "
                "LEFT JOIN profile_photos p ON p.user_id = u.id WHERE m.group_id = ? ORDER BY u.full_name", (group_id,))]
            rows = conn.execute(
                "SELECT c.*, u.full_name, p.revision AS photo FROM chat_group_messages c JOIN users u ON u.id = c.sender_id "
                "LEFT JOIN profile_photos p ON p.user_id = u.id WHERE c.group_id = ? ORDER BY c.id DESC LIMIT 300",
                (group_id,)).fetchall()
            att_ids = [r["attachment_id"] for r in rows if r["attachment_id"]]
            att_rows = {a["id"]: a for a in conn.execute(
                f"SELECT * FROM attachments WHERE id IN ({','.join('?' * len(att_ids))})", att_ids)} if att_ids else {}
            messages = [{
                "id": r["id"], "mine": r["sender_id"] == me, "senderId": r["sender_id"], "sender": r["full_name"],
                "photo": r["photo"], "createdAt": r["created_at"], "recalled": bool(r["recalled"]),
                "body": "Tin nhắn đã được thu hồi." if r["recalled"] else r["body"],
                "attachment": None if r["recalled"] else attachment_json(att_rows.get(r["attachment_id"])),
            } for r in reversed(rows)]
            if rows:
                conn.execute("UPDATE chat_group_members SET last_read_id = ? WHERE group_id = ? AND user_id = ?",
                             (rows[0]["id"], group_id, me))
                conn.commit()
            self.send_json(HTTPStatus.OK, {"group": {"id": group["id"], "name": group["name"]},
                                           "members": members, "messages": messages})

    def handle_group_post(self, path: str) -> None:
        data = self.read_json_body(MAX_LETTER_BODY_BYTES)
        if data is None:
            return
        with get_db() as conn:
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Vui lòng đăng nhập lại."})
                return
            me = user["id"]
            if path == "/api/group/create":
                name = str(data.get("name", "")).strip()[:100]
                ids = data.get("members")
                if not isinstance(ids, list):
                    ids = []
                ids = {i for i in ids if type(i) is int and i != me}
                valid = {r["id"] for r in conn.execute(
                    f"SELECT id, role FROM users WHERE is_locked = 0 AND role IN ('doan_sinh', 'huynh_truong', 'admin') "
                    f"AND id IN ({','.join('?' * len(ids)) or 'NULL'})", list(ids))
                    if user["role"] == "admin" or r["role"] != "admin"}
                if not name or len(valid) < 1:
                    self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Vui lòng nhập tên nhóm và chọn ít nhất 1 người."})
                    return
                cur = conn.execute("INSERT INTO chat_groups (name, created_by) VALUES (?, ?)", (name, me))
                gid = cur.lastrowid
                conn.executemany("INSERT INTO chat_group_members (group_id, user_id) VALUES (?, ?)",
                                 [(gid, uid) for uid in {me, *valid}])
                conn.commit()
                self.send_json(HTTPStatus.OK, {"message": f"Đã tạo nhóm {name}.", "id": gid})
                return
            if path == "/api/group/recall":
                msg_id = data.get("id")
                changed = conn.execute("UPDATE chat_group_messages SET recalled = 1 WHERE id = ? AND (sender_id = ? OR ?)",
                                       (msg_id if type(msg_id) is int else 0, me, int(user["role"] == "admin"))).rowcount
                conn.commit()
                if not changed:
                    self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy tin nhắn của bạn."})
                    return
                self.send_json(HTTPStatus.OK, {"message": "Đã thu hồi tin nhắn."})
                return
            group_id = data.get("id")
            if type(group_id) is not int or not self.group_member(conn, group_id, me):
                self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy nhóm."})
                return
            if path == "/api/group/leave":
                conn.execute("DELETE FROM chat_group_members WHERE group_id = ? AND user_id = ?", (group_id, me))
                conn.commit()
                self.send_json(HTTPStatus.OK, {"message": "Đã rời nhóm."})
                return
            body = str(data.get("body", "")).strip()
            attached = self.own_attachment(conn, user, data.get("attachmentId"))
            if attached is False or len(body) > 2000 or not (body or attached[0]):
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Vui lòng nhập nội dung tin nhắn hợp lệ."})
                return
            conn.execute("INSERT INTO chat_group_messages (group_id, sender_id, body, attachment_id) VALUES (?, ?, ?, ?)",
                         (group_id, me, body, attached[0]))
            conn.commit()
        self.send_json(HTTPStatus.OK, {"message": "Đã gửi."})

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
        has_attendance = data.get("hasAttendance")
        if has_attendance not in (True, False):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Vui lòng chọn sự kiện này có điểm danh hay không."})
            return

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
                "INSERT INTO calendar_events (event_date, lunar_label, title, category, time_range, location, summary, has_attendance) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (event_date, lunar_label, title, category, time_range, location, summary, int(has_attendance)),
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
                     google["subject"] if google else None, google["email"] if google else "", password_set, ""),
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

        ip = self.client_ip()
        now = time.time()
        fails = [t for t in LOGIN_FAILS.get(ip, []) if now - t < LOGIN_WINDOW_SECONDS]
        LOGIN_FAILS[ip] = fails
        if len(fails) >= LOGIN_MAX_FAILS:
            self.send_json(HTTPStatus.TOO_MANY_REQUESTS, {"error": "Bạn nhập sai quá nhiều lần. Vui lòng thử lại sau 15 phút."})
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
                fails.append(now)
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
            LOGIN_FAILS.pop(ip, None)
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

    # ------------------------------------------------------------------
    # Mã xác thực gửi qua Gmail: đăng nhập không cần mật khẩu / quên mật khẩu
    # ------------------------------------------------------------------
    def find_user_by_email(self, conn: sqlite3.Connection, email: str):
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            return None
        return conn.execute(
            "SELECT * FROM users WHERE LOWER(email) = LOWER(?) OR LOWER(google_email) = LOWER(?) ORDER BY id LIMIT 1",
            (email, email),
        ).fetchone()

    def handle_email_code(self) -> None:
        data = self.read_json_body()
        if data is None:
            return
        email = str(data.get("email", "")).strip()
        purpose = data.get("purpose")
        if purpose not in ("login", "reset") or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Vui lòng nhập đúng địa chỉ Gmail."})
            return
        if not mail_config():
            self.send_json(HTTPStatus.SERVICE_UNAVAILABLE, {
                "error": "Chức năng này hiện chưa hỗ trợ. Vui lòng liên hệ SĐT: 0868883376 để được hỗ trợ đổi mật khẩu."})
            return
        ip = self.client_ip()
        now = time.time()
        sends = [t for t in EMAIL_SENDS.get(ip, []) if now - t < 3600]
        if len(sends) >= 10:
            self.send_json(HTTPStatus.TOO_MANY_REQUESTS, {"error": "Bạn đã yêu cầu quá nhiều mã. Vui lòng thử lại sau 1 giờ."})
            return
        generic = {"message": "Nếu Gmail này đã đăng ký tài khoản, mã gồm 6 số sẽ được gửi tới trong ít phút. "
                              "Hãy xem cả mục Thư rác (Spam)."}
        with get_db() as conn:
            user = self.find_user_by_email(conn, email)
            if not user or user["is_locked"]:
                EMAIL_SENDS[ip] = sends + [now]
                self.send_json(HTTPStatus.OK, generic)
                return
            recent = conn.execute(
                "SELECT created_at FROM email_codes WHERE user_id = ? AND created_at > ? ORDER BY id DESC",
                (user["id"], int(now) - 3600),
            ).fetchall()
            if recent and now - recent[0]["created_at"] < 60:
                self.send_json(HTTPStatus.TOO_MANY_REQUESTS, {"error": "Mã vừa được gửi. Vui lòng chờ 1 phút rồi bấm gửi lại."})
                return
            if len(recent) >= 5:
                self.send_json(HTTPStatus.TOO_MANY_REQUESTS, {"error": "Đã gửi quá nhiều mã cho Gmail này. Vui lòng thử lại sau 1 giờ."})
                return
            code = f"{secrets.randbelow(1_000_000):06d}"
            conn.execute("DELETE FROM email_codes WHERE expires_at < ?", (int(now),))
            conn.execute(
                "INSERT INTO email_codes (user_id, purpose, code_hash, expires_at, created_at) VALUES (?, ?, ?, ?, ?)",
                (user["id"], purpose, hashlib.sha256(f"{user['id']}:{code}".encode()).hexdigest(),
                 int(now) + EMAIL_CODE_SECONDS, int(now)),
            )
            conn.commit()
            to_email = user["email"] or user["google_email"] or email
        EMAIL_SENDS[ip] = sends + [now]
        try:
            send_code_email(to_email, code, purpose)
        except Exception as error:  # Lỗi SMTP: báo chung, ghi log để admin xem
            print(f"[email] Gửi mã thất bại: {error.__class__.__name__}: {error}")
            self.send_json(HTTPStatus.BAD_GATEWAY, {"error": "Chưa gửi được email. Vui lòng thử lại sau ít phút."})
            return
        self.send_json(HTTPStatus.OK, generic)

    def check_email_code(self, conn: sqlite3.Connection, email: str, code: str, purpose: str):
        """Trả về user nếu mã đúng (và xoá mã), ngược lại trả về chuỗi lỗi."""
        user = self.find_user_by_email(conn, email)
        row = user and conn.execute(
            "SELECT * FROM email_codes WHERE user_id = ? AND purpose = ? AND expires_at > ? ORDER BY id DESC LIMIT 1",
            (user["id"], purpose, int(time.time())),
        ).fetchone()
        if not row or row["tries"] >= EMAIL_CODE_MAX_TRIES:
            return "Mã không đúng hoặc đã hết hạn. Vui lòng bấm gửi lại mã."
        expected = hashlib.sha256(f"{user['id']}:{code}".encode()).hexdigest()
        if not re.fullmatch(r"\d{6}", code) or not hmac.compare_digest(expected, row["code_hash"]):
            conn.execute("UPDATE email_codes SET tries = tries + 1 WHERE id = ?", (row["id"],))
            conn.commit()
            left = EMAIL_CODE_MAX_TRIES - row["tries"] - 1
            return f"Mã chưa đúng. Còn {left} lần thử." if left > 0 else "Nhập sai quá nhiều lần. Vui lòng bấm gửi lại mã."
        conn.execute("DELETE FROM email_codes WHERE user_id = ? AND purpose = ?", (user["id"], purpose))
        return user

    def handle_email_verify(self, path: str) -> None:
        data = self.read_json_body()
        if data is None:
            return
        email = str(data.get("email", "")).strip()
        code = re.sub(r"\s", "", str(data.get("code", "")))
        purpose = "login" if path.endswith("email-login") else "reset"
        password = str(data.get("password", ""))
        if purpose == "reset" and not 6 <= len(password) <= 128:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Mật khẩu mới cần từ 6 đến 128 ký tự."})
            return
        ip = self.client_ip()
        now = time.time()
        fails = [t for t in LOGIN_FAILS.get(ip, []) if now - t < LOGIN_WINDOW_SECONDS]
        LOGIN_FAILS[ip] = fails
        if len(fails) >= LOGIN_MAX_FAILS:
            self.send_json(HTTPStatus.TOO_MANY_REQUESTS, {"error": "Bạn nhập sai quá nhiều lần. Vui lòng thử lại sau 15 phút."})
            return
        with get_db() as conn:
            user = self.check_email_code(conn, email, code, purpose)
            if isinstance(user, str):
                fails.append(now)
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": user})
                return
            if user["is_locked"]:
                conn.commit()
                self.send_json(HTTPStatus.FORBIDDEN, {"error": "Tài khoản này đã bị khóa. Vui lòng liên hệ đến SĐT: 0868883376 để được hỗ trợ mở khóa lại."})
                return
            if purpose == "reset":
                hashed, salt = hash_password(password)
                conn.execute(
                    "UPDATE users SET password_hash = ?, password_salt = ?, password_set = 1, password_plain = '' WHERE id = ?",
                    (hashed, salt, user["id"]),
                )
                conn.execute("DELETE FROM sessions WHERE user_id = ?", (user["id"],))
            LOGIN_FAILS.pop(ip, None)
            cookie = self.create_session_cookie(conn, user["id"])
            conn.commit()
        message = "Đã đặt lại mật khẩu và đăng nhập." if purpose == "reset" else "Đăng nhập thành công!"
        self.send_json(HTTPStatus.OK, {"message": message, "user": serialize_user(user)}, extra_headers=[cookie])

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

        if target == ATTACH_DIR or ATTACH_DIR in target.parents or any(part.startswith(".") for part in target.parts):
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

        stat = target.stat()
        key = (str(target), stat.st_mtime_ns, stat.st_size, page)
        cached = STATIC_CACHE.get(key)
        if cached is None:
            data = target.read_bytes()
            if page:
                data = data.replace(b"<body>", f'<body data-page="{page}">'.encode(), 1)
            compressible = target.suffix.lower() in GZIP_TYPES and len(data) >= GZIP_MIN_BYTES
            etag = '"%x-%x%s"' % (stat.st_mtime_ns, stat.st_size, ("-" + page) if page else "")
            cached = (data, gzip.compress(data, 6) if compressible else None, etag)
            for old in [k for k in STATIC_CACHE if k[0] == key[0] and k[3] == page]:
                STATIC_CACHE.pop(old, None)  # bỏ bản cũ khi file vừa được sửa
            STATIC_CACHE[key] = cached
        data, gz_data, etag = cached

        # Trình duyệt đã có đúng bản này → trả 304, không gửi lại nội dung
        if not page and self.headers.get("If-None-Match") == etag:
            self.send_response(HTTPStatus.NOT_MODIFIED)
            self.send_header("ETag", etag)
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            return

        use_gzip = gz_data is not None and self.accepts_gzip()
        body = gz_data if use_gzip else data
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type or "application/octet-stream")
        if use_gzip:
            self.send_header("Content-Encoding", "gzip")
        if gz_data is not None:
            self.send_header("Vary", "Accept-Encoding")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store" if page else "no-cache")
        if not page:
            self.send_header("ETag", etag)
        self.end_headers()
        self.wfile.write(body)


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
