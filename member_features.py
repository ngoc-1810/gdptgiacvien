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


# Người đăng ký Huynh trưởng (kể cả đang chờ duyệt) luôn hiển thị là Huynh trưởng;
# quyền truy cập vẫn theo cột role thật.
DISPLAY_ROLE_SQL = "CASE WHEN role = 'doan_sinh' AND requested_role = 'huynh_truong' THEN 'huynh_truong' ELSE role END AS role"


REVIEW_BRANCHES = ("Ngành Đồng (Oanh Vũ)", "Ngành Thiếu", "Ngành Thanh", "Chung")
MAX_REVIEW_DOCX_BYTES = 5 * 1024 * 1024
W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


REVIEW_TYPES = ("mcq", "essay", "fill")


def normalize_answer(text):
    """So đáp án tự luận / điền khuyết: không phân biệt hoa thường, có dấu hay không dấu, khoảng trắng thừa."""
    text = unicodedata.normalize("NFD", str(text or "")).replace("đ", "d").replace("Đ", "D")
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    text = re.sub(r"\s+", " ", text.lower()).strip()
    return re.sub(r"[.!?,;:。]+$", "", text).strip()


def docx_paragraphs(data):
    """Đọc file Word (.docx): trả về danh sách (chữ, có_đánh_số_tự_động) cho từng đoạn."""
    from xml.etree import ElementTree
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            info = archive.getinfo("word/document.xml")
            if info.file_size > 20 * 1024 * 1024:
                raise ValueError("File Word quá lớn.")
            root = ElementTree.fromstring(archive.read(info))
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError):
        raise ValueError("Không đọc được file. Vui lòng chọn file Word dạng .docx.")
    paragraphs = []
    for para in root.iter(f"{W_NS}p"):
        parts = []
        for node in para.iter():
            if node.tag == f"{W_NS}t" and node.text:
                parts.append(node.text)
            elif node.tag in (f"{W_NS}tab", f"{W_NS}br"):
                parts.append(" ")
        is_list = para.find(f"{W_NS}pPr/{W_NS}numPr") is not None
        paragraphs.append((re.sub(r"\s+", " ", "".join(parts)).strip(), is_list))
    return paragraphs


