"""
Máy chủ HTTP & API SQLite cho Gia Đình Phật Tử Giác Viên
Đặt tại Chùa Viên Giác, số 417 Phạm Văn Thuận, KP3, phường Tam Hiệp, tỉnh Đồng Nai.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import json
import mimetypes
import re
import secrets
import sqlite3
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "gdpt_giacvien.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"
SESSION_COOKIE = "gdpt_session"
SESSION_DAYS = 7
PBKDF2_ITERATIONS = 120_000
MAX_BODY_BYTES = 65_536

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
                    "detail": "Làm quen sân chùa Viên Giác, niệm Phật, chắp tay búp sen và thuộc 3 điều luật Oanh Vũ.",
                },
                {
                    "title": "Cánh Mềm",
                    "detail": "Biết giữ vệ sinh, lễ phép, học tiểu sử Đức Phật thuở thiếu thời.",
                },
                {
                    "title": "Chân Cứng",
                    "detail": "Thạo các bài múa tập thể, trò chơi rèn trí nhớ và biết sẻ chia cùng bạn.",
                },
                {
                    "title": "Tung Bay",
                    "detail": "Hoàn thiện nền tảng Oanh Vũ, tự tin chuyển tiếp lên Ngành Thiếu.",
                },
            ],
            ensure_ascii=False,
        ),
        "assets/scene-oanhvu.svg",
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
                    "detail": "Hiểu Tam Bảo, quy y Ngũ giới và ý nghĩa Huy hiệu Hoa Sen Trắng 8 cánh.",
                },
                {
                    "title": "Sơ Thiện",
                    "detail": "Rèn kỷ luật đội chúng, kỹ năng trại căn bản và sống trung thực.",
                },
                {
                    "title": "Trung Thiện",
                    "detail": "Tìm hiểu Bát Chánh Đạo, thực hành chánh niệm và cứu thương sơ cấp.",
                },
                {
                    "title": "Chánh Thiện",
                    "detail": "Làm Đội trưởng/Chúng trưởng gương mẫu, phụ giúp điều hành sinh hoạt.",
                },
            ],
            ensure_ascii=False,
        ),
        "assets/scene-camp.svg",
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
                    "detail": "Đào sâu tinh thần Lục Hòa, giáo lý Duyên Khởi và phương pháp làm việc nhóm phụng sự.",
                },
                {
                    "title": "Bậc Trực",
                    "detail": "Vững vàng chánh kiến, năng lực tổ chức sự kiện thanh niên và chuẩn bị bước vào hàng ngũ Huynh trưởng.",
                },
            ],
            ensure_ascii=False,
        ),
        "assets/scene-phungsu.svg",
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
                    "detail": "Xác lập niềm tin vững chắc và tác phong Huynh trưởng tập sự.",
                },
                {
                    "title": "Bậc Trì (2 năm)",
                    "detail": "Kiên trì giữ giới hạnh, am hiểu tâm lý đoàn sinh và nghiệp vụ đoàn.",
                },
                {
                    "title": "Bậc Định (3 năm)",
                    "detail": "Tâm trí an định, điều hành Gia đình và huấn luyện lớp đàn em.",
                },
                {
                    "title": "Bậc Lực (5 năm)",
                    "detail": "Đủ đạo lực và kinh nghiệm gánh vác Phật sự GĐPT ở cấp rộng hơn.",
                },
            ],
            ensure_ascii=False,
        ),
        "assets/hero-courtyard.svg",
        "Anh chị Huynh trưởng hướng dẫn các em đoàn sinh tại sân Chùa Viên Giác",
        4,
    ),
]

INITIAL_CALENDAR_EVENTS = [
    (
        "2026-12-06",
        "27/10 ÂL",
        "Sinh hoạt Chủ nhật thường kỳ — Tuần 1",
        "sinh-hoat",
        "13:30 – 16:30",
        "Lễ Phật, chào cờ Sen Trắng, học giáo lý theo Ngành và sinh hoạt vòng tròn tại sân Chùa Viên Giác.",
    ),
    (
        "2026-12-09",
        "Mùng 1/11 ÂL",
        "Ngày Sóc Vọng — Sám hối & Ăn chay niệm Phật",
        "nghi-le",
        "18:30 – 20:00",
        "Khuyến khích đoàn sinh ăn chay, giữ giới thanh tịnh và lễ Phật cùng gia đình tại Chùa Viên Giác.",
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
        "2026-12-23",
        "Rằm 15/11 ÂL",
        "Ngày Rằm tháng 11 Âm lịch — Lễ Sám Hối",
        "nghi-le",
        "18:30 – 20:00",
        "Cùng quý Phật tử hành trì thời kinh tối, hồi hướng bình an đến gia đình và chúng sanh.",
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
                ("Trần Bảo Ngọc", "Diệu Ngọc", 15, "Ngành Thiếu (12–18t)", "0911111102", "doansinh123", "doan_sinh"),
                ("Lê Hoàng Phúc", "Minh Phúc", 19, "Ngành Thanh (18t+)", "0911111103", "doansinh123", "doan_sinh"),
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
        conn.commit()


def normalize_phone(phone: str) -> str:
    cleaned = re.sub(r"[\s.\-()]", "", phone.strip())
    if cleaned.startswith("+84"):
        cleaned = "0" + cleaned[3:]
    elif cleaned.startswith("84") and len(cleaned) >= 10:
        cleaned = "0" + cleaned[2:]
    return cleaned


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


def serialize_user(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "fullName": row["full_name"],
        "phapDanh": row["phap_danh"],
        "age": row["age"],
        "branch": row["branch"],
        "phone": row["phone"],
        "email": row["email"],
        "role": row["role"],
        "createdAt": row["created_at"],
    }


class GdptRequestHandler(BaseHTTPRequestHandler):
    server_version = "GDPTGiacVienHTTP/1.0"

    def log_message(self, format: str, *args) -> None:
        # Compact structured log
        print(f"[{self.log_date_time_string()}] {self.address_string()} - {format % args}")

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

    def read_json_body(self) -> dict | None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Độ dài dữ liệu không hợp lệ."})
            return None

        if length <= 0 or length > MAX_BODY_BYTES:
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
        conn.execute("DELETE FROM sessions WHERE expires_at <= ?", (now_iso,))
        row = conn.execute(
            """
            SELECT u.*
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token = ? AND s.expires_at > ?
            """,
            (token, now_iso),
        ).fetchone()
        return row

    def create_session_cookie(self, conn: sqlite3.Connection, user_id: int) -> tuple[str, str]:
        token = secrets.token_urlsafe(32)
        expires_at = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=SESSION_DAYS)).isoformat()
        conn.execute(
            "INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)",
            (token, user_id, expires_at),
        )
        max_age = SESSION_DAYS * 86400
        cookie_val = f"{SESSION_COOKIE}={token}; Path=/; Max-Age={max_age}; HttpOnly; SameSite=Lax"
        return ("Set-Cookie", cookie_val)

    def clear_session_cookie(self) -> tuple[str, str]:
        return ("Set-Cookie", f"{SESSION_COOKIE}=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax")

    # ------------------------------------------------------------------
    # GET Handlers
    # ------------------------------------------------------------------
    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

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
                conn.commit()
            if not user:
                self.send_json(HTTPStatus.OK, {"authenticated": False, "user": None})
            else:
                self.send_json(HTTPStatus.OK, {"authenticated": True, "user": serialize_user(user)})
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
                        "steps": json.loads(r["steps_json"]),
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

        if path == "/api/calendar":
            qs = parse_qs(parsed.query)
            year_str = qs.get("year", ["2026"])[0]
            month_str = qs.get("month", ["12"])[0]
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
                    SELECT id, event_date, lunar_label, title, category, time_range, summary
                    FROM calendar_events
                    WHERE event_date LIKE ?
                    ORDER BY event_date ASC, id ASC
                    """,
                    (prefix,),
                ).fetchall()
            events = [
                {
                    "id": r["id"],
                    "eventDate": r["event_date"],
                    "lunarLabel": r["lunar_label"],
                    "title": r["title"],
                    "category": r["category"],
                    "timeRange": r["time_range"],
                    "summary": r["summary"],
                }
                for r in rows
            ]
            self.send_json(HTTPStatus.OK, {"year": year, "month": month, "events": events})
            return

        if path == "/api/members":
            with get_db() as conn:
                user = self.get_authenticated_user(conn)
                if not user:
                    self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Vui lòng đăng nhập."})
                    return
                if user["role"] not in ("huynh_truong", "admin"):
                    self.send_json(
                        HTTPStatus.FORBIDDEN,
                        {"error": "Chỉ Huynh trưởng và Admin mới có quyền xem danh sách đoàn sinh."},
                    )
                    return

                if user["role"] == "admin":
                    rows = conn.execute(
                        "SELECT id, full_name, phap_danh, age, branch, phone, role, created_at FROM users ORDER BY id ASC"
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT id, full_name, phap_danh, age, branch, phone, role, created_at FROM users WHERE role = 'doan_sinh' ORDER BY id ASC"
                    ).fetchall()

                members = [
                    {
                        "id": r["id"],
                        "fullName": r["full_name"],
                        "phapDanh": r["phap_danh"],
                        "age": r["age"],
                        "branch": r["branch"],
                        "phone": r["phone"],
                        "role": r["role"],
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

        if path == "/api/auth/register":
            self.handle_register()
            return

        if path == "/api/auth/login":
            self.handle_login()
            return

        if path == "/api/auth/logout":
            self.handle_logout()
            return

        if path == "/api/registrations":
            self.handle_create_registration()
            return

        if path == "/api/admin/role":
            self.handle_admin_role()
            return

        if path == "/api/admin/calendar":
            self.handle_admin_calendar()
            return

        self.send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy đường dẫn API."})

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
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
            conn.execute("UPDATE users SET role = ? WHERE id = ?", (new_role, target_id))
            conn.commit()
        self.send_json(HTTPStatus.OK, {"message": "Đã cập nhật quyền thành công."})

    def handle_admin_calendar(self) -> None:
        data = self.read_json_body()
        if data is None:
            return
        event_date = str(data.get("eventDate", "")).strip()
        title = str(data.get("title", "")).strip()
        time_range = str(data.get("timeRange", "13:30 – 16:30")).strip()
        summary = str(data.get("summary", "")).strip()
        lunar_label = str(data.get("lunarLabel", "")).strip()
        category = str(data.get("category", "sinh-hoat")).strip()

        if not re.match(r"^\d{4}-\d{2}-\d{2}$", event_date) or not title:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Vui lòng nhập ngày (YYYY-MM-DD) và tiêu đề sự kiện."})
            return

        with get_db() as conn:
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Vui lòng đăng nhập."})
                return
            if user["role"] != "admin":
                self.send_json(HTTPStatus.FORBIDDEN, {"error": "Chỉ Admin mới có quyền thêm sự kiện lịch."})
                return
            conn.execute(
                "INSERT INTO calendar_events (event_date, lunar_label, title, category, time_range, summary) VALUES (?, ?, ?, ?, ?, ?)",
                (event_date, lunar_label, title, category, time_range, summary),
            )
            conn.commit()
        self.send_json(HTTPStatus.CREATED, {"message": "Đã thêm sự kiện vào lịch."})

    def handle_register(self) -> None:
        data = self.read_json_body()
        if data is None:
            return

        full_name = str(data.get("fullName", "")).strip()
        phap_danh = str(data.get("phapDanh", "")).strip()
        email = str(data.get("email", "")).strip()
        phone_raw = str(data.get("phone", "")).strip()

        try:
            age = int(str(data.get("age", "")))
        except (TypeError, ValueError):
            age = 0

        phone = normalize_phone(phone_raw)

        if len(full_name) < 2:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Vui lòng nhập họ và tên (tối thiểu 2 ký tự)."})
            return
        if not (5 <= age <= 99):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Độ tuổi hợp lệ từ 5 đến 99."})
            return
        if not re.match(r"^0\d{8,10}$", phone):
            self.send_json(
                HTTPStatus.BAD_REQUEST,
                {"error": "Vui lòng nhập số điện thoại hợp lệ (ví dụ: 0912345678)."},
            )
            return
        if age < 12:
            branch = "Ngành Đồng (Oanh Vũ)"
        elif age < 18:
            branch = "Ngành Thiếu (12–18t)"
        else:
            branch = "Ngành Thanh (18t+)"

        # Keep newly registered users eligible for sessions without a usable password.
        pw_hash, pw_salt = hash_password(secrets.token_urlsafe(32))

        try:
            with get_db() as conn:
                cur = conn.execute(
                    """
                    INSERT INTO users (
                        full_name, phap_danh, age, branch, phone, email, password_hash, password_salt
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (full_name, phap_danh, age, branch, phone, email, pw_hash, pw_salt),
                )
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

        phone = normalize_phone(str(data.get("phone", "")))
        password = str(data.get("password", ""))

        if not phone or not password:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Vui lòng nhập số điện thoại và mật khẩu."})
            return

        with get_db() as conn:
            user_row = conn.execute("SELECT * FROM users WHERE phone = ?", (phone,)).fetchone()
            if not user_row or not verify_password(
                password, user_row["password_hash"], user_row["password_salt"]
            ):
                self.send_json(
                    HTTPStatus.UNAUTHORIZED,
                    {"error": "Số điện thoại hoặc mật khẩu chưa đúng. Vui lòng kiểm tra lại."},
                )
                return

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
    def serve_static(self, req_path: str) -> None:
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

        if target.suffix.lower() in BLOCKED_EXTENSIONS:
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
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)


def run_server(host: str = "127.0.0.1", port: int = 8765) -> None:
    init_db()
    server = ThreadingHTTPServer((host, port), GdptRequestHandler)
    print(f"GĐPT Giác Viên server đang chạy tại http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
