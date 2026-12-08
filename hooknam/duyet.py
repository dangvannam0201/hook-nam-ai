"""Trang duyệt thư viện cảnh nền — mở trên điện thoại trong mạng nhà: http://<IP-PC>:8765"""
from __future__ import annotations

from datetime import datetime

from flask import Flask, abort, jsonify, request, send_from_directory

from .chung import doc_json, ghi_json

TRANG = r"""<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Thư viện cảnh — Hook Nam</title>
<style>
:root{--bg:#f2f2f7;--card:#fff;--tx:#000;--sub:#6e6e73;--line:#d1d1d6;--blue:#007aff;--green:#34c759;--red:#ff3b30;--yel:#ffcc00}
@media(prefers-color-scheme:dark){:root:not([data-g=sang]){--bg:#000;--card:#1c1c1e;--tx:#fff;--sub:#98989d;--line:#38383a;--blue:#0a84ff;--green:#30d158;--red:#ff453a}}
:root[data-g=toi]{--bg:#000;--card:#1c1c1e;--tx:#fff;--sub:#98989d;--line:#38383a;--blue:#0a84ff;--green:#30d158;--red:#ff453a}
*{box-sizing:border-box;margin:0}body{font:15px -apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",Roboto,sans-serif;background:var(--bg);color:var(--tx);padding:env(safe-area-inset-top) 12px 24px}
header{display:flex;align-items:center;gap:8px;padding:12px 0 8px;position:sticky;top:0;background:var(--bg);z-index:2;flex-wrap:wrap}
h1{font-size:22px;font-weight:700;flex:1}
.seg{display:flex;background:var(--line);border-radius:9px;padding:2px}.seg button{border:0;background:none;color:var(--tx);padding:5px 10px;border-radius:7px;font:inherit;font-size:13px}
.seg button.on{background:var(--card);box-shadow:0 1px 3px #0003;font-weight:600}
.btn{border:0;border-radius:10px;padding:7px 12px;font:inherit;font-weight:600;color:#fff;background:var(--blue)}
.box{background:var(--card);border-radius:12px;padding:10px;margin:8px 0}
.mau{display:flex;gap:6px;overflow-x:auto}.mau img{height:72px;border-radius:8px}
.row{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.sub{color:var(--sub);font-size:13px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(105px,1fr));gap:8px}
.c{background:var(--card);border-radius:12px;overflow:hidden}.c .m{position:relative;aspect-ratio:9/16;background:#000}
.c img,.c video{width:100%;height:100%;object-fit:cover;display:block}
.tag{position:absolute;left:4px;top:4px;display:flex;gap:3px;flex-wrap:wrap}.tag span{background:#000a;color:#fff;font-size:10px;padding:2px 6px;border-radius:6px}
.c .b{display:flex}.c .b button{flex:1;border:0;padding:8px 0;font:inherit;font-weight:600;background:none;color:var(--sub)}
.c[data-t=giu] .g{color:#fff;background:var(--green)}.c[data-t=bo] .x{color:#fff;background:var(--red)}
.c .n{font-size:12px;color:var(--sub);padding:4px 6px 0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
</style></head><body>
<header><h1>Thư viện cảnh</h1>
<div class="seg" id="loc"><button data-v="cho_duyet" class="on">Chờ</button><button data-v="giu">Giữ</button><button data-v="bo">Bỏ</button><button data-v="">Tất cả</button></div>
<div class="seg" id="giao"><button data-v="tu">Tự động</button><button data-v="sang">Sáng</button><button data-v="toi">Tối</button></div></header>
<div class="box" id="mau"></div>
<div class="row sub" id="tk" style="margin:4px 2px 8px"></div>
<div class="grid" id="ds"></div>
<script>
let D={doan:[]},loc="cho_duyet";
const $=s=>document.querySelector(s);
function giao(v){try{localStorage.giao=v}catch(e){};document.documentElement.dataset.g=v==="tu"?"":v;[...$("#giao").children].forEach(b=>b.classList.toggle("on",b.dataset.v===v))}
let g0="tu";try{g0=localStorage.giao||"tu"}catch(e){};giao(g0);
$("#giao").onclick=e=>e.target.dataset.v&&giao(e.target.dataset.v);
$("#loc").onclick=e=>{if(e.target.dataset.v===undefined)return;loc=e.target.dataset.v;[...$("#loc").children].forEach(b=>b.classList.toggle("on",b===e.target));ve()};
async function tai(){D=await (await fetch("api")).json();ve()}
function ve(){
 const m=D.mat_mau||{};
 $("#mau").innerHTML=`<div class="row" style="justify-content:space-between"><b>Mặt mẫu để nhận diện ${m.da_duyet?"✅":"— cần xác nhận"}</b>
 ${m.da_duyet?"":`<button class="btn" onclick="duyetMau()">Đúng là tôi</button>`}</div>
 <div class="sub" style="margin:4px 0 6px">Máy tự tìm mặt xuất hiện nhiều nhất trong video gốc. Nếu không phải anh, nhắn lại để đổi.</div>
 <div class="mau">${(m.anh||[]).map(a=>`<img src="mau/${a}">`).join("")}</div>`;
 const dem=t=>D.doan.filter(x=>x.trang_thai===t).length;
 $("#tk").innerHTML=`Tổng ${D.doan.length} đoạn · chờ ${dem("cho_duyet")} · giữ ${dem("giu")} · bỏ ${dem("bo")}
  ${loc==="cho_duyet"&&dem("cho_duyet")?`<button class="btn" style="margin-left:auto" onclick="giuHet()">Giữ tất cả đang chờ</button>`:""}`;
 const ds=D.doan.filter(x=>!loc||x.trang_thai===loc);
 $("#ds").innerHTML=ds.map(x=>`<div class="c" data-t="${x.trang_thai}" id="c${x.id}">
  <div class="m" onclick="xem('${x.id}','${x.file}')"><img src="tv/${x.anh}" loading="lazy">
  <div class="tag"><span>${x.do_dai.toFixed(1)}s</span><span>${x.khung}</span>${x.dang_noi?"<span>đang nói</span>":""}</div></div>
  <div class="n">${x.nhan_boi_canh||x.file_goc.split(/[\\/]/).pop()}</div>
  <div class="b"><button class="g" onclick="dat('${x.id}','giu')">Giữ</button><button class="x" onclick="dat('${x.id}','bo')">Bỏ</button></div></div>`).join("")
  ||`<div class="sub">Không có đoạn nào.</div>`;
}
function xem(id,f){const m=document.querySelector("#c"+id+" .m");if(m.querySelector("video"))return;m.innerHTML=`<video src="tv/${f}" controls autoplay playsinline></video>`}
async function dat(id,t){await fetch("api/doan/"+id,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({trang_thai:t})});D.doan.find(x=>x.id===id).trang_thai=t;ve()}
async function giuHet(){await fetch("api/giu-het",{method:"POST"});tai()}
async function duyetMau(){await fetch("api/mat-mau",{method:"POST"});tai()}
tai();
</script></body></html>"""


