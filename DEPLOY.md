# Hướng dẫn Public bản Python (0đ, tắt máy vẫn chạy 24/7)

Hệ thống chạy chung **Web Nhân sự & KPI (`/`)** và **Web Tuyển dụng (`/tuyen-dung/`)** trên cùng 1 backend Python FastAPI.

---

## Cách 1: Miễn phí 100% + Tắt máy vẫn chạy 24/7 (Render Free + Turso Free)
Không cần thẻ ngân hàng, dữ liệu lưu vĩnh viễn trên Turso SQLite Cloud.
*(Lưu ý nhỏ: nếu 15 phút không ai mở web, Render Free sẽ tạm ngủ — khi mở lại chỉ cần đợi 30–50 giây cho web tỉnh dậy, dữ liệu vẫn còn nguyên 100%.)*

### Bước 1: Đẩy code lên GitHub (miễn phí)
1. Vào https://github.com → đăng ký/đăng nhập.
2. Bấm dấu **+** góc phải → **New repository** → đặt tên ví dụ `auto-dong-nam-hr` → chọn **Private** → **Create repository**.
3. Trong trang repo vừa tạo, bấm **uploading an existing file**, kéo thả toàn bộ các file/thư mục bên trong `auto-dong-nam-hr` vào rồi bấm **Commit changes**.

### Bước 2: Tạo kho dữ liệu miễn phí trên Turso (0đ, không cần thẻ)
1. Vào https://turso.tech → đăng nhập bằng tài khoản GitHub vừa tạo (chọn gói **Starter Free**).
2. Bấm **Create Database** → đặt tên ví dụ `autodongnam` → chọn region gần nhất (ví dụ Singapore hoặc Tokyo) → **Create**.
3. Sau khi tạo xong, bấm nút **Create Token** (hoặc **Generate Token**, chọn *No Expiration* và *Read & Write*) để lấy 2 thông tin:
   - `TURSO_DATABASE_URL`: dòng dạng `libsql://autodongnam-....turso.io`
   - `TURSO_AUTH_TOKEN`: chuỗi ký tự dài

### Bước 3: Bật web trên Render (0đ, không cần thẻ)
1. Vào https://render.com → đăng nhập bằng GitHub.
2. Bấm **New +** → **Blueprint** → chọn repo `auto-dong-nam-hr` → **Connect**.
3. Render sẽ tự đọc file `render.yaml` và hỏi bạn điền 3 ô:
   - `TURSO_DATABASE_URL`: dán link `libsql://...` ở Bước 2
   - `TURSO_AUTH_TOKEN`: dán chuỗi token ở Bước 2
   - `HR_ACCESS_PASSWORD`: tự đặt 1 mật khẩu (ví dụ `AutoDongNam@2026`) để khóa web lại
4. Bấm **Deploy Blueprint**, đợi khoảng 2–3 phút là có link `https://auto-dong-nam-hr.onrender.com` dùng chung mãi mãi cho cả công ty!

---

## Cách 2: Lấy link nhanh từ máy Mac (Cloudflare Tunnel — 0đ, không cần tài khoản)
Nếu muốn chạy ngay từ máy Mac mà không cần tạo GitHub/Turso/Render:
1. Cài `cloudflared` (tải file `cloudflared-arm64.pkg` tại https://github.com/cloudflare/cloudflared/releases/latest và bấm đúp cài).
2. Chạy web trên Mac ([Mo_Web_Nhan_Su.command](Mo_Web_Nhan_Su.command)).
3. Mở Terminal, chạy:
   ```bash
   cloudflared tunnel --url http://127.0.0.1:8090
   ```
4. Gửi link `https://....trycloudflare.com` cho mọi người dùng (tắt máy Mac là link tạm tắt).
