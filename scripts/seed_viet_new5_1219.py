#!/usr/bin/env python3
"""越南语千词 · 2026-12-19 用户批的 5 个新选题（reports/topics_selling_1219.html）。

  1 越南人安慰人就这12句   2 越南人拒绝人就这12句   3 越南人说好有12种
  4 越南人抱怨起来就这12句 5 越南人的小名有多随便

产线：和「越南人打电话口头禅8句」(viet-inventory-topup-202611 ep35) 以及泰语口头禅爆款
（thai-1000-catchphrase-series-01-11，13 万播放）同一个 ThaiLearningCards 底盘 ——
12 句用 grid 模式（卡片下半累积显示最近 4 句），每集换主色 / 封面构图。
小名那集用卡片的 photoSrc 放 AI 生成的孩子肖像（ChatGPT 网页版出，提示词在
projects/_shared/kids/viet/prompts/），封面是孩子肖像拼图。

越南语一律出自 viet1000 词库：要么是词条（target_text，按「/」拆开），要么是某条
example_sentence_target 的原文子串。逐行核对写进各项目 artifacts/viet_check.json，
核不上就断言失败、不许开工。小名那集的名字本身是内容（不要求是词条），来源写进
artifacts/nickname_sources.json；名字本来是普通词的（Mít 菠萝蜜等）照样核词条。

    python3 scripts/seed_viet_new5_1219.py            # 建 5 个项目（核对不过就退出）
    P=viet-catch-1219-01-comfort
    python3 scripts/build_thai_learning_batch.py $P && python3 scripts/synth_narration.py $P
    python3 scripts/assemble_thai_learning_batch.py $P && python3 scripts/add_mascot_signboard.py $P
    python3 scripts/render_thai_learning_batch.py $P && python3 scripts/finalize_inventory_topup.py $P
"""
from __future__ import annotations

import glob
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_c = sorted(glob.glob(str(Path.home() / "projects/lang1000/backups/sync_words/viet1000_*_all.json")))
CORPUS = _c[-1] if _c else ""  # 12-23 起备份目录已空：沿用各项目 viet_check.json 里核过的行，没核过的仍然报错
MUSIC = "projects/_shared/music/learning_cards_bgm.mp3"  # 原 dialogue-01-ao 那份 12-22 被清理，内容相同
KIDS = REPO / "projects/_shared/kids/viet"
TITLE_RE = re.compile(r"^[一-鿿0-9]{6,16}$")
BANNED = ["下载", "搜索", "商店", "免费", "真人", "原生", "评论", "app", "App", "APP", "福利"]


def L(vi, xie, zh, spoken=None):
    d = {"thai": vi, "homophone": xie, "chinese": zh}
    if spoken:
        d["spoken_chinese"] = spoken
    return d


