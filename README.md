# 🎬 Facebook Reels Downloader

Công cụ thu thập và tải video Reels từ Facebook profiles.

**🌐 Website:** [webmienphi.site](https://webmienphi.site)

---

## ✨ Tính năng

- 🔐 **Đăng nhập thủ công** - Lưu cookies để sử dụng sau
- 🔍 **Thu thập Reels** - Tự động scroll và lấy tất cả link reels
- ⬇️ **Download videos** - Tải video về máy với yt-dlp
- 📁 **Quản lý theo Profile** - Lưu videos vào thư mục riêng
- 🎛️ **Tùy chỉnh Max Scrolls** - Điều chỉnh số lượng reels thu thập
- ⚡ **Realtime Progress** - Theo dõi tiến độ realtime qua WebSocket

---

## 📋 Yêu cầu hệ thống

- Python 3.8+
- Google Chrome (phiên bản mới nhất)
- Kết nối Internet

---

## 🚀 Cài đặt

### Bước 1: Clone repository

```bash
git clone https://github.com/totorovn/ReelsDownload.git
cd ReelsDownload
```

### Bước 2: Tạo Virtual Environment (khuyến nghị)

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/macOS
python3 -m venv venv
source venv/bin/activate
```

### Bước 3: Cài đặt dependencies

```bash
pip install -r requirements.txt
```

### Bước 4: Chạy ứng dụng

```bash
python app.py
```

Mở trình duyệt: **http://127.0.0.1:5000**

---

## 💻 Hướng dẫn sử dụng

### 1️⃣ Đăng nhập Facebook
- Click **"Mở trình duyệt để đăng nhập"**
- Đăng nhập tài khoản Facebook trong cửa sổ Chrome mở ra
- Cookies sẽ tự động lưu sau khi đăng nhập thành công

### 2️⃣ Thu thập Reels
- Nhập URL profile Facebook (hỗ trợ 2 định dạng):
  - `https://www.facebook.com/username`
  - `https://www.facebook.com/profile.php?id=123456`
- Điều chỉnh **Max Scrolls** (mặc định: 200)
- Click **"Thu thập"** và đợi quá trình hoàn tất

### 3️⃣ Download Videos
- Click ⬇️ bên cạnh profile để download reels của profile đó
- Hoặc click **"Download tất cả"** để tải tất cả
- Videos được lưu trong thư mục `downloads/<profile_id>/`

### 4️⃣ Xem Videos
- Click **"Mở Folder"** để mở thư mục downloads trong File Explorer

---

## 📁 Cấu trúc dự án

```
ReelsDownload/
├── app.py              # Flask web server + API
├── reel_scraper.py     # Thu thập link reels bằng Selenium
├── video_downloader.py # Download videos bằng yt-dlp
├── cookie_manager.py   # Quản lý cookies Facebook
├── config.py           # Cấu hình ứng dụng
├── main.py             # CLI interface
├── requirements.txt    # Python dependencies
├── data/               # Dữ liệu runtime (cookies, links)
├── downloads/          # Videos đã tải
├── templates/          # HTML templates
└── static/             # CSS, JS, images
```

---

## ⚙️ Cấu hình

Chỉnh sửa `config.py` để thay đổi các thiết lập:

| Tham số | Mô tả | Mặc định |
|---------|-------|----------|
| `FLASK_HOST` | IP địa chỉ server | 127.0.0.1 |
| `FLASK_PORT` | Port server | 5000 |
| `PAGE_LOAD_TIMEOUT` | Timeout load trang (giây) | 30 |
| `SCROLL_PAUSE_TIME` | Delay giữa mỗi scroll (giây) | 2 |
| `MAX_CONCURRENT_DOWNLOADS` | Số download đồng thời | 3 |

---

## 🔧 CLI Commands

```bash
# Khởi động web server
python main.py server

# Đăng nhập Facebook
python main.py login

# Thu thập reels từ profile
python main.py scrape <profile_url>

# Download tất cả reels đã thu thập
python main.py download

# Kiểm tra trạng thái
python main.py status
```

---

## ❓ Xử lý lỗi thường gặp

| Lỗi | Giải pháp |
|-----|-----------|
| "Please login first" | Click nút đăng nhập và đăng nhập lại Facebook |
| Không thu thập được nhiều reels | Tăng giá trị Max Scrolls lên 500+ |
| Videos download bị lỗi | Kiểm tra kết nối mạng, cập nhật yt-dlp: `pip install -U yt-dlp` |
| Chrome không mở được | Cài đặt Google Chrome mới nhất |

---

## 📝 License

MIT License - Xem file [LICENSE](LICENSE) để biết thêm chi tiết.

---

## 👨‍💻 Tác giả

**Website:** [webmienphi.site](https://webmienphi.site)

**Repository:** [github.com/totorovn/ReelsDownload](https://github.com/totorovn/ReelsDownload)
