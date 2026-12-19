#!/usr/bin/env python3
"""即梦视频（Seedance 2.0 mini）新版界面驱动：按秒数出片，花费超过余额就不提交。

2026-12-10：即梦 10s·720P 要 60 积分，免费号每天 40 → 改出 5s（单人一镜），两个号各一段拼成一段 10s。
老的 jimeng_run.py 在新版界面上填不进提示词（有两个重叠的 ProseMirror），时长也从按钮改成了滑块+输入框。

Usage:
    python3 scripts/jimeng_video_short.py --tab <TAB_ID> --prompt p.txt --out out.mp4 [--dur 5] [--max-cost 40]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from jimeng_run import connect, list_video_srcs  # noqa: E402


def click(cdp, x: float, y: float):
    for typ in ("mouseMoved", "mousePressed", "mouseReleased"):
        cdp.call("Input.dispatchMouseEvent", {"type": typ, "x": x, "y": y, "button": "left", "clickCount": 1})


def pill(cdp) -> str:
    return cdp.ev("""(() => { const b=[...document.querySelectorAll('button,div')].filter(e=>e.offsetParent&&e.children.length<=2&&/^\\d+s$/.test((e.innerText||'').trim())); return b.length?b[b.length-1].innerText.trim():''; })()""") or ""


def cost(cdp) -> int | None:
    # 提交按钮左边的「✦ 60 90」：第一个数是实际花费（第二个是划掉的原价）
    t = cdp.ev("""(() => { const s=[...document.querySelectorAll('button')].filter(b=>b.offsetParent&&/lv-btn-primary/.test(b.className||'')&&b.getBoundingClientRect().top>700).pop();
      if(!s) return ''; let p=s.parentElement; for(let i=0;i<3&&p;i++){ if(/\\d/.test(p.innerText||'')) return p.innerText; p=p.parentElement;} return ''; })()""") or ""
    m = re.findall(r"\d+", t)
    return int(m[0]) if m else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tab", required=True)
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dur", type=int, default=5)
    ap.add_argument("--max-cost", type=int, default=40)
    ap.add_argument("--image", help="首帧/参考图（固定角色定妆照），2026-12-13 加")
    a = ap.parse_args()
    out = Path(a.out)
    if out.exists() and out.stat().st_size > 200_000:
        print(f"→ {out.name} 已存在，跳过"); return 0
    prompt = Path(a.prompt).read_text(encoding="utf-8").strip()
    cdp = connect(a.tab)
    try:
        cdp.call("Page.bringToFront")
        if "type=video" not in (cdp.ev("location.href") or ""):
            cdp.call("Page.navigate", {"url": "https://jimeng.jianying.com/ai-tool/generate/?type=video"})
            time.sleep(8)
        cdp.ev("""document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))""")
        time.sleep(0.5)

        # 时长：点开时长药丸 → 改输入框 → 回车
        if pill(cdp) != f"{a.dur}s":
            r = cdp.ev("""(() => { const b=[...document.querySelectorAll('button,div')].filter(e=>e.offsetParent&&e.children.length<=2&&/^\\d+s$/.test((e.innerText||'').trim())).pop();
              if(!b) return null; const r=b.getBoundingClientRect(); return [r.x+r.width/2, r.y+r.height/2]; })()""")
            if r:
                click(cdp, *r); time.sleep(1.0)
            # 时长弹层里的数字输入框（lv-input，挨着 lv-slider）；顶栏还有个搜索框，别填错
            # 2026-12-13 新版：弹层「选择视频生成时长」里一个 lv-input（值是数字）；老的 lv-slider-button 类名没了
            ib = cdp.ev("""(() => { const i=[...document.querySelectorAll('input.lv-input')].filter(e=>e.offsetParent&&/^\\d+$/.test(e.value)&&e.getBoundingClientRect().y>300).pop();
              if(!i) return null; const r=i.getBoundingClientRect(); return [r.x+r.width/2, r.y+r.height/2]; })()""")
            ok = "NO_INPUT"
            if ib:
                click(cdp, *ib); time.sleep(0.3)
                for _ in range(4):
                    cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Backspace", "code": "Backspace", "windowsVirtualKeyCode": 8})
                    cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Backspace", "code": "Backspace", "windowsVirtualKeyCode": 8})
                cdp.call("Input.insertText", {"text": str(a.dur)})
                cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13})
                cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13})
                ok = "TYPED"
            time.sleep(0.8)
            cdp.ev("""document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))""")
            time.sleep(0.6)
            print("  时长:", ok, "→", pill(cdp), flush=True)
        if pill(cdp) != f"{a.dur}s":
            print(f"✗ 时长没设成 {a.dur}s（现在 {pill(cdp)!r}），不提交"); return 3

        if a.image:
            # 视频页的上传框点了才临时建 input（拿不到节点），改用拖放：把文件拖到输入区
            box = cdp.ev("""(() => { const e=[...document.querySelectorAll('.tiptap.ProseMirror')].filter(e=>e.offsetParent).pop();
              if(!e) return null; const r=e.getBoundingClientRect(); return [r.x+r.width/2, r.y+r.height/2]; })()""")
            if not box:
                print("✗ 找不到输入区，传不了参考图"); return 3
            data = {"items": [], "files": [str(Path(a.image).resolve())], "dragOperationsMask": 1}
            for typ in ("dragEnter", "dragOver", "drop"):
                cdp.call("Input.dispatchDragEvent", {"type": typ, "x": box[0], "y": box[1], "data": data})
                time.sleep(0.4)
            for _ in range(20):
                time.sleep(1.5)
                if "素材上传中" not in (cdp.ev("document.body.innerText") or ""):
                    break
            print("  参考图: DROPPED", flush=True)

        # 提示词：两个重叠的编辑器，取空的那个（真正的输入框），真实点击后 insertText
        r = cdp.ev("""(() => { const e=[...document.querySelectorAll('.tiptap.ProseMirror')].filter(e=>e.offsetParent).pop();
          if(!e) return null; const r=e.getBoundingClientRect(); return [r.x+r.width-30, r.y+r.height/2]; })()""")
        if not r:
            print("✗ 找不到输入框"); return 3
        # 点右端空白处（左端是参考图缩略图，点了会弹大图预览）；先 Esc 关掉可能已开的预览
        cdp.ev("""document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))""")
        cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
        cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
        time.sleep(0.5)
        click(cdp, *r); time.sleep(0.4)
        cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "End", "code": "End", "windowsVirtualKeyCode": 35})
        cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "End", "code": "End", "windowsVirtualKeyCode": 35})
        cdp.call("Input.insertText", {"text": prompt})
        time.sleep(1.2)
        n = cdp.ev("""Math.max(...[...document.querySelectorAll('.tiptap.ProseMirror')].map(e=>e.innerText.length))""")
        print(f"  提示词长度 {n}/{len(prompt)}", flush=True)
        if not n or n < len(prompt) * 0.8:
            print("✗ 提示词没填进去，不提交"); return 3

        c = cost(cdp)
        print(f"  本次花费 {c} 积分（上限 {a.max_cost}）", flush=True)
        if c is None or c > a.max_cost:
            print("✗ 花费读不到或超过余额，不提交"); return 4

        known = set(list_video_srcs(cdp))
        st = cdp.ev("""(() => { const s=[...document.querySelectorAll('button')].filter(b=>b.offsetParent&&/lv-btn-primary/.test(b.className||'')&&b.getBoundingClientRect().top>700).pop();
          if(!s) return 'NO_BTN'; if(s.disabled) return 'DISABLED'; s.click(); return 'CLICKED'; })()""")
        print("  submit:", st, flush=True)
        if st != "CLICKED":
            return 4
        end = time.time() + 900
        while time.time() < end:
            time.sleep(15)
            tail = (cdp.ev("document.body.innerText") or "")[-500:]
            if re.search(r"积分不足|购买积分|余额不足", tail):
                print("⏸ 积分不足"); return 4
            if re.search(r"生成失败|审核未通过|违反", tail):
                print("✗ 生成失败:", tail[-200:].replace("\n", " ")); return 6
            cur = [u for u in list_video_srcs(cdp) if u not in known]
            if cur:
                req = urllib.request.Request(cur[-1], headers={"User-Agent": "Mozilla/5.0", "Referer": "https://jimeng.jianying.com/"})
                data = urllib.request.urlopen(req, timeout=180).read()
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(data)
                print(f"  ✓ saved {out.name} ({len(data)//1024} KB)", flush=True)
                return 0
        print("✗ 等待超时"); return 9
    finally:
        cdp.close()


if __name__ == "__main__":
    raise SystemExit(main())
