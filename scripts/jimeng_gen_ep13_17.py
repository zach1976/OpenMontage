#!/usr/bin/env python3
"""Generate 9:16 character anchor portraits for Ep13-Ep17 across Jimeng #1 (40 credits) & #2 (25 credits),
sync today's Jimeng credit usage to videopublisher, and build character_review_ep13_17.html."""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jimeng_gen_portraits as jp
import report_ai_credits as rc

REPO = Path(__file__).resolve().parent.parent

BATCHES = [
    (
        "06633F741EA16E3A2EC0E441CE11126E",
        "即梦 1 (zach)",
        40,
        [
            (
                "Ep13",
                "thai-1000-13-cute-shop",
                "《泰国人逛街嘴上说“太可爱”其实疯狂心动》",
                "22岁地道泰国甜美女生（健康暖蜜肤色+热带棉麻吊带/短袖）· 暹罗广场夜市集",
                "竖屏 9:16 真实手机实拍半身肖像照，地道泰国本土长相：一位22岁真实可爱的泰国本土女生，健康自然暖蜜色小麦肤色、深邃灵动双眼皮大眼、自然野生眉、亲切灿烂笑容，乌黑自然微卷长发随性披肩、耳边别着一朵小花发夹，身穿热带清爽淡杏色棉麻方领短袖上衣，站在曼谷暹罗广场热闹露天潮流市集（泰文霓虹招牌与热带灯光柔和虚化），直视镜头自然微笑，人物居中、头顶留白充足，无美颜磨皮、无韩系冷白滤镜、无任何文字水印。",
            ),
            (
                "Ep14",
                "thai-1000-14-yummy",
                "《泰国人说“真香/绝了”从来不直说好吃》",
                "25岁地道泰国吃货暖男（自然小麦肤色+清爽短袖Polo）· 曼谷芒果糯米饭老店",
                "竖屏 9:16 真实手机实拍半身肖像照，地道泰国本土长相：一位25岁阳光亲切的泰国本土男生，自然健康小麦肤色、浓眉大眼、轮廓立体、咧嘴灿烂笑容，利落清爽短黑发，身穿浅卡其色透气棉质短袖T恤，坐在曼谷热带木质泰式甜品老店桌前，桌上摆着一盘金黄芒果糯米饭（背景泰式吊扇与暖灯柔和虚化），直视镜头自然微笑，人物居中、头顶留白充足，无美颜磨皮、无东亚网红感、无任何文字水印。",
            ),
            (
                "Ep15",
                "thai-1000-15-awkward",
                "《泰国人表达“社死/尴尬”居然这样说》",
                "24岁地道泰国元气女生（自然暖棕肤色+清爽马尾）· 曼谷文青咖啡书店",
                "竖屏 9:16 真实手机实拍半身肖像照，地道泰国本土长相：一位24岁元气灵动的泰国本土女生，自然健康暖蜜肤色、深邃大眼、自然浓眉、俏皮笑容，乌黑长发扎成清爽低马尾、两侧自然碎发，身穿热带清爽橄榄绿纯棉短袖衬衫，站在曼谷木质热带绿植与书架的本地咖啡书店里（背景柔和虚化），直视镜头微笑，人物居中、头顶留白充足，无美颜滤镜、无任何文字水印。",
            ),
            (
                "Ep16",
                "thai-1000-16-bar-refuse",
                "《泰国人拒绝喝酒/蹦迪的4句保命神句》",
                "29岁地道泰国松弛帅哥（小麦肤色+花纹古巴领衬衫）· 曼谷露天清吧",
                "竖屏 9:16 真实手机实拍半身肖像照，地道泰国本土长相：一位29岁松弛幽默的泰国本土男生，自然晒黑健康小麦肤色、深邃双眼、自然浓眉微带胡茬、爽朗放松微笑，自然微卷黑短发，身穿曼谷街头常见深藏蓝暗纹透气古巴领短袖衬衫，坐在曼谷暖黄串灯露天清吧吧台前（背景热带绿植与暖光虚化），直视镜头，人物居中、头顶留白充足，无美颜磨皮、无任何文字水印。",
            ),
        ],
    ),
    (
        "741FAF59854DD5EDB97171A71F4E524D",
        "即梦 2 (用户2601)",
        25,
        [
            (
                "Ep17",
                "thai-1000-17-taxi",
                "《泰国打车说错这4句直接被绕路》",
                "28岁地道泰国阳光帅哥（健康小麦肤色+白亚麻短袖）· 曼谷粉红出租车街头",
                "竖屏 9:16 真实手机实拍半身肖像照，地道泰国本土长相：一位28岁阳光随性的泰国本土男生，自然健康小麦肤色、深邃眉眼、轮廓立体、爽朗大笑，利落短黑发，身穿清爽白色亚麻短袖衬衫、领口挂着黑框墨镜，站在曼谷热带阳光街头（背景虚化的亮粉与亮黄泰国出租车及椰子树影），直视镜头，人物居中、头顶留白充足，无美颜滤镜、无任何文字水印。",
            ),
        ],
    ),
]


