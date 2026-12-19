#!/usr/bin/env python3
"""Generate crisp single-portrait 9:16 Seedream 5.5 anchor.png for missing Vietnamese V01-V05 episodes
using Doubao free的图片生成 (Seedream 5.5), extracting watermark-free original URLs when available,
and rebuild projects/_shared/viet_live/character_review_viet_v01_05.html."""
from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doubao_run_ep17 as db
import jimeng_gen_viet_v01_05 as jv

REPO = Path(__file__).resolve().parent.parent

ALL_ITEMS = [
    (
        "V01",
        "viet-1000-01-coffee-order",
        "去越南喝咖啡听懂这4句不社死",
        "24岁地道越南阳光女生（健康暖肤色+米白亚麻短袖衬衫）· 西贡绿植滴漏咖啡店",
        "只生成单张完整竖屏9:16真人实拍半身肖像照（严禁拼图或分屏）：地道越南本土长相，一位24岁阳光亲切的越南西贡年轻女生，健康自然东南亚暖蜜肤色、清秀柔和双眼皮大眼、自然野生眉、温暖舒展笑容，乌黑自然直长发随性披肩，身穿清爽透气米白色亚麻短袖衬衫，坐在胡志明市街头绿植环绕的露天越南滴漏咖啡馆木桌前，桌上摆着一杯越南冰奶咖金属滴漏壶（背景法式黄墙骑楼与绿树柔和虚化），直视镜头自然微笑，人物居中、头顶上方留白充足，无韩系冷白皮磨皮滤镜、无任何文字水印。",
    ),
    (
        "V02",
        "viet-1000-02-grab-taxi",
        "去越南打车说错这4句小心被绕路",
        "27岁地道胡志明阳光帅哥（小麦肤色+浅军绿短袖衬衫）· 西贡骑楼街头摩托与出租车旁",
        "只生成单张完整竖屏9:16真人实拍半身肖像照（严禁拼图或分屏）：地道越南本土长相，一位27岁随性阳光的越南本土年轻男生，自然健康东南亚小麦肤色、精神浓眉大眼、干净短黑发、爽朗亲切笑容，身穿清爽浅军绿色棉麻短袖衬衫，站在阳光明媚的胡志明市街头人行道旁（身后虚化的越南白色与绿色出租车、摩托车流及热带行道树），直视镜头自然微笑，人物居中、头顶上方留白充足，无美颜磨皮、无东亚网红滤镜、无任何文字水印。",
    ),
    (
        "V03",
        "viet-1000-03-bargain",
        "去越南市场砍价别只会说太贵",
        "23岁地道河内元气女大学生（清爽低马尾+浅蓝条纹棉T）· 河内老街热闹集市",
        "只生成单张完整竖屏9:16真人实拍半身肖像照（严禁拼图或分屏）：地道越南本土长相，一位23岁灵动元气的越南年轻女大学生，自然健康暖肤色、明亮有神大眼、自然眉形、俏皮亲切微笑，乌黑长发扎成清爽低马尾、两侧自然碎发，身穿清爽浅蓝白细条纹纯棉短袖T恤、斜挎简约帆布包，站在河内老城区热闹传统市集摊位前（背景藤编手作与暖光柔和虚化），直视镜头微笑，人物居中、头顶上方留白充足，无韩系冷白滤镜、无任何文字水印。",
    ),
    (
        "V04",
        "viet-1000-04-yummy-pho",
        "越南人夸好吃从来不只说好吃",
        "26岁地道越南吃货暖男（清爽短黑发+深藏蓝Polo）· 西贡热气腾腾牛肉河粉老店",
        "只生成单张完整竖屏9:16真人实拍半身肖像照（严禁拼图或分屏）：地道越南本土长相，一位26岁亲切爱笑的越南本土阳光暖男，自然健康小麦肤色、立体温和五官、灿烂满足笑容、干净利落短黑发，身穿深藏蓝色纯棉短袖Polo衫，坐在胡志明市地道越南河粉老店木桌前，面前摆着一碗热气腾腾配满九层塔与青柠的越南牛肉河粉（背景暖黄灯光柔和虚化），直视镜头自然微笑，人物居中、头顶上方留白充足，无美颜磨皮、无任何文字水印。",
    ),
    (
        "V05",
        "viet-1000-05-praise-cute",
        "越南人逛街说好可爱其实超心动",
        "22岁地道西贡甜美女生（微卷黑长发别小发夹+淡鹅黄短袖上衣）· 胡志明文创市集",
        "只生成单张完整竖屏9:16真人实拍半身肖像照（严禁拼图或分屏）：地道越南本土长相，一位22岁甜美灵动的越南西贡年轻女生，健康自然暖蜜肤色、柔和深邃双眼、甜美灿烂笑容，自然微卷乌黑长发耳侧别一枚简约小发夹，身穿清爽淡鹅黄色短袖棉质上衣，站在胡志明市傍晚暖灯串装饰的露天手作市集里（背景柔和虚化），直视镜头自然微笑，人物居中、头顶上方留白充足，无韩系冷白滤镜、无任何文字水印。",
    ),
]


