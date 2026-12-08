"""Pha 1: quét video gốc → tìm đoạn có mặt Nam nhìn máy, miệng rõ → cắt vào thư viện.

Video gốc CHỈ ĐỌC. Chạy lại nhiều lần được: video đã quét sẽ bỏ qua (theo đường dẫn + cỡ + ngày sửa).
"""
from __future__ import annotations

import hashlib
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .chung import doc_json, ghi_json, kiem_tra_khong_ghi_vao_nguon


# ---------- liệt kê ----------
def liet_ke_video(ch: dict) -> list[Path]:
    q = ch["quet"]
    duoi = {d.lower() for d in q["duoi_file"]}
    bo = [b.lower() for b in q["bo_qua_ten_chua"]]
    ds = []
    for p in Path(ch["nguon_video"]).rglob("*"):
        if not p.is_file() or p.suffix.lower() not in duoi:
            continue
        ten = str(p).lower().replace("\\", "/")
        if any(b in ten for b in bo):
            continue
        ds.append(p)
    return sorted(ds)


def dau_van_tay(p: Path) -> str:
    st = p.stat()
    return f"{p}|{st.st_size}|{int(st.st_mtime)}"


# ---------- tìm đoạn (logic thuần, có test) ----------
@dataclass
class Mau:
    t: float          # giây
    tot: bool         # khung đạt chuẩn
    giong: float = 0.0
    chuyen_dong_mieng: float = 0.0


def tim_doan(
    maus: list[Mau],
    ranh_canh: list[tuple[float, float]],
    min_s: float,
    max_s: float,
    cho_phep_hong: float,
) -> list[tuple[float, float]]:
    """Gom các khung tốt liên tiếp (trong cùng một cảnh, không qua điểm cắt) thành đoạn [min_s, max_s]."""
    if not maus:
        return []
    buoc = maus[1].t - maus[0].t if len(maus) > 1 else 0.25
    ket = []
    for (a, b) in ranh_canh:
        trong = [m for m in maus if a <= m.t < b]
        bat_dau, cuoi_tot, hong_tu = None, None, None
        for m in trong:
            if m.tot:
                if bat_dau is None:
                    bat_dau = m.t
                cuoi_tot, hong_tu = m.t, None
            elif bat_dau is not None:
                hong_tu = m.t if hong_tu is None else hong_tu
                if m.t - hong_tu >= cho_phep_hong:
                    ket += _chia(bat_dau, cuoi_tot + buoc, min_s, max_s)
                    bat_dau, cuoi_tot, hong_tu = None, None, None
        if bat_dau is not None:
            ket += _chia(bat_dau, min(cuoi_tot + buoc, b), min_s, max_s)
    return ket


def _chia(a: float, b: float, min_s: float, max_s: float) -> list[tuple[float, float]]:
    dai = b - a
    if dai < min_s:
        return []
    if dai <= max_s:
        return [(round(a, 2), round(b, 2))]
    n = int(np.ceil(dai / max_s))
    while n > 1 and dai / n < min_s:
        n -= 1
    buoc = dai / n
    return [(round(a + i * buoc, 2), round(a + (i + 1) * buoc, 2)) for i in range(n)]


# ---------- phân tích video ----------
def ranh_gioi_canh(p: Path, do_dai: float) -> list[tuple[float, float]]:
    try:
        from scenedetect import ContentDetector, detect

        canh = detect(str(p), ContentDetector(threshold=27.0))
        ds = [(s.get_seconds(), e.get_seconds()) for s, e in canh]
        return ds or [(0.0, do_dai)]
    except Exception as e:
        print(f"  [cảnh] không dò được điểm cắt ({e}) — coi cả video là một cảnh")
        return [(0.0, do_dai)]