EPISODES = [
    dict(pid="viet-catch-1219-01-comfort", sub="经典口头禅", slug="viet_catchphrase_1219_comfort",
         title="越南人安慰人就这12句", topic="安慰12句", cover="越南人安慰人就这12句",
         hook="越南人安慰人，就这十二句。", accent="#A8506A", accent2="#F6C177", variant=0, mode="grid",
         lines=[
             L("Không sao", "空 骚", "没关系"),
             L("Đừng lo", "登 罗", "别担心"),
             L("Bình tĩnh lại", "宾 丁 赖", "冷静下来"),
             L("Cố gắng thư giãn", "故 冈 特 赞", "试着放松"),
             L("Nghỉ ngơi", "你 额", "好好休息"),
             L("Tôi hiểu rồi", "堆 秀 柔", "我懂"),
             L("Kiên nhẫn thêm một chút", "坚 嫩 添 末 竹", "再耐心一点"),
             L("Vẫn hy vọng", "温 希 旺", "还有希望"),
             L("Thua cũng không sao", "拖 共 空 骚", "输了也没关系"),
             L("Lần sau cố gắng hơn", "冷 稍 故 冈 很", "下次再加油"),
             L("Đừng tức giận", "登 德 怎", "别生气"),
             L("Đừng ghen tị với người khác", "登 根 第 喂 能 卡", "别羡慕别人"),
         ]),
    dict(pid="viet-catch-1219-02-refuse", sub="经典口头禅", slug="viet_catchphrase_1219_refuse",
         title="越南人拒绝人就这12句", topic="拒绝12句", cover="越南人拒绝就这12句",
         hook="越南人拒绝人，就这十二句。", accent="#3C5A8C", accent2="#F2C14E", variant=2, mode="grid",
         lines=[
             L("Không muốn", "空 闷", "不想"),
             L("Không cần", "空 根", "不用了"),
             L("Không được", "空 德", "不行"),
             L("Không phải", "空 派", "不是"),
             L("Tôi không đi", "堆 空 低", "我不去"),
             L("Hôm nay tôi không muốn đi", "魂 耐 堆 空 闷 低", "今天不想去"),
             L("Hôm nay tôi rất bận", "魂 耐 堆 则 笨", "今天很忙"),
             L("Tôi no rồi", "堆 挪 柔", "我吃饱了"),
             L("Tôi không khỏe", "堆 空 跨", "我不太舒服"),
             L("Tôi không có đủ tiền", "堆 空 果 杜 店", "我钱不够"),
             L("Không còn thời gian nữa", "空 棍 透 赞 努", "没时间了"),
             L("Khuya rồi, về nhà thôi", "亏呀 柔 喂 那 推", "太晚了，回家吧", "太晚了，回家吧。"),
         ]),
    dict(pid="viet-catch-1219-03-ok", sub="经典口头禅", slug="viet_catchphrase_1219_ok",
         title="越南人说好有12种", topic="说好12种", cover="越南人说好有12种",
         hook="一个好字，越南人有十二种说法。", accent="#2C7A55", accent2="#FFD36F", variant=3, mode="grid",
         lines=[
             L("Vâng", "温", "好的"),
             L("Được", "德", "行，好"),
             L("Đúng rồi", "东 柔", "对，没错"),
             L("Tất nhiên", "达 年", "当然好"),
             L("Hiểu rồi", "秀 柔", "好，懂了"),
             L("Tốt", "多", "好"),
             L("Rất tốt", "则 多", "很好"),
             L("Tuyệt vời", "对 威", "太好了"),
             L("Rất hay", "则 嗨", "真好听"),
             L("Rất ngon", "则 恩", "真好吃"),
             L("Rất đẹp", "则 碟", "真好看"),
             L("Tốt cho sức khỏe", "多 遮 色 跨", "对身体好"),
         ]),
    dict(pid="viet-catch-1219-04-complain", sub="经典口头禅", slug="viet_catchphrase_1219_complain",
         title="越南人抱怨起来就这12句", topic="抱怨12句", cover="越南人抱怨就这12句",
         hook="越南人抱怨起来，就这十二句。", accent="#B0522C", accent2="#FFE08A", variant=4, mode="grid",
         lines=[
             L("Đắt quá", "达 瓜", "太贵了"),
             L("Ở đây ồn ào quá", "额 呆 温 傲 瓜", "这里太吵了"),
             L("Hàng xóm rất ồn ào", "杭 松 则 温 傲", "邻居好吵"),
             L("Tôi bực bội vì kẹt xe", "堆 卜 背 维 该 些", "堵车烦死了"),
             L("Internet ở nhà rất chậm", "因特内 额 那 则 沾", "家里网好慢"),
             L("Máy giặt bị hỏng rồi", "买 咂 备 轰 柔", "洗衣机坏了"),
             L("Điều hòa không hoạt động", "丢 华 空 华 动", "空调不转了"),
             L("Không có nước nóng", "空 果 呢 弄", "没有热水"),
             L("Món này hơi mặn quá", "蒙 耐 嘿 慢 瓜", "这菜有点咸"),
             L("Cái giường này quá cứng", "盖 仍 耐 瓜 更", "床太硬了"),
             L("Tôi chán lắm", "堆 盏 览", "好无聊"),
             L("Làm việc cả ngày, rất mệt mỏi", "蓝 越 嘎 艾 则 灭 摸伊", "上一天班，累死了", "上一天班，累死了。"),
         ]),
    dict(pid="viet-nickname-1219-01-casual", sub="越南名字", slug="viet_name_1219_casual_nickname",
         title="越南人的小名有多随便", topic="越南小名", cover_lines=["越南人的小名", "有多随便"],
         hook="越南人的小名有多随便？水果、玉米、蘑菇，都能当名字。老一辈觉得名字土一点，孩子好养活。", accent="#1F6F78", accent2="#FFC857", mode="cards",
         lines=[
             dict(L("Mít", "米", "菠萝蜜", "菠萝蜜。外皮粗糙，果肉香甜，盼孩子结结实实、好养活。"), note="结实 好养活", kid="kid_mit.png"),
             dict(L("Xoài", "帅", "芒果", "芒果。又香又甜，谁都喜欢，盼孩子人缘好。"), note="人缘好 人人喜欢", kid="kid_xoai.png"),
             dict(L("Bắp", "巴", "玉米", "玉米。颗颗饱满，盼孩子壮壮实实，男孩女孩都有人叫。"), note="壮实 男孩女孩都叫", kid="kid_bap.png"),
             dict(L("Cà Rốt", "嘎 若", "胡萝卜", "胡萝卜。红红脆脆，盼孩子健康又活泼。"), note="健康又活泼", kid="kid_carot.png"),
             dict(L("Nấm", "喃", "蘑菇", "蘑菇。小小一朵，圆滚滚的，一叫就觉得可爱。"), note="小小一朵 好可爱", kid="kid_nam.png"),
             # 2026-12-23 用户同意补上 Tôm / Heo / Bin 三张
             dict(L("Tôm", "东", "小虾", "小虾。活蹦乱跳，手脚快，盼孩子机灵。"), note="机灵 手脚快", kid="kid_tom.png"),
             dict(L("Heo", "嘿欧", "小猪", "小猪。胖乎乎的，盼孩子能吃能睡、好养活。"), note="胖乎乎 好养", kid="kid_heo.png"),
             dict(L("Bin", "宾", "宾"), note="一个音 好喊", kid="kid_bin.png"),
             dict(L("Bạn tên là gì?", "班 癫 拉 资", "你叫什么名字"), note="问名字就这句"),
         ]),
]

