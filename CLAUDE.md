# CLAUDE.md — Hook Nam AI (repo `hook-nam-ai`)

> File bàn giao. Phiên Claude Code mới: đọc hết file này + `PROGRESS.md` rồi làm tiếp, không hỏi lại những gì đã ghi ở đây.
> Chủ dự án: Nam Đặng (không biết code). Trả lời bằng **tiếng Việt**. AI tự làm, tự test, tự sửa, tự review tối đa; chỉ hỏi khi thật sự không tự làm được (gửi yêu cầu duyệt qua Telegram).

## 1. Mục tiêu

Tự động tạo **đoạn hook 3–6 giây ở đầu mỗi video bản đồ BĐS** (BDS Studio), trong đó **chính Nam xuất hiện nói câu hook**. Video phải giống quay thật 100%, mỗi video ở một vị trí/tư thế khác nhau.

- **Hướng đã chốt (08/12/2026): miễn phí + giống nhất.** Không dùng AI vẽ mặt. Dùng **cảnh quay thật của Nam** làm nền, AI chỉ **sửa khẩu hình miệng** theo câu hook mới, đọc bằng **giọng clone "Nam Đặng"**.
- Không dùng dịch vụ trả phí. Mọi model chạy trên máy nhà.

## 2. Máy & dữ liệu

| Máy | Vai trò |
|---|---|
| PC Windows (i5-13500, 64GB RAM, **RTX 3060 12GB**) | Worker GPU: quét cảnh, khớp môi |
| Mac mini (24/7) | Dịch vụ giọng clone "Nam Đặng" (model tron50, có MCP endpoint, repo `giong-clone`), BDS Studio tự động, bot Telegram |
| Cloud Claude Code | Viết code, đẩy GitHub |

