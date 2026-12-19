#!/usr/bin/env python3
"""Reusable Jimeng (jimeng.jianying.com) Seedance 2.0 mini CDP video generator.

Usage:
    python3 scripts/jimeng_run.py --tab <TAB_ID> --prompt <prompt.txt> --out <out.mp4> [--ref <anchor.png>] [--dur 10]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

import websocket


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


def connect(tab_id: str) -> TabCDP:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json", timeout=10).read())
    t = next((x for x in tabs if x["id"] == tab_id), None)
    if not t:
        raise RuntimeError(f"Jimeng tab {tab_id} not found on port 9222")
    print(f"Connected Jimeng tab: {t['id']} {t['url']}", flush=True)
    return TabCDP(t["webSocketDebuggerUrl"])


def list_video_srcs(cdp: TabCDP) -> list[str]:
    return cdp.ev("""(() => {
      const urls = [];
      for (const v of document.querySelectorAll("video")) {
        const s = v.currentSrc || v.src || "";
        if (s && s.startsWith("http")) urls.push(s);
      }
      return [...new Set(urls)];
    })()""") or []


def attach_ref(cdp: TabCDP, img_path: Path):
    import base64
    already = cdp.ev("""[...document.querySelectorAll("[class*=reference] img")].length""") or 0
    if already > 0:
        print(f"  [ref] reference image already attached ({already}), skip", flush=True)
        return
    b64 = base64.b64encode(img_path.read_bytes()).decode()
    name = img_path.name
    cdp.ev(f"""(() => {{
      const bin = atob({json.dumps(b64)});
      const arr = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
      const file = new File([arr], {json.dumps(name)}, {{type: "image/png"}});
      const dt = new DataTransfer();
      dt.items.add(file);
      const target = document.querySelector("[class*=reference-upload-]") || document.querySelector(".tiptap.ProseMirror");
      target.dispatchEvent(new DragEvent("drop", {{bubbles: true, cancelable: true, dataTransfer: dt}}));
    }})()""")
    time.sleep(3.5)
    cnt = cdp.ev("""[...document.querySelectorAll("[class*=reference] img")].length""") or 0
    if cnt == 0:
        raise RuntimeError("Drop upload did not attach reference image on Jimeng")
    print(f"  [ref] attached {name} via DragEvent drop (imgs={cnt})", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tab", required=True)
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ref", default="")
    ap.add_argument("--dur", type=int, default=10)
    args = ap.parse_args()

    out_path = Path(args.out)
    if out_path.exists() and out_path.stat().st_size > 200_000:
        print(f"→ {out_path.name} already exists, skip")
        return 0

    prompt = Path(args.prompt).read_text(encoding="utf-8").strip()
    cdp = connect(args.tab)
    try:
        cdp.call("Page.bringToFront")
        time.sleep(1.0)
        cur_url = cdp.ev("location.href") or ""
        if "type=video" not in cur_url:
            cdp.call("Page.navigate", {"url": "https://jimeng.jianying.com/ai-tool/generate/?type=video"})
        for _ in range(20):
            if cdp.ev("""[...document.querySelectorAll(".tiptap.ProseMirror")].some(e => e.offsetParent)"""):
                break
            time.sleep(1.0)

        # Ensure 9:16
        cdp.ev("""[...document.querySelectorAll("button")].find(b=>b.offsetParent&&/16:9|9:16/.test(b.innerText||""))?.click()""")
        time.sleep(0.8)
        cdp.ev("""[...document.querySelectorAll("*")].filter(e=>e.offsetParent&&e.children.length<=1&&(e.innerText||"").trim()==="9:16").pop()?.click()""")
        time.sleep(0.6)

        # Ensure duration (e.g. 10s or 5s)
        dur_str = str(args.dur)
        cdp.ev("""[...document.querySelectorAll("button")].find(b=>b.offsetParent&&/^\\d+s$/.test((b.innerText||"").trim()))?.click()""")
        time.sleep(0.8)
        cdp.ev(f"""[...document.querySelectorAll("button")].find(b=>b.offsetParent&&(b.innerText||"").trim()==={json.dumps(dur_str)})?.click()""")
        time.sleep(0.6)
        cdp.ev("""document.dispatchEvent(new KeyboardEvent("keydown", {key:"Escape", bubbles:true}))""")
        time.sleep(0.5)

        if args.ref:
            attach_ref(cdp, Path(args.ref))

        known = set(list_video_srcs(cdp))
        print(f"  known videos before submit: {len(known)}", flush=True)

        # Fill visible ProseMirror editor
        js_text = json.dumps(prompt)
        ok_ed = cdp.ev(f"""(() => {{
          const eds = [...document.querySelectorAll(".tiptap.ProseMirror")].filter(e => e.offsetParent);
          const ed = eds[eds.length - 1];
          if (!ed) return "NO_EDITOR";
          ed.focus();
          const sel = window.getSelection();
          const range = document.createRange();
          range.selectNodeContents(ed);
          sel.removeAllRanges(); sel.addRange(range);
          document.execCommand("insertText", false, {js_text});
          return ed.innerText.length;
        }})()""")
        print(f"  filled prompt len={ok_ed}", flush=True)
        time.sleep(1.5)

        # Click primary submit button at bottom right (y > 740)
        submitted = cdp.ev("""(() => {
          const btns = [...document.querySelectorAll("button")].filter(b => {
            const r = b.getBoundingClientRect();
            return b.offsetParent && r.top > 740 && /lv-btn-primary/.test(b.className || "");
          });
          const btn = btns[btns.length - 1];
          if (!btn) return "NO_BTN";
          if (btn.disabled) return "DISABLED";
          btn.click();
          return "CLICKED";
        })()""")
        print(f"  submit: {submitted}", flush=True)
        if submitted != "CLICKED":
            return 4

        time.sleep(4)
        tail = (cdp.ev("document.body.innerText") or "")[-600:]
        if re.search(r"积分不足|开通会员|购买积分|余额不足", tail):
            print("⏸ 即梦积分不足，优雅停机！", flush=True)
            return 4

        # Poll up to 8 minutes for a new video
        end = time.time() + 480
        while time.time() < end:
            time.sleep(12)
            cur = [u for u in list_video_srcs(cdp) if u not in known]
            if cur:
                url = cur[-1]
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://jimeng.jianying.com/"})
                with urllib.request.urlopen(req, timeout=180) as r:
                    data = r.read()
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_bytes(data)
                print(f"  ✓ saved {out_path.name} ({len(data)//1024} KB)", flush=True)
                return 0
            tail = (cdp.ev("document.body.innerText") or "")[-400:]
            if re.search(r"生成失败|审核未通过|违反", tail):
                print("✗ 即梦生成失败:", tail[-200:].replace("\n", " "), flush=True)
                return 6
        print("✗ 等待即梦视频超时", flush=True)
        return 9
    finally:
        cdp.close()


if __name__ == "__main__":
    raise SystemExit(main())
