"""Test các phần không cần GPU: chia đoạn, chặn ghi vào nguồn, cắt video, trang duyệt."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from hooknam.chung import doc_cau_hinh, kiem_tra_khong_ghi_vao_nguon
from hooknam.quet import Mau, _chia, liet_ke_video, tim_doan, xuat_doan


def mau_tu(chuoi: str, buoc=0.25):
    return [Mau(t=i * buoc, tot=(c == "1")) for i, c in enumerate(chuoi)]


def test_doan_lien_mach_7s():
    maus = mau_tu("1" * 28)  # 7 giây tốt
    assert tim_doan(maus, [(0, 7)], 5, 15, 0.5) == [(0.0, 7.0)]


def test_doan_ngan_bi_loai():
    assert tim_doan(mau_tu("1" * 12), [(0, 3)], 5, 15, 0.5) == []


def test_hong_ngan_van_noi_lien():
    # 3s tốt, 0.25s xấu, 3s tốt → vẫn 1 đoạn
    maus = mau_tu("1" * 12 + "0" + "1" * 12)
    assert tim_doan(maus, [(0, 7)], 5, 15, 0.5) == [(0.0, 6.25)]


def test_hong_dai_tach_doan():
    maus = mau_tu("1" * 24 + "0" * 4 + "1" * 24)
    assert tim_doan(maus, [(0, 20)], 5, 15, 0.5) == [(0.0, 6.0), (7.0, 13.0)]


def test_khong_vuot_qua_diem_cat():
    maus = mau_tu("1" * 48)  # 12s tốt nhưng có điểm cắt ở 6s
    assert tim_doan(maus, [(0, 6), (6, 12)], 5, 15, 0.5) == [(0.0, 6.0), (6.0, 12.0)]


def test_doan_dai_chia_nho():
    for a, b in _chia(0, 40, 5, 15):
        assert 5 <= b - a <= 15


@pytest.fixture
def cau_hinh(tmp_path):
    nguon = tmp_path / "VIDEO REVIEW BDS"
    (nguon / "flycam").mkdir(parents=True)
    lv = tmp_path / "HOOK-NAM"
    goc = yaml.safe_load(open(Path(__file__).parent.parent / "config.yaml", encoding="utf-8"))
    goc["nguon_video"] = str(nguon)
    goc["thu_muc_lam_viec"] = str(lv)
    goc["telegram"]["bat"] = False
    p = tmp_path / "c.yaml"
    yaml.safe_dump(goc, open(p, "w", encoding="utf-8"), allow_unicode=True)
    return doc_cau_hinh(str(p)), nguon


def test_chan_ghi_vao_nguon(cau_hinh):
    ch, nguon = cau_hinh
    with pytest.raises(RuntimeError):
        kiem_tra_khong_ghi_vao_nguon(ch, nguon / "con")
    kiem_tra_khong_ghi_vao_nguon(ch, ch["_dir"]["thu_vien"])  # không lỗi


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="cần ffmpeg")
def test_liet_ke_va_cat_doan(cau_hinh):
    ch, nguon = cau_hinh
    goc = nguon / "lo dat KP-0001.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=720x1280:rate=30:duration=12",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=12", "-shortest",
                    "-c:v", "libx264", "-c:a", "aac", str(goc)], check=True)
    shutil.copy(goc, nguon / "flycam" / "DJI_0001.mp4")
    ds = liet_ke_video(ch)
    assert ds == [goc]  # flycam bị bỏ qua

    truoc = goc.stat().st_mtime
    d = xuat_doan({"file_goc": str(goc), "tu_giay": 2.0, "den_giay": 9.0, "do_dai": 7.0}, ch)
    ra = ch["_dir"]["thu_vien"] / d["file"]
    assert ra.exists() and (ch["_dir"]["thu_vien"] / d["anh"]).exists()
    assert d["khung"] == "9:16" and d["trang_thai"] == "cho_duyet"
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ra)],
                               capture_output=True, text=True).stdout)
    assert abs(dur - 7.0) < 0.2
    assert goc.stat().st_mtime == truoc  # video gốc không bị đụng


def test_trang_duyet(cau_hinh):
    from hooknam.chung import ghi_json
    from hooknam.duyet import tao_app

    ch, _ = cau_hinh
    tv = ch["_dir"]["thu_vien"]
    ghi_json(tv / "thu-vien.json", {"da_quet": [], "doan": [
        {"id": "a1", "file": "a1.mp4", "anh": "a1.jpg", "do_dai": 7.0, "khung": "9:16", "dang_noi": True,
         "file_goc": "D:/x.mp4", "trang_thai": "cho_duyet", "nhan_boi_canh": ""},
        {"id": "b2", "file": "b2.mp4", "anh": "b2.jpg", "do_dai": 9.0, "khung": "16:9", "dang_noi": False,
         "file_goc": "D:/y.mp4", "trang_thai": "cho_duyet", "nhan_boi_canh": ""},
    ]})
    c = tao_app(ch).test_client()
    assert "Thư viện cảnh" in c.get("/").get_data(as_text=True)
    assert len(c.get("/api").get_json()["doan"]) == 2
    assert c.post("/api/doan/a1", json={"trang_thai": "bo"}).status_code == 200
    assert c.post("/api/doan/a1", json={"trang_thai": "linh-tinh"}).status_code == 400
    c.post("/api/giu-het")
    c.post("/api/mat-mau")
    d = json.load(open(tv / "thu-vien.json", encoding="utf-8"))
    assert {x["id"]: x["trang_thai"] for x in d["doan"]} == {"a1": "bo", "b2": "giu"}
    assert c.get("/api").get_json()["mat_mau"]["da_duyet"] is True
