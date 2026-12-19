#!/usr/bin/env python3
"""固定角色换场景（2026-12-11 用户：「后续出视频都用这两组」）。

拿 projects/_shared/cast/fixed/<角色>.png 当参考图，用豆包免费「图片生成」出这一集的场景定妆照，
存到 projects/<pid>/assets/raw/anchor_cand_F_<n>.png，交挑选页由用户点选。

    python3 scripts/doubao_cast_scene.py <pid> <thai_female|thai_male|viet_female|viet_male> "<服装+场景>" [n=2] [tab]
"""
from __future__ import annotations

import subprocess
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doubao_run_ep17 as db

REPO = Path(__file__).resolve().parent.parent
CAST = REPO / "projects/_shared/cast/fixed"
TAB = "C4AE38C00A38C90DBE653381A7B210EE"
# 2026-12-12 用户：生成人物照片尽量在同一个会话里做，不要每张图都新开对话。所有出图共用这一个豆包对话。
CHAT_FILE = REPO / "projects/_shared/cast/doubao_image_chat.txt"


def extract_doubao_images(cdp) -> list[str]:
    """只认豆包生成图（rc_gen_image），优先无水印 image_raw；上传的参考图不算。"""
    return cdp.ev("""(()=>{const out=[];const seen=new Set();
      const walk=(o,d)=>{if(!o||typeof o!=='object'||d>6||seen.has(o))return;seen.add(o);
        for(const v of Object.values(o)){if(typeof v==='string'&&/rc_gen_image/.test(v)&&/image_raw[.]png/.test(v))out.push(v);
          else if(v&&typeof v==='object')walk(v,d+1);}};
      for(const img of document.querySelectorAll('img')){if(!/rc_gen_image/.test(img.src)||img.naturalWidth<1000)continue;
        let el=img;for(let up=0;up<6&&el;up++){const fk=Object.keys(el).find(k=>k.startsWith('__reactFiber'));
          if(fk){let c=el[fk];for(let i=0;i<6&&c;i++){walk(c.memoizedProps,0);c=c.return}}el=el.parentElement}}
      return [...new Set(out)];})()""") or []


def attach(cdp, img: Path) -> bool:
    doc = cdp.call("DOM.getDocument", {"depth": -1})
    q = cdp.call("DOM.querySelectorAll", {"nodeId": doc["root"]["nodeId"], "selector": "input[type=file]"})
    for nid in reversed(q.get("nodeIds", [])):
        try:
            cdp.call("DOM.setFileInputFiles", {"nodeId": nid, "files": [str(img)]})
            time.sleep(4)
            return True
        except Exception:
            pass
    return False


def gen(cdp, ref: Path, prompt: str, out: Path) -> bool:
    cdp.call("Page.bringToFront")
    chat = CHAT_FILE.read_text().strip() if CHAT_FILE.exists() else ""
    cur = cdp.ev("location.href") or ""
    if chat and cur != chat:
        cdp.call("Page.navigate", {"url": chat})
        time.sleep(5)
    elif not chat:
        cdp.call("Page.navigate", {"url": "https://www.doubao.com/chat/"})
        time.sleep(4.5)
    cdp.ev("""(() => {const b=[...document.querySelectorAll("button,[role=button],div,span")]
      .filter(e=>e.offsetParent&&e.children.length<=2&&(e.innerText||"").trim()==="图片生成").pop(); if(b)b.click();})()""")
    time.sleep(1.8)
    cdp.ev("""(() => {const b=[...document.querySelectorAll("button")].find(e=>e.offsetParent&&/比例/.test(e.innerText||"")); if(b)b.click();})()""")
    time.sleep(1.0)
    cdp.ev("""(() => {const o=[...document.querySelectorAll("*")].filter(e=>e.offsetParent&&e.children.length===0&&(e.textContent||"").trim()==="9:16").pop(); if(o)o.click();})()""")
    time.sleep(0.8)
    cdp.ev("""document.dispatchEvent(new KeyboardEvent("keydown",{key:"Escape",bubbles:true}))""")
    time.sleep(0.6)
    if not attach(cdp, ref):
        print("  ✗ 找不到上传入口", flush=True)
        return False
    known = set(extract_doubao_images(cdp))
    db.send_chat(cdp, prompt)
    end = time.time() + 150
    got = None
    while time.time() < end:
        time.sleep(5)
        body = cdp.ev("document.body.innerText.slice(-600)") or ""
        if any(k in body for k in ("不支持真人", "真人人脸", "无法处理该图片", "暂不支持")):
            print("  ✗ 平台拒绝：" + body[-200:].replace("\n", " "), flush=True)
            return False
        cur = [u for u in extract_doubao_images(cdp) if u not in known]
        if cur:
            time.sleep(2)
            cur = [u for u in extract_doubao_images(cdp) if u not in known]
            got = cur[-1]
            break
    if not got:
        print("  ✗ 超时，页面末尾：" + (cdp.ev("document.body.innerText.slice(-300)") or "").replace("\n", " "), flush=True)
        return False
    if not chat:
        url = cdp.ev("location.href") or ""
        if "/chat/" in url and url.rstrip("/").split("/")[-1].isdigit():
            CHAT_FILE.write_text(url)
    tmp = out.with_suffix(".dl")
    req = urllib.request.Request(got, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.doubao.com/"})
    with urllib.request.urlopen(req, timeout=60) as r:
        tmp.write_bytes(r.read())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp), str(out)], check=True)
    tmp.unlink(missing_ok=True)
    print(f"  ✓ {out}", flush=True)
    return True


def main() -> int:
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    pid, role, scene = sys.argv[1:4]
    n = int(sys.argv[4]) if len(sys.argv) > 4 else 2
    tab = sys.argv[5] if len(sys.argv) > 5 else TAB
    ref = CAST / f"{role}.png"
    raw = REPO / "projects" / pid / "assets/raw"
    raw.mkdir(parents=True, exist_ok=True)
    prompt = ("以上传的参考图人物为准，生成同一个人的新照片：脸型、五官、发际线、肤色、年龄完全保持一致，不要换脸、不要美颜磨皮。"
              f"这次的造型与场景：{scene}。"
              "单张竖屏9:16真人实拍半身照（严禁拼图或分屏），人物居中直视镜头自然微笑，头顶上方留白充足，画面无任何文字水印。")
    cdp = db.connect(tab)
    ok = 0
    try:
        for i in range(n):
            out = raw / f"anchor_cand_F_{i}.png"
            print(f"=== {pid} {role} #{i} ===", flush=True)
            ok += gen(cdp, ref, prompt, out)
    finally:
        cdp.close()
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
