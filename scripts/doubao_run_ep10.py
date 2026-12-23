#!/usr/bin/env python3
"""Resumable Doubao Seedance 2.0 Fast runner for Ep10 (thai-1000-doubao-10-offwork).

- Brand-new presenter: 26yo Thai male office worker in a sunlit Bangkok high-rise office at dusk.
- Generates clip1 in a fresh Doubao chat, extracts watermark-free anchor.png,
  then attaches anchor.png for clip2..clip4 so face/hair/glasses/shirt stay 100% locked across days.
- Exits cleanly with code 4 when daily free quota is exhausted.
"""
from __future__ import annotations

import base64
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import websocket

REPO = Path(__file__).resolve().parent.parent
PROJ = REPO / "projects/thai-1000-doubao-10-offwork"
PROMPTS = PROJ / "assets/prompts"
RAW = PROJ / "assets/raw"
ANCHOR = RAW / "anchor.png"

QUOTA_RE = re.compile(r"额度已用完|今日额度已用尽|今日免费额度已用完|明天再来|额度不足|没办法直接(执行|生成|帮你生成)|无法直接(执行|调用)视频")
FAIL_RE = re.compile(r"生成失败|无法生成|内容不符合|涉嫌违规")

CHAR = (
    "竖屏 9:16 真人出镜短视频，10秒，单镜头中景手持微动，自然黄昏实拍质感，画面无任何字幕、文字、水印、贴纸。"
    "人物与场景：一位26岁阳光帅气的泰国年轻男白领，利落黑色短发，戴细框银色眼镜，身穿浅雾霾蓝牛津布衬衫（领口解开一颗扣子），"
    "胸前挂着简约工牌，站在曼谷现代写字楼落地窗边，窗外是温暖黄昏城市天际线柔和虚化，面带幽默松弛的微笑直视镜头说话。"
)

CLIPS = [
    (
        "clip1",
        f"{CHAR}\n"
        "台词与口型（全程自然清晰的男生原声直出，无背景音乐，普通话标准清晰，泰语词发音地道准确，口型完全同步）：\n"
        "0到3.5秒：他轻松耸耸肩笑着对镜头说普通话：“在泰国上班，千万别傻傻问老板几点下班！”\n"
        "3.5到10秒：他竖起一根手指，俏皮地说：“第一句，” 接着用清晰地道的泰语说：“เลิกงานแล้ว，” 停顿半秒后用普通话解释：“字面是下班啦，在泰国到点准时走天经地义！”\n"
        "要求：全程单镜头不切镜，人物表情自然生动，无任何画面文字或字幕。",
    ),
    (
        "clip2",
        f"延续参考图中完全相同的男主讲、黑色短发、银框眼镜、浅雾霾蓝衬衫和曼谷写字楼落地窗黄昏场景，{CHAR}\n"
        "台词与口型（全程自然清晰的男生原声直出，无背景音乐，普通话标准清晰，泰语词发音地道准确，口型完全同步）：\n"
        "0到10秒：他竖起两根手指并握拳打气，笑着对镜头说：“第二句，” 接着用清晰地道的泰语说：“สู้ๆ นะ，” 停顿半秒后用普通话解释：“听起来像加油打气，其实是泰国职场最暖心的万能安慰！”\n"
        "要求：全程单镜头不切镜，人物长相发型服装与参考图保持100%一致，无任何画面文字或字幕。",
    ),
    (
        "clip3",
        f"延续参考图中完全相同的男主讲、黑色短发、银框眼镜、浅雾霾蓝衬衫和曼谷写字楼落地窗黄昏场景，{CHAR}\n"
        "台词与口型（全程自然清晰的男生原声直出，无背景音乐，普通话标准清晰，泰语词发音地道准确，口型完全同步）：\n"
        "0到10秒：他竖起三根手指，轻松地摆摆手笑着说：“第三句，” 接着用清晰地道的泰语说：“พรุ่งนี้ค่อยทำ，” 停顿半秒后用普通话吐槽：“字面是明天再做吧，泰国老板最爱的佛系金句，千万别傻傻通宵！”\n"
        "要求：全程单镜头不切镜，人物长相发型服装与参考图保持100%一致，无任何画面文字或字幕。",
    ),
    (
        "clip4",
        f"延续参考图中完全相同的男主讲、黑色短发、银框眼镜、浅雾霾蓝衬衫和曼谷写字楼落地窗黄昏场景，{CHAR}\n"
        "台词与口型（全程自然清晰的男生原声直出，无背景音乐，普通话标准清晰，泰语词发音地道准确，口型完全同步）：\n"
        "0到6.2秒：他竖起四根手指温和笑着说：“第四句，” 接着用清晰地道的泰语说：“เหนื่อยไหม，” 停顿半秒用普通话解释：“字面是累不累，是同事下班前最贴心的关心！”\n"
        "6.2到10秒：他笑着指向镜头热情地说：“你最羡慕泰国职场的哪一句？点个收藏，下次去泰国直接用！”\n"
        "要求：全程单镜头不切镜，人物长相发型服装与参考图保持100%一致，无任何画面文字或字幕。",
    ),
]