def parse_review_docx(data):
    """Tách câu hỏi trắc nghiệm từ file Word.
    Mẫu: "Câu 1: ...", các dòng "A. ...", "B. ..."; đáp án đúng đánh dấu * trước chữ cái,
    ghi "(đúng)" cuối đáp án, hoặc thêm dòng "Đáp án: B"."""
    questions, cur = [], None
    letters = "ABCDEF"

    def mark(option_text, starred):
        text = option_text.strip()
        correct = starred
        if re.search(r"\((đúng|dung|đ)\)\s*$", text, re.I):
            text = re.sub(r"\s*\((đúng|dung|đ)\)\s*$", "", text, flags=re.I)
            correct = True
        return text, correct

    for text, is_list in docx_paragraphs(data):
        if not text or re.fullmatch(r"[_\-–—.\s]+", text) \
                or re.fullmatch(r"\(?\s*(trắc nghiệm|tự luận|điền khuyết)\s*\)?:?", text, re.I):
            continue
        answer_line = re.match(r"^(đáp\s*án|dap\s*an|đ/a|câu\s*trả\s*lời|cau\s*tra\s*loi)(\s*đúng|\s*dung)?\s*[:：.\-–]?\s*(.+)$", text, re.I)
        answer = answer_line and re.fullmatch(r"([A-Fa-f])[.)]?", answer_line.group(3).strip())
        question = re.match(r"^(câu\s*hỏi|cau\s*hoi|câu|cau)\s*\d+\s*[:.)\-–]?\s*(.*)$", text, re.I)
        option = re.match(r"^(\*)?\s*([A-Fa-f])\s*[.):/]\s*(.+)$", text)
        if answer and cur and cur["options"]:
            cur["answer"] = letters.index(answer.group(1).upper())
        elif answer_line and cur and not cur["options"]:
            cur["answerText"] = answer_line.group(3).strip()
        elif question:
            cur = {"q": question.group(2).strip(), "options": [], "answer": None}
            questions.append(cur)
        elif cur and (option or (is_list and cur["q"])):
            starred = bool(option and option.group(1)) or text.startswith("*")
            body = option.group(3) if option else text.lstrip("*").strip()
            body, correct = mark(body, starred)
            if correct:
                cur["answer"] = len(cur["options"])
            cur["options"].append(body)
        elif cur is None or len(cur["options"]) >= 2:
            cur = {"q": text, "options": [], "answer": None}
            questions.append(cur)
        elif not cur["options"]:
            cur["q"] = f"{cur['q']} {text}".strip()
    valid, errors = [], []
    for number, item in enumerate(questions, 1):
        label = f"Câu {number}" + (f" ({item['q'][:40]}…)" if item["q"] else "")
        if item["q"] and not item["options"] and item.get("answerText"):
            item["type"] = "fill" if "___" in item["q"] else "essay"
            item["answer"] = -1
            if len(item["q"]) > 1000 or len(item["answerText"]) > 2000:
                errors.append(f"{label}: câu hỏi hoặc câu trả lời quá dài.")
            else:
                valid.append(item)
            continue
        item["type"], item["answerText"] = "mcq", ""
        if not item["q"]:
            errors.append(f"{label}: thiếu nội dung câu hỏi.")
        elif not item["options"]:
            errors.append(f"{label}: chưa có đáp án hoặc câu trả lời đúng.")
        elif not 2 <= len(item["options"]) <= 6:
            errors.append(f"{label}: cần từ 2 đến 6 đáp án.")
        elif item["answer"] is None or item["answer"] >= len(item["options"]):
            errors.append(f"{label}: chưa đánh dấu đáp án đúng.")
        elif len(item["q"]) > 500 or any(len(o) > 300 for o in item["options"]):
            errors.append(f"{label}: câu hỏi hoặc đáp án quá dài.")
        else:
            valid.append(item)
    return valid, errors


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
        if path not in ("/api/notices", "/api/reviews", "/api/reviews/results", "/api/reviews/attempts", "/api/tracking", "/api/tracking/export", "/api/overview", "/api/overview/search"):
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
                    "SELECT id, branch, set_name, question, options_json, answer_index, qtype, answer_text, created_at "
                    "FROM review_questions ORDER BY id ASC"
                ).fetchall()
                reviews = []
                for r in rows:
                    # Đoàn sinh chỉ nhận đề của ngành mình
                    if user["role"] not in STAFF and r["branch"] != user["branch"]:
                        continue
                    reviews.append({
                        "id": r["id"],
                        "branch": r["branch"],
                        "setName": r["set_name"] or "Đề 1",
                        "type": r["qtype"] or "mcq",
                        "q": r["question"],
                        "options": json.loads(r["options_json"]),
                        "answer": r["answer_index"],
                        "answerText": r["answer_text"],
                        "created_at": r["created_at"],
                    })
                limits = {r["set_name"]: r["time_limit"] for r in conn.execute("SELECT * FROM review_sets")}
                self.send_json(200, {"reviews": reviews, "timeLimits": limits})
            elif path == "/api/reviews/results":
                self.ensure_reviews_table(conn)
                self.send_json(200, self.review_results(conn, user, query))
            elif path == "/api/reviews/attempts":
                self.ensure_reviews_table(conn)
                if user["role"] not in STAFF:
                    self.send_json(403, {"error": "Chỉ Huynh trưởng và Admin mới được duyệt bài."})
                else:
                    self.send_json(200, self.review_attempts(conn, query))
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
            f"SELECT id, full_name, phap_danh, birth_date, branch, gender, phone, {DISPLAY_ROLE_SQL}, "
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
            f"SELECT {DISPLAY_ROLE_SQL}, id, full_name, phap_danh, age, birth_date, branch, gender, substr(created_at, 1, 10) AS joined "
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
        report = self.overview_report(conn, rows, today)
        return {
            "report": report,
            "year": today.year,
            "currentMonth": today.month,
            "total": total,
            "change": total - count_until(month_ago),
            "months": months,
            "branches": branches,
            "members": [
                {"id": r["id"], "name": r["full_name"], "phapDanh": r["phap_danh"] or "", "branch": r["branch"] or "",
                 "gender": r["gender"] or "", "age": r["age"]}
                for r in sorted(members, key=lambda r: (
                    0 if r["branch"].startswith("Ngành Đồng") else 1 if r["branch"].startswith("Ngành Thiếu") else 2,
                    r["full_name"].split()[-1].lower() if r["full_name"] else "", r["full_name"] or ""))
            ],
        }

    def overview_report(self, conn, rows, today):
        """Báo cáo: sĩ số theo ngành, so với cùng kỳ năm trước, tỉ lệ tham gia.
        Nghỉ hẳn: đoàn sinh không có mặt buổi nào quá 3 tháng (90 ngày); Tạm nghỉ: 30–90 ngày."""
        att = [dict(r) for r in conn.execute("SELECT user_id, event_date, status FROM attendance")]
        ds_ids = {r["id"] for r in rows if r["role"] == "doan_sinh"}
        att = [a for a in att if a["user_id"] in ds_ids]

        def same_day_last_year(d):
            try:
                return d.replace(year=d.year - 1)
            except ValueError:
                return d.replace(year=d.year - 1, day=28)

        def status_at(r, day):
            """'active' | 'tam' | 'han' của đoàn sinh r tại ngày day."""
            if r["joined"] > day.isoformat():
                return None
            seen = [a["event_date"] for a in att if a["user_id"] == r["id"] and a["status"] == "present"
                    and a["event_date"] <= day.isoformat()]
            last = max(seen) if seen else r["joined"]
            gap = (day - dt.date.fromisoformat(last[:10])).days
            return "han" if gap > 90 else "tam" if gap > 30 else "active"

        def rate(start, end):
            items = [a for a in att if start.isoformat() <= a["event_date"] <= end.isoformat()]
            if not items:
                return None
            return round(100 * sum(1 for a in items if a["status"] == "present") / len(items))

        ds = [r for r in rows if r["role"] == "doan_sinh"]
        ht = [r for r in rows if r["role"] == "huynh_truong"]

        def split(items):
            nam = sum(1 for r in items if r["gender"] == "nam")
            nu = sum(1 for r in items if r["gender"] == "nu")
            return {"nam": nam, "nu": nu, "total": len(items)}

        roster = [
            {"label": "Oanh Vũ", **split([r for r in ds if (r["branch"] or "").startswith("Ngành Đồng")])},
            {"label": "Thiếu", **split([r for r in ds if (r["branch"] or "").startswith("Ngành Thiếu")])},
            {"label": "Thanh", **split([r for r in ds if (r["branch"] or "").startswith("Ngành Thanh")])},
            {"label": "Huynh Trưởng", **split(ht)},
        ]
        other = [r for r in ds if not (r["branch"] or "").startswith(("Ngành Đồng", "Ngành Thiếu", "Ngành Thanh"))]
        if other:
            roster.insert(3, {"label": "Chưa rõ ngành", **split(other)})
        states = [status_at(r, today) for r in ds]

        def compare(day):
            start = dt.date(day.year, 1, 1)
            st = [status_at(r, day) for r in ds]
            return {
                "doanSinh": sum(1 for s in st if s in ("active", "tam")),
                "huynhTruong": sum(1 for r in ht if r["joined"] <= day.isoformat()),
                "vaoMoi": sum(1 for r in ds if start.isoformat() <= r["joined"] <= day.isoformat()),
                "nghi": sum(1 for s in st if s == "han"),
                "thamGia": rate(start, day),
            }

        last_year_day = same_day_last_year(today)
        month_start = today.replace(day=1)
        prev_month_end = month_start - dt.timedelta(days=1)
        prev_month_start = prev_month_end.replace(day=1)
        prev2_end = prev_month_start - dt.timedelta(days=1)
        q = (today.month - 1) // 3
        q_start = dt.date(today.year, q * 3 + 1, 1)
        pq_end = q_start - dt.timedelta(days=1)
        pq_start = dt.date(pq_end.year, ((pq_end.month - 1) // 3) * 3 + 1, 1)
        year_start = dt.date(today.year, 1, 1)
        return {
            "roster": roster,
            "total": split(ds + ht),
            "tamNghi": states.count("tam"),
            "nghiHan": states.count("han"),
            "compare": {"lastYear": today.year - 1, "thisYear": today.year,
                        "before": compare(last_year_day), "now": compare(today)},
            "rates": [
                {"label": "Tháng này", "value": rate(month_start, today), "prev": rate(prev_month_start, prev_month_end)},
                {"label": "Tháng trước", "value": rate(prev_month_start, prev_month_end), "prev": rate(prev2_end.replace(day=1), prev2_end)},
                {"label": f"Quý {q + 1}", "value": rate(q_start, today), "prev": rate(pq_start, pq_end)},
                {"label": f"Năm {today.year}", "value": rate(year_start, today), "prev": rate(dt.date(today.year - 1, 1, 1), last_year_day)},
            ],
        }

    def tracking(self, conn, path, query):
        member_id = query.get("id", [""])[0]
        today_dt = local_today()
        today = today_dt.isoformat()
        past_cutoff = dt.datetime.now(VIETNAM).time() > dt.time(16, 30)
        members = conn.execute("""
            SELECT id, full_name, phap_danh, birth_date, branch, gender, phone, age, created_at,
                   CASE WHEN role = 'doan_sinh' AND requested_role = 'huynh_truong' THEN 'huynh_truong' ELSE role END AS role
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
        # Chỉ những buổi "có điểm danh" mới được tính; ngày chỉ có sự kiện "không điểm danh" thì bỏ qua (kể cả Chủ nhật)
        dates = [row[0] for row in conn.execute("""
            SELECT DISTINCT event_date FROM calendar_events
            WHERE has_attendance = 1
              AND (category = 'sinh-hoat' OR (strftime('%w', event_date) = '0' AND category <> 'nghi-le'))
            ORDER BY event_date DESC
        """)]
        off_dates = {row[0] for row in conn.execute(
            "SELECT DISTINCT event_date FROM calendar_events WHERE has_attendance = 0")} - set(dates)
        event_today = today in dates or (local_today().weekday() == 6 and today not in off_dates)
        results = []
        all_dates = set()
        for row in members:
            member = dict(row)
            branch = re.sub(r"\s*\(\d+[^)]*t\+?\)", "", member["branch"])
            gender = member.get("gender", "")
            if member["role"] == "huynh_truong":
                branch = {"nam": "Huynh trưởng Nam", "nu": "Huynh trưởng Nữ"}.get(gender, "Huynh trưởng")
            elif gender in ("nam", "nu"):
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
                if sunday.isoformat() not in off_dates:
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
        range_from = range_to = ""
        if not member_id:
            # Mặc định: bảng của tháng hiện tại (sang ngày 1 tự sang bảng mới).
            # Tìm lại bảng cũ: truyền from/to (từ ngày ... đến ngày ...).
            month_raw = query.get("month", [""])[0] or today[:7]
            try:
                month_start = dt.date.fromisoformat(f"{month_raw[:7]}-01")
            except ValueError:
                month_start = today_dt.replace(day=1)
            month_label = month_start.isoformat()[:7]
            start = month_start
            end = (month_start.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)
            try:
                start = dt.date.fromisoformat(query["from"][0])
                end = dt.date.fromisoformat(query["to"][0])
                if end < start:
                    start, end = end, start
                if (end - start).days > 366:
                    end = start + dt.timedelta(days=366)
                range_from, range_to, month_label = start.isoformat(), end.isoformat(), ""
            except (KeyError, IndexError, ValueError):
                pass
            first, last = start.isoformat(), end.isoformat()
            in_range = lambda d: first <= d <= last
            month_dates = set()
            day = start + dt.timedelta(days=(6 - start.weekday()) % 7)
            while day <= end:
                if day.isoformat() not in off_dates:
                    month_dates.add(day.isoformat())
                day += dt.timedelta(days=7)
            month_dates |= {d for d in dates if in_range(d)}
            for history in recorded.values():
                month_dates |= {d for d in history if in_range(d)}
            session_dates = sorted(month_dates)
            nganh = query.get("nganh", [""])[0]
            nganh_map = {
                "oanh-nam": ("doan_sinh", "Oanh Vũ Nam"), "oanh-nu": ("doan_sinh", "Oanh Vũ Nữ"),
                "thieu-nam": ("doan_sinh", "Thiếu Nam"), "thieu-nu": ("doan_sinh", "Thiếu Nữ"),
                "thanh-nam": ("doan_sinh", "Thanh Nam"), "thanh-nu": ("doan_sinh", "Thanh Nữ"),
                "ht-nam": ("huynh_truong", "nam"), "ht-nu": ("huynh_truong", "nu"),
            }
            if nganh in nganh_map:
                role, key = nganh_map[nganh]
                results = [m for m in results if m["role"] == role
                           and (m["gender"] == key if role == "huynh_truong" else m["branch"] == key)]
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
                                 "sessionDates": session_dates, "month": month_label,
                                 "from": range_from, "to": range_to})
            return
        if path.endswith("/export"):
            export_role = query.get("role", [""])[0]
            if not member_id and export_role in ("doan_sinh", "huynh_truong"):
                results = [m for m in results if m.get("role") == export_role]
            col_name = {"huynh_truong": "Huynh trưởng", "doan_sinh": "Đoàn sinh"}.get(export_role, "Họ và tên")
            if member_id:
                col_name = "Đoàn sinh"
            headers = [col_name, "Ngành", *[format_vn_date(d) for d in session_dates]]
            export_rows = [
                [m["full_name"], m["branch"], *[STATUS_LABELS.get(m["attendance"].get(d, ""), "") for d in session_dates]]
                for m in results
            ]
            if range_from:
                month_label = f"{range_from}-den-{range_to}"
                export_role = export_role or "tat-ca"
            data = attendance_workbook(headers, export_rows)
            self.send_response(200)
            self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            role_slug = {"huynh_truong": "huynh-truong", "doan_sinh": "doan-sinh"}.get(export_role, export_role or "doan-sinh")
            suffix = f"-{role_slug}-{month_label}" if month_label else ""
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
        conn.execute("""
            CREATE TABLE IF NOT EXISTS review_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                branch TEXT NOT NULL,
                set_name TEXT NOT NULL,
                score INTEGER NOT NULL,
                total INTEGER NOT NULL,
                seconds INTEGER NOT NULL,
                left_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS review_sets (
                set_name TEXT PRIMARY KEY,
                time_limit INTEGER NOT NULL DEFAULT 0
            )
        """)
        for table, column, definition in (
            ("review_questions", "qtype", "TEXT NOT NULL DEFAULT 'mcq'"),
            ("review_questions", "answer_text", "TEXT NOT NULL DEFAULT ''"),
            ("review_results", "answers_json", "TEXT NOT NULL DEFAULT '[]'"),
        ):
            if column not in {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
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

    def review_results(self, conn, user, query):
        """Điểm ôn tập. Không truyền set: điểm cao nhất của chính mình cho từng đề.
        Có branch + set: bảng xếp hạng (mỗi người lấy lần làm tốt nhất); HT/Admin xem thêm số lần làm, số lần rời màn hình."""
        set_name = query.get("set", [""])[0]
        branch = query.get("branch", [""])[0]
        if not set_name:
            mine = {}
            for r in conn.execute(
                "SELECT branch, set_name, score, total, seconds FROM review_results WHERE user_id = ? "
                "ORDER BY CAST(score AS REAL) / total DESC, seconds ASC", (user["id"],)
            ):
                mine.setdefault(f"{r['branch']}|{r['set_name']}", {"score": r["score"], "total": r["total"], "seconds": r["seconds"]})
            return {"mine": mine}
        rows = conn.execute("""
            SELECT r.user_id, u.full_name, r.score, r.total, r.seconds, r.left_count, r.created_at
            FROM review_results r JOIN users u ON u.id = r.user_id
            WHERE r.branch = ? AND r.set_name = ? AND u.is_locked = 0
            ORDER BY CAST(r.score AS REAL) / r.total DESC, r.seconds ASC, r.id ASC
        """, (branch, set_name)).fetchall()
        best, attempts, left = {}, {}, {}
        for r in rows:
            best.setdefault(r["user_id"], r)
            attempts[r["user_id"]] = attempts.get(r["user_id"], 0) + 1
            left[r["user_id"]] = left.get(r["user_id"], 0) + r["left_count"]
        board = []
        for rank, r in enumerate(best.values(), 1):
            item = {"rank": rank, "name": r["full_name"], "score": r["score"], "total": r["total"],
                    "seconds": r["seconds"], "isMe": r["user_id"] == user["id"]}
            if user["role"] in STAFF:
                item.update({"attempts": attempts[r["user_id"]], "leftCount": left[r["user_id"]],
                             "lastAt": max(x["created_at"] for x in rows if x["user_id"] == r["user_id"])})
            board.append(item)
        if user["role"] not in STAFF:
            mine = [b for b in board if b["isMe"]]
            board = board[:10] + [b for b in mine if b["rank"] > 10]
        return {"board": board, "staff": user["role"] in STAFF}

    @staticmethod
    def save_time_limit(conn, set_name, minutes):
        """Thời gian làm bài của một bộ đề (phút). None = giữ nguyên; 0 = không giới hạn."""
        if minutes in (None, ""):
            return
        try:
            minutes = max(0, min(300, int(minutes)))
        except (TypeError, ValueError):
            return
        conn.execute("INSERT INTO review_sets (set_name, time_limit) VALUES (?, ?) "
                     "ON CONFLICT(set_name) DO UPDATE SET time_limit = excluded.time_limit", (set_name, minutes))

    def review_attempts(self, conn, query):
        """Các bài làm có câu tự luận / điền khuyết của một đề để Huynh trưởng duyệt lại."""
        set_name = query.get("set", [""])[0]
        branch = query.get("branch", [""])[0]
        questions = {r["id"]: r for r in conn.execute("SELECT id, question, answer_text, qtype FROM review_questions")}
        attempts = []
        for r in conn.execute("""
            SELECT r.id, r.score, r.total, r.created_at, r.answers_json, u.full_name
            FROM review_results r JOIN users u ON u.id = r.user_id
            WHERE r.branch = ? AND r.set_name = ? ORDER BY r.id DESC LIMIT 200
        """, (branch, set_name)):
            items = []
            for a in json.loads(r["answers_json"] or "[]"):
                q = questions.get(a.get("id"))
                if a.get("type") in ("essay", "fill") and q:
                    items.append({"id": a["id"], "type": a["type"], "q": q["question"], "given": a.get("given", ""),
                                  "answerText": q["answer_text"], "correct": bool(a.get("correct")),
                                  "reviewed": bool(a.get("reviewed"))})
            if items:
                attempts.append({"id": r["id"], "name": r["full_name"], "score": r["score"], "total": r["total"],
                                 "createdAt": r["created_at"], "items": items})
        return {"attempts": attempts}

    def save_review_result(self, conn, user, data):
        """Chấm bài phía server từ câu trả lời của người làm; lưu lại để xếp hạng và duyệt."""
        branch = str(data.get("branch", ""))
        set_name = str(data.get("setName", "")).strip()[:80]
        answers = data.get("answers")
        try:
            seconds, left_count = int(data.get("seconds", -1)), int(data.get("leftCount", -1))
        except (TypeError, ValueError):
            seconds = left_count = -1
        if branch not in (*REVIEW_BRANCHES, "all") or not set_name or not isinstance(answers, list) \
                or not 0 < len(answers) <= 500 or not 0 <= seconds <= 86400 or not 0 <= left_count <= 1000:
            self.send_json(400, {"error": "Kết quả không hợp lệ."})
            return
        ids = [a.get("id") for a in answers if isinstance(a, dict) and isinstance(a.get("id"), int)]
        if len(ids) != len(answers) or len(set(ids)) != len(ids):
            self.send_json(400, {"error": "Kết quả không hợp lệ."})
            return
        rows = {r["id"]: r for r in conn.execute(
            f"SELECT * FROM review_questions WHERE set_name = ? AND id IN ({','.join('?' * len(ids))})", (set_name, *ids))}
        if len(rows) != len(ids):
            self.send_json(400, {"error": "Đề đã thay đổi, vui lòng tải lại trang rồi làm lại."})
            return
        graded = []
        for a in answers:
            q = rows[a["id"]]
            qtype = q["qtype"] or "mcq"
            if qtype == "mcq":
                choice = a.get("choice")
                correct = isinstance(choice, int) and choice == q["answer_index"]
                graded.append({"id": q["id"], "type": "mcq", "choice": choice if isinstance(choice, int) else None, "correct": correct})
            else:
                given = str(a.get("text") or "")[:2000]
                correct = bool(given.strip()) and normalize_answer(given) == normalize_answer(q["answer_text"])
                graded.append({"id": q["id"], "type": qtype, "given": given, "correct": correct})
        score = sum(1 for g in graded if g["correct"])
        conn.execute(
            "INSERT INTO review_results (user_id, branch, set_name, score, total, seconds, left_count, created_at, answers_json) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], branch, set_name, score, len(graded), seconds, left_count,
             dt.datetime.now(VIETNAM).isoformat(timespec="seconds"), json.dumps(graded, ensure_ascii=False)),
        )
        conn.commit()
        self.send_json(201, {"message": "Đã lưu điểm.", "score": score, "total": len(graded),
                             "graded": [{"id": g["id"], "correct": g["correct"]} for g in graded]})

    def grade_review_answer(self, conn, data):
        """Huynh trưởng chấm lại một câu tự luận / điền khuyết: đổi đúng ↔ sai, điểm tự tính lại."""
        result_id, question_id, correct = data.get("resultId"), data.get("questionId"), data.get("correct")
        if not isinstance(result_id, int) or not isinstance(question_id, int) or not isinstance(correct, bool):
            self.send_json(400, {"error": "Dữ liệu không hợp lệ."})
            return
        row = conn.execute("SELECT answers_json FROM review_results WHERE id = ?", (result_id,)).fetchone()
        if not row:
            self.send_json(404, {"error": "Không tìm thấy bài làm."})
            return
        answers = json.loads(row["answers_json"] or "[]")
        target = next((a for a in answers if a.get("id") == question_id and a.get("type") in ("essay", "fill")), None)
        if not target:
            self.send_json(400, {"error": "Chỉ duyệt lại được câu tự luận và điền khuyết."})
            return
        target["correct"] = correct
        target["reviewed"] = True
        score = sum(1 for a in answers if a.get("correct"))
        conn.execute("UPDATE review_results SET answers_json = ?, score = ? WHERE id = ?",
                     (json.dumps(answers, ensure_ascii=False), score, result_id))
        conn.commit()
        self.send_json(200, {"message": "Đã cập nhật.", "score": score, "total": len(answers)})

    def review_import(self):
        """HT/Admin tải file Word lên để tạo đề. ?preview=1 chỉ đọc thử, không lưu."""
        from urllib.parse import parse_qs, unquote, urlparse
        with self.db() as conn:
            user = self.get_authenticated_user(conn)
        if not user or user["role"] not in STAFF:
            self.send_json(403, {"error": "Chỉ Huynh trưởng và Admin mới được nhập đề."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if not 0 < length <= MAX_REVIEW_DOCX_BYTES:
            self.send_json(400, {"error": "Vui lòng chọn file Word (.docx) dưới 5 MB."})
            self.close_connection = True
            return
        data = self.rfile.read(length)
        branch = unquote(self.headers.get("X-Review-Branch", ""))
        set_name = unquote(self.headers.get("X-Review-Set", "")).strip()[:80] or "Đề 1"
        if branch not in REVIEW_BRANCHES:
            self.send_json(400, {"error": "Vui lòng chọn ngành hợp lệ."})
            return
        try:
            questions, errors = parse_review_docx(data)
        except ValueError as error:
            self.send_json(400, {"error": str(error)})
            return
        if not questions:
            self.send_json(400, {"error": "Không tìm thấy câu hỏi hợp lệ nào trong file.", "errors": errors[:30]})
            return
        if len(questions) > 300:
            self.send_json(400, {"error": "Mỗi lần chỉ nhập tối đa 300 câu."})
            return
        if parse_qs(urlparse(self.path).query).get("preview", [""])[0] == "1":
            self.send_json(200, {"questions": questions, "errors": errors[:30]})
            return
        now = dt.datetime.now(VIETNAM).isoformat(timespec="seconds")
        with self.db() as conn:
            self.ensure_reviews_table(conn)
            conn.executemany(
                "INSERT INTO review_questions (branch, set_name, question, options_json, answer_index, created_by, created_at, qtype, answer_text) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [(branch, set_name, q["q"], json.dumps(q["options"], ensure_ascii=False), q["answer"], user["id"], now,
                  q["type"], q["answerText"]) for q in questions],
            )
            self.save_time_limit(conn, set_name, unquote(self.headers.get("X-Review-Time", "")))
            conn.commit()
        self.send_json(201, {"message": f"Đã thêm {len(questions)} câu hỏi vào {set_name}."})

    def member_post(self, path):
        if path == "/api/reviews/import":
            self.review_import()
            return True
        if path not in ("/api/attendance", "/api/notices", "/api/notices/read", "/api/reviews", "/api/reviews/result", "/api/reviews/grade", "/api/auth/recover", "/api/auth/set-password"):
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
                if user["password_set"]:
                    from server import verify_password
                    if not current_password or not verify_password(
                        current_password, user["password_hash"], user["password_salt"]
                    ):
                        self.send_json(400, {"error": "Mật khẩu cũ chưa đúng."})
                        return True
                hashed, salt = self.password_hash(password)
                changed = conn.execute(
                    "UPDATE users SET password_hash = ?, password_salt = ?, password_set = 1, password_plain = '' "
                    "WHERE id = ?", (hashed, salt, user["id"]),
                ).rowcount
                conn.commit()
                self.send_json(200 if changed else 400, {"message": "Đã cập nhật mật khẩu."} if changed else
                               {"error": "Không thể cập nhật mật khẩu."})
                return True
            if path == "/api/attendance":
                self.save_attendance(conn, user, data)
                return True
            if path == "/api/reviews/result":
                self.ensure_reviews_table(conn)
                self.save_review_result(conn, user, data)
                return True
            if path == "/api/reviews/grade":
                if user["role"] not in STAFF:
                    self.send_json(403, {"error": "Chỉ Huynh trưởng và Admin mới được duyệt bài."})
                    return True
                self.ensure_reviews_table(conn)
                self.grade_review_answer(conn, data)
                return True
            if path == "/api/reviews":
                if user["role"] not in STAFF:
                    self.send_json(403, {"error": "Chỉ Huynh trưởng và Admin mới có quyền tạo bài ôn tập."})
                    return True
                self.ensure_reviews_table(conn)
                branch = str(data.get("branch", "")).strip()
                set_name = str(data.get("setName") or "Đề 1").strip()[:80] or "Đề 1"
                qtype = data.get("type", "mcq")
                question = str(data.get("question", "")).strip()
                options = [str(o).strip() for o in (data.get("options") or []) if str(o).strip()]
                answer_text = str(data.get("answerText", "")).strip()
                try:
                    answer_index = int(data.get("answerIndex", 0))
                except (TypeError, ValueError):
                    answer_index = -1
                if branch not in REVIEW_BRANCHES:
                    self.send_json(400, {"error": "Vui lòng chọn ngành hợp lệ."})
                    return True
                if qtype not in REVIEW_TYPES or not question or len(question) > 1000 or len(answer_text) > 2000:
                    self.send_json(400, {"error": "Vui lòng nhập câu hỏi (tối đa 1.000 ký tự)."})
                    return True
                if qtype == "mcq" and (len(options) < 2 or not 0 <= answer_index < len(options)):
                    self.send_json(400, {"error": "Câu trắc nghiệm cần ít nhất 2 đáp án và chọn câu trả lời đúng."})
                    return True
                if qtype != "mcq" and not answer_text:
                    self.send_json(400, {"error": "Vui lòng nhập câu trả lời đúng."})
                    return True
                if qtype == "fill" and "___" not in question:
                    self.send_json(400, {"error": "Câu điền khuyết cần có chỗ trống ___ (3 dấu gạch dưới) trong câu hỏi."})
                    return True
                if qtype != "mcq":
                    options, answer_index = [], -1
                now = dt.datetime.now(VIETNAM).isoformat(timespec="seconds")
                conn.execute(
                    "INSERT INTO review_questions (branch, set_name, question, options_json, answer_index, created_by, created_at, qtype, answer_text) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (branch, set_name, question, json.dumps(options, ensure_ascii=False), answer_index, user["id"], now,
                     qtype, answer_text if qtype != "mcq" else ""),
                )
                self.save_time_limit(conn, set_name, data.get("timeLimit"))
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
            "UPDATE users SET password_hash = ?, password_salt = ?, password_set = 1, password_plain = '', "
            "google_subject = ?, google_email = ? WHERE id = ?",
            (hashed, salt, proof["subject"], proof["email"], user["id"]),
        )
        conn.execute("DELETE FROM sessions WHERE user_id = ?", (user["id"],))
        conn.commit()
        self.send_json(200, {"message": "Đã đặt lại mật khẩu. Vui lòng đăng nhập."})
