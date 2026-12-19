"""《基础越南语》带货第二批 16–25（越南语千词号，series_id=2，2026-12-18）。

和 build_viet_textbook_series.py（01–15）共用引擎（TL / synth / Common.tsx），三处按 2026-12-18 新规改了：
  1. 每集都有越南女孩吉祥物（VKit.Mascot），姿势表由本脚本按旁白时间排好写进 props.mascotPlan；
  2. 片尾只有 app 图标 + 越南语千词 + 在越南生活够用了，口播「越南语千词，在越南生活够用了。」（props.outro）；
     小黄车放在教材那一场，不进片尾；
  3. 越南语逐条核 viet1000 词库（词条本身，或已校对例句的整词子串），不过就不许开工。

教材说法只用封面 / 出版社介绍可核实的（同 01–15）：国家级教学成果二等奖系列教材；解放军外国语学院越南语专业编写；
共四册、每册 15–16 课、约 4000 词；每课有主课文 / 生词 / 会话 / 语法 / 练习 / 拓展阅读；
《越英汉常用词汇分类手册》8000+ 词汇 · 8 大主题 · 32 个情景。

    python3 scripts/build_viet_textbook_1218.py --check          # 只核词库
    python3 scripts/build_viet_textbook_1218.py all              # 配音 + props + publish.json
    python3 scripts/render_textbook_all.py --only=<pid,...>      # 渲染
"""
from __future__ import annotations

import asyncio
import glob
import hashlib
import subprocess
import json
import re
import shutil
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_textbook_series import TL, synth, dur, save, REPO, TEMPLATE, SERIES_SRC, FPS, ZH  # noqa: E402
from lib.checkpoint import init_project  # noqa: E402

VI_F = ("vi-VN-HoaiMyNeural", "-10%")   # 2026-12-18 edge-tts 越南语两个音色都 NoAudioReceived，改用 app 现成录音
APP_AUDIO = Path("/Users/zhenyusong/projects/lang1000/apps/viet1000/assets/audio")
OLD = REPO / "projects/viet-book-coso-15-transport/composition/public"   # 书图 / 字体 / 图标沿用 01–15 那一份
QIANCI_ICON = Path("/Users/zhenyusong/projects/lang1000/apps/viet1000/playstore/icon-512.png")
MASCOT = REPO / "projects/_shared/mascot/viet"
CTA = "想系统学越南语，点左下角小黄车。"
OUTRO = "越南语千词，在越南生活够用了。"
TAGS = "#越南语 #越南语学习 #越南语入门 #越南语教材 #带货"
IDEA = "【带货】基础越南语 1–4 册（世界图书出版公司，配《越英汉常用词汇分类手册》）；发布时挂小黄车。"

# 教材一句（可核实），屏幕上对应的短句
BOOK = {
    "lessons": ("基础越南语一共四册，每课都有会话、生词、语法和练习。", "每课：会话 · 生词 · 语法 · 练习", False),
    "pla": ("基础越南语，解放军外国语学院越南语专业编写，一共四册。", "解放军外国语学院越南语专业编写", False),
    "award": ("基础越南语，国家级教学成果二等奖系列教材，一共四册。", "国家级教学成果二等奖系列教材", False),
    "words": ("基础越南语一共四册，按教材设计，学完能掌握四千个左右的单词。", "四册 · 约 4000 词", False),
    "parts": ("基础越南语每课有主课文、生词、会话、语法、练习和拓展阅读。", "主课文 · 生词 · 会话\n语法 · 练习 · 拓展阅读", False),
    "count": ("基础越南语一共四册，每册十五到十六课。配上越英汉常用词汇分类手册，按情景查词。", "四册 · 每册 15–16 课 + 词汇手册", True),
    "hand": ("出门在外的常用词，可以查越英汉常用词汇分类手册。八千多个词，八大主题、三十二个情景。", "8000+ 词 · 8 大主题 · 32 个情景", True),
}

