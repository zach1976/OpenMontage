#!/usr/bin/env python3
"""越南招牌识字 · 实拍招牌（2026-12-18 立项，series_id=2，越南语千词）。

照搬泰语实拍招牌（seed_thai_signs_real.py）的结构：一块招牌一条；封面后看整块牌子并用编号框标出要学的位置，
逐词细讲（同一集第一次出现的词讲透 + 跟读，重复的只报中文），讲到哪个词大字就换成哪个词，结尾对着整块牌子再读一遍。

照片只走 Wikimedia Commons（CC 授权的真实越南招牌），署名写进 artifacts/photo_credit.json。
**只讲牌子上真有的字**，而且每个词都要是 viet1000 词条或词库例句里的原文子串（--check 逐个核）。
找不到合适实拍的选题（咖啡店菜单、换钱取钱）不做，不拿别的图冒充。

    python3 scripts/seed_viet_signs_real.py --check
    python3 scripts/seed_viet_signs_real.py
    P=viet-signboard-real-202612
    python3 scripts/build_thai_learning_batch.py $P && python3 scripts/synth_narration.py $P
    python3 scripts/assemble_thai_learning_batch.py $P && python3 scripts/render_thai_learning_batch.py $P
    python3 scripts/finalize_inventory_topup.py $P
"""
from __future__ import annotations

import glob
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import seed_inventory_topup_202611 as base  # noqa: E402

PID = "viet-signboard-real-202612"
PHO, BANHMI, PHARM = "pho_ga_bac_ha_laocai.jpg", "banh_mi_phuong_hoian.jpg", "pharmacy_vungtau.jpg"

CREDITS = {
    PHO: {"file": "File:2025-02-09 Vietnamese Phở Restaurant on Nguyễn Huệ Street, Phố Mới Ward, Lào Cai City.jpg",
          "author": "源義信", "license": "CC BY 4.0", "place": "老街市 Phở Gà Bắc Hà"},
    BANHMI: {"file": "File:Bánh Mì Phượng (2024) - img 01.jpg", "author": "Chainwit.", "license": "CC BY 4.0",
             "place": "会安 Bánh Mì Phượng"},
    PHARM: {"file": "File:Apoteko en Vũng Tàu.jpg", "author": "RG72", "license": "CC BY-SA 4.0", "place": "头顿 药店街"},
}


def bd(*pairs):
    return [{"thai": t, "chinese": c, "spoken_chinese": c + "。"} for t, c in pairs]


def it(vi, xie, zh, *pairs, cap=None):
    d = {"thai": vi, "homophone": xie, "chinese": zh}
    if pairs:
        d["breakdown"] = bd(*pairs)
    if cap:
        d["photoCaption"] = cap
    return d


# 卡片照片 crop=w:h:x:y（原图像素，2.68:1）
EPISODES = [
    {"title": "越南河粉店招牌看懂就会点", "lines": ["越南河粉招牌", "看懂就会点"], "slug": "viet_signboard_real_01",
     "hook": "越南河粉店门口的招牌，几个词就能看懂。", "accent": "#C8463C",
     "cover": {"mode": "full", "src": PHO},
     "items": [(it("Phở gà", "佛 嘎", "鸡肉河粉", ("Phở", "越南河粉"), ("gà", "鸡")), PHO, "1667:622:556:796"),
               (it("Phở chua", "佛 朱阿", "酸河粉", ("Phở", "越南河粉"), ("chua", "酸")), PHO, "778:290:1830:2420"),
               (it("Phở trộn", "佛 宗", "拌河粉", ("Phở", "越南河粉"), ("trộn", "拌")), PHO, "778:290:1830:2500"),
               (it("Phục vụ cả ngày", "富 武 嘎 艾", "全天营业", ("phục vụ", "服务"), ("cả ngày", "一整天")), PHO, "778:290:1830:2640")]},
    {"title": "越南法棍店招牌上写的是啥", "lines": ["越南法棍店", "招牌写的啥"], "slug": "viet_signboard_real_03",
     "hook": "越南法棍老店的木招牌，写着能买到什么。", "accent": "#8A4A22",
     "cover": {"mode": "band", "src": BANHMI, "crop": "1848:690:714:1008"},
     "items": [(it("Tiệm bánh mì", "点 班 米", "法棍面包店", ("tiệm", "店"), ("bánh mì", "越南法棍")), BANHMI, "1848:690:714:1008"),
               (it("Thịt heo, gà, chả", "替嘿欧 嘎 渣", "猪肉、鸡肉、肉饼", ("thịt heo", "猪肉"), ("gà", "鸡"), ("chả", "越式肉饼")), BANHMI, "1512:564:882:1302"),
               (it("Bánh ngọt các loại", "班 诺 嘎来", "各式甜点", ("bánh", "糕点"), ("ngọt", "甜"), ("các loại", "各种")), BANHMI, "1512:564:882:1302")]},
    {"title": "越南药店招牌认准这几个字", "lines": ["越南药店", "认准这几个字"], "slug": "viet_signboard_real_04",
     "hook": "在越南找药店，认准招牌上这几个字。", "accent": "#1E8A5A",
     "cover": {"mode": "band", "src": PHARM, "crop": "832:310:896:704"},
     "items": [(it("Nhà thuốc", "娘 托", "药店", ("nhà", "房子"), ("thuốc", "药")), PHARM, "608:227:1120:1872"),
               (it("Thuốc tây", "托 呆", "西药", ("thuốc", "药"), ("tây", "西方")), PHARM, "832:310:896:704"),
               (it("Mệt mỏi", "灭 莫伊", "疲劳", cap="广告上这样写"), PHARM, "528:197:624:1944")]},
]

