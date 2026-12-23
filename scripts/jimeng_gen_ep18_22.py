#!/usr/bin/env python3
"""即梦出图：趣味泰语 Ep18–22「生活高频词」新人物定妆照（用户 2026-12-10：即梦每天 40 分先给趣味视频·生活高频词）。

两个即梦号轮流出：号 1 出每个人物的 A 版，号 2 出 B 版；还有余额就再出 C 版，直到花费超过余额。
每次提交即梦给 4 张，全部存成 assets/raw/anchor_cand_<版>_<k>.png，用户挑中的再复制成 anchor.png。
只出图，不点任何会员/购买入口；出现「积分不足/开通会员」立即停。

Usage: python3 scripts/jimeng_gen_ep18_22.py [--budget1 40] [--budget2 40]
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
from jimeng_run import connect  # noqa: E402
from jimeng_video_short import click, cost  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
ACCOUNTS = [("6709E8CF204FB95956B59B45C6912426", "即梦 1 (zach)"), ("CB57F817554B7D9FAAA9EE33D14A5A39", "即梦 2 (用户2601)")]
TAIL = "直视镜头自然微笑，人物居中、头顶留白充足，真实手机实拍质感，无美颜磨皮、无韩系冷白皮滤镜、无任何文字水印。"
BASE = "竖屏 9:16 真实手机实拍半身肖像照，地道泰国本土长相："

CHARS = [
    ("Ep18", "thai-1000-18-spicy", "泰国点餐说不辣也能辣哭你", "เผ็ด / ไม่เผ็ด / เผ็ดนิดหน่อย / ห่อกลับบ้าน",
     "26岁泰国路边摊女老板 · 曼谷街头青木瓜沙拉摊",
     "一位26岁爽朗能干的泰国本土女生，健康暖蜜色小麦肤色、深邃大眼、自然浓眉、灿烂笑容，乌黑长发高高扎成丸子头、额前几缕碎发，穿橙色短袖T恤系着格纹围裙，站在曼谷街头的青木瓜沙拉小摊后，面前石臼与一排青柠辣椒（背景摩托车与夜市暖灯柔和虚化），"),
    ("Ep19", "thai-1000-19-near", "泰国人说很近其实还要走很远", "ใกล้ / ไกล / ตรงไป / เลี้ยว",
     "32岁摩的大哥 · 曼谷巷口摩托出租站",
     "一位32岁憨厚幽默的泰国本土男生，晒黑的健康小麦肤色、浓眉、笑出眼角细纹，短黑发，穿曼谷摩的司机标志性的亮橙色号码背心套在白T恤外，跨坐在摩托车上，身后是曼谷小巷口的摩的等候站与蓝色路牌（背景柔和虚化），"),
    ("Ep20", "thai-1000-20-hot", "泰国人喊热死了有四种说法", "ร้อน / ร้อนมาก / หนาว / น้ำแข็ง",
     "24岁上班族女生 · 曼谷轻轨站台手持小风扇",
     "一位24岁元气的泰国本土女生，自然暖棕肤色、深邃双眼皮大眼、俏皮笑容，齐肩黑发被汗微微贴在额角，穿浅蓝色短袖衬衫，手里举着一把粉色手持小风扇对着脸吹，站在曼谷高架轻轨站台上（背景城市天际线与刺眼阳光柔和虚化），"),
    ("Ep21", "thai-1000-21-unwell", "泰国人说不舒服不一定是生病", "ไม่สบาย / สบายใจ / เหนื่อย / อิ่ม",
     "28岁温柔药房店员 · 曼谷社区小药房",
     "一位28岁温柔亲切的泰国本土女生，健康暖蜜肤色、柔和大眼、自然眉形、温暖微笑，黑色长发低低挽在脑后，穿白色短袖药剂师工作服、胸口别着名牌（名牌无文字），站在曼谷社区小药房的柜台后，身后货架摆满药盒（背景柔和虚化），"),
    ("Ep22", "thai-1000-22-howareyou", "泰国人问你好吗别只会说很好", "สบายดีไหม / สบายดี / ไม่ค่อยสบาย / เรื่อยๆ",
     "60岁菜市场阿姨 · 曼谷清晨菜市场",
     "一位60岁慈祥热情的泰国本土阿姨，白皙偏暖的自然肤色、笑出深深的眼角纹、花白短卷发，穿紫色碎花短袖上衣，站在曼谷清晨传统菜市场自己的蔬果摊前，面前堆着香蕉与青柠（背景遮阳棚与晨光柔和虚化），"),
]
VARIANTS = {
    "A": "",
    "B": "换一个角度：身体微微侧向一边、回头看向镜头，",
    "C": "换一种光线：傍晚暖橙色自然光，",
}


def gen_imgs(cdp) -> list[str]:
    return cdp.ev("""[...document.querySelectorAll('img')].filter(i=>i.naturalWidth>=400&&i.naturalHeight>=500&&(i.src||'').startsWith('http')).map(i=>i.src)""") or []


def fill_prompt(cdp, text: str) -> bool:
    import sys as _s; _s.path.insert(0, "/Users/zhenyusong/projects/OpenMontage/scripts"); import pron_prompt as _pp; _pp.guard(text, 'scripts/jimeng_gen_ep18_22.py')  # 12-19 谐音硬拦截
    r = cdp.ev("""(() => { const e=[...document.querySelectorAll('.tiptap.ProseMirror')].filter(x=>x.offsetParent).pop();
      if(!e) return null; const b=e.getBoundingClientRect(); return {x:b.left+30,y:b.top+18}; })()""")
    if not r:
        return False
    click(cdp, r["x"], r["y"])
    time.sleep(0.2)
    for key, code, vk, mod in (("a", "KeyA", 65, 4), ("Backspace", "Backspace", 8, 0)):
        for typ in ("keyDown", "keyUp"):
            cdp.call("Input.dispatchKeyEvent", {"type": typ, "modifiers": mod, "key": key, "code": code, "windowsVirtualKeyCode": vk})
    time.sleep(0.3)
    cdp.call("Input.insertText", {"text": text})
    time.sleep(1.2)
    # 图片页有两个重叠的编辑器，字会进其中一个（多半是第一个），取最长的那个判断
    got = cdp.ev("""Math.max(0,...[...document.querySelectorAll('.tiptap.ProseMirror')].filter(x=>x.offsetParent).map(e=>(e.innerText||'').length))""") or 0
    return got > 40


def submit(cdp) -> bool:
    return cdp.ev("""(() => { const b=[...document.querySelectorAll('button')].filter(b=>b.offsetParent&&/lv-btn-primary/.test(b.className||'')&&b.getBoundingClientRect().top>700).pop();
      if(!b||b.disabled) return false; b.click(); return true; })()""") is True


def blocked(cdp) -> bool:
    tail = cdp.ev("document.body.innerText") or ""
    return bool(re.search(r"积分不足|余额不足|升级会员即可|购买积分", tail[-3000:]))


def close_popups(cdp):
    cdp.ev("""document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))""")
    cdp.ev("""[...document.querySelectorAll('[class*=close],[aria-label=close],[aria-label=关闭]')].filter(e=>e.offsetParent&&e.closest('.lv-modal,[role=dialog]')).forEach(e=>e.click())""")


def grab_latest(cdp, n: int) -> list[str]:
    """缩略图只有 203×360 且签名链接不能改尺寸 → 逐张点开大图查看器取 608×1080 的图（带「AI生成」角标）。"""
    cdp.ev("[...document.querySelectorAll('*')].filter(e=>e.offsetParent&&(e.innerText||'').trim()==='回到底部').pop()?.click()")
    time.sleep(1.5)
    th = json.loads(cdp.ev("""JSON.stringify([...document.querySelectorAll('img')].filter(i=>{const r=i.getBoundingClientRect();return i.offsetParent&&r.left>250&&r.width>150&&r.height>150&&r.top>0&&r.top<window.innerHeight}).map(i=>{const r=i.getBoundingClientRect();return [r.top,r.left,r.left+r.width/2,r.top+r.height/2]}).sort((a,b)=>a[0]-b[0]||a[1]-b[1]))""") or "[]")[-n:]
    urls = []
    for *_, x, y in th:
        click(cdp, x, y)
        time.sleep(2.5)
        urls.append(cdp.ev("""(()=>{const im=[...document.querySelectorAll('img')].filter(i=>i.offsetParent&&i.naturalWidth>=500).sort((a,b)=>b.getBoundingClientRect().width-a.getBoundingClientRect().width);return im[0]?im[0].src:null})()"""))
        for typ in ("keyDown", "keyUp"):
            cdp.call("Input.dispatchKeyEvent", {"type": typ, "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
        time.sleep(1.2)
    return [u for u in urls if u]


def set_count(cdp, n: int) -> bool:
    """把「4张」改成 n 张（余额不够 4 张时用）。"""
    cdp.ev("[...document.querySelectorAll('*')].filter(e=>e.offsetParent&&e.children.length===0&&/^\\d张$/.test((e.innerText||'').trim())).pop()?.click()")
    time.sleep(0.8)
    ok = cdp.ev(f"(()=>{{const o=[...document.querySelectorAll('*')].filter(e=>e.offsetParent&&e.children.length===0&&(e.innerText||'').trim()==='{n}张');if(!o.length)return false;o[o.length-1].click();return true}})()")
    time.sleep(0.6)
    return ok is True


def run_account(tab: str, name: str, budget: int, jobs: list[tuple]) -> list[dict]:
    cdp = connect(tab)
    done = []
    try:
        cdp.call("Page.bringToFront")
        cdp.call("Page.navigate", {"url": "https://jimeng.jianying.com/ai-tool/generate/?type=image"})
        for _ in range(25):
            time.sleep(1)
            if cdp.ev("[...document.querySelectorAll('.tiptap.ProseMirror')].some(e=>e.offsetParent)"):
                break
        time.sleep(2)
        close_popups(cdp)
        cdp.ev("""[...document.querySelectorAll('button')].find(b=>b.offsetParent&&/1:1|16:9|3:4|9:16|自动/.test(b.innerText||''))?.click()""")
        time.sleep(0.8)
        cdp.ev("""[...document.querySelectorAll('*')].filter(e=>e.offsetParent&&e.children.length<=1&&(e.innerText||'').trim()==='9:16').pop()?.click()""")
        time.sleep(0.6)
        close_popups(cdp)
        left = budget
        for ver, (ep, pid, title, words, cast, desc) in jobs:
            outdir = REPO / "projects" / pid / "assets/raw"
            outdir.mkdir(parents=True, exist_ok=True)
            if list(outdir.glob(f"anchor_cand_{ver}_*.png")):
                print(f"→ [{name}] {ep}{ver} 已有，跳过", flush=True)
                continue
            if not fill_prompt(cdp, BASE + desc + VARIANTS[ver] + TAIL):
                print(f"✗ [{name}] 提示词没填进去，停", flush=True)
                break
            per = cost(cdp)  # 按钮旁的数字是「每张」的价（实测 4/张，一次出 4 张 = 16）
            if per is None:
                print(f"✗ [{name}] 读不到价格，停", flush=True)
                break
            n = min(4, left // per)
            if n < 1:
                print(f"⏸ [{name}] 余额 {left} 不够一张（{per}/张），停", flush=True)
                break
            if n < 4 and not set_count(cdp, n):
                print(f"⏸ [{name}] 余额只够 {n} 张，但改不了张数，停", flush=True)
                break
            c = per * n
            print(f"=== [{name}] {ep}{ver} {n} 张 × {per} = {c}，剩 {left}", flush=True)
            if not submit(cdp):
                print(f"✗ [{name}] 提交按钮不可点，停", flush=True)
                break
            time.sleep(3)
            if blocked(cdp):
                close_popups(cdp)
                print(f"⏸ [{name}] 提示积分不足/需会员，停（未购买）", flush=True)
                break
            left -= c
            time.sleep(45)  # 出 4 张约 30–60 秒
            for _ in range(12):
                if "生成中" not in (cdp.ev("document.body.innerText") or "")[-3000:]:
                    break
                time.sleep(10)
            time.sleep(3)
            new = grab_latest(cdp, n)
            for k, u in enumerate(new):
                req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://jimeng.jianying.com/"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    (outdir / f"anchor_cand_{ver}_{k}.png").write_bytes(r.read())
            print(f"  ✓ {ep}{ver} 存了 {len(new)} 张", flush=True)
            done.append({"ep": ep, "ver": ver, "cost": c, "n": len(new)})
            time.sleep(2)
    finally:
        cdp.close()
    return done


def review_page():
    cards = []
    for ep, pid, title, words, cast, _ in CHARS:
        imgs = sorted((REPO / "projects" / pid / "assets/raw").glob("anchor_cand_*.png"))
        tiles = "".join(f'<figure><img src="file://{p}"><figcaption>{p.stem.replace("anchor_cand_", "")}</figcaption></figure>' for p in imgs)
        cards.append(f'<section><h2><b>{ep}</b> {title}</h2><p>{words} · {cast}</p><div class="g">{tiles or "（今天还没出）"}</div></section>')
    html = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><title>趣味泰语 Ep18–22 定妆照</title><style>
body{{font-family:-apple-system,"PingFang SC",sans-serif;background:#101418;color:#eef2f5;padding:28px}}
h1{{font-size:24px}} h2{{font-size:17px;margin:26px 0 4px}} h2 b{{background:#f2b33d;color:#1a1204;padding:2px 8px;border-radius:6px;font-size:13px;margin-right:6px}}
p{{color:#93a1b0;font-size:13px;margin:0 0 10px}} .g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px}}
figure{{margin:0}} img{{width:100%;border-radius:8px;display:block}} figcaption{{font-size:12px;color:#7d8b99;text-align:center;margin-top:4px}}
</style></head><body><h1>趣味泰语 · 生活高频词 Ep18–22 新人物定妆照</h1>
<p>每位挑一张（例如「Ep18 A_2、Ep19 B_0」），或说哪位要换造型。挑中的复制成 anchor.png 后再开拍。</p>{''.join(cards)}</body></html>"""
    page = REPO / "projects/_shared/flow_live/character_review_ep18_22.html"
    page.write_text(html, encoding="utf-8")
    print("REVIEW_PAGE:", page, flush=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget1", type=int, default=40)
    ap.add_argument("--budget2", type=int, default=40)
    a = ap.parse_args()
    for ep, pid, title, words, cast, _ in CHARS:
        pj = REPO / "projects" / pid / "script_seed.json"
        if not pj.exists():
            pj.parent.mkdir(parents=True, exist_ok=True)
            pj.write_text(json.dumps({"ep": ep, "pid": pid, "title": title, "words": words.split(" / "), "cast": cast,
                                      "series": "泰语千词 · 趣味泰语", "theme": "生活高频词"}, ensure_ascii=False, indent=1))
    jobs1 = [("A", c) for c in CHARS]  # 一次 4 张 = 16 分，每号 40 分只够 2 个半人物 → 每人只出 A 版
    jobs2 = [("A", c) for c in CHARS]  # 号 1 已出的会跳过，号 2 接着出剩下的人物
    r1 = run_account(ACCOUNTS[0][0], ACCOUNTS[0][1], a.budget1, jobs1)
    r2 = run_account(ACCOUNTS[1][0], ACCOUNTS[1][1], a.budget2, jobs2)
    (REPO / "projects/_shared/flow_live/jimeng_ep18_22_last_run.json").write_text(
        json.dumps({"acct1": r1, "acct2": r2}, ensure_ascii=False, indent=1))
    print("USED:", sum(x["cost"] for x in r1), sum(x["cost"] for x in r2), flush=True)
    review_page()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
