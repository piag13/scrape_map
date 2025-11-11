## Google Maps Scraper (Playwright, BeautifulSoup)

Thu thập nhanh địa chỉ và rating từ kết quả tìm kiếm Google Maps cho danh sách từ khóa định sẵn. Script chạy Chromium bằng Playwright, phân tích HTML với BeautifulSoup và in kết quả ra terminal.

### Yêu cầu
- Python 3.9+ (khuyến nghị 3.10 hoặc 3.11)
- Hệ điều hành: Windows/macOS/Linux
- Internet ổn định, có thể cần tắt VPN/Proxy khi bị Google chặn

### Cài đặt

#### 1) Tạo và kích hoạt virtualenv (khuyến nghị)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

#### 2) Cài dependencies Python

```powershell
pip install -r requirements.txt
```

**File `requirements.txt`:**
```
playwright==1.40.0
beautifulsoup4==4.12.0
lxml==4.9.3
```

#### 3) Cài đặt browser cho Playwright (Chromium)

```powershell
python -m playwright install chromium
```

Nếu bạn đang ở Linux/CI, có thể cần thêm:

```powershell
python -m playwright install-deps chromium
```

### Cấu hình

Sửa file `__init__.py`:
- `KEYWORDS`: Danh sách từ khóa cần tìm.
- `RESULTS_PER_KEYWORD`: Số kết quả tối đa lấy cho mỗi từ khóa (mặc định 5).
- `HEADLESS`: `True` chạy ẩn, `False` mở cửa sổ trình duyệt để quan sát.

Ví dụ trong `__init__.py`:

```python
KEYWORDS = [
    "cà phê Hà Nội",
    "nhà hàng quận 1",
    "spa TP.HCM",
    "trà sữa Đà Nẵng",
    "gym Hà Nội",
    "tiệm bánh Cần Thơ",
    "quán ăn vặt Nha Trang",
]

RESULTS_PER_KEYWORD = 5  # Mỗi keyword lấy 5 địa điểm
HEADLESS = True          # True = chạy ẩn, False = hiện cửa sổ trình duyệt
```

### Chạy

```powershell
python run.py
```

Trong quá trình chạy:
- Script truy cập Google Maps cho từng từ khóa và cuộn để tải kết quả.
- Trích xuất nhanh địa chỉ và rating từ ô kết quả (không vào trang chi tiết) để tăng tốc.
- In ra terminal theo dạng: `[keyword] <địa chỉ> | <rating>★`.

**Output mẫu:**
```
============================================================
🔍 cà phê Hà Nội (5 địa điểm)
============================================================
📊 Tìm thấy 24 kết quả
  ✓ 52 Hàng Buồm, Hoàn Kiếm, Hà Nội | 4.5⭐
  ✓ 130 Nguyễn Huệ, Hoàn Kiếm, Hà Nội | 4.3⭐
  ✓ 15 Tràng Tiền, Hoàn Kiếm, Hà Nội | 4.6⭐
  ✓ 82 Mã Mây, Hoàn Kiếm, Hà Nội | 4.2⭐
  ✓ 96 Hàng Gai, Hoàn Kiếm, Hà Nội | 4.4⭐
✅ Lấy 5/5

💾 Lưu 15 kết quả → results.json
```

Ghi log ra file (tùy chọn):

```powershell
python run.py *> output.log
```

Lưu ý: Script tự động lưu kết quả vào file `results.json`. Dữ liệu nằm trong biến `extractor.results` nếu bạn muốn mở rộng để xuất CSV hoặc định dạng khác.

### Lỗi thường gặp và cách xử lý

| Lỗi | Nguyên nhân | Giải pháp |
|-----|-----------|----------|
| **Playwright browser không cài đặt** | Chưa chạy `playwright install` | Chạy `python -m playwright install chromium` |
| **Bị yêu cầu đồng ý cookie** | Script không nhấn được nút "Đồng ý" | Chạy `HEADLESS=False` để thao tác thủ công, hoặc chờ vài giây |
| **Trang trống hoặc ít kết quả** | Keyword không hợp lệ hoặc Google chưa load đủ | Thử từ khóa cụ thể hơn, tăng `SCROLL_COUNT` hoặc `PAGE_LOAD_DELAY` |
| **Google chặn tạm thời** | Scrape quá nhanh | Chờ vài phút, đổi IP, hoặc tăng `REQUEST_DELAY` |
| **"Timeout waiting for selector"** | Element không tìm thấy | Kiểm tra F12 xem selector có đúng không, cập nhật `RATING_SEL` hoặc `ADDRESS_SEL` |
| **Không tìm thấy Chromium** | Playwright chưa được cài đúng môi trường | Đảm bảo virtualenv đang hoạt động, chạy lại `playwright install chromium` |
| **Dữ liệu bị cắt ngắn hoặc sai** | Logic làm sạch quá aggressive | Kiểm tra `_clean_address()`, mở DevTools (F12) xem HTML thực tế |

### Cấu trúc dự án

```
d:\TIN_UNG_DUNG\
├── run.py              # Logic chính (class GoogleMapsExtractor)
├── __init__.py         # Cấu hình keywords, HEADLESS, RESULTS_PER_KEYWORD
├── requirements.txt    # Danh sách thư viện
├── results.json        # Output kết quả (auto-generated)
└── README.md  # File này
```

### Giải thích Playwright & BeautifulSoup

#### Playwright - Tự động hóa trình duyệt

**Playwright** mở trình duyệt Chromium thực để tự động hóa các thao tác:

**Ưu điểm so với Selenium:**
- Nhanh hơn (parallel execution, single connection)
- Support Async/Await
- Headless mode tốt hơn
- Xử lý timeouts tự động

#### BeautifulSoup - Phân tích HTML

**BeautifulSoup** parse HTML string thành object Python để trích dữ liệu:

### Gợi ý mở rộng

- **Lưu CSV**: Thêm phương thức `save_csv()` sử dụng module `csv`
- **Thêm proxy**: Dùng `browser.new_context(proxy={"server": "http://proxy:port"})`
- **Rotating User-Agent**: Thêm `user_agent` khi tạo page
- **Mở rộng trường dữ liệu**: Trích số điện thoại, giờ mở cửa, website
- **Retry logic**: Thêm vòng lặp retry nếu tìm kiếm thất bại
- **Parallel scraping**: Sử dụng `asyncio` với Playwright async API

### Giấy phép & Lưu ý

Chỉ sử dụng cho mục đích hợp pháp và tuân thủ điều khoản của Google Maps. Bạn chịu trách nhiệm cho việc sử dụng công cụ này.

**Lưu ý:**
- Đừng scrape quá nhanh để tránh bị chặn
- Thêm delay giữa các request
- Tôn trọng robots.txt của Google