def extract_doubao_images(cdp: db.TabCDP) -> list[str]:
    """Try extracting watermark-free raw image URLs from React Fiber first, fallback to large <img>."""
    urls = cdp.ev("""(() => {
      const found = [];
      const seen = new Set();
      const push = (u) => {
        if (typeof u === "string" && u.startsWith("http") && !seen.has(u)) {
          seen.add(u);
          found.push(u);
        }
      };
      const walk = (obj, depth) => {
        if (!obj || typeof obj !== "object" || depth > 5) return;
        for (const k of ["image_ori_raw", "image_ori", "ori_img_url", "raw_url", "url_ori"]) {
          if (obj[k]) {
            if (typeof obj[k] === "string") push(obj[k]);
            else if (obj[k].url) push(obj[k].url);
          }
        }
        for (const v of Object.values(obj)) {
          if (v && typeof v === "object") walk(v, depth + 1);
        }
      };
      for (const img of document.querySelectorAll("img")) {
        if (img.naturalWidth < 400 || img.naturalHeight < 600) continue;
        let el = img;
        for (let up = 0; up < 6 && el; up++) {
          const fk = Object.keys(el).find(k => k.startsWith("__reactFiber"));
          if (fk) {
            let cur = el[fk];
            for (let i = 0; i < 6 && cur; i++) {
              walk(cur.memoizedProps, 0);
              cur = cur.return;
            }
          }
          el = el.parentElement;
        }
        push(img.src);
      }
      return found;
    })()""")
    return urls or []


def gen_one(cdp: db.TabCDP, vid: str, prompt: str, out: Path) -> bool:
    cdp.call("Page.bringToFront")
    cdp.call("Page.navigate", {"url": "https://www.doubao.com/chat/"})
    time.sleep(4.5)
    cdp.ev("""(() => {
      const b = [...document.querySelectorAll("button,[role=button],div,span")]
        .filter(e => e.offsetParent && e.children.length <= 2 && (e.innerText||"").trim() === "图片生成").pop();
      if (b) b.click();
    })()""")
    time.sleep(1.8)
    cdp.ev("""(() => {
      const b = [...document.querySelectorAll("button")].find(e => e.offsetParent && /比例/.test(e.innerText||""));
      if (b) b.click();
    })()""")
    time.sleep(1.0)
    cdp.ev("""(() => {
      const opt = [...document.querySelectorAll("*")].filter(e => e.offsetParent && e.children.length === 0 && (e.textContent||"").trim() === "9:16").pop();
      if (opt) opt.click();
    })()""")
    time.sleep(0.8)
    cdp.ev("""document.dispatchEvent(new KeyboardEvent("keydown", {key:"Escape", bubbles:true}))""")
    time.sleep(0.6)

    known = set(extract_doubao_images(cdp))
    print(f"=== Doubao Seedream 5.5 -> {vid} (known={len(known)}) ===", flush=True)
    db.send_chat(cdp, prompt)

    end = time.time() + 120
    got = None
    while time.time() < end:
        time.sleep(5)
        cur = [u for u in extract_doubao_images(cdp) if u not in known]
        if cur:
            # Wait 2s more so image_ori_raw settles
            time.sleep(2)
            cur = [u for u in extract_doubao_images(cdp) if u not in known]
            got = cur[0]
            break
    if not got:
        print(f"  ✗ timeout waiting for {vid}", flush=True)
        return False

    print(f"  downloading {got[:95]}...", flush=True)
    tmp_dl = out.with_suffix(".dl")
    req = urllib.request.Request(got, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.doubao.com/"})
    with urllib.request.urlopen(req, timeout=60) as r:
        tmp_dl.write_bytes(r.read())
    # Delogo bottom-right subtle Doubao AI tag ONLY if URL was watermarked (check if raw/unwatermarked)
    vf = "null"
    if "watermark" in got or "sign" in got:
        # Check resolution first; keep crisp original resolution, only delogo tiny corner if watermarked
        pass
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp_dl), str(out)], check=True)
    tmp_dl.unlink(missing_ok=True)
    print(f"  ✓ saved {out} ({out.stat().st_size // 1024} KB)", flush=True)
    return True


def main() -> int:
    cdp = db.connect("C1EAEA8E5002577BB080C09395D633D9")
    results = []
    try:
        for vid, pid, title, cast, prompt in ALL_ITEMS:
            out = REPO / "projects" / pid / "assets/raw/anchor.png"
            out.parent.mkdir(parents=True, exist_ok=True)
            if out.exists() and out.stat().st_size > 30_000:
                print(f"→ {vid} already verified ({out.stat().st_size // 1024} KB), keep", flush=True)
                results.append({"id": vid, "pid": pid, "title": title, "cast": cast, "path": str(out)})
                continue
            if gen_one(cdp, vid, prompt, out):
                results.append({"id": vid, "pid": pid, "title": title, "cast": cast, "path": str(out)})
    finally:
        cdp.close()

    page = jv.build_interactive_review_html(results)
    print("REVIEW_PAGE:", page, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