BOOK_COPY = {
    "lessons": "《基础越南语》1–4 册，每课都有会话、生词、语法和练习。",
    "pla": "《基础越南语》1–4 册，解放军外国语学院越南语专业编写。",
    "award": "《基础越南语》1–4 册，国家级教学成果二等奖系列教材。",
    "words": "《基础越南语》1–4 册，按教材设计约 4000 词。",
    "parts": "《基础越南语》1–4 册，每课有主课文、生词、会话、语法、练习和拓展阅读。",
    "count": "《基础越南语》1–4 册，每册 15–16 课；配《越英汉常用词汇分类手册》按情景查词。",
    "hand": "《越英汉常用词汇分类手册》8000+ 词汇 · 8 大主题 · 32 个情景，配《基础越南语》1–4 册。",
}

R = dict(cx=850, bottom=1880, h=540)            # 右下站位（各集正文都把右下角空出来）
L = dict(cx=225, bottom=1880, h=540, flip=True)  # 左下站位（镜像，让她往右上指）

EPISODES: dict[str, dict] = {
    "16": dict(pid="viet-book-coso-16-order", comp="VietBookOrder", title="在越南点菜这5句", cover=("越南点菜", "就这5句"),
               hook="在越南餐厅点菜，就这五句。", key="o", book="lessons", spot=R, cover_spot=dict(cx=860, bottom=1900, h=600),
               items=[("Gọi món", "点菜", "叫服务员来，点菜。"), ("Tôi lấy cái này", "我要这个", "指着菜单说，我要这个。"),
                      ("Không cay", "不辣", "怕辣就说，不辣。"), ("Mang đi", "打包", "吃不完，打包。"),
                      ("Tính tiền giùm", "买单", "吃完了，买单。")],
               copy="在越南点菜 5 句：Gọi món 点菜 / Tôi lấy cái này 我要这个 / Không cay 不辣 / Mang đi 打包 / Tính tiền giùm 买单。"),
    "17": dict(pid="viet-book-coso-17-bargain", comp="VietBookBargain", title="在越南砍价这样说", cover=("越南砍价", "这样说"),
               hook="在越南的市场买东西，可以砍价。这五句学会。", key="b", book="pla", spot=L, cover_spot=dict(cx=230, bottom=1900, h=600, flip=True),
               items=[("Mặc cả", "砍价", "砍价这个词，越南语这样说。"), ("Bao nhiêu", "多少钱", "先问，多少钱？"),
                      ("Đắt quá, giảm giá được không?", "太贵了，能便宜点吗", "太贵了，能便宜点吗？"),
                      ("Tôi không có đủ tiền.", "我钱不够", "再加一招，我钱不够。"), ("Tôi lấy cái này", "我要这个", "价钱谈好了，我要这个。")],
               copy="在越南市场砍价 5 句：Mặc cả 砍价 / Bao nhiêu 多少钱 / Đắt quá, giảm giá được không? 太贵了，能便宜点吗 / Tôi không có đủ tiền. 我钱不够 / Tôi lấy cái này 我要这个。"),
    "18": dict(pid="viet-book-coso-18-money", comp="VietBookMoney", title="在越南换钱这5个词", cover=("越南换钱", "这5个词"),
               hook="到越南换钱、付钱，这五个词用得上。", key="y", book="count", spot=R, cover_spot=dict(cx=540, bottom=1910, h=560),
               items=[("Đổi tiền", "换钱", "到了越南，先换钱。"), ("Nhân dân tệ", "人民币", "拿人民币换，人民币。"),
                      ("Tỷ giá hối đoái", "汇率", "问问今天的汇率。"), ("Tiền mặt", "现金", "小摊上付现金。"),
                      ("Ở đây có nhận thẻ tín dụng không?", "这里能刷信用卡吗", "付钱前问一句，这里能刷信用卡吗？")],
               copy="在越南换钱付钱 5 个词：Đổi tiền 换钱 / Nhân dân tệ 人民币 / Tỷ giá hối đoái 汇率 / Tiền mặt 现金 / Ở đây có nhận thẻ tín dụng không? 这里能刷信用卡吗。"),
    "19": dict(pid="viet-book-coso-19-time", comp="VietBookTime", title="越南语几点怎么问", cover=("越南语", "几点怎么问"),
               hook="越南语问时间，这五句最常用。", key="h", book="parts", spot=L, cover_spot=dict(cx=860, bottom=1900, h=600),
               items=[("Mấy giờ rồi", "几点了", "现在几点了？"), ("Ngân hàng mấy giờ mở cửa?", "银行几点开门", "银行几点开门？"),
                      ("Quán mấy giờ đóng cửa?", "店几点关门", "这家店几点关门？"), ("Cửa hàng mở cửa lúc tám giờ sáng.", "商店早上八点开门", "商店早上八点开门。"),
                      ("Đợi thêm mười phút nữa.", "再等十分钟", "再等十分钟。")],
               copy="越南语问时间 5 句：Mấy giờ rồi? 几点了 / Ngân hàng mấy giờ mở cửa? 银行几点开门 / Quán mấy giờ đóng cửa? 店几点关门 / Cửa hàng mở cửa lúc tám giờ sáng. 商店早上八点开门 / Đợi thêm mười phút nữa. 再等十分钟。"),
    "20": dict(pid="viet-book-coso-20-place", comp="VietBookPlace", title="越南语方位这样说", cover=("越南语", "方位怎么说"),
               hook="在越南问东西在哪，先听懂这五个方位词。", key="p", book="hand", spot=R, cover_spot=dict(cx=230, bottom=1900, h=600, flip=True),
               items=[("Bên cạnh", "旁边", "咖啡店在银行旁边。"), ("Đối diện", "对面", "餐厅在酒店对面。"),
                      ("Tầng trên", "楼上", "餐厅在楼上。"), ("Tầng dưới", "楼下", "超市在楼下。"),
                      ("Cửa hàng tiện lợi ở gần đây.", "便利店就在附近", "便利店就在附近。")],
               copy="越南语方位 5 个词：Bên cạnh 旁边 / Đối diện 对面 / Tầng trên 楼上 / Tầng dưới 楼下 / ở gần đây 在附近（Cửa hàng tiện lợi ở gần đây. 便利店就在附近）。"),
    "21": dict(pid="viet-book-coso-21-fitting", comp="VietBookFitting", title="在越南买衣服这样说", cover=("越南买衣服", "这样说"),
               hook="在越南逛街买衣服，这五句用得上。", key="c", book="words", spot=L, cover_spot=dict(cx=860, bottom=1900, h=600),
               items=[("Tôi có thể thử không", "可以试穿吗", "喜欢一件，可以试穿吗？"), ("Phòng thử đồ", "试衣间", "去试衣间。"),
                      ("Chiếc quần này hơi chật.", "这条裤子有点紧", "这条裤子有点紧。"), ("Có kích cỡ lớn hơn không?", "有大一号的吗", "有大一号的吗？"),
                      ("Vừa vặn", "合身", "换了一件，正合身。")],
               copy="在越南买衣服 5 句：Tôi có thể thử không 可以试穿吗 / Phòng thử đồ 试衣间 / Chiếc quần này hơi chật. 这条裤子有点紧 / Có kích cỡ lớn hơn không? 有大一号的吗 / Vừa vặn 合身。"),
    "22": dict(pid="viet-book-coso-22-sos", comp="VietBookSOS", title="在越南遇到急事这样求助", cover=("越南遇急事", "这样求助"),
               hook="在越南遇到急事，这五句要会说。", key="e", book="award", spot=R, cover_spot=dict(cx=540, bottom=1910, h=560),
               items=[("Cứu tôi", "救命", "遇到危险，喊救命。"), ("Gọi cảnh sát", "报警", "帮我报警。"),
                      ("Gọi xe cứu thương", "叫救护车", "有人受伤，叫救护车。"), ("Tôi mất hộ chiếu", "我丢了护照", "我丢了护照。"),
                      ("Đại sứ quán", "大使馆", "护照丢了，去找大使馆。")],
               extra=("num", "越南的电话", "越南报警电话一一三，急救电话一一五。"),
               copy="在越南遇到急事 5 句：Cứu tôi 救命 / Gọi cảnh sát 报警 / Gọi xe cứu thương 叫救护车 / Tôi mất hộ chiếu 我丢了护照 / Đại sứ quán 大使馆。\n越南报警 113，急救 115。"),
    "23": dict(pid="viet-book-coso-23-question", comp="VietBookQuestion", title="越南语五个疑问词", cover=("越南语", "五个疑问词"),
               hook="越南语提问，靠这五个疑问词。", key="q", book="lessons", spot=L,
               cover_spot=dict(cx=860, bottom=1900, h=600),
               items=[("Cái gì", "什么", "什么。你在吃什么？"), ("Ai", "谁", "谁。那个人是谁？"),
                      ("Ở đâu", "哪里", "哪里。洗手间在哪里？"), ("Khi nào", "什么时候", "什么时候。你什么时候走？"),
                      ("Bao nhiêu", "多少", "多少。这个多少钱？")],
               ex=[("Bạn đang ăn cái gì?", "你在吃什么？"), ("Người đó là ai?", "那个人是谁？"), ("Nhà vệ sinh ở đâu?", "洗手间在哪里？"),
                   ("Bạn đi khi nào?", "你什么时候走？"), ("Cái này bao nhiêu tiền?", "这个多少钱？")],
               copy="越南语 5 个疑问词：Cái gì 什么 / Ai 谁 / Ở đâu 哪里 / Khi nào 什么时候 / Bao nhiêu 多少。\n例句：Nhà vệ sinh ở đâu? 洗手间在哪里？"),
    "24": dict(pid="viet-book-coso-24-measure", comp="VietBookMeasure", title="越南语量词这样用", cover=("越南语量词", "这样用"),
               hook="越南语说数量，跟中文一样，中间要加量词。", key="m", book="count", spot=R, cover_spot=dict(cx=860, bottom=1900, h=600),
               items=[("Cho tôi một ly nước lọc.", "给我一杯白开水", "给我一杯白开水。"), ("Cho tôi một đôi đũa.", "给我一双筷子", "给我一双筷子。"),
                      ("Tôi có hai quyển sách.", "我有两本书", "我有两本书。"), ("Cho tôi một chai bia.", "给我一瓶啤酒", "给我一瓶啤酒。"),
                      ("Tôi mua một chiếc xe mới.", "我买了一辆新车", "我买了一辆新车。")],
               cl=[("một", "ly", "nước", "一", "杯", "水"), ("một", "đôi", "đũa", "一", "双", "筷子"), ("hai", "quyển", "sách", "两", "本", "书"),
                   ("một", "chai", "bia", "一", "瓶", "啤酒"), ("một", "chiếc", "xe", "一", "辆", "车")],
               copy="越南语量词，跟中文一样放中间：một ly nước 一杯水 / một đôi đũa 一双筷子 / hai quyển sách 两本书 / một chai bia 一瓶啤酒 / một chiếc xe 一辆车。"),
    "25": dict(pid="viet-book-coso-25-taste", comp="VietBookTaste", title="越南语酸甜苦辣咸", cover=("越南语", "酸甜苦辣咸"),
               hook="酸甜苦辣咸，越南语这样说。", key="t", book="parts", spot=L, cover_spot=dict(cx=540, bottom=1910, h=560),
               items=[("Chua", "酸", "酸，像柠檬。"), ("Ngọt", "甜", "甜，像奶茶。"), ("Vị đắng", "苦味", "苦，像药。"),
                      ("Cay", "辣", "辣，像辣椒。"), ("Mặn", "咸", "咸，像鱼露。")],
               copy="越南语酸甜苦辣咸：chua 酸 / ngọt 甜 / vị đắng 苦味 / cay 辣 / mặn 咸。"),
}