def quet_mot_video(p: Path, ch: dict, emb_nam: np.ndarray) -> list[dict]:
    import cv2

    from .mat import cat_mieng_xam, phan_tich

    q = ch["quet"]
    cap = cv2.VideoCapture(str(p))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
    do_dai = n / fps if fps else 0
    if do_dai < q["do_dai_toi_thieu"]:
        cap.release()
        return []
    cach = max(1, int(round(fps / q["khung_hinh_moi_giay"])))

    maus: list[Mau] = []
    mieng_truoc = None
    i = 0
    while True:
        if i % cach == 0:
            ok, f = cap.read()
            if not ok:
                break
            kq = phan_tich(f, emb_nam)
            tot = (
                kq.co_mat
                and kq.giong >= q["do_giong_toi_thieu"]
                and abs(kq.yaw) <= q["lech_ngang_toi_da"]
                and abs(kq.pitch) <= q["cui_ngua_toi_da"]
                and kq.ti_le_cao >= q["mat_cao_toi_thieu"]
                and kq.do_sang >= q["do_sang_toi_thieu"]
                and kq.vung_mieng is not None
                and kq.det_score >= 0.6
            )
            mieng = cat_mieng_xam(f, kq.vung_mieng) if kq.co_mat else None
            cd = float(np.abs(mieng - mieng_truoc).mean()) if (mieng is not None and mieng_truoc is not None) else 0.0
            mieng_truoc = mieng
            maus.append(Mau(t=i / fps, tot=bool(tot), giong=kq.giong, chuyen_dong_mieng=cd))
        else:
            if not cap.grab():
                break
        i += 1
    cap.release()

    doan = tim_doan(
        maus, ranh_gioi_canh(p, do_dai), q["do_dai_toi_thieu"], q["do_dai_toi_da"], q["cho_phep_hong"]
    )
    ket = []
    for a, b in doan:
        trong = [m for m in maus if a <= m.t < b]
        giong_tb = float(np.mean([m.giong for m in trong])) if trong else 0.0
        cd_tb = float(np.mean([m.chuyen_dong_mieng for m in trong])) if trong else 0.0
        ket.append({
            "file_goc": str(p),
            "tu_giay": a,
            "den_giay": b,
            "do_dai": round(b - a, 2),
            "giong_tb": round(giong_tb, 3),
            "chuyen_dong_mieng": round(cd_tb, 2),
            "dang_noi": cd_tb >= 6.0,   # ngưỡng tạm, hiệu chỉnh sau khi xem kết quả thật
        })
    return ket


# ---------- xuất đoạn ----------
def ma_doan(file_goc: str, tu: float) -> str:
    return hashlib.sha1(f"{file_goc}|{tu:.2f}".encode()).hexdigest()[:10]


def xuat_doan(doan: dict, ch: dict) -> dict:
    """Cắt đoạn (mã hoá lại chất lượng cao, KHÔNG lọc màu/ánh sáng) + ảnh đại diện + xác định khung."""
    import cv2

    tv = ch["_dir"]["thu_vien"]
    kiem_tra_khong_ghi_vao_nguon(ch, tv)
    mid = ma_doan(doan["file_goc"], doan["tu_giay"])
    ra = tv / f"{mid}.mp4"
    anh = tv / f"{mid}.jpg"
    if not ra.exists():
        lenh = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-ss", f"{doan['tu_giay']:.3f}", "-i", doan["file_goc"], "-t", f"{doan['do_dai']:.3f}",
            "-map", "0:v:0", "-map", "0:a:0?",
            "-c:v", "libx264", "-crf", str(ch["xuat"]["crf"]), "-preset", ch["xuat"]["preset"],
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(ra),
        ]
        subprocess.run(lenh, check=True)
    cap = cv2.VideoCapture(str(ra))
    W, H = cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    cap.set(cv2.CAP_PROP_POS_MSEC, doan["do_dai"] * 500)
    ok, f = cap.read()
    cap.release()
    if ok:
        cv2.imwrite(str(anh), f)
    doan.update({
        "id": mid,
        "file": ra.name,
        "anh": anh.name,
        "khung": "9:16" if H > W else "16:9",
        "trang_thai": "cho_duyet",     # cho_duyet | giu | bo
        "nhan_boi_canh": "",           # AI mô tả sau (vd "đứng ven đường nhựa")
        "so_lan_da_dung": 0,
        "lan_dung_cuoi": None,
    })
    return doan


# ---------- chạy cả thư mục ----------
def quet_thu_muc(ch: dict, emb_nam: np.ndarray, gioi_han: int | None = None) -> dict:
    d = ch["_dir"]
    p_tv = d["thu_vien"] / "thu-vien.json"
    tv = doc_json(p_tv, {"doan": [], "da_quet": []})
    da_quet = set(tv["da_quet"])
    co_san = {x["id"] for x in tv["doan"]}

    videos = [v for v in liet_ke_video(ch) if dau_van_tay(v) not in da_quet]
    if gioi_han:
        videos = videos[:gioi_han]
    print(f"[quét] {len(videos)} video mới cần quét.")
    moi = 0
    for k, v in enumerate(videos, 1):
        print(f"[{k}/{len(videos)}] {v.name}")
        try:
            for doan in quet_mot_video(v, ch, emb_nam):
                doan = xuat_doan(doan, ch)
                if doan["id"] not in co_san:
                    tv["doan"].append(doan)
                    co_san.add(doan["id"])
                    moi += 1
        except Exception as e:
            print(f"  LỖI: {e} — bỏ qua video này, quét tiếp")
            continue
        tv["da_quet"].append(dau_van_tay(v))
        ghi_json(p_tv, tv)   # lưu sau mỗi video để dừng giữa chừng không mất
    tv["_moi_lan_nay"] = moi
    return tv
