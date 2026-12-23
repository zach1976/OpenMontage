#!/usr/bin/env python3
"""Generate remaining Ep08 clips (clip2..clip4) in the existing Doubao Seedance 2.0 Fast chat
silently via CDP without stealing Chrome focus from autopost."""
from __future__ import annotations

import base64
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

import websocket

REPO = Path(__file__).resolve().parent.parent
PROJ = REPO / "projects/thai-1000-doubao-08-soon"
PROMPTS = PROJ / "assets/prompts"
RAW = PROJ / "assets/raw"
ANCHOR = RAW / "anchor.png"
CHAT_ID = "38457963259934466"

QUOTA_RE = re.compile(r"额度已用完|今日额度已用尽|今日免费额度已用完|明天再来|额度不足|没办法直接(执行|生成|帮你生成)|无法直接(执行|调用)视频")
FAIL_RE = re.compile(r"生成失败|无法生成|内容不符合|涉嫌违规")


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


def connect(tab_match: str = CHAT_ID) -> TabCDP:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json", timeout=10).read())
    t = next((x for x in tabs if tab_match == x.get("id") or tab_match == x.get("url", "").rstrip("/")), None)
    if not t:
        t = next((x for x in tabs if tab_match in x.get("url", "")), None)
    if not t:
        t = next((x for x in tabs if "doubao.com/chat" in x.get("url", "")), None)
    if not t:
        raise RuntimeError(f"No Doubao chat tab matching {tab_match!r} found on port 9222")
    print(f"Connected to tab: {t.get('id')} {t.get('url')}", flush=True)
    return TabCDP(t["webSocketDebuggerUrl"])


def dismiss_safety_modal(cdp: TabCDP):
    clicked = cdp.ev("""(() => {
      if (!/安全确认/.test(document.body.innerText || "")) return false;
      const btns = [...document.querySelectorAll("button")].filter(b => b.offsetParent && b.innerText.trim() === "确认");
      if (btns.length) { btns[btns.length - 1].click(); return true; }
      return false;
    })()""")
    if clicked:
        print("  [safety] clicked 安全确认 -> 确认", flush=True)
        time.sleep(1.5)


def ensure_video_mode(cdp: TabCDP):
    """Ensure the tab is in 视频生成 -> Seedance 2.0 Fast -> 9:16 · 10s mode."""
    dismiss_safety_modal(cdp)
    has_mode = cdp.ev("""!!([...document.querySelectorAll("button")].find(b=>b.offsetParent&&/Seedance|·\\s*\\d+s/.test(b.innerText||"")))""")
    if has_mode:
        return
    # Bring tab to front so Doubao's SPA renders the center composer & 视频生成 button
    cdp.call("Page.bringToFront")
    time.sleep(1.5)
    has_mode = cdp.ev("""!!([...document.querySelectorAll("button")].find(b=>b.offsetParent&&/Seedance|·\\s*\\d+s/.test(b.innerText||"")))""")
    if has_mode:
        return
    # Navigate to fresh /chat/ so the 视频生成 skill button is right there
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
    # Select Seedance 2.0 Fast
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
    # Select 9:16 · 10s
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
        raise RuntimeError("Failed to enter 视频生成 mode on Doubao tab")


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
    q = cdp.call("DOM.querySelectorAll", {
        "nodeId": doc["root"]["nodeId"],
        "selector": "input[type=file]",
    })
    node_ids = q.get("nodeIds", [])
    if not node_ids:
        print("  [anchor] no input[type=file] found, continuing text-only", flush=True)
        return False
    # Pick the last file input (usually the chat composer attachment input)
    for nid in reversed(node_ids):
        try:
            cdp.call("DOM.setFileInputFiles", {"nodeId": nid, "files": [str(ANCHOR)]})
            time.sleep(2.5)
            dismiss_safety_modal(cdp)
            print(f"  [anchor] attached {ANCHOR.name} to file input nodeId={nid}", flush=True)
            return True
        except Exception as e:
            print(f"  [anchor] skip nodeId={nid}: {e}", flush=True)
    return False


def send_chat(cdp: TabCDP, text: str):
    import sys as _s; _s.path.insert(0, "/Users/zhenyusong/projects/OpenMontage/scripts"); import pron_prompt as _pp; _pp.guard(text, 'scripts/doubao_run_ep08.py')  # 12-19 谐音硬拦截
    js_text = json.dumps(text)
    ok = cdp.ev(f"""(() => {{
      const ed = document.querySelector(".tiptap.ProseMirror");
      if (!ed) return "NO_EDITOR";
      ed.focus();
      const sel = window.getSelection();
      const range = document.createRange();
      range.selectNodeContents(ed);
      sel.removeAllRanges();
      sel.addRange(range);
      document.execCommand("insertText", false, {js_text});
      return ed.innerText.length;
    }})()""")
    if ok == "NO_EDITOR":
        raise RuntimeError("No ProseMirror editor found")
    for _ in range(15):
        time.sleep(1.5)
        clicked = cdp.ev("""(() => {
          const btn = document.querySelector("[data-testid=chat_input_send_button]");
          if (!btn || btn.disabled) return false;
          btn.click();
          return true;
        })()""")
        if clicked:
            break
    if not clicked:
        raise RuntimeError("Send button missing or disabled")
    time.sleep(2.0)