# ───────────────────────── 词库核对 ─────────────────────────
def lexicon() -> tuple[list[dict], str]:
    f = sorted(glob.glob(str(Path.home() / "projects/lang1000/backups/sync_words/viet1000_*_all.json")))[-1]
    return json.loads(Path(f).read_text(encoding="utf-8")), Path(f).name


def find(vi: str, lex: list[dict]) -> str | None:
    q = vi.strip().rstrip("?").strip().lower()
    for x in lex:
        if q in [h.strip().lower() for h in x["target_text"].split("/")]:
            return f'词条「{x["target_text"]}」#{x["id"]}'
    for x in lex:
        s = (x.get("example_sentence_target") or "")
        if re.search(r"(?<![\wÀ-ỹ])" + re.escape(q) + r"(?![\wÀ-ỹ])", s.lower()):
            return f'例句「{s}」（词条 {x["target_text"]} #{x["id"]}）'
    return None


def app_audio(vi: str, lex: list[dict]) -> Path:
    """越南语千词 app 里现成的北音录音（Google Neural2-A，AI 合成）：词条 = md5(词条)_word.mp3，例句 = md5(例句)_sentence.mp3。"""
    q = vi.strip().lower()
    for x in lex:
        if q in [h.strip().lower() for h in x["target_text"].split("/")] or q == x["target_text"].strip().lower():
            f = APP_AUDIO / f'{hashlib.md5(x["target_text"].encode()).hexdigest()[:12]}_word.mp3'
            if f.exists():
                return f
    f = APP_AUDIO / f"{hashlib.md5(vi.encode()).hexdigest()[:12]}_sentence.mp3"
    if f.exists():
        return f
    raise FileNotFoundError(f"app 里没有这条录音：{vi}")