# 小名的来源（越南育儿 / 药房 / 新闻站「tên ở nhà cho bé」推荐清单，2026-12-19 检索）
NICK_SOURCES = {
    "Mít": ["https://fptshop.com.vn/tin-tuc/danh-gia/ten-o-nha-cho-be-trai-189770"],
    "Xoài": ["https://fptshop.com.vn/tin-tuc/danh-gia/ten-o-nha-cho-be-trai-189770"],
    "Bắp": ["https://mytour.vn/en/blog/bai-viet/over-500-creative-and-adorable-home-nicknames-for-baby-girls-in-2024.html",
            "https://shopee.vn/blog/ten-o-nha-cho-be-trai/"],
    "Cà Rốt": ["https://hellobacsi.com/mang-thai/thai-ky/ten-o-nha-cho-be-gai/",
               "https://vnexpress.net/ten-doc-o-nha-cua-be-2761839.html"],
    "Nấm": ["https://mytour.vn/en/blog/bai-viet/over-500-creative-and-adorable-home-nicknames-for-baby-girls-in-2024.html"],
    "Tôm": ["https://mytour.vn/en/blog/bai-viet/over-500-creative-and-adorable-home-nicknames-for-baby-girls-in-2024.html",
            "https://hellobacsi.com/mang-thai/thai-ky/cau-chuyen-me-bau/ten-o-nha-cho-be-gai/"],
    "Heo": ["https://hellobacsi.com/mang-thai/thai-ky/ten-o-nha-cho-be-gai/"],
    "Bin": ["https://nhathuoclongchau.com.vn/bai-viet/goi-y-mot-so-ten-o-nha-cho-be-trai-cho-cha-me-tham-khao-64370.html",
            "https://shopee.vn/blog/ten-o-nha-cho-be-trai/"],
}
NICK_REASON = ("越南家里普遍给孩子起「tên ở nhà」（在家叫的小名），和户口上的正式名字分开。上面这些网站的推荐清单里"
               "反复出现水果（Mít 菠萝蜜、Xoài 芒果）、蔬菜（Bắp 玉米、Cà Rốt 胡萝卜、Nấm 蘑菇）、小动物（Tôm 虾、Heo 小猪）"
               "和短洋名（Bin）。卡片上的一句说明只取来源里写的寓意（可爱/结实/好养/人缘好/机灵/好喊），不另编。"
               "Bin 是音译式小名，中文只写音。孩子肖像为 AI 生成（ChatGPT 网页版），不是真实儿童照片。")


def norm(s: str) -> str:
    return unicodedata.normalize("NFC", s).strip().rstrip("?.!,").strip()