- **Nguồn video gốc:** `D:\VIDEO REVIEW BDS` → **CHỈ ĐỌC. Tuyệt đối không sửa/xoá/đổi tên/di chuyển file trong đó.**
- **Thư mục làm việc (đề xuất):** `D:\HOOK-NAM\`
  - `thu-vien-canh\` — các đoạn cảnh nền đã cắt (mp4) + `thu-vien.json`
  - `anh-mat-mau\` — 3–5 ảnh mặt Nam để nhận diện (Nam duyệt)
  - `ket-qua\<ma-tin>\` — hook đã khớp môi, các phiên bản v1, v2…
  - `tam\` — file tạm, tự dọn
- Không đưa video/model lên GitHub (thêm vào `.gitignore`).
- Nguồn dự phòng: tải video của chính kênh TikTok @namdang0201 (yt-dlp, bản không logo) — chỉ dùng khi thư viện thiếu cảnh; đoạn có chữ đè lên mặt bị loại.

## 3. Công cụ (đã kiểm tra 08/12/2026)

- **Khớp môi chính: MuseTalk 1.5** (Tencent, giấy phép MIT, miễn phí, chạy tốt trên RTX 3060 12GB, nhanh gần thời gian thực). Repo: github.com/TMElyralab/MuseTalk
- **Khớp môi chất lượng cao để so sánh: LatentSync 1.5** (ByteDance, Apache-2.0, cần ≥ 8GB VRAM). **Không dùng bản 1.6** (cần 18GB, không chạy được trên 3060).
- Pha 2 chạy **cả hai trên cùng 3 đoạn mẫu**, tự chấm điểm (độ khớp môi bằng SyncNet, độ nét vùng miệng, độ giống mặt), gửi Nam so sánh rồi chốt mặc định.
- Nhận diện mặt: InsightFace (hoặc tương đương), so với `anh-mat-mau` để chỉ lấy đúng mặt Nam (trong cảnh có khách, chủ đất…).
- Hướng mặt / miệng: MediaPipe Face Mesh.
- Cắt, ghép: FFmpeg. Môi trường: Python 3.10, CUDA, chạy trên Windows (ghi rõ lệnh cài trong `docs/CAI-DAT.md`).

## 4. Quy trình

### Pha 1 — Quét & lập thư viện cảnh nền (làm trước)
1. Quét toàn bộ `D:\VIDEO REVIEW BDS` (đệ quy). Bỏ qua flycam/action cam (không có mặt Nam).
2. Tìm đoạn đạt chuẩn, dài **5–15 giây**, liền mạch (không cắt cảnh giữa đoạn):
   - Đúng mặt Nam (độ giống ≥ ngưỡng, tự hiệu chỉnh).
   - Mặt nhìn gần thẳng máy (lệch trái/phải ≤ ~25°, cúi/ngửa ≤ ~20°), mặt cao ≥ ~15% khung hình.
   - Miệng rõ, không bị tay/micro/vật che, đủ sáng.
   - Không có chữ/phụ đề đè lên mặt.
   - Ưu tiên đoạn Nam **đang nói** (cử động đầu, tay tự nhiên). Đoạn im lặng nhìn máy cũng giữ, gắn nhãn riêng.
3. Mỗi đoạn: cắt ra mp4 (giữ nguyên chất lượng, **không chỉnh màu/ánh sáng**), làm ảnh đại diện, ghi vào `thu-vien.json`:
   `id, file_goc, tu_giay, den_giay, do_dai, khung (9:16/16:9), diem_chat_luong, nhan_boi_canh` (ví dụ "đứng ven đường nhựa", "ngồi trên xe máy", "trong vườn cà phê" — AI tự mô tả từ ảnh đại diện), `so_lan_da_dung, lan_dung_cuoi`.
4. Làm trang duyệt thư viện (web nội bộ, chạy được trên điện thoại, kiểu iOS mới, sáng/tối/tự động, gọn một màn hình): lưới ảnh đại diện, bấm xem, nút **Giữ / Bỏ**. Báo Nam qua Telegram kèm link trang duyệt và số liệu cụ thể.
5. Báo cáo: tổng số đoạn đạt chuẩn, phân bổ theo bối cảnh; nếu < 15 đoạn hoặc thiếu đa dạng → đề xuất danh sách cảnh nên quay thêm (mục 7).

### Pha 2 — Máy khớp môi
1. Cài MuseTalk 1.5 + LatentSync 1.5 trên PC, chạy thử, so sánh (mục 3).
2. Hàm chính: `tao_hook(ma_tin, cau_hook_text) → file mp4`
   - Gọi dịch vụ giọng "Nam Đặng" trên Mac mini (tốc độ 1.2x như video bản đồ). Nếu không gọi được → giọng dự phòng `vi-VN-NamMinhNeural`.
   - Chọn cảnh nền: đã duyệt, dài ≥ độ dài audio + 0,5s, **ưu tiên cảnh lâu chưa dùng nhất / bối cảnh khác video trước** → mỗi video một vị trí, một tư thế.
   - Khớp môi → ghép audio → xuất 9:16 (nếu nguồn 16:9 thì cắt khung theo mặt, mặt nằm trong vùng an toàn TikTok).
3. Tự kiểm tra trước khi báo: điểm khớp môi đạt ngưỡng, mặt vẫn giống Nam, không nhòe răng/môi, chụp 4–6 khung hình tự xem. Không đạt → tự thử cảnh nền khác (tối đa 3 lần) rồi mới báo lỗi kèm lý do.

### Pha 3 — Ghép vào BDS Studio
- BDS Studio nhận file hook làm **lớp video thường, chỉnh được** (không vẽ bằng code mẫu), đặt ở đầu video, rồi mới vào bản đồ.
- Câu hook do BDS Studio/kịch bản tạo theo luật của Nam (mục 6). Lời nói phải khớp đúng chữ hook và phụ đề trên màn hình.
- Chữ hook/phụ đề **không được che mặt/miệng Nam**.
- Phần sửa BDS Studio làm trong repo BDS Studio, ghi chú lại ở `PROGRESS.md` của cả hai repo.

### Pha 4 — Tự động hoàn toàn
- Hàng đợi việc: BDS Studio (Mac mini) tạo việc `{ma_tin, cau_hook}` → worker trên PC nhận, làm, trả file → BDS Studio chèn vào video.
- Cách lưu hàng đợi: Claude Code **đề xuất** (ví dụ thư mục chia sẻ mạng nhà, hoặc bảng Supabase **riêng**, không dùng chung Supabase của app môi giới), Nam duyệt rồi mới làm.
- PC tắt/bận → việc chờ, báo Telegram. Thư viện sắp cạn cảnh chưa dùng → báo Telegram kèm gợi ý cảnh cần quay.
- Mọi báo cáo Telegram phải có **link xem/duyệt + chi tiết cụ thể** (mã tin, cảnh nền đã dùng, độ dài, điểm khớp môi), không gửi tiêu đề trống.

## 5. Ràng buộc bắt buộc
- Không chỉnh màu/ánh sáng cảnh của Nam (Nam tự làm màu).
- Không dùng lại cùng một cảnh nền 2 lần trong một video; giữa các video thì xoay vòng, tránh lặp gần nhau.
- Không nói/hiện số điện thoại trong video.
- Video đăng TikTok: bật nhãn "nội dung do AI tạo" — **không** xoá dấu/nhãn AI.
- Mỗi thay đổi lớn: cập nhật `PROGRESS.md` (đã xong / đang dở / việc tiếp theo) để phiên mới làm tiếp được ngay.

## 6. Luật câu hook (lấy từ luật BDS Studio của Nam)
- Từ khoá hook là **danh từ**: con số, tên đường, địa danh, kích thước, mức giảm giá.
- Viết thành một cụm câu, ví dụ: "4 tỷ 300 triệu cho lô đất 5x28,5m mặt tiền Trần Hưng Đạo" — từ khoá in to, từ nối in nhỏ.
- Không câu cảm thán giật tít; không lặp thông tin.
- Số thập phân đọc là "phẩy": "28 phẩy 5 mét", "1 phẩy 2 km".
- Giá đất/nhà theo mét ngang, rẫy theo sào.

## 7. Danh sách cảnh nên quay thêm (nếu thư viện thiếu)
Mỗi cảnh 10–15 giây, nhìn thẳng máy, nói tự nhiên một câu bất kỳ, áo thương hiệu, điện thoại dựng dọc, không đeo kính râm, không che miệng.
1. Đứng giữa lô đất trống, phía sau là đường
2. Đứng cạnh cột mốc ranh đất
3. Ngồi trên xe máy dựng ven QL26
4. Ngồi trong ô tô (ghế lái), quay qua máy
5. Đứng trong vườn cà phê
6. Đứng trong vườn sầu riêng
7. Đứng trước cổng nhà phố
8. Ngồi bàn quán cà phê ven đường
9. Ngồi trên ghế đá / bậc thềm
10. Đứng ở ngã 3 Phước An (thấy giao lộ)
11. Đứng gần chợ Phước An
12. Đi bộ chậm về phía máy trên đường đất
13. Đứng cầm sổ đất (không quay rõ chữ trên sổ)
14. Đứng chỉ tay về phía lô đất
15. Ngồi bàn làm việc, sau lưng là bản đồ/màn hình
16. Đứng ven hồ Tân An
17. Đứng trên đường bê tông trong hẻm
18. Góc nghiêng 3/4 trái, đứng ngoài trời
19. Góc nghiêng 3/4 phải, đứng ngoài trời
20. Buổi chiều nắng nghiêng (ánh sáng ấm)

## 8. Thứ tự việc
1. Pha 1 — quét, thư viện, trang duyệt → Nam duyệt
2. Pha 2 — cài, so sánh MuseTalk/LatentSync → Nam chọn
3. Làm thử 3 hook cho 3 mã tin thật → Nam duyệt
4. Pha 3 — ghép BDS Studio
5. Pha 4 — tự động + Telegram
