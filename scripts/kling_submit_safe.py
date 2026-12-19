#!/usr/bin/env python3
"""Safe Kling 4.0 web submit (10s · 9:16) — encodes all hard-won rules.

Usage:
    python3 scripts/kling_submit_safe.py --prompt projects/<pid>/assets/prompts/partN.txt [--tab F0F3...]

Rules enforced:
  * multi-line prompt joined to one line before Input.insertText
  * settings popover -> 10s + 9:16 (retry once), verified in settings bar text
  * wait 2.5s after insertText, then ASSERT button text contains "100" (10s cost) or abort (rc=3)
  * real CDP mouse click (mouseMoved/pressed/released) — DOM .click() silently fails
  * verify 任务提交成功 / 排队中 / 生成中 after click (rc=5 if unverified)
  * rc=4 if balance < 100
Does NOT download; use kling_fetch_latest.py for that.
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

DEFAULT_TAB = "F0F3A5D734C1018E29AA785042EE5513"


class CDP:
    def __init__(self, tab_id: str):
        tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json", timeout=10).read())
        t = next((x for x in tabs if x["id"] == tab_id), None)
        if not t:
            raise SystemExit(f"tab {tab_id} not found on 9222")
        self.ws = websocket.create_connection(t["webSocketDebuggerUrl"], timeout=60, suppress_origin=True)
        self.i = 0
        print("tab:", t["url"], flush=True)

    def call(self, m, p=None):
        self.i += 1
        self.ws.send(json.dumps({"id": self.i, "method": m, "params": p or {}}))
        while True:
            r = json.loads(self.ws.recv())
            if r.get("id") == self.i:
                return r.get("result", {})

    def ev(self, js):
        return self.call("Runtime.evaluate", {"expression": js, "returnByValue": True}).get("result", {}).get("value")

    def click(self, x, y):
        for t in ("mouseMoved", "mousePressed", "mouseReleased"):
            p = {"type": t, "x": x, "y": y}
            if t != "mouseMoved":
                p.update(button="left", clickCount=1)
            self.call("Input.dispatchMouseEvent", p)
            time.sleep(0.08)


def rect(c, js_el):
    return c.ev(f"""(()=>{{const e={js_el};if(!e)return null;const r=e.getBoundingClientRect();return {{x:r.left+r.width/2,y:r.top+r.height/2}}}})()""")


def settings_text(c):
    return c.ev('(document.querySelector(".omni-setting-area .setting-select, .video-setting-section")?.innerText||"").replace(/\\s+/g," ")') or ""


def set_10s_916(c):
    for attempt in range(2):
        s = settings_text(c)
        if "10s" in s and "9:16" in s:
            return s
        r = rect(c, 'document.querySelector(".omni-setting-area .setting-select, .video-setting-section")')
        if not r:
            raise SystemExit("no .video-setting-section")
        c.click(r["x"], r["y"]); time.sleep(1.3)
        # duration = slider tick button "10" (new UI) or leaf "10s" (old UI)
        rr = rect(c, """[...document.querySelectorAll("button.omni-setting-slide__tick")].find(e=>e.offsetParent&&(e.innerText||"").trim()==="10")||[...document.querySelectorAll("div,span,button")].filter(e=>e.offsetParent&&e.children.length===0&&(e.innerText||"").trim()==="10s"&&!e.closest(".setting-select")).pop()""")
        if rr:
            c.click(rr["x"], rr["y"]); time.sleep(0.7)
        rr = rect(c, """[...document.querySelectorAll("div,span,button")].filter(e=>e.offsetParent&&e.children.length===0&&(e.innerText||"").trim()==="9:16"&&!e.closest(".setting-select")).pop()""")
        if rr:
            c.click(rr["x"], rr["y"]); time.sleep(0.7)
        c.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
        c.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
        time.sleep(0.8)
    return settings_text(c)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--tab", default=DEFAULT_TAB)
    a = ap.parse_args()
    prompt = " ".join(l.strip() for l in Path(a.prompt).read_text(encoding="utf-8").splitlines() if l.strip())
    c = CDP(a.tab)
    c.call("Page.bringToFront"); time.sleep(1)
    body = c.ev("document.body.innerText") or ""
    if re.search(r"排队中|生成中", body):
        print("BUSY: a task is already queued/generating — not submitting"); return 2
    m = re.search(r"\n(\d{1,6})\n会员", body)
    bal = int(m.group(1)) if m else -1
    print("balance:", bal)
    if 0 <= bal < 100:
        print("INSUFFICIENT credits"); return 4
    c.ev("""document.querySelector(".kling-br-notice__close")?.click()""")
    s = set_10s_916(c)
    print("settings:", s)
    if not ("10s" in s and "9:16" in s):
        print("ABORT: could not set 10s/9:16"); return 3
    ed = c.ev("""(()=>{const eds=[...document.querySelectorAll("[contenteditable=true],textarea")].filter(e=>e.offsetParent);const ed=eds[eds.length-1];if(!ed)return null;ed.focus();const s=window.getSelection(),r=document.createRange();r.selectNodeContents(ed);s.removeAllRanges();s.addRange(r);document.execCommand("delete");const b=ed.getBoundingClientRect();return {x:b.left+40,y:b.top+20}})()""")
    if not ed:
        print("ABORT: no editor"); return 3
    c.click(ed["x"], ed["y"]); time.sleep(0.4)
    c.call("Input.insertText", {"text": prompt})
    time.sleep(2.5)
    btn = c.ev("""(()=>{const b=[...document.querySelectorAll("button.generic-button.critical.big")].filter(b=>b.getBoundingClientRect().width>0).pop();if(!b)return null;const r=b.getBoundingClientRect();return {t:b.innerText.replace(/\\s+/g," ").trim(),x:r.left+r.width/2,y:r.top+r.height/2,d:b.disabled}})()""")
    print("button:", btn)
    if not btn or btn["d"] or "100" not in btn["t"]:
        print("ABORT: button not showing 100 (10s) cost — refusing to submit"); return 3
    c.click(btn["x"], btn["y"])
    for _ in range(12):
        time.sleep(2)
        b = c.ev("document.body.innerText") or ""
        if re.search(r"任务提交成功|排队中|生成中", b):
            print("SUBMITTED OK"); return 0
    print("UNVERIFIED: no 提交成功/排队中 seen — check manually before retrying"); return 5


if __name__ == "__main__":
    sys.exit(main())