def check_line(vi: str, corpus: list) -> dict | None:
    q = norm(vi)
    for x in corpus:
        for part in x["target_text"].split("/"):
            if norm(part).lower() == q.lower():
                return {"vi": vi, "match": "entry", "id": x["id"], "source": x["target_text"], "entry_zh": x["chinese_translation"]}
    for mode in ("substring", "substring_casefold"):
        for x in corpus:
            s = unicodedata.normalize("NFC", x.get("example_sentence_target") or "")
            hit = (q in s) if mode == "substring" else (q.lower() in s.lower())
            if hit:
                return {"vi": vi, "match": mode, "id": x["id"], "source": s, "entry": x["target_text"]}
    return None


def prev(pid: str) -> dict:
    f = REPO / "projects" / pid / "artifacts/viet_check.json"
    return {x["vi"]: x for x in json.loads(f.read_text())["lines"]} if f.exists() else {}


def main() -> int:
    corpus = json.load(open(CORPUS)) if CORPUS else []
    bad = []
    for ep in EPISODES:
        assert TITLE_RE.match(ep["title"]), ep["title"]
        texts = [ep["title"], ep["hook"]] + [l["chinese"] for l in ep["lines"]] + [l.get("note", "") for l in ep["lines"]]
        for t in texts:
            assert not any(b in t for b in BANNED), t
        ep["check"] = []
        for l in ep["lines"]:
            r = check_line(l["thai"], corpus) if corpus else prev(ep["pid"]).get(l["thai"])
            if r is None and ep["pid"].startswith("viet-nickname") and l["thai"] in NICK_SOURCES:
                r = {"vi": l["thai"], "match": "nickname_only", "sources": NICK_SOURCES[l["thai"]]}
            if r is None:
                bad.append((ep["pid"], l["thai"]))
            else:
                if l["thai"] in NICK_SOURCES:
                    r["nickname_sources"] = NICK_SOURCES[l["thai"]]
                ep["check"].append(r)
    if bad:
        print("词库核不上：", bad)
        return 1
    for ep in EPISODES:
        seed(ep)
    return 0


def seed(ep: dict) -> None:
    pid = ep["pid"]
    proj = REPO / "projects" / pid
    for folder in ("artifacts/episodes", "assets/audio", "assets/music", "composition", "renders"):
        (proj / folder).mkdir(parents=True, exist_ok=True)
    (proj / "project.json").write_text(json.dumps({
        "version": "1.0", "created_at": datetime.now(timezone.utc).isoformat(), "project_id": pid,
        "title": f"越南语千词 · {ep['title']}", "pipeline_type": "animated-explainer"}, ensure_ascii=False, indent=2) + "\n")
    nick = pid.startswith("viet-nickname")
    items = []
    for l in ep["lines"]:
        it = {k: v for k, v in l.items() if k in ("thai", "homophone", "chinese", "spoken_chinese", "note")}
        if l.get("kid"):
            it["photoSrc"] = f"series/{pid}/ep01/kids/{l['kid']}"
            it["photoSquare"] = True  # 12-19 用户打回「画面太小、截了一部分」→ 整张方图大幅显示，不裁
        if nick and l["thai"] == "Bin":
            it["spoken_chinese"] = "这个是音译，就叫宾。"
        items.append(it)
    render = {"series_name": f"越南语千词 · {ep['sub']}", "episode": ep["sub"], "topic": ep["topic"],
              "hook": ep["hook"], "cover_title": ep.get("cover", ep["title"]), "cover_variant": ep.get("variant", 0),
              "accent": ep["accent"], "accent2": ep["accent2"], "mode": ep["mode"], "cover_end": 2.4,
              "language_gap": 0.16, "minimum_card_seconds": 3.4, "tail_gap": 0.3,
              "outro_seconds": 3.5, "music_source": MUSIC}
    if nick:
        render["cover_image_src"] = f"series/{pid}/ep01/cover_kids.png"
        render["cover_lines"] = ep["cover_lines"]
        render["minimum_card_seconds"] = 4.0
        pub = REPO / "remotion-composer/public/series" / pid / "ep01"
        (pub / "kids").mkdir(parents=True, exist_ok=True)
        for l in ep["lines"]:
            if l.get("kid"):
                shutil.copy(KIDS / l["kid"], pub / "kids" / l["kid"])  # 整张方图（原 face_strip 横条被用户打回）
        collage([KIDS / l["kid"] for l in ep["lines"] if l.get("kid")], pub / "cover_kids.png")
        (proj / "artifacts/nickname_sources.json").write_text(json.dumps(
            {"reason": NICK_REASON, "sources": NICK_SOURCES,
             "kid_images": {l["kid"]: f"projects/_shared/kids/viet/prompts（{l['thai']}）" for l in ep["lines"] if l.get("kid")},
             "ai_generated_images": True}, ensure_ascii=False, indent=1) + "\n")
    episode = {"id": "ep01", "target_lang": "vi", "series_title": f"越南语千词 · {ep['sub']}", "title": ep["title"],
               "voice_energy": "medium-high", "items": items, "render_config": render}
    (proj / "artifacts/episodes/ep01.json").write_text(json.dumps(episode, ensure_ascii=False, indent=2) + "\n")
    (proj / "artifacts/viet_check.json").write_text(json.dumps(
        {"corpus": CORPUS or "词库备份已不在，沿用 2026-12-19 核对结果", "rule": "词条（target_text 按 / 拆）或 example_sentence_target 原文子串；substring_casefold＝只差首字母大小写",
         "lines": ep["check"]}, ensure_ascii=False, indent=1) + "\n")
    listing = " / ".join(f"{i['thai']} {i['chinese']}" for i in items)
    tags = f"#越南语千词 #越南语 #{ep['sub']} #越南生活"
    ai_note = "孩子肖像为AI生成。" if nick else ""
    publish = {"episode_id": "ep01", "series_id": 2, "sub_series": ep["sub"], "slug": ep["slug"], "title": ep["title"],
               "publish_copy": f"{ep['title']}\n{ep['hook']}先听越南语，再看中文和谐音，收藏起来慢慢练。{ai_note}\n{listing}\n\n{tags}",
               "wechat_copy": f"{ep['title']} {tags}", "video_path": "renders/ep01.mp4",
               "ai_generated": bool(nick),
               "idea_notes": "2026-12-19 用户批选题；越南语逐行核 viet1000 词库（artifacts/viet_check.json）" + ("；小名来源 artifacts/nickname_sources.json；孩子肖像 AI 生成" if nick else "")}
    (proj / "artifacts/publish_batch.json").write_text(json.dumps({"version": "1.0", "episodes": [publish]}, ensure_ascii=False, indent=2) + "\n")
    print(pid, len(items), "lines;", ", ".join(f"{c['vi']}={c['match']}" for c in ep["check"]))


