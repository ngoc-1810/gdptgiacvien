import datetime as dt
import io
import json
import os
import re
import secrets
import time
import zipfile
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape


STAFF = ("huynh_truong", "admin")
STATUS_LABELS = {"present": "Có", "excused": "Vắng", "absent": "Vắng0"}
VIETNAM = dt.timezone(dt.timedelta(hours=7))


def local_today():
    return dt.datetime.now(VIETNAM).date()


def col_letter(index):
    result = ""
    while index > 0:
        index, rem = divmod(index - 1, 26)
        result = chr(65 + rem) + result
    return result


def format_vn_date(iso_date):
    parts = iso_date.split("-")
    return f"{parts[2]}/{parts[1]}/{parts[0]}" if len(parts) == 3 else iso_date


def attendance_workbook(headers, rows):
    namespace = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    relations = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    package_relations = "http://schemas.openxmlformats.org/package/2006/relationships"
    entries = [headers, *rows]
    sheet_rows = []
    for index, row in enumerate(entries, 1):
        cells = []
        for col_idx, value in enumerate(row, 1):
            column = col_letter(col_idx)
            value = escape(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(value)))
            cells.append(f'<c r="{column}{index}" t="inlineStr"><is><t xml:space="preserve">{value}</t></is></c>')
        sheet_rows.append(f'<row r="{index}">{"".join(cells)}</row>')
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", """<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
</Types>""")
        archive.writestr("_rels/.rels", f'<Relationships xmlns="{package_relations}"><Relationship Id="rId1" Type="{relations}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        archive.writestr("xl/_rels/workbook.xml.rels", f'<Relationships xmlns="{package_relations}"><Relationship Id="rId1" Type="{relations}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        archive.writestr("xl/workbook.xml", f'<workbook xmlns="{namespace}" xmlns:r="{relations}"><sheets><sheet name="Điểm danh" sheetId="1" r:id="rId1"/></sheets></workbook>')
        archive.writestr("xl/worksheets/sheet1.xml", f'<worksheet xmlns="{namespace}"><cols><col min="1" max="2" width="28" customWidth="1"/><col min="3" max="4" width="15" customWidth="1"/></cols><sheetData>{"".join(sheet_rows)}</sheetData></worksheet>')
    return buffer.getvalue()


class MemberFeatures:
    def redirect_member(self, location, cookie=None):
        self.send_response(303)
        self.send_header("Location", location)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        if cookie:
            self.send_header(*cookie)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def google_registration(self, token):
        with self.db() as conn:
            return conn.execute(
                "SELECT * FROM google_flows WHERE token = ? AND kind = 'profile' AND expires_at > ?",
                (token, int(time.time())),
            ).fetchone()

    def google_auth(self, path, query):
        client = os.environ.get("GDPT_GOOGLE_CLIENT_ID")
        secret = os.environ.get("GDPT_GOOGLE_CLIENT_SECRET")
        redirect = os.environ.get("GDPT_GOOGLE_REDIRECT_URI")
        if not all((client, secret, redirect)):
            self.redirect_member("/#google-unavailable")
            return
        now = int(time.time())
        if path.endswith("/start"):
            mode = query.get("mode", ["login"])[0]
            if mode not in ("login", "register", "recover"):
                self.send_json(400, {"error": "Yêu cầu Google không hợp lệ."})
                return
            state = secrets.token_urlsafe(32)
            binding = secrets.token_urlsafe(32)
            with self.db() as conn:
                conn.execute("DELETE FROM google_flows WHERE expires_at <= ?", (now,))
                conn.execute(
                    "INSERT INTO google_flows (token, kind, subject, expires_at) VALUES (?, ?, ?, ?)",
                    (state, mode, binding, now + 600),
                )
            cookie = f"gdpt_oauth={binding}; Path=/api/auth/google; Max-Age=600; HttpOnly; SameSite=Lax"
            if redirect.startswith("https://"):
                cookie += "; Secure"
            params = urlencode({"client_id": client, "redirect_uri": redirect, "response_type": "code",
                                "scope": "openid email", "state": state, "prompt": "select_account"})
            self.redirect_member(f"https://accounts.google.com/o/oauth2/v2/auth?{params}", ("Set-Cookie", cookie))
            return
        from http.cookies import CookieError, SimpleCookie
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
        except CookieError:
            self.redirect_member("/#google-error")
            return
        binding = cookie.get("gdpt_oauth")
        state = query.get("state", [""])[0]
        code = query.get("code", [""])[0]
        if not binding or not code:
            self.redirect_member("/#google-error")
            return
        with self.db() as conn:
            flow = conn.execute(
                "DELETE FROM google_flows WHERE token = ? AND subject = ? AND expires_at > ? "
                "AND kind IN ('login','register','recover') RETURNING kind",
                (state, binding.value, now),
            ).fetchone()
        if not flow:
            self.redirect_member("/#google-error")
            return
        try:
            request = Request("https://oauth2.googleapis.com/token", data=urlencode({
                "code": code, "client_id": client, "client_secret": secret, "redirect_uri": redirect,
                "grant_type": "authorization_code",
            }).encode())
            with urlopen(request, timeout=10) as response:
                access = json.load(response)["access_token"]
            request = Request("https://openidconnect.googleapis.com/v1/userinfo", headers={"Authorization": f"Bearer {access}"})
            with urlopen(request, timeout=10) as response:
                profile = json.load(response)
            subject, email = profile["sub"], profile["email"]
            if profile.get("email_verified") is not True or not email.lower().endswith("@gmail.com"):
                raise ValueError("Unverified Google email")
        except (OSError, ValueError, KeyError):
            self.redirect_member("/#google-error")
            return
        with self.db() as conn:
            user = conn.execute("SELECT id FROM users WHERE google_subject = ?", (subject,)).fetchone()
            if user and flow["kind"] != "recover":
                session = self.create_session_cookie(conn, user["id"])
                conn.commit()
                self.redirect_member("/", session)
                return
            token = secrets.token_urlsafe(32)
            kind = "recovery" if flow["kind"] == "recover" else "profile"
            conn.execute(
                "INSERT INTO google_flows (token, kind, subject, email, expires_at) VALUES (?, ?, ?, ?, ?)",
                (token, kind, subject, email, now + 600),
            )
        self.redirect_member(f"/#google-{kind}={token}")

    def member_get(self, path, query):
        if path in ("/api/auth/google/start", "/api/auth/google/callback"):
            self.google_auth(path, query)
            return True
        if path not in ("/api/notices", "/api/reviews", "/api/tracking", "/api/tracking/export"):
            return False
        with self.db() as conn:
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(401, {"error": "Vui lòng đăng nhập lại."})
            elif path == "/api/notices":
                rows = conn.execute(
                    "SELECT n.*, r.notice_id IS NOT NULL AS read FROM notices n "
                    "LEFT JOIN notice_reads r ON r.notice_id = n.id AND r.user_id = ? ORDER BY n.id DESC",
                    (user["id"],),
                )
                self.send_json(200, {"notices": [dict(row) for row in rows]})
            elif path == "/api/reviews":
                self.ensure_reviews_table(conn)
                rows = conn.execute(
                    "SELECT id, branch, set_name, question, options_json, answer_index, created_at FROM review_questions ORDER BY id DESC"
                ).fetchall()
                reviews = []
                for r in rows:
                    reviews.append({
                        "id": r["id"],
                        "branch": r["branch"],
                        "setName": r["set_name"] or "Đề 1",
                        "q": r["question"],
                        "options": json.loads(r["options_json"]),
                        "answer": r["answer_index"],
                        "created_at": r["created_at"],
                    })
                self.send_json(200, {"reviews": reviews})
            elif user["role"] not in STAFF:
                self.send_json(403, {"error": "Chức năng dành cho Huynh trưởng."})
            else:
                self.tracking(conn, path, query)
        return True

    def tracking(self, conn, path, query):
        member_id = query.get("id", [""])[0]
        today_dt = local_today()
        today = today_dt.isoformat()
        past_cutoff = dt.datetime.now(VIETNAM).time() > dt.time(16, 30)
        members = conn.execute("""
            SELECT id, full_name, phap_danh, birth_date, branch, gender, phone, age, role, created_at
            FROM users WHERE (? = '' AND role IN ('doan_sinh', 'huynh_truong')) OR (? != '' AND id = ? AND role IN ('doan_sinh', 'huynh_truong'))
            ORDER BY CASE WHEN branch LIKE 'Ngành Đồng%' THEN 0
                          WHEN branch LIKE 'Ngành Thiếu%' THEN 1 ELSE 2 END, full_name, id
        """, (member_id, member_id, member_id)).fetchall()
        if member_id and not members:
            self.send_json(404, {"error": "Không tìm thấy đoàn sinh."})
            return
        recorded = {}
        for row in conn.execute("SELECT * FROM attendance ORDER BY event_date DESC"):
            recorded.setdefault(row["user_id"], {})[row["event_date"]] = dict(row)
        dates = [row[0] for row in conn.execute("""
            SELECT DISTINCT event_date FROM calendar_events
            WHERE category = 'sinh-hoat' OR (strftime('%w', event_date) = '0' AND category <> 'nghi-le')
            ORDER BY event_date DESC
        """)]
        event_today = today in dates or local_today().weekday() == 6
        results = []
        all_dates = set()
        for row in members:
            member = dict(row)
            branch = re.sub(r"\s*\(\d+[^)]*t\+?\)", "", member["branch"])
            gender = member.get("gender", "")
            if gender in ("nam", "nu"):
                suffix = "Nam" if gender == "nam" else "Nữ"
                if branch.startswith("Ngành Đồng") or "Oanh Vũ" in branch:
                    branch = f"Oanh Vũ {suffix}"
                elif branch.startswith("Ngành Thiếu"):
                    branch = f"Thiếu {suffix}"
                elif branch.startswith("Ngành Thanh"):
                    branch = f"Thanh {suffix}"
            member["branch"] = branch
            if member["phone"].startswith("google:"):
                member["phone"] = ""
            history = recorded.get(row["id"], {})
            joined = max(row["created_at"][:10], (local_today() - dt.timedelta(days=366)).isoformat())
            upcoming = local_today() + dt.timedelta(days=28)
            sunday = dt.date.fromisoformat(joined)
            sunday += dt.timedelta(days=(6 - sunday.weekday()) % 7)
            eligible = {date for date in dates if date >= row["created_at"][:10]} | set(history)
            while sunday <= upcoming:
                eligible.add(sunday.isoformat())
                sunday += dt.timedelta(days=7)
            if event_today:
                eligible.add(today)
            all_dates |= eligible
            schedule = []
            att_map = {}
            for date in sorted(eligible, reverse=True):
                entry = history.get(date)
                is_past = date < today or (date == today and past_cutoff)
                status = entry["status"] if entry else ("absent" if is_past else "")
                schedule.append({"date": date, "status": status, "reason": entry["reason"] if entry else ""})
                if status:
                    att_map[date] = status
            member["today"] = history.get(today, {}).get("status", "absent" if (event_today and past_cutoff) else "")
            member["attendance"] = att_map
            if member_id:
                member["schedule"] = schedule
            results.append(member)
        session_dates = sorted(all_dates)
        if not member_id and not path.endswith("/export"):
            ds_results = [m for m in results if m.get("role") == "doan_sinh"]
            ht_results = [m for m in results if m.get("role") == "huynh_truong"]
            self.send_json(200, {"members": ds_results, "huynhTruong": ht_results, "today": today, "sessionDates": session_dates})
            return
        if path.endswith("/export"):
            from urllib.parse import parse_qs, urlparse
            export_role = parse_qs(urlparse(self.path).query).get("role", ["doan_sinh"])[0]
            if not member_id:
                results = [m for m in results if m.get("role") == export_role]
            col_name = "Huynh trưởng" if export_role == "huynh_truong" else "Đoàn sinh"
            headers = [col_name, "Ngành", *[format_vn_date(d) for d in session_dates]]
            export_rows = [
                [m["full_name"], m["branch"], *[STATUS_LABELS.get(m["attendance"].get(d, ""), "") for d in session_dates]]
                for m in results
            ]
            data = attendance_workbook(headers, export_rows)
            self.send_response(200)
            self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            self.send_header("Content-Disposition", 'attachment; filename="diem-danh.xlsx"')
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_json(200, {"today": today, "members": results, "sessionDates": session_dates})

    def ensure_reviews_table(self, conn):
        conn.execute("""
            CREATE TABLE IF NOT EXISTS review_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                branch TEXT NOT NULL,
                set_name TEXT NOT NULL DEFAULT 'Bộ đề 1',
                question TEXT NOT NULL,
                options_json TEXT NOT NULL,
                answer_index INTEGER NOT NULL,
                created_by INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        try:
            conn.execute("ALTER TABLE review_questions ADD COLUMN set_name TEXT NOT NULL DEFAULT 'Đề 1'")
        except Exception:
            pass
        conn.execute("UPDATE review_questions SET set_name = 'Đề 1' WHERE set_name = 'Bộ đề 1' OR set_name = ''")
        if conn.execute("SELECT COUNT(*) FROM review_questions").fetchone()[0] == 0:
            seeds = [
                ("Chung", "Châm ngôn của Gia đình Phật tử Việt Nam là gì?", ["Bi - Trí - Dũng", "Hòa - Tin - Vui", "Tinh Tấn - Hỷ Xả", "Từ Bi - Hỷ Xả"], 0),
                ("Chung", "Tam Bảo gồm những ngôi nào?", ["Phật - Pháp - Tăng", "Giới - Định - Tuệ", "Từ - Bi - Hỷ", "Thân - Khẩu - Ý"], 0),
                ("Ngành Đồng (Oanh Vũ)", "Ngành Đồng (Oanh Vũ) dành cho lứa tuổi nào?", ["Từ 6 đến 12 tuổi", "Từ 13 đến 17 tuổi", "Từ 18 tuổi trở lên", "Dưới 6 tuổi"], 0),
                ("Ngành Thiếu", "Trong bảng mã Morse, chữ E được biểu diễn bằng tín hiệu nào?", ["1 tích (.)", "1 tè (-)", "2 tích (..)", "1 tích 1 tè (.-)"], 0),
                ("Ngành Thanh", "Bốn bậc tu học của Ngành Thanh gồm những bậc nào?", ["Hòa - Minh - Kiến - Trực", "Hướng Thiện - Sơ Thiện - Trung Thiện - Chánh Thiện", "Mở Mắt - Cánh Mềm - Chân Cứng - Tung Bay", "Kiên - Trì - Định - Lực"], 0),
            ]
            now = dt.datetime.now(VIETNAM).isoformat(timespec="seconds")
            for branch, q, opts, ans in seeds:
                conn.execute(
                    "INSERT INTO review_questions (branch, question, options_json, answer_index, created_by, created_at) VALUES (?, ?, ?, ?, 1, ?)",
                    (branch, q, json.dumps(opts, ensure_ascii=False), ans, now),
                )
            conn.commit()

    def member_post(self, path):
        if path not in ("/api/attendance", "/api/notices", "/api/notices/read", "/api/reviews", "/api/auth/recover", "/api/auth/set-password"):
            return False
        data = self.read_json_body()
        if data is None:
            return True
        with self.db() as conn:
            if path == "/api/auth/recover":
                self.recover_password(conn, data)
                return True
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(401, {"error": "Vui lòng đăng nhập lại."})
                return True
            if path == "/api/auth/set-password":
                current_password = str(data.get("currentPassword", ""))
                password = str(data.get("password", ""))
                min_len = 1 if user["role"] == "admin" else 6
                if not min_len <= len(password) <= 128:
                    self.send_json(400, {"error": f"Mật khẩu mới cần từ {min_len} đến 128 ký tự."})
                    return True
                if user["role"] != "admin" and user["password_set"]:
                    from server import verify_password
                    if not current_password or not verify_password(
                        current_password, user["password_hash"], user["password_salt"]
                    ):
                        self.send_json(400, {"error": "Mật khẩu cũ chưa đúng."})
                        return True
                hashed, salt = self.password_hash(password)
                changed = conn.execute(
                    "UPDATE users SET password_hash = ?, password_salt = ?, password_set = 1, password_plain = ? "
                    "WHERE id = ?", (hashed, salt, password, user["id"]),
                ).rowcount
                conn.commit()
                self.send_json(200 if changed else 400, {"message": "Đã cập nhật mật khẩu."} if changed else
                               {"error": "Không thể cập nhật mật khẩu."})
                return True
            if path == "/api/attendance":
                self.save_attendance(conn, user, data)
                return True
            if path == "/api/reviews":
                if user["role"] not in STAFF:
                    self.send_json(403, {"error": "Chỉ Huynh trưởng và Admin mới có quyền tạo bài ôn tập."})
                    return True
                self.ensure_reviews_table(conn)
                branch = str(data.get("branch", "")).strip()
                set_name = str(data.get("setName") or "Đề 1").strip() or "Đề 1"
                question = str(data.get("question", "")).strip()
                options = [str(o).strip() for o in (data.get("options") or []) if str(o).strip()]
                try:
                    answer_index = int(data.get("answerIndex", 0))
                except (TypeError, ValueError):
                    answer_index = -1
                if branch not in ("Ngành Đồng (Oanh Vũ)", "Ngành Thiếu", "Ngành Thanh", "Chung"):
                    self.send_json(400, {"error": "Vui lòng chọn ngành hợp lệ."})
                    return True
                if not question or len(options) < 2 or not (0 <= answer_index < len(options)):
                    self.send_json(400, {"error": "Vui lòng nhập câu hỏi, ít nhất 2 đáp án và chọn đáp án đúng."})
                    return True
                now = dt.datetime.now(VIETNAM).isoformat(timespec="seconds")
                conn.execute(
                    "INSERT INTO review_questions (branch, set_name, question, options_json, answer_index, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (branch, set_name, question, json.dumps(options, ensure_ascii=False), answer_index, user["id"], now),
                )
                conn.commit()
                self.send_json(201, {"message": "Đã thêm câu hỏi ôn tập."})
                return True
            if path.endswith("/read"):
                if data.get("all"):
                    conn.execute(
                        "INSERT OR IGNORE INTO notice_reads SELECT ?, id FROM notices",
                        (user["id"],),
                    )
                else:
                    conn.execute(
                        "INSERT OR IGNORE INTO notice_reads SELECT ?, id FROM notices WHERE id = ?",
                        (user["id"], data.get("id") if isinstance(data.get("id"), int) else 0),
                    )
            else:
                if user["role"] not in STAFF:
                    self.send_json(403, {"error": "Chức năng dành cho Huynh trưởng."})
                    return True
                title, body = str(data.get("title", "")).strip(), str(data.get("body", "")).strip()
                if not (1 <= len(title) <= 150 and 1 <= len(body) <= 4000):
                    self.send_json(400, {"error": "Vui lòng nhập tiêu đề và nội dung thông báo hợp lệ."})
                    return True
                conn.execute("INSERT INTO notices (title, body) VALUES (?, ?)", (title, body))
            conn.commit()
        self.send_json(200, {"message": "Đã lưu."})
        return True

    def save_attendance(self, conn, user, data):
        today = local_today()
        try:
            date = dt.date.fromisoformat(str(data.get("date") or today.isoformat()))
        except ValueError:
            self.send_json(400, {"error": "Ngày không hợp lệ."})
            return
        target = data.get("userId", user["id"])
        status = data.get("status")
        reason = str(data.get("reason", "")).strip() if status == "excused" else ""
        own_attendance = target == user["id"]
        staff_override = user["role"] in STAFF and not own_attendance
        if status == "excused" and date < today and not staff_override:
            self.send_json(400, {"error": "Chỉ có thể xin nghỉ cho hôm nay hoặc một buổi sắp tới."})
            return
        is_session = date.weekday() == 6 or conn.execute(
            "SELECT 1 FROM calendar_events WHERE event_date = ? AND category = 'sinh-hoat'", (date.isoformat(),)
        ).fetchone()
        if not is_session:
            self.send_json(400, {"error": "Hôm nay không có buổi sinh hoạt." if status == "present" else "Vui lòng chọn ngày sinh hoạt hợp lệ."})
            return
        if (type(target) is not int or not 0 < target <= 2**63 - 1
                or not isinstance(status, str) or status not in STATUS_LABELS
                or (status == "excused" and not 1 <= len(reason) <= 1000)
                or (status == "present" and date != today)
                or (status == "absent" and (not staff_override or date > today))):
            self.send_json(400, {"error": "Vui lòng chọn ngày sinh hoạt hợp lệ và nhập lý do nếu xin nghỉ."})
            return
        if own_attendance:
            allowed = user["role"] in ("doan_sinh", "huynh_truong", "admin")
        else:
            allowed = staff_override and conn.execute(
                "SELECT 1 FROM users WHERE id = ? AND role = 'doan_sinh'", (target,)
            ).fetchone() is not None
        if not allowed:
            self.send_json(403, {"error": "Bạn không có quyền cập nhật điểm danh này."})
            return
        if not staff_override:
            existing = conn.execute(
                "SELECT status FROM attendance WHERE user_id = ? AND event_date = ?",
                (target, date.isoformat()),
            ).fetchone()
            if existing:
                if existing["status"] == "present" and status == "excused":
                    self.send_json(409, {"error": "Bạn đã điểm danh cho buổi sinh hoạt này, không thể báo nghỉ."})
                    return
                if existing["status"] == "excused" and status == "present":
                    self.send_json(409, {"error": "Bạn đã báo nghỉ cho buổi sinh hoạt này, không thể điểm danh."})
                    return
        conn.execute("""
            INSERT INTO attendance (user_id, event_date, status, reason) VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, event_date) DO UPDATE SET status=excluded.status, reason=excluded.reason
        """, (target, date.isoformat(), status, reason))
        conn.commit()
        self.send_json(200, {"message": "Đã lưu đơn xin nghỉ." if status == "excused" else "Đã lưu điểm danh."})

    def recover_password(self, conn, data):
        fields = [str(data.get(key, "")).strip() for key in ("phone", "fullName", "phapDanh", "birthDate")]
        phone, name, dharma, birth = fields
        password = str(data.get("password", ""))
        token = str(data.get("googleToken", ""))
        if not (phone and name and birth and 8 <= len(password) <= 128 and token):
            self.send_json(400, {"error": "Nhập đủ thông tin, mật khẩu mới và xác minh Google."})
            return
        proof = conn.execute(
            "DELETE FROM google_flows WHERE token = ? AND kind = 'recovery' AND expires_at > ? RETURNING *",
            (token, int(time.time())),
        ).fetchone()
        user = conn.execute("SELECT * FROM users WHERE phone = ?", (self.clean_phone(phone),)).fetchone()
        if (not proof or not user or name.casefold() != user["full_name"].casefold()
                or dharma.casefold() != user["phap_danh"].casefold() or birth != user["birth_date"]
                or proof["email"].casefold() != user["email"].casefold()
                or (user["google_subject"] and proof["subject"] != user["google_subject"])):
            conn.commit()
            self.send_json(400, {"error": "Thông tin khôi phục hoặc Gmail xác minh không khớp."})
            return
        hashed, salt = self.password_hash(password)
        linked = conn.execute("SELECT id FROM users WHERE google_subject = ?", (proof["subject"],)).fetchone()
        if linked and linked["id"] != user["id"]:
            conn.commit()
            self.send_json(409, {"error": "Gmail này đã liên kết với tài khoản khác."})
            return
        conn.execute(
            "UPDATE users SET password_hash = ?, password_salt = ?, password_set = 1, "
            "google_subject = ?, google_email = ? WHERE id = ?",
            (hashed, salt, proof["subject"], proof["email"], user["id"]),
        )
        conn.execute("DELETE FROM sessions WHERE user_id = ?", (user["id"],))
        conn.commit()
        self.send_json(200, {"message": "Đã đặt lại mật khẩu. Vui lòng đăng nhập."})
