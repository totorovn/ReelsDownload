# 🎬 Facebook Reels Downloader

Công cụ thu thập và tải video Reels từ Facebook profiles.

## ✨ Tính năng

- 🔐 **Đăng nhập thủ công** - Lưu cookies để sử dụng sau
- 🔍 **Thu thập Reels** - Tự động scroll và lấy tất cả link reels
- ⬇️ **Download videos** - Tải video về máy với yt-dlp
- 📁 **Quản lý theo Profile** - Lưu videos vào thư mục riêng
- 🎛️ **Tùy chỉnh Max Scrolls** - Điều chỉnh số lượng reels thu thập

## 📋 Yêu cầu

- Python 3.8+
- Google Chrome

## 🚀 Cài đặt

```bash
# Clone hoặc tải project
cd c:\000_SOFT\ReelsDownload

# Cài đặt dependencies
pip install -r requirements.txt
```

## 💻 Sử dụng

### Khởi động server

```bash
python app.py
```

Mở trình duyệt: **http://127.0.0.1:5000**

### Các bước sử dụng

#### 1️⃣ Đăng nhập Facebook
- Click **"Mở trình duyệt để đăng nhập"**
- Đăng nhập tài khoản Facebook trong cửa sổ mở ra
- Cookies sẽ tự động lưu

#### 2️⃣ Thu thập Reels
- Nhập URL profile Facebook (hỗ trợ 2 định dạng):
  - `https://www.facebook.com/username`
  - `https://www.facebook.com/profile.php?id=123456`
- Điều chỉnh **Max Scrolls** (default: 200)
- Click **"Thu thập"**

#### 3️⃣ Download Videos
- Click ⬇️ bên cạnh profile để download
- Hoặc click **"Download tất cả"**
- Videos lưu trong `downloads/<profile_id>/`

#### 4️⃣ Xem Videos
- Click **"Mở Folder"** để mở thư mục downloads

## 📁 Cấu trúc thư mục

```
ReelsDownload/
├── app.py              # Flask web server
├── reel_scraper.py     # Thu thập link reels
├── video_downloader.py # Download videos
├── cookie_manager.py   # Quản lý cookies
├── config.py           # Cấu hình
├── requirements.txt    # Dependencies
├── data/               # Dữ liệu (cookies, links)
│   ├── cookies.json
│   └── reels_links.json
├── downloads/          # Videos đã tải
│   └── <profile_id>/
├── templates/          # HTML templates
└── static/             # CSS, JS
```

## ⚙️ Cấu hình

Chỉnh sửa `config.py` để thay đổi:

| Tham số | Mô tả | Default |
|---------|-------|---------|
| `FLASK_PORT` | Port server | 5000 |
| `PAGE_LOAD_TIMEOUT` | Timeout load trang | 30s |
| `SCROLL_PAUSE_TIME` | Delay giữa mỗi scroll | 2s |

## 🔧 CLI Commands

```bash
# Khởi động web server
python main.py server

# Đăng nhập
python main.py login

# Thu thập reels từ profile
python main.py scrape <profile_url>

# Download tất cả reels
python main.py download

# Kiểm tra trạng thái
python main.py status
```

## ❓ FAQ

**Q: Bị lỗi "Please login first"?**
> Click nút đăng nhập và đăng nhập lại Facebook.

**Q: Không thu thập được nhiều reels?**
> Tăng giá trị Max Scrolls lên 500 hoặc cao hơn.

**Q: Videos download bị lỗi?**
> Kiểm tra kết nối mạng và đảm bảo đã cài yt-dlp.

## 📝 License

MIT License