# 逐词细讲：谐音 / 屏上一句（≤12 字）/ 旁白讲解（中文，不夹越南文 —— 中文 TTS 念不了）
WORDS = {
    "Phở": ("佛", "越南人的早餐", "越南河粉，越南人早餐最常吃的就是它"),
    "gà": ("嘎", "鸡", "鸡，放在河粉后面就是鸡肉河粉"),
    "chua": ("朱阿", "酸", "酸，柠檬的酸也是这个词"),
    "trộn": ("宗", "拌、混合", "拌，不放汤，拌着吃"),
    "phục vụ": ("富 武", "服务", "服务，服务员里也有这个词"),
    "cả ngày": ("嘎 艾", "整个＋天", "前半是整个，后半是天，合起来是一整天"),
    "tiệm": ("点", "店铺", "店，理发店、面包店都用它"),
    "bánh mì": ("班 米", "越南法棍", "越南法棍面包，夹肉夹菜一起吃"),
    "thịt heo": ("替 嘿欧", "肉＋猪", "前半是肉，后半是猪，就是猪肉"),
    "chả": ("渣", "越式肉饼", "越式肉饼，烤肉米粉里也有它"),
    "bánh": ("班", "饼、糕点", "饼和糕点的统称"),
    "ngọt": ("诺", "甜", "甜，奶茶太甜就说这个词"),
    "các loại": ("嘎 来", "各种", "各种、各类"),
    "nhà": ("娘", "房子、家", "房子、家，放在前面表示某种店"),
    "thuốc": ("托", "药", "药，吃药买药都用它"),
    "tây": ("呆", "西方", "西方，放在药后面就是西药"),
}


def vocab():
    f = sorted(glob.glob(str(Path.home() / "projects/lang1000/backups/sync_words/viet1000_*_all.json")))[-1]
    d = json.loads(Path(f).read_text())
    heads = {p.strip().lower() for e in d for p in e["target_text"].split("/")}
    exs = [(e.get("example_sentence_target") or "").lower() for e in d]
    return heads, exs


def check() -> bool:
    heads, exs = vocab()
    ok = True
    for ep in EPISODES:
        for item, *_ in ep["items"]:
            words = [w["thai"] for w in item.get("breakdown", [])] or [item["thai"]]
            for w in words:
                lw = w.lower()
                if lw in heads:
                    how = "词条"
                elif any(re.search(r"(?<!\w)" + re.escape(lw) + r"(?!\w)", s) for s in exs):
                    how = "例句子串"
                else:
                    how, ok = "✗ 不在词库", False
                print(f"  {ep['slug']}  {w:<14} {how}")
    return ok