class TabCDP:
    def __init__(self, ws_url: str):
        self.ws = websocket.create_connection(ws_url, timeout=30)
        self.cid = 0

    def call(self, method: str, params: dict | None = None):
        self.cid += 1
        cid = self.cid
        self.ws.send(json.dumps({"id": cid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == cid:
                if "error" in msg:
                    raise RuntimeError(f"CDP {method} error: {msg['error']}")
                return msg.get("result", {})

    def ev(self, expr: str):
        r = self.call("Runtime.evaluate", {"expression": expr, "returnByValue": True})
        if "exceptionDetails" in r:
            raise RuntimeError(f"JS error: {r['exceptionDetails']}")
        return r.get("result", {}).get("value")

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass


def connect(tab_match: str) -> TabCDP:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json", timeout=10).read())
    t = next((x for x in tabs if tab_match == x.get("id") or tab_match in x.get("url", "")), None)
    if not t:
        raise RuntimeError(f"No Doubao tab matching {tab_match!r}")
    print(f"Connected to tab: {t.get('id')} {t.get('url')}", flush=True)
    return TabCDP(t["webSocketDebuggerUrl"])


def dismiss_safety(cdp: TabCDP):
    clicked = cdp.ev("""(() => {
      if (!/安全确认/.test(document.body.innerText || "")) return false;
      const btns = [...document.querySelectorAll("button")].filter(b => b.offsetParent && b.innerText.trim() === "确认");
      if (btns.length) { btns[btns.length - 1].click(); return true; }
      return false;
    })()""")
    if clicked:
        print("  [safety] dismissed 安全确认", flush=True)
        time.sleep(1.5)


def start_fresh_video_chat(cdp: TabCDP):
    cdp.call("Page.bringToFront")
    time.sleep(1.0)
    cdp.call("Page.navigate", {"url": "https://www.doubao.com/chat/"})
    time.sleep(6.0)
    cdp.ev("""(() => {
      const later = [...document.querySelectorAll("*")].filter(e=>e.offsetParent&&e.children.length==0&&e.textContent.trim()==="下次提醒我").pop();
      if (later) later.click();
    })()""")
    time.sleep(0.8)
    cdp.ev("""(() => {
      const b = [...document.querySelectorAll("button,[role=button],div,span")].filter(e=>e.offsetParent&&e.children.length<=2&&(e.innerText||"").trim()==="视频生成").pop();
      if (b) b.click();
    })()""")
    time.sleep(2.5)
    cdp.ev("""(() => {
      const b = [...document.querySelectorAll("button")].find(b=>b.offsetParent&&/Seedance|模型/.test(b.innerText||""));
      if (b) b.click();
    })()""")
    time.sleep(1.2)
    cdp.ev("""(() => {
      const opt = [...document.querySelectorAll("*")].filter(e=>e.offsetParent&&e.children.length<=1&&e.textContent.trim()==="Seedance 2.0 Fast").pop();
      if (opt) opt.click();
    })()""")
    time.sleep(1.0)
    cdp.ev("""(() => {
      const b = [...document.querySelectorAll("button")].find(b=>b.offsetParent&&/·\\s*\\d+s/.test(b.innerText||""));
      if (b) b.click();
    })()""")
    time.sleep(1.2)
    cdp.ev("""(() => {
      const opt = [...document.querySelectorAll("*")].filter(e=>e.offsetParent&&e.children.length==0&&e.textContent.trim()==="9:16").pop();
      if (opt) opt.click();
    })()""")
    time.sleep(0.8)
    cdp.ev("""document.dispatchEvent(new KeyboardEvent("keydown", {key:"Escape", bubbles:true}))""")
    time.sleep(0.8)
    bar = cdp.ev("""[...document.querySelectorAll("button")].filter(b=>b.offsetParent&&/Seedance|·\\s*\\d+s/.test(b.innerText||"")).map(b=>b.innerText.replace(/\\s+/g," ").trim())""")
    print("  video mode bar:", bar, flush=True)
    if not bar:
        raise RuntimeError("Failed to enter 视频生成 mode")


def get_vids(cdp: TabCDP) -> list[dict]:
    return cdp.ev("""(() => {
      const out = [];
      for (const b of document.querySelectorAll("[class*=block-video]")) {
        const fk = Object.keys(b).find(k => k.startsWith("__reactFiber"));
        if (!fk) continue;
        let cur = b[fk];
        for (let i = 0; i < 6 && cur; i++) {
          const p = cur.memoizedProps;
          if (p && p.video && p.video.vid && p.video.videoModel) {
            out.push({vid: p.video.vid, vm: p.video.videoModel});
            break;
          }
          cur = cur.return;
        }
      }
      const seen = new Set();
      return out.filter(x => { if (seen.has(x.vid)) return false; seen.add(x.vid); return true; });
    })()""") or []


def attach_anchor(cdp: TabCDP) -> bool:
    if not ANCHOR.exists():
        return False
    doc = cdp.call("DOM.getDocument", {"depth": -1})
    q = cdp.call("DOM.querySelectorAll", {"nodeId": doc["root"]["nodeId"], "selector": "input[type=file]"})
    node_ids = q.get("nodeIds", [])
    for nid in reversed(node_ids):
        try:
            cdp.call("DOM.setFileInputFiles", {"nodeId": nid, "files": [str(ANCHOR)]})
            time.sleep(2.5)
            dismiss_safety(cdp)
            print(f"  [anchor] attached {ANCHOR.name} (nodeId={nid})", flush=True)
            return True
        except Exception:
            pass
    return False


def send_chat(cdp: TabCDP, text: str):
    import sys as _s; _s.path.insert(0, "/Users/zhenyusong/projects/OpenMontage/scripts"); import pron_prompt as _pp; _pp.guard(text, 'scripts/doubao_run_ep10.py')  # 12-19 谐音硬拦截
    js_text = json.dumps(text)
    cdp.ev(f"""(() => {{
      const ed = document.querySelector(".tiptap.ProseMirror");
      ed.focus();
      const sel = window.getSelection();
      const range = document.createRange();
      range.selectNodeContents(ed);
      sel.removeAllRanges(); sel.addRange(range);
      document.execCommand("insertText", false, {js_text});
    }})()""")
    for _ in range(15):
        time.sleep(1.5)
        ok = cdp.ev("""(() => {
          const btn = document.querySelector("[data-testid=chat_input_send_button]");
          if (!btn || btn.disabled) return false;
          btn.click();
          return true;
        })()""")
        if ok:
            time.sleep(2.0)
            return
    raise RuntimeError("Send button missing or disabled")


def download_vid(vm_str: str, out_path: Path):
    vm = json.loads(vm_str)
    vl = vm.get("video_list", {})
    best = next((v for v in vl.values() if v.get("codec_type") == "h264"), max(vl.values(), key=lambda v: v.get("vwidth", 0)))
    url = base64.b64decode(best["main_url"]).decode()
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.doubao.com/"})
    with urllib.request.urlopen(req, timeout=180) as r:
        data = r.read()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(data)
    print(f"  ✓ saved {out_path.name} ({len(data)//1024} KB, {best.get('vwidth')}x{best.get('vheight')})", flush=True)


def ensure_anchor():
    if ANCHOR.exists() and ANCHOR.stat().st_size > 20_000:
        return
    c1 = RAW / "clip1.mp4"
    if not c1.exists():
        return
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", "4.5", "-i", str(c1),
         "-vf", "delogo=x=20:y=25:w=235:h=72,delogo=x=495:y=1195:w=205:h=55",
         "-frames:v", "1", str(ANCHOR)],
        check=True,
    )
    print(f"  ✓ extracted anchor.png ({ANCHOR.stat().st_size // 1024} KB)", flush=True)


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    PROMPTS.mkdir(parents=True, exist_ok=True)
    tab_id = sys.argv[1] if len(sys.argv) > 1 else "2121429281D6E1250CEE20E31047C390"
    cdp = connect(tab_id)
    try:
        start_fresh_video_chat(cdp)
        for name, prompt in CLIPS:
            out = RAW / f"{name}.mp4"
            if out.exists() and out.stat().st_size > 200_000:
                print(f"→ {name} already done, skip", flush=True)
                if name == "clip1":
                    ensure_anchor()
                continue

            (PROMPTS / f"{name}.txt").write_text(prompt, encoding="utf-8")
            known = {x["vid"] for x in get_vids(cdp)}
            print(f"\n=== Ep10 / {name} (known={len(known)}) ===", flush=True)
            if name != "clip1":
                ensure_anchor()
                attach_anchor(cdp)

            pre_q = len(QUOTA_RE.findall(cdp.ev("document.body.innerText") or ""))
            send_chat(cdp, prompt)
            print("  sent prompt, waiting for parameter confirmation...", flush=True)

            need_confirm = False
            for _ in range(18):
                time.sleep(5)
                full = cdp.ev("document.body.innerText") or ""
                tail = full[-900:]
                if len(QUOTA_RE.findall(full)) > pre_q:
                    print("⏸ 今日免费额度已用完，优雅停机，明天重置后续跑！", flush=True)
                    return 4
                if "确认后我再开始生成视频" in tail or "参数确认" in tail[-500:]:
                    need_confirm = True
                    break
                if "视频生成好后，我会主动发送给你" in tail:
                    break
                cur = [x for x in get_vids(cdp) if x["vid"] not in known]
                if cur:
                    download_vid(cur[-1]["vm"], out)
                    if name == "clip1":
                        ensure_anchor()
                    need_confirm = False
                    break

            if out.exists() and out.stat().st_size > 200_000:
                continue

            if need_confirm:
                print("  replying 确认...", flush=True)
                send_chat(cdp, "确认")

            end = time.time() + 600
            saved = False
            while time.time() < end:
                time.sleep(15)
                cdp.ev("window.scrollTo(0, document.body.scrollHeight)")
                full = cdp.ev("document.body.innerText") or ""
                tail = full[-900:]
                if len(QUOTA_RE.findall(full)) > pre_q:
                    print("⏸ 今日免费额度已用完，优雅停机，明天重置后续跑！", flush=True)
                    return 4
                if FAIL_RE.search(tail[-350:]):
                    print("✗ 生成失败:", tail[-250:].replace("\n", " "), flush=True)
                    return 6
                cur = [x for x in get_vids(cdp) if x["vid"] not in known]
                if cur:
                    download_vid(cur[-1]["vm"], out)
                    if name == "clip1":
                        ensure_anchor()
                    saved = True
                    break
            if not saved:
                print("✗ TIMEOUT", flush=True)
                return 9
            time.sleep(6)
    finally:
        cdp.close()
    print("\n🎉 Ep10 ALL 4 CLIPS COMPLETE!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