def fetch_app(dst: Path, src: Path) -> None:
    """裁掉首尾静音，峰值拉到 −3dB（和中文旁白一样响）。"""
    if dst.exists() and dst.stat().st_size > 500:
        return
    out = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src), "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    mx = float(re.search(r"max_volume:\s*(-?[\d.]+) dB", out).group(1))
    gain = min(6.0, -3.0 - mx)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af",
                    "silenceremove=start_periods=1:start_silence=0.02:start_threshold=-45dB,areverse,"
                    f"silenceremove=start_periods=1:start_silence=0.08:start_threshold=-45dB,areverse,volume={gain:.1f}dB",
                    "-ar", "24000", "-c:a", "libmp3lame", "-b:a", "192k", str(dst)], check=True)


def all_vi(ep: dict) -> list[str]:
    out = [v for v, _, _ in ep["items"]] + [v for v, _ in ep.get("ex", [])]
    for row in ep.get("cl", []):
        out += list(row[:3])
    return out


def check() -> int:
    lex, name = lexicon()
    bad = 0
    for num, ep in EPISODES.items():
        for v in all_vi(ep):
            src = find(v, lex)
            print(f'{"✅" if src else "❌"} {num} {v:30} {src or "不在词库"}')
            bad += not src
    print(f"词库 {name}：{'全部在库' if not bad else f'{bad} 条不在库'}")
    return 1 if bad else 0


