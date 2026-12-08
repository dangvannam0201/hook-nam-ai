# PROGRESS — Hook Nam AI

## Đã xong (08/12/2026, phiên chat Claude)
- CLAUDE.md: mục tiêu, kiến trúc 4 pha, luật, danh sách 20 cảnh nên quay.
- Code Pha 1 (chưa chạy trên máy thật):
  - `hooknam/quet.py` — liệt kê video (bỏ flycam/action cam theo tên), dò điểm cắt cảnh (PySceneDetect), phân tích 4 khung/giây, gom đoạn 5–15s, cắt mp4 (CRF 16, không lọc màu), ảnh đại diện, `thu-vien.json`. Quét lại được (bỏ video đã quét), lưu sau mỗi video.
  - `hooknam/mat.py` — InsightFace buffalo_l: độ giống mặt Nam, yaw/pitch, cỡ mặt, độ sáng, vùng miệng (đo đang nói).
  - `hooknam/mat_mau.py` — tự tìm mặt Nam: lấy mẫu 40 video, gom cụm DBSCAN, cụm lớn nhất = Nam, lưu 8 ảnh để Nam xác nhận.
  - `hooknam/duyet.py` — trang duyệt (Flask, kiểu iOS, sáng/tối/tự động, 3 cột trên điện thoại): mặt mẫu + "Đúng là tôi", lọc Chờ/Giữ/Bỏ, xem video, Giữ/Bỏ, Giữ tất cả.
  - `chay.py` — lệnh `pha1`, `pha1 --thu N`, `duyet`, `mat-mau`; báo Telegram có link + số liệu.
  - `tests/test_pha1.py` — 9 test (chia đoạn, chặn ghi vào nguồn, cắt video, trang duyệt) — **đều qua** trên Linux.

## Việc tiếp theo (Claude Code trên PC Windows)
1. Cài theo `docs/CAI-DAT.md`, chạy `pytest`.
2. `python chay.py pha1 --thu 3` → xem các đoạn ra, **hiệu chỉnh ngưỡng** trong `config.yaml` (do_giong_toi_thieu, lech_ngang_toi_da, mat_cao_toi_thieu) và ngưỡng `dang_noi` (6.0, tạm) trong `quet.py` theo video thật. Kiểm tra video quay dọc trên điện thoại có bị xoay sai không.
3. Kiểm tra tên thư mục flycam/action cam thật trong `D:\VIDEO REVIEW BDS` → cập nhật `bo_qua_ten_chua`.
4. Chạy toàn bộ → gửi Telegram → Nam duyệt.
5. Thêm bước AI đặt `nhan_boi_canh` cho từng đoạn (xem ảnh đại diện, mô tả ngắn: "đứng ven đường nhựa", "ngồi trên xe máy"…).
6. Kiểm tra thêm: miệng bị che (tay, micro) và chữ đè mặt — hiện mới lọc qua det_score/độ sáng, cần bổ sung nếu kết quả thật còn lọt.
7. Sang Pha 2 (CLAUDE.md mục 4).

## Ghi chú
- GitHub repo chưa tạo được từ phiên chat (quyền phiên bị giới hạn) — Nam tạo repo trống `hook-nam-ai`, phiên chat đẩy code lên.
