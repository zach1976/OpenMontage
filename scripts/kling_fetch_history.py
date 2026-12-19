#!/usr/bin/env python3
"""从可灵创作网格的历史里取回已生成过的原片（不提交新任务、不花积分）。

做法沿用 agy 12-06 取回 M1/M2 原片的方式：在网格里找卡片文字含该段提示词泰语台词的那张，
悬停让 <video> 挂载，带 Referer 下载。同一句台词命中多张卡时，要求卡片也含第二句台词。

用法：python3 scripts/kling_fetch_history.py <pid> [<pid> ...]
     （读 projects/<pid>/assets/prompts/partN.txt，存到 assets/raw/partN.mp4，已存在的跳过）
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import sys
import time
import urllib.request
from pathlib import Path

import websocket

REPO = Path(__file__).resolve().parent.parent
import os
TAB = os.environ.get("KLING_TAB", "9DB958163F21AC8BA677D1174F6A3591")  # 默认可灵主力号；另一个号 2403BBF252BBDC69C669BFE3AFD57CBF

tabs = {t["id"]: t for t in json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json").read())}
ws = websocket.create_connection(tabs[TAB]["webSocketDebuggerUrl"], timeout=30)
_cid = 0


def call(m, p=None):
    global _cid
    _cid += 1
    ws.send(json.dumps({"id": _cid, "method": m, "params": p or {}}))
    while True:
        r = json.loads(ws.recv())
        if r.get("id") == _cid:
            return r.get("result", {})


def ev(js):
    return call("Runtime.evaluate", {"expression": js, "returnByValue": True}).get("result", {}).get("value")


def thai_quotes(prompt: str) -> list[str]:
    return [q.strip() for q in re.findall(r'[“"]([^”"]*[฀-๿][^”"]*)[”"]', prompt)]


def find_card(needles: list[str]):
    js_needles = json.dumps(needles)
    for scroll_y in range(0, 60000, 450):
        box = ev(f"""(() => {{
          const ns = {js_needles};
          const cards = [...document.querySelectorAll('.project-grid-view__item')];
          let hit = cards.filter(c => (c.innerText||'').includes(ns[0]));
          if (hit.length > 1 && ns.length > 1) hit = hit.filter(c => (c.innerText||'').includes(ns[1]));
          if (!hit.length) {{
            document.querySelectorAll('*').forEach(d => {{ if (d.scrollHeight > d.clientHeight + 200) d.scrollTop = {scroll_y}; }});
            return null;
          }}
          hit[0].scrollIntoView({{block: 'center'}});
          return {{n: hit.length}};
        }})()""")
        if box:
            return box
        time.sleep(0.7 + random.random() * 0.4)
    return None


def video_src(needles: list[str]):
    js_needles = json.dumps(needles)
    for attempt in range(10):
        box = ev(f"""(() => {{
          const ns = {js_needles};
          let hit = [...document.querySelectorAll('.project-grid-view__item')].filter(c => (c.innerText||'').includes(ns[0]));
          if (hit.length > 1 && ns.length > 1) hit = hit.filter(c => (c.innerText||'').includes(ns[1]));
          const card = hit[0]; if (!card) return null;
          const r = card.getBoundingClientRect(); const v = card.querySelector('video');
          return {{x: Math.round(r.x + r.width/2), y: Math.round(r.y + r.height/3), src: v ? v.src : ''}};
        }})()""")
        if box and str(box.get("src", "")).startswith("http"):
            return box["src"]
        if box:
            call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": 80, "y": 120})
            time.sleep(0.2)
            call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": box["x"] + (attempt % 3) * 9, "y": box["y"]})
            time.sleep(1.1)
    return None


def main() -> int:
    call("Page.bringToFront")
    time.sleep(1.5)
    seen = set()
    miss = 0
    for pid in sys.argv[1:]:
        proj = REPO / "projects" / pid
        for pf in sorted((proj / "assets/prompts").glob("part*.txt")):
            out = proj / "assets/raw" / (pf.stem + ".mp4")
            if out.exists() and out.stat().st_size > 200_000:
                seen.add(hashlib.md5(out.read_bytes()).hexdigest())
                continue
            quotes = thai_quotes(pf.read_text(encoding="utf-8"))
            if not quotes:
                print(f"✗ {pid}/{pf.stem}: 提示词里没有泰语台词", flush=True); miss += 1; continue
            hit = None
            for k in range(len(quotes)):  # 本地提示词可能跟实际提交的不完全一样：逐句台词试
                needles = quotes[k:k + 2]
                hit = find_card(needles)
                if hit:
                    break
            if not hit:
                print(f"✗ {pid}/{pf.stem}: 网格里找不到（{needles[0]}）", flush=True); miss += 1; continue
            time.sleep(0.8)
            src = video_src(needles)
            if not src:
                print(f"✗ {pid}/{pf.stem}: video 没挂载", flush=True); miss += 1; continue
            data = urllib.request.urlopen(urllib.request.Request(
                src, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://klingai.com/"}), timeout=180).read()
            h = hashlib.md5(data).hexdigest()
            if h in seen:
                print(f"✗ {pid}/{pf.stem}: 下到了重复的片（md5 {h[:8]}），跳过", flush=True); miss += 1; continue
            seen.add(h)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
            print(f"✓ {pid}/{pf.stem}  {len(data)//1024} KB  命中 {hit['n']} 张", flush=True)
            time.sleep(1.5 + random.random() * 1.5)
    print(f"完成，缺 {miss} 段", flush=True)
    return 0 if miss == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
