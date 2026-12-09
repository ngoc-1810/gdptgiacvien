# CLAUDE.md — Website GĐPT Giác Viên

## Cách làm việc
- Luôn trả lời bằng **tiếng Việt**.
- **Chỉ sửa đúng yêu cầu**; có ý tưởng thêm thì hỏi trước.
- **Sửa trực tiếp trên file gốc** trong `D:\webgdpt`, **không cần sao lưu** vào backup, **không cần tạo bản sao** để test. Được test thẳng trên database/web gốc và tạo tài khoản test.
- **Làm xong phải mở trang web cho người dùng xem**: mở 3 tab (Đoàn sinh, Huynh trưởng, Admin), mỗi tab đã đăng nhập sẵn bằng 3 tài khoản test bên dưới để người dùng thử chức năng. (Cookie đăng nhập dùng chung theo tên miền nên mỗi tab dùng một host khác nhau: `localhost`, `127.0.0.1`, `gdpt.localhost`.)
- Sửa server xong thì **chỉ nhắc** người dùng chạy lại `chayweb.bat` (web đang chạy thật qua cloudflared), không tự khởi động lại.
- Test giao diện cả mobile (375px) lẫn desktop; người dùng gồm đoàn sinh nhỏ tuổi, huynh trưởng, phụ huynh → chữ dễ đọc, thao tác đơn giản.
- Thẻ/khối giao diện mới: kiểm tra padding để chữ không dính viền.
- **Giữ đúng tông màu và font hiện tại** (xanh lá mạ, Be Vietnam Pro + Lora).
- Nội dung Phật pháp: được viết nháp, nhưng phải báo rõ là tự viết để người dùng duyệt.
- Máy không có Node.js: kiểm tra JS bằng console trình duyệt.

## Dự án
- Trang đơn `index.html`, trang con qua `?trang=...` (map `pages` đầu `app.js`). Không có build step.
- Server Python thuần (`server.py`, `member_features.py`), SQLite; cột mới thêm bằng `ALTER TABLE` trong `init_db()`.
- **Ngành** (Oanh Vũ/Thiếu/Thanh, theo tuổi) khác **Vai trò** (`doan_sinh`, `huynh_truong`, `admin`) — luôn hiển thị tách biệt.

## Liên hệ hỗ trợ
- SĐT hiện tại **0868883376** (có thể đổi sau). Khi đổi, Grep và sửa mọi chỗ.

## Tài khoản test (dùng lâu dài, nằm trong database gốc)
Đăng ký qua `/api/auth/register`, rồi đổi vai trò bằng SQL. Mật khẩu chung: `Test@123456`. Nếu thiếu tài khoản nào thì tạo lại.

| Vai trò | SĐT | Gmail |
|---|---|---|
| Admin | 0901000001 | test.admin.gdpt@gmail.com |
| Huynh trưởng | 0901000002 | test.huynhtruong.gdpt@gmail.com |
| Đoàn sinh Thiếu Nam (sinh 2011) | 0901000003 | test.thieu.gdpt@gmail.com |

## Việc còn mở
- **Quyền riêng tư** mới áp dụng cho bảng "Thông tin thành viên" (trang Cài đặt). Người dùng muốn mở rộng nhưng chưa quyết định ở đâu — hỏi lại khi làm tiếp.
