#!/usr/bin/env python3
"""Reusable Kling AI (klingai.com) Kling 4.0 web CDP video generator.

Usage:
    python3 scripts/kling_web_run.py --tab <TAB_ID> --prompt <prompt.txt> --out <out.mp4> [--ref <anchor.png>] [--dur 10]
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

    def click_xy(self, x: float, y: float):
        self.call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": x, "y": y, "button": "left", "clickCount": 1})
        self.call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": x, "y": y, "button": "left", "clickCount": 1})

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass


def connect(tab_id: str) -> TabCDP:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json", timeout=10).read())
    t = next((x for x in tabs if x["id"] == tab_id), None)
    if not t:
        raise RuntimeError(f"Kling tab {tab_id} not found on port 9222")
    print(f"Connected Kling tab: {t['id']} {t['url']}", flush=True)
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


def attach_first_frame(cdp: TabCDP, img_path: Path):
    cdp.call("DOM.enable")
    doc = cdp.call("DOM.getDocument", {"depth": -1})
    q = cdp.call("DOM.querySelectorAll", {
        "nodeId": doc["root"]["nodeId"],
        "selector": 'input[type="file"]',
    })
    node_ids = q.get("nodeIds", [])
    # Pick the first input that accepts .png (Kling's 首帧 upload input)
    for nid in node_ids:
        attrs = cdp.call("DOM.getAttributes", {"nodeId": nid}).get("attributes", [])
        adict = dict(zip(attrs[::2], attrs[1::2]))
        if ".png" in adict.get("accept", ""):
            cdp.call("DOM.setFileInputFiles", {"nodeId": nid, "files": [str(img_path.resolve())]})
            time.sleep(3.5)
            print(f"  [ref] uploaded {img_path.name} to Kling 首帧 input nodeId={nid} (accept={adict.get('accept')})", flush=True)
            return
    raise RuntimeError("No suitable file input found on Kling")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tab", required=True)
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ref", default="")
    ap.add_argument("--dur", type=int, default=10)
    ap.add_argument("--no-wait", action="store_true")
    args = ap.parse_args()

    out_path = Path(args.out)
    if out_path.exists() and out_path.stat().st_size > 200_000:
        print(f"→ {out_path.name} already exists, skip")
        return 0

    prompt = " ".join(line.strip() for line in Path(args.prompt).read_text(encoding="utf-8").splitlines() if line.strip())
    cdp = connect(args.tab)
    try:
        cdp.call("Page.bringToFront")
        time.sleep(1.0)
        cur_u = cdp.ev("location.href") or ""
        if "/creations/grid" not in cur_u or "404" in (cdp.ev("document.title") or ""):
            if "klingai.com/app" not in cur_u:
                cdp.call("Page.navigate", {"url": "https://klingai.com/app"})
                time.sleep(4.5)
            cdp.ev("""[...document.querySelectorAll("a,div,button,span")].find(e=>e.offsetParent&&e.children.length<=1&&(e.innerText||"").trim()==="生成")?.click()""")
            for _ in range(15):
                if cdp.ev('!!document.querySelector(".video-setting-section")'):
                    break
                time.sleep(1.0)
        # Dismiss any floating notices
        cdp.ev("""(() => {
          document.querySelector(".kling-br-notice__close")?.click();
          const b = [...document.querySelectorAll("button")].find(x => x.offsetParent && (x.innerText||"").trim() === "我知道了");
          if (b) b.click();
        })()""")
        time.sleep(0.5)

        if args.ref:
            attach_first_frame(cdp, Path(args.ref))

        # Open video settings popover via trusted click on .video-setting-section
        rect = cdp.ev("""(() => {
          const el = document.querySelector(".video-setting-section");
          if (!el) return null;
          const r = el.getBoundingClientRect();
          return {x: r.left + r.width/2, y: r.top + r.height/2};
        })()""")
        if rect:
            cdp.click_xy(rect["x"], rect["y"])
            time.sleep(1.2)
            # Select duration (e.g. 10s) and 9:16
            dur_lbl = f"{args.dur}s"
            cdp.ev(f"""(() => {{
              const ds = [...document.querySelectorAll("div,span,button")].filter(e => e.offsetParent && e.children.length === 0 && (e.innerText||"").trim() === {json.dumps(dur_lbl)});
              if (ds.length) ds[ds.length - 1].click();
              const rs = [...document.querySelectorAll("div,span,button")].filter(e => e.offsetParent && e.children.length === 0 && (e.innerText||"").trim() === "9:16");
              if (rs.length) rs[rs.length - 1].click();
            }})()""")
            time.sleep(0.8)
            cdp.click_xy(rect["x"], rect["y"])
            time.sleep(0.5)
        bar_txt = cdp.ev('document.querySelector(".video-setting-section")?.innerText?.replace(/\\s+/g," ")')
        print(f"  settings: {bar_txt}", flush=True)

        known = set(list_video_srcs(cdp))
        print(f"  known videos before submit: {len(known)}", flush=True)

        # Focus prompt editor and insert text via CDP Input.insertText
        ed_rect = cdp.ev("""(() => {
          const eds = [...document.querySelectorAll("[contenteditable=true],textarea")].filter(e => e.offsetParent);
          const ed = eds[eds.length - 1];
          if (!ed) return null;
          ed.focus();
          const sel = window.getSelection();
          const range = document.createRange();
          range.selectNodeContents(ed);
          sel.removeAllRanges(); sel.addRange(range);
          document.execCommand("delete");
          const r = ed.getBoundingClientRect();
          return {x: r.left + 40, y: r.top + 20};
        })()""")
        if not ed_rect:
            raise RuntimeError("No visible prompt editor on Kling")
        cdp.click_xy(ed_rect["x"], ed_rect["y"])
        time.sleep(0.4)
        cdp.call("Input.insertText", {"text": prompt})
        time.sleep(1.2)
        filled_len = cdp.ev("""(() => {
          const eds = [...document.querySelectorAll("[contenteditable=true],textarea")].filter(e => e.offsetParent);
          const ed = eds[eds.length - 1];
          return (ed && (ed.value || ed.innerText || "").length) || 0;
        })()""")
        print(f"  filled prompt len={filled_len}", flush=True)

        # Click 生成 button via DOM .click() (reliable even in background window)
        btn_txt = cdp.ev("""(() => {
          const bs = [...document.querySelectorAll("button.generic-button.critical.big")].filter(b => b.getBoundingClientRect().width > 0 && !b.disabled);
          if (!bs.length) return null;
          const b = bs[bs.length - 1];
          const txt = b.innerText.replace(/\\s+/g, " ").trim();
          b.click();
          return txt;
        })()""")
        if not btn_txt:
            raise RuntimeError("Kling 生成 button missing or disabled")
        print(f"  clicked submit: {btn_txt}", flush=True)
        time.sleep(3)

        tail = (cdp.ev("document.body.innerText") or "")[-500:]
        if re.search(r"灵感值不足|余额不足|积分不足", tail):
            print("⏸ 可灵灵感值不足，优雅停机！", flush=True)
            return 4

        if args.no_wait:
            print("✓ submitted (--no-wait), queued on Kling", flush=True)
            return 0

        # Poll up to 8 minutes for the new video URL
        end = time.time() + 480
        while time.time() < end:
            time.sleep(15)
            cur = [u for u in list_video_srcs(cdp) if u not in known]
            if cur:
                # Pick newest (first or last in grid — check both; Kling grid puts newest at top)
                url = cur[0]
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://klingai.com/"})
                with urllib.request.urlopen(req, timeout=180) as r:
                    data = r.read()
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_bytes(data)
                print(f"  ✓ saved {out_path.name} ({len(data)//1024} KB)", flush=True)
                return 0
            print(f"  waiting... (videos={len(list_video_srcs(cdp))})", flush=True)
        print("✗ 等待可灵视频超时", flush=True)
        return 9
    finally:
        cdp.close()


if __name__ == "__main__":
    raise SystemExit(main())
