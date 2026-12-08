"""Lệnh chạy Hook Nam AI.

  python chay.py pha1            # tự tìm mặt mẫu (nếu chưa có) → quét toàn bộ → báo Telegram
  python chay.py pha1 --thu 3    # chạy thử trên 3 video đầu
  python chay.py duyet           # mở trang duyệt  http://<IP-PC>:8765
  python chay.py mat-mau         # làm lại mặt mẫu
"""
from __future__ import annotations

import argparse
import sys
import time

from hooknam.chung import doc_cau_hinh, gui_telegram, ip_lan


def pha1(ch: dict, thu: int | None) -> None:
    from hooknam.mat_mau import doc_mat_mau, tao_mat_mau
    from hooknam.quet import quet_thu_muc

    t0 = time.time()
    emb = doc_mat_mau(ch)
    if emb is None:
        tao_mat_mau(ch)
        emb = doc_mat_mau(ch)

    tv = quet_thu_muc(ch, emb, gioi_han=thu)
    ds = tv["doan"]
    giu = [x for x in ds if x["trang_thai"] != "bo"]
    dang_noi = sum(1 for x in giu if x.get("dang_noi"))
    doc = sum(1 for x in giu if x.get("khung") == "9:16")
    phut = (time.time() - t0) / 60
    link = f"http://{ip_lan()}:{ch['duyet']['cong']}"

    bao = (
        "🎬 Hook Nam AI — Pha 1 xong\n"
        f"• Đoạn mới lần này: {tv.get('_moi_lan_nay', 0)}\n"
        f"• Tổng thư viện: {len(ds)} đoạn ({doc} dọc 9:16, {dang_noi} đoạn đang nói)\n"
        f"• Video đã quét: {len(tv['da_quet'])} · thời gian {phut:.0f} phút\n"
        f"• Nguồn: {ch['nguon_video']}\n"
        f"👉 Duyệt Giữ/Bỏ (mạng nhà): {link}\n"
        "   (PC phải đang chạy: python chay.py duyet)"
    )
    if len(giu) < 15:
        bao += "\n⚠️ Ít hơn 15 đoạn đạt chuẩn — xem danh sách cảnh nên quay thêm ở CLAUDE.md mục 7."
    print(bao)
    gui_telegram(ch, bao)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Hook Nam AI")
    ap.add_argument("lenh", choices=["pha1", "duyet", "mat-mau"])
    ap.add_argument("--thu", type=int, default=None, help="chỉ quét N video (chạy thử)")
    ap.add_argument("--config", default=None)
    a = ap.parse_args(argv)
    ch = doc_cau_hinh(a.config)

    if a.lenh == "pha1":
        pha1(ch, a.thu)
    elif a.lenh == "mat-mau":
        from hooknam.mat_mau import tao_mat_mau

        tao_mat_mau(ch)
    elif a.lenh == "duyet":
        from hooknam.duyet import tao_app

        cong = ch["duyet"]["cong"]
        print(f"Trang duyệt: http://{ip_lan()}:{cong}  (Ctrl+C để tắt)")
        tao_app(ch).run(host="0.0.0.0", port=cong, threaded=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