def run_batch(tab_id: str, account_name: str, init_credits: int, chars: list) -> tuple[list[dict], int]:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json", timeout=10).read())
    t = next(x for x in tabs if x["id"] == tab_id)
    cdp = jp.TabCDP(t["webSocketDebuggerUrl"])
    results = []
    done_count = 0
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

        for ep, pid, title, cast, prompt in chars:
            out = REPO / "projects" / pid / "assets/raw/anchor.png"
            out.parent.mkdir(parents=True, exist_ok=True)
            if out.exists() and out.stat().st_size > 30_000:
                print(f"→ [{account_name}] {ep} already exists, skip", flush=True)
                results.append({"ep": ep, "title": title, "cast": cast, "path": str(out)})
                continue

            known = set(jp.list_gen_imgs(cdp))
            print(f"\n=== [{account_name}] {ep} ({pid}) known={len(known)} ===", flush=True)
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
            time.sleep(0.2)
            cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "modifiers": 4, "key": "a", "code": "KeyA", "windowsVirtualKeyCode": 65})
            cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "modifiers": 4, "key": "a", "code": "KeyA", "windowsVirtualKeyCode": 65})
            cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Backspace", "code": "Backspace", "windowsVirtualKeyCode": 8})
            cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Backspace", "code": "Backspace", "windowsVirtualKeyCode": 8})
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
                time.sleep(5)
                tail = (cdp.ev("document.body.innerText") or "")[-400:]
                if re.search(r"积分不足|开通会员|余额不足", tail):
                    print("⏸ 积分不足，停机", flush=True)
                    break
                cur = [u for u in jp.list_gen_imgs(cdp) if u not in known]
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
            done_count += 1
            time.sleep(2.5)
    finally:
        cdp.close()
    return results, done_count


def main() -> int:
    all_results = []
    credit_items = []
    today = dt.date.today().isoformat()
    for tab_id, account_name, init_credits, chars in BATCHES:
        res, done = run_batch(tab_id, account_name, init_credits, chars)
        all_results.extend(res)
        used = done * 10
        rem = max(0, init_credits - used)
        eps = ", ".join(r["ep"] for r in res)
        credit_items.append({
            "date": today,
            "provider": "jimeng",
            "account_name": account_name,
            "unit": "积分",
            "daily_limit": init_credits,
            "used": used,
            "remaining": rem,
            "clips_done": done,
            "reset_info": "每日签到积分（Seedream 5.5 出图10积分/次）",
            "note": f"已出 {eps} 9:16 定妆照 anchor.png（剩 {rem} 积分）",
        })

    if credit_items:
        resp = rc.upsert_items(credit_items)
        print("CREDITS_SYNCED:", resp.get("ok"), flush=True)

    if all_results:
        cards = []
        for r in all_results:
            cards.append(f"""
            <div class="card">
              <div class="head"><span class="ep">{r['ep']}</span><span class="title">{r['title']}</span></div>
              <div class="cast">{r['cast']}</div>
              <img src="file://{r['path']}" alt="{r['ep']}" />
              <div class="foot">文件：{r['path']}</div>
            </div>
            """)
        html_doc = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8"><title>Ep13–Ep17 新人物定妆照审定</title>
<style>
  body {{ font-family: -apple-system, "PingFang SC", sans-serif; background:#0f141b; color:#f3f6fb; padding:28px; }}
  h1 {{ font-size:24px; margin-bottom:6px; }}
  p {{ color:#93a1b5; font-size:14px; margin-bottom:20px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(260px, 1fr)); gap:18px; }}
  .card {{ background:#171f2b; border:1px solid rgba(255,255,255,0.1); border-radius:16px; padding:14px; }}
  .head {{ display:flex; align-items:center; gap:8px; margin-bottom:6px; }}
  .ep {{ background:#f5b742; color:#191105; font-weight:700; font-size:12px; padding:2px 8px; border-radius:6px; }}
  .title {{ font-weight:700; font-size:14px; }}
  .cast {{ font-size:12px; color:#93a1b5; margin-bottom:10px; }}
  img {{ width:100%; border-radius:10px; display:block; }}
  .foot {{ font-size:11px; color:#6b7a90; margin-top:8px; word-break:break-all; }}
</style></head>
<body>
  <h1>Ep13–Ep17 全新人物定妆照审定</h1>
  <p>请核对人物长相、发型、服装与背景，直接告诉我哪几位通过（例如「全通过」或「Ep15 换造型」），通过的人物我将锁定为 anchor.png 自动生成整集。</p>
  <div class="grid">{''.join(cards)}</div>
</body></html>"""
        page = REPO / "projects/_shared/flow_live/character_review_ep13_17.html"
        page.write_text(html_doc, encoding="utf-8")
        print("REVIEW_PAGE:", page, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
