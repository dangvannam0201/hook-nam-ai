"""Tự tìm mặt Nam: lấy mặt to, nhìn thẳng từ nhiều video, gom cụm — cụm lớn nhất là Nam.

Kết quả:
  anh-mat-mau/nam_embedding.npy   — vector mặt trung bình (dùng để lọc cảnh)
  anh-mat-mau/ung-vien/*.jpg      — 8 ảnh mặt để Nam xác nhận trên trang duyệt
  anh-mat-mau/trang-thai.json     — {"da_duyet": false, ...}
"""
from __future__ import annotations

import random
from pathlib import Path

import cv2
import numpy as np

from .chung import doc_json, ghi_json
from .mat import phan_tich
from .quet import liet_ke_video


def tao_mat_mau(ch: dict, so_video: int = 40, khung_moi_video: int = 8) -> Path:
    d = ch["_dir"]
    videos = liet_ke_video(ch)
    if not videos:
        raise RuntimeError(f"Không thấy video nào trong {ch['nguon_video']}")
    random.seed(7)
    mau = random.sample(videos, min(so_video, len(videos)))

    embs, anh = [], []
    for v in mau:
        cap = cv2.VideoCapture(str(v))
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
        if n <= 0:
            cap.release()
            continue
        for i in np.linspace(n * 0.1, n * 0.9, khung_moi_video).astype(int):
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
            ok, f = cap.read()
            if not ok:
                continue
            kq = phan_tich(f, None)
            if kq.co_mat and kq.ti_le_cao >= 0.15 and abs(kq.yaw) < 20 and abs(kq.pitch) < 20:
                embs.append(kq.embedding)
                x1, y1, x2, y2 = (int(t) for t in kq.bbox)
                pad = int((y2 - y1) * 0.3)
                anh.append(f[max(0, y1 - pad):y2 + pad, max(0, x1 - pad):x2 + pad].copy())
        cap.release()

    if len(embs) < 5:
        raise RuntimeError("Tìm được quá ít mặt rõ để làm mẫu — cần Nam gửi 3–5 ảnh mặt.")

    from sklearn.cluster import DBSCAN

    X = np.stack(embs)
    nhan = DBSCAN(eps=0.5, min_samples=3, metric="cosine").fit_predict(X)
    cum = [c for c in set(nhan) if c != -1]
    if not cum:
        raise RuntimeError("Không gom được cụm mặt — cần Nam gửi ảnh mặt mẫu.")
    lon_nhat = max(cum, key=lambda c: (nhan == c).sum())
    idx = np.where(nhan == lon_nhat)[0]
    tb = X[idx].mean(axis=0)
    tb = tb / np.linalg.norm(tb)

    np.save(d["anh_mau"] / "nam_embedding.npy", tb.astype(np.float32))
    for f in d["ung_vien_mau"].glob("*.jpg"):
        f.unlink()
    gan_nhat = sorted(idx, key=lambda i: -float(np.dot(X[i], tb)))[:8]
    for k, i in enumerate(gan_nhat):
        cv2.imwrite(str(d["ung_vien_mau"] / f"mat_{k + 1}.jpg"), anh[i])

    tt = doc_json(d["anh_mau"] / "trang-thai.json", {})
    tt.update({"da_duyet": False, "so_mat_cum": int(len(idx)), "tong_mat": int(len(embs))})
    ghi_json(d["anh_mau"] / "trang-thai.json", tt)
    print(f"[mặt mẫu] Cụm Nam: {len(idx)}/{len(embs)} mặt. Đã lưu 8 ảnh để duyệt.")
    return d["anh_mau"] / "nam_embedding.npy"


def doc_mat_mau(ch: dict) -> np.ndarray | None:
    p = ch["_dir"]["anh_mau"] / "nam_embedding.npy"
    return np.load(p) if p.exists() else None