def ff(*args: str) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def main() -> None:
    if "--check" in sys.argv:
        raise SystemExit(0 if check() else 1)
    assert check(), "有词不在 viet1000 词库里"
    proj = REPO / "projects" / PID
    assets = proj / "assets" / "images"
    rows = []
    for n, ep in enumerate(EPISODES, 1):
        eid = f"ep{n:02d}"
        public = REPO / "remotion-composer" / "public" / "series" / PID / eid
        public.mkdir(parents=True, exist_ok=True)
        items = []
        for k, (item, src, crop) in enumerate(ep["items"], 1):
            out = public / f"sign_{k:02d}.jpg"
            ff("-i", str(assets / f"orig_{src}"), "-vf", f"crop={crop},scale=1608:600:flags=lanczos", "-q:v", "2", str(out))
            items.append({**item, "photoSrc": f"series/{PID}/{eid}/sign_{k:02d}.jpg"})
        cover, cv = public / "cover.jpg", ep["cover"]
        src = assets / f"orig_{cv['src']}"
        if cv["mode"] == "full":       # 竖拍 3:4：整张铺满 1080x1920
            ff("-i", str(src), "-vf", "scale=1440:1920,crop=1080:1920", "-q:v", "2", str(cover))
        else:                          # 横拍：整张虚化铺底，招牌本身清晰压在上部（y≈300，3:4 与 9:16 都看得见）
            ff("-i", str(src), "-filter_complex",
               f"[0]scale=-2:1920,crop=1080:1920,gblur=sigma=18,eq=brightness=-0.16[bg];"
               f"[0]crop={cv['crop']},scale=1040:-2[fg];[bg][fg]overlay=20:300", "-q:v", "2", str(cover))
        rows.append(("招牌识字", "signboard_real", n, ep["title"], ep["lines"][1][:10], ep["hook"], ep["accent"], "#FFD36F", items))
    for row in rows:
        seen = set()
        for item in row[8]:
            for w in item.get("breakdown", []):
                if w["thai"] in WORDS:
                    w["homophone"], w["tip"], explain = WORDS[w["thai"]]
                    assert len(w["tip"]) <= 12, w
                else:
                    explain = None
                if w["thai"].lower() in seen:
                    w["spoken_chinese"] = f"{w['chinese']}。"
                    w.pop("tip", None)
                elif explain:
                    w["spoken_chinese"] = f"{w['chinese']}。{explain}。"
                    w["drill"] = True
                    seen.add(w["thai"].lower())
    base.seed(PID, "vi", rows)
    for n, ep in enumerate(EPISODES, 1):
        eid = f"ep{n:02d}"
        epf = proj / "artifacts" / "episodes" / f"{eid}.json"
        e = json.loads(epf.read_text())
        e["series_title"] = "越南语千词 · 招牌识字"
        e["render_config"].update({"spoken_hook": ep["hook"], "cover_image_src": f"series/{PID}/{eid}/cover.jpg",
                                   "cover_lines": ep["lines"]})
        src = ep["items"][0][1]
        full = REPO / "remotion-composer" / "public" / "series" / PID / eid / "full.jpg"
        ff("-i", str(assets / f"orig_{src}"), "-vf", "scale='min(1600,iw)':-2", "-q:v", "2", str(full))
        w, h = Image.open(assets / f"orig_{src}").size
        boxes = [[int(v) for v in (c.split(":")[2], c.split(":")[3], c.split(":")[0], c.split(":")[1])] for _, _, c in ep["items"]]
        view = {"src": f"series/{PID}/{eid}/full.jpg", "w": w, "h": h, "label": "整块招牌"}
        e["render_config"]["overview"] = {**view, "boxes": boxes, "caption": "先看整块，再逐词学",
                                          "say": "先看整块招牌，框出来的地方，一个词一个词学。"}
        e["render_config"]["poster_review"] = {**view, "boxes": boxes, "caption": "对着整块再读一遍",
                                               "follow": len(ep["items"]) < 4,
                                               "say": f"最后对着整块招牌，再读一遍{'，跟着念' if len(ep['items']) < 4 else ''}。"}
        epf.write_text(json.dumps(e, ensure_ascii=False, indent=2) + "\n")
    pb = proj / "artifacts" / "publish_batch.json"
    data = json.loads(pb.read_text())
    for ep, row in zip(EPISODES, data["episodes"]):
        row["slug"] = ep["slug"]
        listing = "\n".join(f"{item['thai']} {item['chinese']}" for item, *_ in ep["items"])
        words = " · ".join(f"{w['thai']} {w['chinese']}" for item, *_ in ep["items"] for w in item.get("breakdown", []))
        row["publish_copy"] = f"{ep['title']}\n{ep['hook']}实拍招牌，一个词一个词拆开看。\n{listing}\n{words}\n\n#越南语千词 #越南语 #招牌识字 #越南生活"
        row["wechat_copy"] = f"{ep['title']} #越南语千词 #越南语 #招牌识字 #越南生活"
    pb.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    credit = []
    for n, ep in enumerate(EPISODES, 1):
        c = CREDITS[ep["items"][0][1]]
        credit.append({"episode": f"ep{n:02d}", **c, "source": "Wikimedia Commons",
                       "url": "https://commons.wikimedia.org/wiki/" + c["file"].replace(" ", "_")})
    (proj / "artifacts" / "photo_credit.json").write_text(json.dumps(credit, ensure_ascii=False, indent=2) + "\n")
    meta = json.loads((proj / "project.json").read_text())
    meta["title"] = "越南招牌识字 · 实拍招牌（一块一条）"
    (proj / "project.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
    print("seeded", PID, len(EPISODES))


if __name__ == "__main__":
    main()