def face_strip(src: Path, out: Path, ratio: float = 824 / 248) -> None:
    """卡片下方照片框是 824×248 的横条（有 note 时）；直接 objectFit:cover 会从正中裁，方形肖像的眼睛被切掉。
    按 OpenCV 人脸框把横条的中心放在眼睛到嘴之间。"""
    import cv2
    from PIL import Image
    im = Image.open(src).convert("RGB")
    W, H = im.size
    g = cv2.cvtColor(cv2.imread(str(src)), cv2.COLOR_BGR2GRAY)
    det = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    faces = det.detectMultiScale(g, 1.1, 6, minSize=(W // 8, W // 8))
    h = int(W / ratio)
    if len(faces):
        x, y, w, fh = max(faces, key=lambda r: r[2] * r[3])
        cy = y + fh * 0.55
    else:
        cy = H * 0.42
    top = int(min(max(0, cy - h / 2), H - h))
    im.crop((0, top, W, top + h)).save(out)


def collage(files: list[Path], out: Path) -> None:
    """封面底图（12-19 用户打回横条拼图「截了一部分」后重做）：4 张完整方图，
    标题带（660–1260）上下各一排 2 张，每张整图不裁；其余地方用第一张的模糊放大垫底。"""
    from PIL import Image, ImageFilter
    W, H, S, GAP = 1080, 1920, 460, 14  # 460：3:4 版位（y240–1680）只切掉上排头顶几十像素
    ims = [Image.open(f).convert("RGB") for f in files[:4]]
    bg = ims[0].resize((H, H)).crop(((H - W) // 2, 0, (H - W) // 2 + W, H)).filter(ImageFilter.GaussianBlur(40))
    bg = Image.eval(bg, lambda v: int(v * 0.45))
    x0 = (W - 2 * S - GAP) // 2
    for i, k in enumerate(ims):
        y = 660 - GAP - S if i < 2 else 1260 + GAP
        bg.paste(k.resize((S, S)), (x0 + (i % 2) * (S + GAP), y))
    bg.save(out)

if __name__ == "__main__":
    only = sys.argv[1:]
    if only:
        EPISODES[:] = [e for e in EPISODES if e["pid"] in only]
    raise SystemExit(main())
