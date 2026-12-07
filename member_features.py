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


def attendance_workbook(rows):
    namespace = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    relations = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    package_relations = "http://schemas.openxmlformats.org/package/2006/relationships"
    entries = [("Họ tên", "Đoàn", "Ngày", "Điểm danh"), *rows]
    sheet_rows = []
    for index, row in enumerate(entries, 1):
        cells = []
        for column, value in zip("ABCD", row):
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
        if path not in ("/api/notices", "/api/tracking", "/api/tracking/export"):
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
            elif user["role"] not in STAFF:
                self.send_json(403, {"error": "Chức năng dành cho Huynh trưởng."})
            else:
                self.tracking(conn, path, query)
        return True

    def tracking(self, conn, path, query):
        member_id = query.get("id", [""])[0]
        today = local_today().isoformat()
        members = conn.execute("""
            SELECT id, full_name, phap_danh, birth_date, branch, phone, age, created_at
            FROM users WHERE role = 'doan_sinh' AND (? = '' OR id = ?)
            ORDER BY CASE WHEN branch LIKE 'Ngành Đồng%' THEN 0
                          WHEN branch LIKE 'Ngành Thiếu%' THEN 1 ELSE 2 END, full_name, id
        """, (member_id, member_id)).fetchall()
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
        results, export_rows = [], []
        for row in members:
            member = dict(row)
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
            schedule = []
            for date in sorted(eligible, reverse=True):
                entry = history.get(date)
                status = entry["status"] if entry else ("absent" if date <= today else "")
                schedule.append({"date": date, "status": status, "reason": entry["reason"] if entry else ""})
                if status:
                    export_rows.append((row["full_name"], row["branch"], date, STATUS_LABELS[status]))
            member["today"] = history.get(today, {}).get("status", "absent" if event_today else "")
            if member_id:
                member["schedule"] = schedule
            results.append(member)
        if path.endswith("/export"):
            data = attendance_workbook(export_rows)
            self.send_response(200)
            self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            self.send_header("Content-Disposition", 'attachment; filename="diem-danh.xlsx"')
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_json(200, {"today": today, "members": results})

    def member_post(self, path):
        if path not in ("/api/attendance", "/api/notices", "/api/notices/read", "/api/auth/recover", "/api/auth/set-password"):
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
                password = str(data.get("password", ""))
                if user["password_set"] or not 8 <= len(password) <= 128:
                    self.send_json(400, {"error": "Chỉ có thể thiết lập lần đầu với mật khẩu từ 8 đến 128 ký tự."})
                    return True
                hashed, salt = self.password_hash(password)
                changed = conn.execute(
                    "UPDATE users SET password_hash = ?, password_salt = ?, password_set = 1 "
                    "WHERE id = ? AND password_set = 0", (hashed, salt, user["id"]),
                ).rowcount
                conn.commit()
                self.send_json(200 if changed else 409, {"message": "Đã thiết lập mật khẩu."} if changed else
                               {"error": "Mật khẩu đã được thiết lập."})
                return True
            if path == "/api/attendance":
                self.save_attendance(conn, user, data)
                return True
            if path.endswith("/read"):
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
        if (not is_session or type(target) is not int or not 0 < target <= 2**63 - 1
                or not isinstance(status, str) or status not in STATUS_LABELS
                or (status == "excused" and not 1 <= len(reason) <= 1000)
                or (status == "present" and date != today)
                or (status == "absent" and (not staff_override or date > today))):
            self.send_json(400, {"error": "Vui lòng chọn ngày sinh hoạt hợp lệ và nhập lý do nếu xin nghỉ."})
            return
        if own_attendance:
            allowed = user["role"] in ("doan_sinh", "huynh_truong")
        else:
            allowed = staff_override and conn.execute(
                "SELECT 1 FROM users WHERE id = ? AND role = 'doan_sinh'", (target,)
            ).fetchone() is not None
        if not allowed:
            self.send_json(403, {"error": "Bạn không có quyền cập nhật điểm danh này."})
            return
        changed = conn.execute("""
            INSERT INTO attendance (user_id, event_date, status, reason) VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, event_date) DO UPDATE SET status=excluded.status, reason=excluded.reason
            WHERE ? OR attendance.status <> 'present'
        """, (target, date.isoformat(), status, reason, staff_override)).rowcount
        conn.commit()
        if not changed and status == "excused":
            self.send_json(409, {"error": "Bạn đã điểm danh cho buổi sinh hoạt này."})
            return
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