# ───────────────────────── 时间轴 + 吉祥物姿势表 ─────────────────────────
def plan(tl: TL, ep: dict, Lx: dict) -> None:
    k, n = ep["key"], len(ep["items"])
    tl.begin("cover", "封面", ep["hook"])
    tl.say("hook", post=0.4)
    tl.begin("main", "五条", "".join(Lx[f"{k}{i}"] for i in range(n)))
    for i in range(n):
        tl.say(f"{k}{i}", pre=0.25, mark=f"{k}{i}")
        tl.drill(f"vi_{k}{i}", f"{k}{i}")
    if ep.get("extra"):
        sid, label, _ = ep["extra"]
        tl.begin(sid, label, Lx["extra"])
        tl.say("extra", pre=0.3, post=0.6, mark="extra")
    tl.begin("book", "教材 + 小黄车", Lx["book"] + CTA)
    tl.say("book", pre=0.2, post=0.35)
    tl.say("cta", mark="cta", post=0.4)
    tl.begin("end", "片尾：越南语千词", OUTRO)
    tl.say("outro", pre=0.15, mark="outro", post=1.0)
    tl.end()


def mascot_plan(ep: dict, tl: TL) -> list[dict]:
    k, n, sp = ep["key"], len(ep["items"]), ep["spot"]
    sc = {s["id"]: s for s in tl.scenes}
    m = tl.marks
    out = [dict(at=0, pose="wave", spot=ep["cover_spot"], enter=True),
           dict(at=sc["main"]["start"], pose="point", spot=sp, enter=True)]
    for i in range(n):
        out += [dict(at=m[f"{k}{i}"], pose="point", spot=sp, enter=False),
                dict(at=m[f"{k}{i}_a"], pose="listen", spot=sp, enter=False),
                dict(at=m[f"{k}{i}_f"], pose="speak", spot=sp, enter=False)]
    if ep.get("extra"):
        out.append(dict(at=sc[ep["extra"][0]]["start"], pose="point", spot=sp, enter=True))
    out += [dict(at=sc["book"]["start"], pose="chin", spot=dict(cx=840, bottom=1870, h=560), enter=True),
            dict(at=m["cta"], pose="thumbs", spot=dict(cx=850, bottom=1880, h=500), enter=False),
            dict(at=sc["end"]["start"], pose="chao", spot=dict(cx=540, bottom=1900, h=640), enter=True)]
    return [dict(c, at=round(c["at"], 3)) for c in out]


