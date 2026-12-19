#!/usr/bin/env python3
"""Queue as many 10s 9:16 Kling 4.0 tasks as allowed on Kling Account #2 (4,345+ credits).
Stops gracefully the moment Kling reports concurrency limit or insufficient credits."""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

import websocket

REPO = Path(__file__).resolve().parent.parent
TAB_ID = "F0F3A5D734C1018E29AA785042EE5513"

TASKS = [
    ("S3_part1", REPO / "projects/thai-street-02-no-work-tomorrow/assets/prompts/part1.txt"),
    ("S3_part2", REPO / "projects/thai-street-02-no-work-tomorrow/assets/prompts/part2.txt"),
    ("S4_part1", REPO / "projects/thai-street-03-guy-plus-points/assets/prompts/part1.txt"),
    ("S4_part2", REPO / "projects/thai-street-03-guy-plus-points/assets/prompts/part2.txt"),
    ("S5_part1", REPO / "projects/thai-street-04-small-happiness/assets/prompts/part1.txt"),
    ("S5_part2", REPO / "projects/thai-street-04-small-happiness/assets/prompts/part2.txt"),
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
                return msg.get("result", {})

    def ev(self, expr: str):
        return self.call("Runtime.evaluate", {"expression": expr, "returnByValue": True}).get("result", {}).get("value")

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass


def read_balance(cdp: TabCDP) -> float | None:
    val = cdp.ev("""(() => { const m = (document.body.innerText||"").match(/资产\\s*([\\d.]+)/); return m ? m[1] : null; })()""")
    return float(val) if val else None


def clear_and_fill(cdp: TabCDP, text: str) -> int:
    # Focus TipTap editor, select all via Meta+A, Backspace, then insertText
    cdp.ev("""(() => {
      const eds = [...document.querySelectorAll("[contenteditable=true],textarea")].filter(e => e.offsetParent);
      const ed = eds[eds.length - 1];
      if (!ed) return false;
      ed.focus();
      const sel = window.getSelection();
      const range = document.createRange();
      range.selectNodeContents(ed);
      sel.removeAllRanges(); sel.addRange(range);
      return true;
    })()""")
    time.sleep(0.2)
    cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Backspace", "code": "Backspace", "windowsVirtualKeyCode": 8})
    cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Backspace", "code": "Backspace", "windowsVirtualKeyCode": 8})
    time.sleep(0.2)
    # Extra Meta+A + Backspace safety pass
    cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "modifiers": 4, "key": "a", "code": "KeyA", "windowsVirtualKeyCode": 65})
    cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "modifiers": 4, "key": "a", "code": "KeyA", "windowsVirtualKeyCode": 65})
    cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Backspace", "code": "Backspace", "windowsVirtualKeyCode": 8})
    cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Backspace", "code": "Backspace", "windowsVirtualKeyCode": 8})
    time.sleep(0.3)
    cdp.call("Input.insertText", {"text": text})
    time.sleep(0.8)
    return int(cdp.ev("""(() => {
      const eds = [...document.querySelectorAll("[contenteditable=true],textarea")].filter(e => e.offsetParent);
      const ed = eds[eds.length - 1];
      return (ed && (ed.value || ed.innerText || "").trim().length) || 0;
    })()""") or 0)


def main() -> int:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json", timeout=10).read())
    t = next(x for x in tabs if x["id"] == TAB_ID)
    cdp = TabCDP(t["webSocketDebuggerUrl"])
    queued = []
    stop_reason = ""
    try:
        cdp.call("Page.bringToFront")
        time.sleep(0.8)
        for name, pfile in TASKS:
            prompt = " ".join(line.strip() for line in pfile.read_text(encoding="utf-8").splitlines() if line.strip())
            filled = clear_and_fill(cdp, prompt)
            btn_txt = cdp.ev("""(() => {
              const bs = [...document.querySelectorAll("button.generic-button.critical.big")].filter(b => b.getBoundingClientRect().width > 0 && !b.disabled);
              if (!bs.length) return null;
              const b = bs[bs.length - 1];
              const txt = b.innerText.replace(/\\s+/g, " ").trim();
              b.click();
              return txt;
            })()""")
            time.sleep(2.5)
            toasts = cdp.ev("""[...document.querySelectorAll("[class*=message],[class*=toast],[class*=notice]")].filter(e => e.offsetParent).map(e => (e.innerText||"").replace(/\\s+/g," ").trim().slice(0,120)).filter(Boolean)""") or []
            joined = " | ".join(toasts)
            print(f"→ {name}: len={filled} btn={btn_txt} toast={joined}", flush=True)
            if "提交成功" in joined:
                queued.append(name)
            elif re.search(r"上限|已满|最多|并发|会员|不足|排队", joined):
                stop_reason = joined
                print(f"⏸ Hit Kling queue/limit: {stop_reason}", flush=True)
                break
            else:
                # Check if a modal popped up (e.g. concurrency limit upgrade dialog)
                dlg = cdp.ev("""[...document.querySelectorAll("[role=dialog],[class*=modal]")].filter(e=>e.offsetParent).map(e=>(e.innerText||"").replace(/\\s+/g," ").trim().slice(0,120)).filter(Boolean)""") or []
                if dlg:
                    stop_reason = " | ".join(dlg)
                    print(f"⏸ Modal stop: {stop_reason}", flush=True)
                    break
                queued.append(name)
            time.sleep(2.0)

        bal = read_balance(cdp)
        print(f"\nSUMMARY: queued={queued} balance={bal} stop={stop_reason}", flush=True)

        # Sync to videopublisher AI Credits dashboard
        sys.path.insert(0, str(REPO))
        from scripts.report_ai_credits import upsert_items
        today = dt.date.today().isoformat()
        total_clips = 2 + len(queued)
        total_used = 150 + 100 * len(queued)
        rem = bal if bal is not None else max(0, round(4345.7 - 100 * len(queued), 1))
        note = f"Ep10 clip4(已出片) + S1 part1 + 本轮批量排入：{', '.join(queued) or '无新排入'}"
        if stop_reason:
            note += f"（停止原因：{stop_reason[:60]}）"
        upsert_items([{
            "date": today,
            "provider": "kling",
            "account_name": "可灵 2 (主力号)",
            "unit": "灵感值",
            "daily_limit": 1000,
            "used": total_used,
            "remaining": rem,
            "clips_done": total_clips,
            "reset_info": f"总余额 {rem} 灵感值",
            "note": note,
        }])
        print("✓ Synced Kling 2 usage to videopublisher AI Credits", flush=True)
    finally:
        cdp.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
