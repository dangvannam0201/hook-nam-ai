"""Hàm dùng chung: đọc cấu hình, đường dẫn, ghi JSON an toàn, Telegram."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

import yaml

GOC = Path(__file__).resolve().parent.parent


def doc_cau_hinh(duong_dan: str | None = None) -> dict:
    p = Path(duong_dan) if duong_dan else GOC / "config.yaml"
    with open(p, encoding="utf-8") as f:
        ch = yaml.safe_load(f)
    lv = Path(ch["thu_muc_lam_viec"])
    ch["_dir"] = {
        "lam_viec": lv,
        "thu_vien": lv / "thu-vien-canh",
        "anh_mau": lv / "anh-mat-mau",
        "ung_vien_mau": lv / "anh-mat-mau" / "ung-vien",
        "ket_qua": lv / "ket-qua",
        "tam": lv / "tam",
    }
    for d in ch["_dir"].values():
        d.mkdir(parents=True, exist_ok=True)
    return ch


def kiem_tra_khong_ghi_vao_nguon(ch: dict, dich: Path) -> None:
    """Chặn mọi thao tác ghi vào thư mục video gốc."""
    nguon = Path(ch["nguon_video"]).resolve()
    dich = Path(dich).resolve()
    if dich == nguon or nguon in dich.parents:
        raise RuntimeError(f"Cấm ghi vào thư mục video gốc: {dich}")


def doc_json(p: Path, mac_dinh):
    if not Path(p).exists():
        return mac_dinh
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def ghi_json(p: Path, du_lieu) -> None:
    """Ghi qua file tạm rồi đổi tên để không hỏng file khi mất điện giữa chừng."""
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=p.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(du_lieu, f, ensure_ascii=False, indent=2)
    os.replace(tmp, p)


def gui_telegram(ch: dict, noi_dung: str) -> bool:
    if not ch.get("telegram", {}).get("bat"):
        return False
    token = os.environ.get("HOOKNAM_TG_TOKEN")
    chat = os.environ.get("HOOKNAM_TG_CHAT")
    if not token or not chat:
        print("[telegram] Chưa đặt HOOKNAM_TG_TOKEN / HOOKNAM_TG_CHAT — bỏ qua gửi.")
        return False
    import requests

    try:
        r = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat, "text": noi_dung, "disable_web_page_preview": True},
            timeout=20,
        )
        return r.ok
    except Exception as e:  # mạng lỗi thì không làm hỏng cả quy trình
        print(f"[telegram] Lỗi gửi: {e}")
        return False


def ip_lan() -> str:
    import socket

    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()
