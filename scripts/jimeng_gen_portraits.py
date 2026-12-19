#!/usr/bin/env python3
"""Generate 9:16 character anchor portraits for Ep11-Ep14 using Jimeng Image Generation (Seedream 5.5)
and build an interactive Chrome approval page (character_review.html)."""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.request
from pathlib import Path

import websocket

REPO = Path(__file__).resolve().parent.parent
TAB_ID = "741FAF59854DD5EDB97171A71F4E524D"  # Jimeng Account 2 (23 credits)

CHARACTERS = [
    (
        "Ep11",
        "thai-1000-11-fat-praise",
        "《泰国人叫你“肥/胖”其实在夸你？》",
        "23岁甜酷泰国男生 · 曼谷潮牌买手店暖霓虹",
        "竖屏 9:16 真人实拍半身肖像照，手机前置实拍自然质感，一位23岁阳光帅气甜酷的泰国年轻男生，微卷狼尾黑色短发，戴单边小银耳钉，身穿深炭灰宽松复古潮牌卫衣，站在曼谷暖色霓虹与木质衣架虚化背景的潮牌买手店里，面带调皮自然的微笑直视镜头，人物居中、头顶上方留白充足，画面无任何文字、水印、贴纸。",
    ),
    (
        "Ep12",
        "thai-1000-12-7eleven",
        "《去泰国7-11结账听懂这4句不社死》",
        "24岁阳光女大学生（高马尾+条纹T）· 明亮便利店饮品区",
        "竖屏 9:16 真人实拍半身肖像照，手机实拍清新自然光质感，一位24岁活力阳光的泰国年轻女大学生，利落高马尾黑发、清爽空气刘海，身穿蓝白细条纹休闲T恤、肩背帆布包，站在泰国明亮干净的便利店彩色饮品冷柜前（背景柔和虚化），面带亲切灿烂微笑直视镜头，头顶上方留白充足，画面无任何文字、logo、水印。",
    ),
    (
        "Ep13",
        "thai-1000-13-cute-shop",
        "《泰国人逛街嘴上说“太可爱”其实疯狂心动》",
        "22岁时尚博主风女生（法式卷发+贝雷帽）· 暹罗广场市集",
        "竖屏 9:16 真人实拍半身肖像照，自然柔和日光质感，一位22岁甜美时髦的泰国年轻女生，栗棕色法式微卷长发，戴米杏色针织贝雷帽与珍珠耳钉，身穿奶黄色针织短袖开衫，站在曼谷暹罗广场潮流露天市集（温暖灯光与潮流摊位柔和虚化），面带甜美心动微笑直视镜头，头顶上方留白充足，画面无任何文字、水印。",
    ),
    (
        "Ep14",
        "thai-1000-14-yummy",
        "《泰国人说“真香/绝了”从来不直说好吃》",
        "25岁吃货暖男（圆框眼镜+米色卫衣）· 芒果糯米饭甜品店",
        "竖屏 9:16 真人实拍半身肖像照，温暖自然光实拍质感，一位25岁亲切爱笑的泰国年轻暖男，干净短黑发，戴复古圆框金属眼镜，身穿暖米色简约圆领卫衣，坐在曼谷温暖木质泰式甜品店桌前，桌上放着一盘金黄芒果糯米饭（背景柔和虚化），面带满足灿烂笑容直视镜头，头顶上方留白充足，画面无任何文字、水印。",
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

    def click_xy(self, x: float, y: float):
        self.call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": x, "y": y, "button": "left", "clickCount": 1})
        self.call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": x, "y": y, "button": "left", "clickCount": 1})

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass


def list_gen_imgs(cdp: TabCDP) -> list[str]:
    return cdp.ev("""(() => {
      return [...document.querySelectorAll("img")]
        .filter(i => i.naturalWidth >= 400 && i.naturalHeight >= 500 && (i.src || "").startsWith("http"))
        .map(i => i.src);
    })()""") or []


def build_review_html(results: list[dict]):
    cards = []
    for r in results:
        cards.append(f"""
        <div class="card">
          <div class="head"><span class="ep">{r['ep']}</span><span class="title">{r['title']}</span></div>
          <div class="cast">{r['cast']}</div>
          <img src="file://{r['path']}" alt="{r['ep']}" />
          <div class="foot">文件：{r['path']}</div>
        </div>
        """)
    html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8"><title>Ep11–Ep14 新人物定妆照审定</title>
<style>
  body {{ font-family: -apple-system, "PingFang SC", sans-serif; background:#0f141b; color:#f3f6fb; padding:28px; }}
  h1 {{ font-size:24px; margin-bottom:6px; }}
  p {{ color:#93a1b5; font-size:14px; margin-bottom:20px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(280px, 1fr)); gap:18px; }}
  .card {{ background:#171f2b; border:1px solid rgba(255,255,255,0.1); border-radius:16px; padding:14px; }}
  .head {{ display:flex; align-items:center; gap:8px; margin-bottom:6px; }}
  .ep {{ background:#f5b742; color:#191105; font-weight:700; font-size:12px; padding:2px 8px; border-radius:6px; }}
  .title {{ font-weight:700; font-size:14px; }}
  .cast {{ font-size:12px; color:#93a1b5; margin-bottom:10px; }}
  img {{ width:100%; border-radius:10px; display:block; }}
  .foot {{ font-size:11px; color:#6b7a90; margin-top:8px; word-break:break-all; }}
</style></head>
<body>
  <h1>Ep11–Ep14 全新人物定妆照审定</h1>
  <p>请核对人物长相、发型、服装与背景，直接告诉我哪几位通过（例如「全通过」或「Ep11 换短发」），通过的人物我将锁定为 anchor.png 自动生成整集。</p>
  <div class="grid">{''.join(cards)}</div>
</body></html>"""
    out = REPO / "projects/_shared/flow_live/character_review.html"
    out.write_text(html, encoding="utf-8")
    return out


def main() -> int:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json", timeout=10).read())
    t = next(x for x in tabs if x["id"] == TAB_ID)
    cdp = TabCDP(t["webSocketDebuggerUrl"])
    results = []
    try:
        cdp.call("Page.bringToFront")
        time.sleep(0.8)
        cdp.call("Page.navigate", {"url": "https://jimeng.jianying.com/ai-tool/generate/?type=image"})
        for _ in range(20):
            if cdp.ev("""[...document.querySelectorAll(".tiptap.ProseMirror")].some(e => e.offsetParent)"""):
                break
            time.sleep(1.0)
        time.sleep(1.5)

        # Switch ratio to 9:16
        cdp.ev("""[...document.querySelectorAll("button")].find(b=>b.offsetParent&&/1:1|16:9|3:4|9:16|自动/.test(b.innerText||""))?.click()""")
        time.sleep(0.8)
        cdp.ev("""[...document.querySelectorAll("*")].filter(e=>e.offsetParent&&e.children.length<=1&&(e.innerText||"").trim()==="9:16").pop()?.click()""")
        time.sleep(0.6)
        cdp.ev("""document.dispatchEvent(new KeyboardEvent("keydown", {key:"Escape", bubbles:true}))""")

        for ep, pid, title, cast, prompt in CHARACTERS:
            out = REPO / "projects" / pid / "assets/raw/anchor.png"
            out.parent.mkdir(parents=True, exist_ok=True)
            if out.exists() and out.stat().st_size > 30_000:
                print(f"→ {ep} anchor already exists, skip", flush=True)
                results.append({"ep": ep, "title": title, "cast": cast, "path": str(out)})
                continue

            known = set(list_gen_imgs(cdp))
            print(f"\n=== {ep} ({pid}) known_imgs={len(known)} ===", flush=True)
            ed_rect = cdp.ev("""(() => {
              const eds = [...document.querySelectorAll(".tiptap.ProseMirror")].filter(e => e.offsetParent);
              const ed = eds[eds.length - 1];
              if (!ed) return null;
              ed.focus();
              const sel = window.getSelection();
              const range = document.createRange();
              range.selectNodeContents(ed);
              sel.removeAllRanges(); sel.addRange(range);
              document.execCommand("delete");
              const r = ed.getBoundingClientRect();
              return {x: r.left + 30, y: r.top + 20};
            })()""")
            if not ed_rect:
                print("✗ No editor", flush=True)
                break
            cdp.click_xy(ed_rect["x"], ed_rect["y"])
            time.sleep(0.3)
            cdp.call("Input.insertText", {"text": prompt})
            time.sleep(1.2)

            submitted = cdp.ev("""(() => {
              const btns = [...document.querySelectorAll("button")].filter(b => {
                const r = b.getBoundingClientRect();
                return b.offsetParent && r.top > 700 && /lv-btn-primary/.test(b.className || "");
              });
              const b = btns[btns.length - 1];
              if (!b || b.disabled) return "DISABLED";
              b.click();
              return "CLICKED";
            })()""")
            print("  submit:", submitted, flush=True)
            if submitted != "CLICKED":
                break

            end = time.time() + 120
            got = None
            while time.time() < end:
                time.sleep(6)
                tail = (cdp.ev("document.body.innerText") or "")[-400:]
                if re.search(r"积分不足|开通会员|余额不足", tail):
                    print("⏸ 积分不足，停机", flush=True)
                    break
                cur = [u for u in list_gen_imgs(cdp) if u not in known]
                if cur:
                    got = cur[-1]
                    break
            if not got:
                print(f"  ✗ no image generated for {ep}", flush=True)
                continue
            req = urllib.request.Request(got, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://jimeng.jianying.com/"})
            with urllib.request.urlopen(req, timeout=60) as r:
                out.write_bytes(r.read())
            print(f"  ✓ saved {out} ({out.stat().st_size // 1024} KB)", flush=True)
            results.append({"ep": ep, "title": title, "cast": cast, "path": str(out)})
            time.sleep(3)
    finally:
        cdp.close()

    if results:
        page = build_review_html(results)
        print("REVIEW_PAGE:", page, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