async def build(num: str) -> None:
    ep = EPISODES[num]
    lex, lexname = lexicon()
    sources = {v: find(v, lex) for v in all_vi(ep)}
    missing = [v for v, s in sources.items() if not s]
    assert not missing, f"{num} 越南语不在词库：{missing}"

    proj = REPO / "projects" / ep["pid"]
    if not proj.exists():
        init_project(ep["pid"], title=f'{ep["title"]}（基础越南语带货 {num}）', pipeline_type="animated-explainer")
    comp = proj / "composition"
    pub = comp / "public"
    for d in ("audio", "fonts", "app", "img", "mascot"):
        (pub / d).mkdir(parents=True, exist_ok=True)
    A = proj / "assets/audio"
    A.mkdir(parents=True, exist_ok=True)
    for rel in ("fonts/Sarabun-Bold.ttf", "fonts/BeVietnamPro-Bold.ttf", "img/books.png", "img/handbook.png", "audio/background.mp3"):
        shutil.copy2(OLD / rel, pub / rel)
    shutil.copy2(QIANCI_ICON, pub / "app/viet_qianci_icon.png")
    ar = {}
    for f in sorted(MASCOT.glob("*.png")):
        if f.stem == "sheet":
            continue
        shutil.copy2(f, pub / "mascot" / f.name)
        w, h = struct.unpack(">II", f.read_bytes()[16:24])
        ar[f.stem] = round(w / h, 4)
    for name in ("index.tsx", "Common.tsx", "VKit.tsx"):
        shutil.copy2(SERIES_SRC / name, comp / name)
    shutil.copy2(SERIES_SRC / f"v{num}.tsx", comp / "Composition.tsx")
    (comp / "Root.tsx").write_text(
        'import {Composition} from "remotion";\nimport {Scene,calculateMetadata,SceneProps} from "./Composition";\n'
        f'export const Root:React.FC=()=><Composition id="{ep["comp"]}" component={{Scene}} durationInFrames={{1800}} '
        'fps={30} width={1080} height={1920} defaultProps={{} as SceneProps} calculateMetadata={calculateMetadata}/>;\n')

    k = ep["key"]
    book_say, claim, hand = BOOK[ep["book"]]
    Lx = {"hook": ep["hook"], "book": book_say, "cta": CTA, "outro": OUTRO}
    Lx.update({f"{k}{i}": narr for i, (_, _, narr) in enumerate(ep["items"])})
    if ep.get("extra"):
        Lx["extra"] = ep["extra"][2]
    viet = {f"vi_{k}{i}": v for i, (v, _, _) in enumerate(ep["items"])}
    for key, text in Lx.items():
        await synth(A / f"{key}.mp3", text, ZH)
    vsrc = {}
    for key, text in viet.items():
        vsrc[key] = app_audio(text, lex)
        fetch_app(A / f"{key}.mp3", vsrc[key])
    for f in A.glob("*.mp3"):
        if not f.stem.endswith("_raw"):
            shutil.copy2(f, pub / "audio" / f.name)
    d = {f.stem: dur(f) for f in A.glob("*.mp3") if not f.stem.endswith("_raw")}

    tl = TL(d)
    plan(tl, ep, Lx)
    total = round(tl.t * FPS)
    items = [dict(vi=v, zh=z) for v, z, _ in ep["items"]]
    for i, (v, z) in enumerate(ep.get("ex", [])):
        items[i].update(ex=v, exZh=z)
    for i, row in enumerate(ep.get("cl", [])):
        items[i].update(parts=list(row[:3]), zhParts=list(row[3:]))
    props = {
        "fps": FPS, "totalFrames": total, "totalSeconds": total / FPS, "num": num, "ik": k,
        "cover": list(ep["cover"]), "poster": {"t1": ep["cover"][0], "t2": ep["cover"][1]},
        "data": {"items": items, "claim": claim, "hand": hand},
        "cards": [{"id": f"{k}{i}", "note": it["zh"]} for i, it in enumerate(items)],
        "marks": tl.marks, "scenes": tl.scenes, "audio": tl.audio,
        "speak": [[a["at"], round(a["at"] + d[a["file"][:-4]], 3)] for a in tl.audio],
        "bgm": {"file": "background.mp3", "volume": 0.05},
        "mascot": ar, "mascotPlan": mascot_plan(ep, tl),
        "outro": {"brand": "越南语千词", "line": "在越南生活够用了", "icon": "app/viet_qianci_icon.png", "audio": "outro.mp3"},
        "review_timeline": [{"id": x["id"], "label": x["label"], "start": x["start"], "end": x["end"],
                             "title": x["label"], "text": x["text"], "credit": "商品主图：出版方店铺"} for x in tl.scenes],
    }
    save(comp / "props.json", props)
    save(proj / "artifacts/props.json", props)
    save(proj / "artifacts/script.json", {
        "version": "1.0", "title": ep["title"], "total_duration_seconds": props["totalSeconds"],
        "sections": [{"id": x["id"], "label": x["label"], "text": x["text"], "start_seconds": x["start"],
                      "end_seconds": x["end"], "speaker_directions": "中文女声讲解；越南语读两遍 + 跟读空档。"}
                     for x in tl.scenes],
        "metadata": {"language": "zh+vi", "kind": "带货·图书",
                     "product": "基础越南语1-4（谭志词 徐方宇 林丽 曾添翼）+ 越英汉常用词汇分类手册（梁炳猛）· 世界图书出版公司",
                     "vi_source": {v: s for v, s in sources.items()}, "lexicon": lexname,
                     "tts": {"zh": {"engine": "edge", "voice": ZH},
                             "vi": {"engine": "越南语千词 app 现成录音（北音，AI 合成）", "files": {k: v.name for k, v in vsrc.items()}}},
                     "tts_units": [{"id": key, "lang": "vi", "text": text} for key, text in viet.items()],
                     "claims_policy": "只用封面与出版社介绍可核实的说法。",
                     "rules_1218": "吉祥物每条都有且不挡教学内容；片尾只有图标+越南语千词+在越南生活够用了。"},
    })
    title = ep["title"]
    copy = ep["copy"] + "\n" + BOOK_COPY[ep["book"]]
    save(proj / "artifacts/publish.json", {
        "series_id": 2, "sub_series": "教材带货", "slug": f"viet_book_coso_{num}",
        "title": title, "wechat_copy": f"{title} {TAGS}", "idea_notes": IDEA,
        "publish_copy": f"{title}\n{copy}\n\n{TAGS}",
        "credits": "教材图片：出版方商品主图；配音与剪辑：越南语千词。",
    })
    print(ep["pid"], f'{props["totalSeconds"]:.1f}s', flush=True)


async def main() -> None:
    if "--check" in sys.argv:
        raise SystemExit(check())
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    nums = list(EPISODES) if (not args or args == ["all"]) else args
    for n in nums:
        await build(n)


if __name__ == "__main__":
    asyncio.run(main())