def body_tail(cdp: TabCDP, n: int = 1200) -> str:
    return (cdp.ev("document.body.innerText") or "")[-n:]


def download_vid(vm_str: str, out_path: Path):
    vm = json.loads(vm_str)
    vl = vm.get("video_list", {})
    best = None
    for v in vl.values():
        if v.get("codec_type") == "h264" and (best is None or v.get("vwidth", 0) > best.get("vwidth", 0)):
            best = v
    if best is None:
        best = max(vl.values(), key=lambda v: v.get("vwidth", 0))
    url = base64.b64decode(best["main_url"]).decode()
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.doubao.com/"})
    with urllib.request.urlopen(req, timeout=180) as r:
        data = r.read()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(data)
    print(f"  ✓ saved {out_path.name} ({len(data)//1024} KB, {best.get('vwidth')}x{best.get('vheight')} {best.get('codec_type')})", flush=True)


def run_one(cdp: TabCDP, name: str, use_anchor: bool = True) -> int:
    out_path = RAW / f"{name}.mp4"
    if out_path.exists() and out_path.stat().st_size > 200_000:
        print(f"→ {name} already exists ({out_path.stat().st_size} bytes), skip", flush=True)
        return 0

    prompt = (PROMPTS / f"{name}.txt").read_text().strip()
    known_vids = {x["vid"] for x in get_vids(cdp)}
    print(f"\n=== {name} (known_vids={len(known_vids)}) ===", flush=True)

    # Make sure video-gen skill is active if needed; in this chat it stays in video-gen or we attach anchor
    if use_anchor:
        attach_anchor(cdp)

    pre_quota_cnt = len(QUOTA_RE.findall(cdp.ev("document.body.innerText") or ""))
    send_chat(cdp, prompt)
    print("  sent prompt, waiting for parameter confirmation...", flush=True)

    # Wait up to 90s for Doubao to reply with parameter confirmation or directly start generating
    need_confirm = False
    for _ in range(18):
        time.sleep(5)
        tail = body_tail(cdp, 900)
        if len(QUOTA_RE.findall(cdp.ev("document.body.innerText") or "")) > pre_quota_cnt:
            print("  ✗ QUOTA EXHAUSTED:", tail[-200:].replace("\n", " "), flush=True)
            return 4
        if "确认后我再开始生成视频" in tail or "回复“确认”" in tail or "回复确认" in tail or "参数确认" in tail[-500:]:
            need_confirm = True
            break
        if "视频生成好后，我会主动发送给你" in tail or "正在生成视频" in tail:
            need_confirm = False
            break
        cur = [x for x in get_vids(cdp) if x["vid"] not in known_vids]
        if cur:
            download_vid(cur[-1]["vm"], out_path)
            return 0

    if need_confirm:
        print("  replying 确认...", flush=True)
        send_chat(cdp, "确认")

    # Poll up to 10 minutes for the new video
    end = time.time() + 600
    while time.time() < end:
        time.sleep(15)
        cdp.ev("window.scrollTo(0, document.body.scrollHeight)")
        full = cdp.ev("document.body.innerText") or ""
        tail = full[-900:]
        if len(QUOTA_RE.findall(full)) > pre_quota_cnt:
            print("  ✗ QUOTA EXHAUSTED:", tail[-200:].replace("\n", " "), flush=True)
            return 4
        if FAIL_RE.search(tail[-350:]):
            print("  ✗ GENERATION FAILED:", tail[-250:].replace("\n", " "), flush=True)
            return 6
        cur = [x for x in get_vids(cdp) if x["vid"] not in known_vids]
        if cur:
            download_vid(cur[-1]["vm"], out_path)
            return 0
    print("  ✗ TIMEOUT waiting for video", flush=True)
    return 9


def main() -> int:
    args = sys.argv[1:]
    tab_match = CHAT_ID
    if "--tab" in args:
        idx = args.index("--tab")
        tab_match = args[idx + 1]
        args = args[:idx] + args[idx + 2:]
    targets = args or ["clip2", "clip3", "clip4"]
    cdp = connect(tab_match)
    try:
        ensure_video_mode(cdp)
        for name in targets:
            rc = run_one(cdp, name, use_anchor=True)
            if rc != 0:
                return rc
            time.sleep(8)
    finally:
        cdp.close()
    print("\nALL DONE!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
