# Cài đặt trên PC Windows (RTX 3060 12GB)

Claude Code trên PC tự làm các bước này; ghi ra để phiên nào cũng làm giống nhau.

1. Có sẵn: Python 3.10 (bản 64-bit), Git, FFmpeg (thêm vào PATH), driver NVIDIA mới.
2. Trong thư mục repo:
   ```powershell
   py -3.10 -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
   - Nếu `insightface` báo lỗi biên dịch: cài "Microsoft C++ Build Tools" hoặc dùng bản wheel dựng sẵn cho Python 3.10.
   - Kiểm tra GPU: `python -c "import onnxruntime as o; print(o.get_available_providers())"` phải có `CUDAExecutionProvider`.
3. Telegram (đặt một lần, không ghi vào file):
   ```powershell
   setx HOOKNAM_TG_TOKEN "<token bot>"
   setx HOOKNAM_TG_CHAT "<chat id của Nam>"
   ```
   Dùng lại bot "Văn phòng Nam Review" nếu tiện.
4. Chạy:
   ```powershell
   python chay.py pha1 --thu 3   # thử 3 video trước, xem kết quả
   python chay.py pha1           # quét toàn bộ D:\VIDEO REVIEW BDS
   python chay.py duyet          # trang duyệt http://<IP-PC>:8765
   ```
5. Cho trang duyệt chạy nền khi bật máy: tạo Task Scheduler "Hook Nam - duyet" chạy `python chay.py duyet` lúc đăng nhập. Mở cổng 8765 trong Windows Firewall (chỉ mạng Private).

Lần đầu chạy, InsightFace tự tải model `buffalo_l` (~300MB) vào `%USERPROFILE%\.insightface`.
