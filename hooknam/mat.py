"""Nhận diện mặt bằng InsightFace (buffalo_l: phát hiện + nhận dạng + hướng đầu)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

_APP = None


def lay_bo_nhan_dien():
    global _APP
    if _APP is None:
        from insightface.app import FaceAnalysis

        _APP = FaceAnalysis(
            name="buffalo_l",
            providers=["CUDAExecutionProvider", "CPUExecutionProvider"],
            allowed_modules=["detection", "recognition", "landmark_3d_68"],
        )
        _APP.prepare(ctx_id=0, det_size=(640, 640))
    return _APP


@dataclass
class KetQuaMat:
    co_mat: bool
    giong: float = 0.0          # cosine với mặt Nam
    yaw: float = 0.0
    pitch: float = 0.0
    ti_le_cao: float = 0.0      # chiều cao mặt / chiều cao khung
    do_sang: float = 0.0
    bbox: tuple | None = None
    vung_mieng: tuple | None = None  # x1,y1,x2,y2 quanh miệng
    embedding: np.ndarray | None = None
    det_score: float = 0.0


def _chuan_hoa(v: np.ndarray) -> np.ndarray:
    return v / (np.linalg.norm(v) + 1e-9)


def phan_tich(khung_bgr: np.ndarray, emb_nam: np.ndarray | None) -> KetQuaMat:
    """Trả về mặt giống Nam nhất trong khung (hoặc mặt to nhất nếu chưa có mẫu)."""
    app = lay_bo_nhan_dien()
    mats = app.get(khung_bgr)
    if not mats:
        return KetQuaMat(co_mat=False)
    h = khung_bgr.shape[0]

    def diem(m):
        if emb_nam is not None:
            return float(np.dot(_chuan_hoa(m.normed_embedding), emb_nam))
        x1, y1, x2, y2 = m.bbox
        return (y2 - y1) / h

    m = max(mats, key=diem)
    x1, y1, x2, y2 = [float(v) for v in m.bbox]
    giong = float(np.dot(_chuan_hoa(m.normed_embedding), emb_nam)) if emb_nam is not None else 0.0
    pitch, yaw, _roll = (float(v) for v in (m.pose if m.pose is not None else (0, 0, 0)))

    xa, ya, xb, yb = max(0, int(x1)), max(0, int(y1)), int(x2), int(y2)
    vung = khung_bgr[ya:yb, xa:xb]
    do_sang = float(vung.mean()) if vung.size else 0.0

    # 5 điểm kps: mắt trái, mắt phải, mũi, khoé miệng trái, khoé miệng phải
    vung_mieng = None
    if m.kps is not None and len(m.kps) >= 5:
        ml, mr = m.kps[3], m.kps[4]
        rong = abs(mr[0] - ml[0])
        cx, cy = (ml[0] + mr[0]) / 2, (ml[1] + mr[1]) / 2
        vung_mieng = (int(cx - rong), int(cy - rong * 0.6), int(cx + rong), int(cy + rong * 0.8))

    return KetQuaMat(
        co_mat=True,
        giong=giong,
        yaw=yaw,
        pitch=pitch,
        ti_le_cao=(y2 - y1) / h,
        do_sang=do_sang,
        bbox=(x1, y1, x2, y2),
        vung_mieng=vung_mieng,
        embedding=_chuan_hoa(np.asarray(m.normed_embedding, dtype=np.float32)),
        det_score=float(m.det_score),
    )


def cat_mieng_xam(khung_bgr: np.ndarray, vung: tuple | None, co=(48, 32)) -> np.ndarray | None:
    """Ảnh xám nhỏ vùng miệng để đo cử động (đang nói hay im)."""
    import cv2

    if vung is None:
        return None
    x1, y1, x2, y2 = vung
    H, W = khung_bgr.shape[:2]
    x1, y1, x2, y2 = max(0, x1), max(0, y1), min(W, x2), min(H, y2)
    if x2 - x1 < 8 or y2 - y1 < 8:
        return None
    g = cv2.cvtColor(khung_bgr[y1:y2, x1:x2], cv2.COLOR_BGR2GRAY)
    return cv2.resize(g, co).astype(np.float32)