def tao_app(ch: dict) -> Flask:
    d = ch["_dir"]
    p_tv = d["thu_vien"] / "thu-vien.json"
    p_tt = d["anh_mau"] / "trang-thai.json"
    app = Flask(__name__)

    @app.get("/")
    def trang():
        return TRANG

    @app.get("/api")
    def api():
        tv = doc_json(p_tv, {"doan": []})
        tt = doc_json(p_tt, {})
        tt["anh"] = sorted(p.name for p in d["ung_vien_mau"].glob("*.jpg"))
        return jsonify({"doan": tv.get("doan", []), "mat_mau": tt})

    @app.post("/api/doan/<mid>")
    def dat(mid):
        t = (request.get_json(silent=True) or {}).get("trang_thai")
        if t not in ("giu", "bo", "cho_duyet"):
            abort(400)
        tv = doc_json(p_tv, {"doan": [], "da_quet": []})
        for x in tv["doan"]:
            if x["id"] == mid:
                x["trang_thai"] = t
                x["duyet_luc"] = datetime.now().isoformat(timespec="seconds")
        ghi_json(p_tv, tv)
        return jsonify(ok=True)

    @app.post("/api/giu-het")
    def giu_het():
        tv = doc_json(p_tv, {"doan": [], "da_quet": []})
        for x in tv["doan"]:
            if x["trang_thai"] == "cho_duyet":
                x["trang_thai"] = "giu"
        ghi_json(p_tv, tv)
        return jsonify(ok=True)

    @app.post("/api/mat-mau")
    def duyet_mau():
        tt = doc_json(p_tt, {})
        tt["da_duyet"] = True
        tt["duyet_luc"] = datetime.now().isoformat(timespec="seconds")
        ghi_json(p_tt, tt)
        return jsonify(ok=True)

    @app.get("/tv/<path:ten>")
    def tv_file(ten):
        return send_from_directory(d["thu_vien"], ten, conditional=True)

    @app.get("/mau/<path:ten>")
    def mau_file(ten):
        return send_from_directory(d["ung_vien_mau"], ten)

    return app
