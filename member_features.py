import datetime as dt
import io
import json
import os
import re
import secrets
import time
import unicodedata
import zipfile
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape


STAFF = ("huynh_truong", "admin")
MAX_SEARCH_MONTHS = 50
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
        if path not in ("/api/notices", "/api/reviews", "/api/tracking", "/api/tracking/export", "/api/overview", "/api/overview/search"):
            return False
        with self.db() as conn:
            user = self.get_authenticated_user(conn)
            if not user:
                self.send_json(401, {"error": "Vui lòng đăng nhập lại."})
            elif path in ("/api/overview", "/api/overview/search"):
                if user["role"] not in STAFF:
                    self.send_json(403, {"error": "Chỉ Huynh trưởng và Admin mới xem được tổng quan."})
                elif path == "/api/overview":
                    self.send_json(200, self.overview(conn))
                else:
                    question = query.get("q", [""])[0].strip()[:120]
                    if not question:
                        self.send_json(400, {"error": "Vui lòng nhập câu hỏi."})
                    else:
                        self.send_json(200, self.search_answer(conn, question))
            elif path == "/api/notices":
                rows = conn.execute(
                    "SELECT n.*, r.notice_id IS NOT NULL AS read FROM notices n "
                    "LEFT JOIN notice_reads r ON r.notice_id = n.id AND r.user_id = ? WHERE n.kind = 'staff' ORDER BY n.id DESC",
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

    # ------------------------------------------------------------------
    # Thanh hỏi nhanh ở trang Tổng quan (chỉ Huynh trưởng / Admin)
    # ------------------------------------------------------------------
    SUPPORT_PHONE = "0868883376"

    @staticmethod
    def fold(text):
        text = unicodedata.normalize("NFD", str(text or "").lower().replace("đ", "d"))
        return re.sub(r"\s+", " ", "".join(c for c in text if unicodedata.category(c) != "Mn")).strip()

    @staticmethod
    def add_months(day, delta):
        month_index = day.year * 12 + day.month - 1 + delta
        year, month = divmod(month_index, 12)
        month += 1
        last = (dt.date(year + (month == 12), month % 12 + 1, 1) - dt.timedelta(days=1)).day
        return dt.date(year, month, min(day.day, last))

    def session_dates(self, conn, start, end):
        events = conn.execute(
            "SELECT event_date, category FROM calendar_events WHERE event_date BETWEEN ? AND ?",
            (start.isoformat(), end.isoformat()),
        ).fetchall()
        dates = {r[0] for r in events if r[1] == "sinh-hoat"}
        off = {r[0] for r in events if r[1] == "nghi-le"}
        day = start
        while day <= end:
            if day.weekday() == 6:
                dates.add(day.isoformat())
            day += dt.timedelta(days=1)
        return dates - off

    def attendance_stats(self, conn, members, start, end):
        sessions = self.session_dates(conn, start, end)
        records = {}
        for row in conn.execute(
            "SELECT user_id, event_date, status FROM attendance WHERE event_date BETWEEN ? AND ?",
            (start.isoformat(), end.isoformat()),
        ):
            records.setdefault(row[0], {})[row[1]] = row[2]
        marked = {d for history in records.values() for d in history}
        stats = []
        for m in members:
            history = records.get(m["id"], {})
            eligible = {d for d in sessions if d >= m["joined"]}
            present = sum(1 for d, s in history.items() if s == "present")
            away = sum(1 for s in history.values() if s in ("excused", "absent"))
            excused = sum(1 for s in history.values() if s == "excused")
            total = len(eligible | set(history))
            # Chuỗi buổi liên tục: đếm lùi từ buổi gần nhất đã có điểm danh
            streak = 0
            for d in sorted(eligible | set(history), reverse=True):
                if d not in marked:
                    continue
                if history.get(d) != "present":
                    break
                streak += 1
            # Vắng liên tiếp: các buổi đã điểm danh gần nhất mà bạn không có mặt
            absent_streak = 0
            for d in sorted(eligible | set(history), reverse=True):
                if d not in marked:
                    continue
                if history.get(d) == "present":
                    break
                absent_streak += 1
            stats.append({**m, "present": present, "away": away, "excused": excused, "total": total,
                          "streak": streak, "absent_streak": absent_streak, "rate": present / total if total else 0.0})
        return stats

    def search_answer(self, conn, question):
        fold = self.fold
        q = fold(question)
        today = local_today()
        rows = [dict(r) for r in conn.execute(
            "SELECT id, full_name, phap_danh, birth_date, branch, gender, phone, role, "
            "substr(created_at, 1, 10) AS joined FROM users "
            "WHERE role IN ('doan_sinh', 'huynh_truong') AND is_locked = 0 ORDER BY full_name"
        )]
        for r in rows:
            if r["phone"].startswith(("google:", "email:")):
                r["phone"] = ""
        kids = [r for r in rows if r["role"] == "doan_sinh"]

        def branch_label(r):
            if r["role"] == "huynh_truong":
                return "Huynh Trưởng"
            b = re.sub(r"\s*\([^)]*\)", "", r["branch"]).strip()
            return "Oanh Vũ" if b.startswith("Ngành Đồng") else (b or "Chưa có ngành")

        def branch_key(r):
            if r["role"] == "huynh_truong":
                return "huynh-truong"
            b = r["branch"]
            return "oanh-vu" if b.startswith("Ngành Đồng") else "thieu" if b.startswith("Ngành Thiếu") else "thanh" if b.startswith("Ngành Thanh") else "thieu"

        def sex(r):
            return {"nam": "Nam", "nu": "Nữ"}.get(r["gender"], "")

        def person(r, extra=""):
            return {"primary": r["full_name"] + (f" ({r['phap_danh']})" if r["phap_danh"] else ""),
                    "secondary": " · ".join(x for x in (branch_label(r), sex(r), extra) if x)}

        def result(title, items=None, note="", table=None):
            return {"question": question, "title": title, "items": items or [], "note": note, "table": table}

        def pct(x):
            return f"{round(x * 100)}%"

        def has(*keys):
            return any(k in q for k in keys)

        def initials(name):
            words = name.split()[-2:]
            return "".join(w[0] for w in words).upper()

        def card(r, secondary, right="", tone="", rank=None, right_sub=""):
            """Một hàng có ô chữ viết tắt (màu theo ngành), dùng cho các câu trả lời dạng danh sách."""
            return {"primary": r["full_name"], "secondary": secondary, "initials": initials(r["full_name"]),
                    "avatarKey": branch_key(r), "right": right, "rightTone": tone, "rank": rank, "rightSub": right_sub}

        def with_alias(r):
            return " · ".join(x for x in (branch_label(r), r["phap_danh"]) if x)

        weekdays = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]
        months_match = re.search(r"(\d+)\s*thang", q)

        if has("sinh nhat"):
            m = re.search(r"thang\s*(\d{1,2})", q)
            if m and 1 <= int(m.group(1)) <= 12:
                month = int(m.group(1))
                hits = []
                for r in rows:
                    parts = r["birth_date"].split("-")
                    if len(parts) == 3 and parts[1].isdigit() and int(parts[1]) == month:
                        hits.append((int(parts[2]), r))
                hits.sort(key=lambda x: x[0])
                if not hits:
                    return result(f"Sinh nhật tháng {month}", note=f"Không có ai sinh nhật trong tháng {month}.")
                return result(f"{len(hits)} sinh nhật trong tháng {month}",
                              [card(r, with_alias(r), f"{d:02d}/{month:02d}") for d, r in hits[:20]])
            hits = []
            for r in rows:
                parts = r["birth_date"].split("-")
                if len(parts) != 3 or not all(p.isdigit() for p in parts):
                    continue
                month_, day_ = int(parts[1]), int(parts[2])
                for year in (today.year, today.year + 1):
                    try:
                        when = dt.date(year, month_, day_)
                    except ValueError:
                        when = dt.date(year, 2, 28)
                    if today <= when <= today + dt.timedelta(days=30):
                        hits.append((when, r))
                        break
            hits.sort(key=lambda x: (x[0], x[1]["full_name"]))
            if not hits:
                return result("Sinh nhật trong 30 ngày tới", note="Không có ai sinh nhật trong 30 ngày tới.")
            return result(f"{len(hits)} sinh nhật trong 30 ngày tới",
                          [card(r, with_alias(r), f"{weekdays[w.weekday()]} {w.day:02d}/{w.month:02d}") for w, r in hits[:20]])

        def ranked(r, rank, secondary, right, right_sub):
            return card(r, secondary, right, rank=rank, right_sub=right_sub)

        too_many = "Vui lòng chọn từ 50 tháng trở lại (từ 1 đến 50 tháng)."
        if months_match and not 1 <= int(months_match.group(1)) <= MAX_SEARCH_MONTHS and has("duy tri", "chuyen can", "tot nhat"):
            return result("Số tháng chưa hợp lệ", note=too_many)

        if has("duy tri", "chuyen can", "tot nhat"):
            n = int(months_match.group(1)) if months_match else 6
            stats = [s for s in self.attendance_stats(conn, kids, self.add_months(today, -n), today) if s["present"]]
            stats.sort(key=lambda s: (-s["rate"], -s["present"], -s["streak"], s["full_name"]))
            if not stats:
                return result(f"Duy trì tốt nhất {n} tháng", note="Chưa có dữ liệu điểm danh trong khoảng thời gian này.")
            items = [ranked(s, i, f"{s['streak']} buổi liên tục", pct(s["rate"]),
                            f"{s['present']}/{s['total']} buổi · {s['excused']}P") for i, s in enumerate(stats[:10], 1)]
            return result(f"Top {len(items)} duy trì tốt nhất {n} tháng gần đây", items,
                          "P = số buổi vắng có phép.")

        if has("vang"):
            stats = self.attendance_stats(conn, kids, self.add_months(today, -12), today)
            hits = [s for s in stats if s["absent_streak"] >= 3]
            hits.sort(key=lambda s: (-s["absent_streak"], s["full_name"]))
            if not hits:
                return result("Vắng từ 3 buổi liên tiếp", note="Hiện chưa có ai vắng từ 3 buổi liên tiếp.")
            return result(f"{len(hits)} bạn vắng từ 3 buổi liên tiếp",
                          [card(s, with_alias(s), f"{s['absent_streak']} buổi", tone="red") for s in hits[:10]])

        if has("nam ngoai"):
            last_year = self.add_months(today, -12)
            this_start = dt.date(today.year, 1, 1)
            last_start = dt.date(today.year - 1, 1, 1)

            def head(day):
                return sum(1 for r in kids if r["joined"] <= day.isoformat())

            def staff_head(day):
                return sum(1 for r in rows if r["role"] == "huynh_truong" and r["joined"] <= day.isoformat())

            def participation(start, end):
                stats = self.attendance_stats(conn, kids, start, end)
                total = sum(s["total"] for s in stats)
                return sum(s["present"] for s in stats) / total if total else None

            def delta(a, b, percent=False):
                if a is None or b is None:
                    return {"text": "–", "trend": "flat"}
                diff = round((b - a) * 100) if percent else b - a
                if diff == 0:
                    return {"text": "0%" if percent else "0", "trend": "flat"}
                body = f"{abs(diff)}%" if percent else str(abs(diff))
                return {"text": f"{'▲ +' if diff > 0 else '▼ -'}{body}", "trend": "up" if diff > 0 else "down"}

            then_p, now_p = participation(last_start, last_year), participation(this_start, today)
            rows_t = [
                {"label": "Đoàn sinh", "a": str(head(last_year)), "b": str(head(today)), "delta": delta(head(last_year), head(today))},
                {"label": "Huynh trưởng", "a": str(staff_head(last_year)), "b": str(staff_head(today)), "delta": delta(staff_head(last_year), staff_head(today))},
                {"label": "Tham gia", "a": pct(then_p) if then_p is not None else "–", "b": pct(now_p) if now_p is not None else "–", "delta": delta(then_p, now_p, True)},
            ]
            return result(f"So với cùng kỳ {today.year - 1}", note="Sĩ số tính theo ngày tạo tài khoản.",
                          table={"columns": [str(today.year - 1), str(today.year)], "rows": rows_t})

        if has("quay lai"):
            counts = {}
            for row in conn.execute("SELECT substr(event_date, 1, 7) AS ym, COUNT(*) FROM attendance WHERE status = 'present' GROUP BY ym"):
                counts[row[0]] = row[1]
            if not counts:
                return result("Tháng đoàn sinh đi sinh hoạt đông nhất", note="Chưa có dữ liệu điểm danh.")
            best = sorted(counts.items(), key=lambda x: (-x[1], x[0]))[:5]
            return result("Tháng đoàn sinh đi sinh hoạt đông nhất",
                          [{"primary": f"Tháng {ym[5:7]}/{ym[:4]}", "secondary": f"{n} lượt có mặt"} for ym, n in best])

        if has("huynh truong"):
            staff = [r for r in rows if r["role"] == "huynh_truong"]
            if not staff:
                return result("Huynh trưởng", note="Chưa có huynh trưởng nào.")
            return result(f"Huynh trưởng ({len(staff)} người)", [person(r, r["phone"]) for r in staff])

        if has("si so", "bao nhieu", "tong so", "so luong"):
            groups = [("Oanh Vũ", [r for r in kids if r["branch"].startswith("Ngành Đồng")]),
                      ("Ngành Thiếu", [r for r in kids if r["branch"].startswith("Ngành Thiếu")]),
                      ("Ngành Thanh", [r for r in kids if r["branch"].startswith("Ngành Thanh")]),
                      ("Huynh trưởng", [r for r in rows if r["role"] == "huynh_truong"])]
            items = [{"primary": f"{name}: {len(g)}", "secondary": f"{sum(1 for r in g if r['gender'] == 'nam')} nam · {sum(1 for r in g if r['gender'] == 'nu')} nữ"} for name, g in groups]
            return result(f"Sĩ số: {len(kids)} đoàn sinh · {len(groups[3][1])} huynh trưởng", items)

        stop = {"so", "lien", "he", "sdt", "dien", "thoai", "phone", "cua", "ai", "la", "tim", "xem"}
        words = [w for w in q.split() if w not in stop and len(w) >= 2]

        def matches_name(r):
            name = fold(r["full_name"])
            alias = fold(r["phap_danh"])
            if name and name in q or alias and alias in q:
                return True
            return bool(words) and all(w in name.split() or (alias and w in alias.split()) for w in words)

        named = [r for r in rows if matches_name(r)]
        if has("lien he", "sdt", "so dien thoai", "dien thoai", "phone"):
            if named:
                return result("Số liên hệ", [person(r, r["phone"] or "chưa có số") for r in named[:5]])
            return result("Số liên hệ hỗ trợ", [{"primary": self.SUPPORT_PHONE, "secondary": "Số hỗ trợ của GĐPT Giác Viên"}],
                          "Muốn xem số của một người, hãy ghi thêm tên, ví dụ: “số liên hệ Ngọc”.")

        if named:
            start = self.add_months(today, -6)
            stats = {s["id"]: s for s in self.attendance_stats(conn, named[:5], start, today)}
            items = []
            for r in named[:5]:
                s = stats[r["id"]]
                age = ""
                parts = r["birth_date"].split("-")
                if len(parts) == 3 and parts[0].isdigit():
                    age = f"{today.year - int(parts[0])} tuổi"
                items.append(person(r, " · ".join(x for x in (age, r["phone"], f"có mặt {s['present']}/{s['total']} buổi (6 tháng)") if x)))
            return result(f"Tìm thấy {len(named)} người", items)

        return result("Chưa hiểu câu hỏi", note="Thử gõ tên một đoàn sinh, hoặc bấm câu hỏi gợi ý. Ô này trả lời được: sinh nhật, ai vắng nhiều, ai duy trì tốt nhất (có thể ghi số tháng, ví dụ “3 tháng”), so với năm ngoái, tháng hay quay lại, Huynh trưởng, sĩ số, số liên hệ.")

    def overview(self, conn):
        """Tổng quan: số đoàn sinh theo tháng trong năm, theo ngành/giới tính, và Huynh trưởng."""
        today = local_today()
        rows = [dict(r) for r in conn.execute(
            "SELECT role, branch, gender, substr(created_at, 1, 10) AS joined "
            "FROM users WHERE role IN ('doan_sinh', 'huynh_truong') AND is_locked = 0"
        )]
        members = [r for r in rows if r["role"] == "doan_sinh"]

        def count_until(day):
            return sum(1 for r in members if r["joined"] <= day.isoformat())

        months = []
        for month in range(1, 13):
            first = dt.date(today.year, month, 1)
            if first > today:
                months.append(None)
                continue
            last = (dt.date(today.year + (month == 12), month % 12 + 1, 1) - dt.timedelta(days=1))
            months.append(count_until(min(last, today)))
        prev_month = today.month - 1 or 12
        prev_year = today.year - (today.month == 1)
        last_day_prev = (dt.date(prev_year + (prev_month == 12), prev_month % 12 + 1, 1) - dt.timedelta(days=1)).day
        month_ago = dt.date(prev_year, prev_month, min(today.day, last_day_prev))
        total = count_until(today)

        def split(items):
            return {
                "total": len(items),
                "nam": sum(1 for r in items if r["gender"] == "nam"),
                "nu": sum(1 for r in items if r["gender"] == "nu"),
            }

        def in_branch(prefix):
            return [r for r in members if r["branch"].startswith(prefix)]

        branches = [
            {"key": "oanh-vu", "label": "Oanh Vũ", **split(in_branch("Ngành Đồng"))},
            {"key": "thieu", "label": "Ngành Thiếu", **split(in_branch("Ngành Thiếu"))},
            {"key": "thanh", "label": "Ngành Thanh", **split(in_branch("Ngành Thanh"))},
            {"key": "huynh-truong", "label": "Huynh Trưởng", **split([r for r in rows if r["role"] == "huynh_truong"])},
        ]
        return {
            "year": today.year,
            "currentMonth": today.month,
            "total": total,
            "change": total - count_until(month_ago),
            "months": months,
            "branches": branches,
        }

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
        month_label = ""
        if not member_id:
            # Bảng theo dõi chỉ tồn tại trong 1 tháng: mặc định tháng hiện tại, sang ngày 1 tự sang bảng mới.
            month_raw = query.get("month", [""])[0] or today[:7]
            try:
                month_start = dt.date.fromisoformat(f"{month_raw[:7]}-01")
            except ValueError:
                month_start = today_dt.replace(day=1)
            month_label = month_start.isoformat()[:7]
            next_month = (month_start.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
            month_dates = set()
            day = month_start + dt.timedelta(days=(6 - month_start.weekday()) % 7)
            while day < next_month:
                month_dates.add(day.isoformat())
                day += dt.timedelta(days=7)
            month_dates |= {d for d in dates if d.startswith(month_label)}
            for history in recorded.values():
                month_dates |= {d for d in history if d.startswith(month_label)}
            session_dates = sorted(month_dates)
            for member in results:
                history = recorded.get(member["id"], {})
                joined_day = member["created_at"][:10]
                att_map = {}
                for d in session_dates:
                    entry = history.get(d)
                    is_past = d < today or (d == today and past_cutoff)
                    if entry:
                        att_map[d] = entry["status"]
                    elif is_past and d >= joined_day:
                        att_map[d] = "absent"
                member["attendance"] = att_map
                member["reasons"] = {d: history[d]["reason"] for d in session_dates if d in history and history[d]["reason"]}
        if not member_id and not path.endswith("/export"):
            ds_results = [m for m in results if m.get("role") == "doan_sinh"]
            ht_results = [m for m in results if m.get("role") == "huynh_truong"]
            self.send_json(200, {"members": ds_results, "huynhTruong": ht_results, "today": today,
                                 "sessionDates": session_dates, "month": month_label})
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
            suffix = f"-{'huynh-truong' if export_role == 'huynh_truong' else 'doan-sinh'}-{month_label}" if month_label else ""
            self.send_header("Content-Disposition", f'attachment; filename="diem-danh{suffix}.xlsx"')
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
        if staff_override and status == "excused" and not reason:
            reason = "Vắng có phép (Huynh trưởng ghi nhận)"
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
                or (status == "present" and (date > today if staff_override else date != today))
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
