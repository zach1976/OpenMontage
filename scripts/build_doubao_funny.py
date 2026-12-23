#!/usr/bin/env python3
"""趣味泰语 Ep18–Ep27（豆包单人口播 4–5×10s）一个脚本出五集。照 build_doubao_ep23.py 的流程：
去水印 → htdemucs 降噪 → 末帧定格接品牌片尾 → Remotion 渲染 → QA 帧 → 审片页。

    python3 scripts/build_doubao_funny.py <project_id> [v1] [--visual-only] [--no-mascot]

--visual-only：素材没变、只改画面时用 —— 直接复用上一次的 composition/public/video/broll.mp4、bgm、
               assets/segs，不重跑去水印 / htdemucs，所以音轨和上一版逐字节同源。
吉祥物（2026-12-18 用户：真人片也要带动画人物）默认开：scripts/real_mascot.py 按人脸检测逐卡选站位，
               站在卡片上沿的角上，绝不挡脸；封面和片尾不出。卡片上沿 y 写在 EPS 的 card_top（默认 1150）。

卡片时间窗写在各项目 artifacts/windows.json（whisper large-v3-turbo 逐词时间手定，fp16=False）。
每集的装置组件各写一份（composition/<Comp>.tsx），只共用底盘逻辑，不共用创意组件。
不删任何东西：上一次的中间产物挪到 projects/_scratch_discard/（can_deleted.md 已登记）。
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUTRO_MP3 = REPO / "projects/_shared/brand_outro/thai1000_brand_outro.mp3"
ICON = REPO / "projects/thai-1000-hfx-01-ao/composition/public/app/app_icon.png"
BGM = REPO / "projects/_shared/bgm/catchphrase_ep01.mp3"  # 12-23 原 public/series 已被磁盘清理搬走
DISCARD = REPO / "projects/_scratch_discard"
FPS = 30
DELOGO = "delogo=x=20:y=25:w=235:h=72,delogo=x=495:y=1195:w=205:h=55"
SERIES = "泰语千词 · 趣味泰语"
TAGS_BASE = ["泰语", "学泰语", "泰国生活", "趣味泰语"]

def _dub(rows):
    """(clip, 起, 止, 泰文[, 逐音节起止][, "edge"])；逐音节给了就把新发音切开逐个对口型；"edge" 跳过 app 录音。
    2026-12-18 第二轮（用户：「这几个里面都还有没有替换的泰语部分」）：不再只换 whisper FAIL，演员念的每一段泰语都换。"""
    out = []
    for r in rows:
        d = {"clip": r[0], "start": r[1], "end": r[2], "th": r[3]}
        for x in r[4:]:
            d.update({"src": x} if isinstance(x, str) else {"syl": x})
        out.append(d)
    return out


EPS: dict[str, dict] = {
    "thai-1000-18-spicy": {
        "comp": "DoubaoSpicy", "n": 4, "card_top": 1150, "slug": "thai_1000_18_spicy",
        "title": "泰国点餐说不辣也能辣哭你",
        "hook": ("泰国说不辣", "也能辣哭你"), "brand": "泰语千词 · 点餐不怕辣",
        "hook_vo": "在泰国点餐，说不辣也能辣哭你！",
        "outro_vo": "这四句记住了，在泰国点餐不怕辣！泰语千词，在泰国生活够用了。",
        "cards": [
            {"id": 1, "thai": "เผ็ด", "xie": "配", "chinese": "辣", "level": 3},
            {"id": 2, "thai": "ไม่เผ็ด", "xie": "麦配", "chinese": "不辣", "level": 0},
            {"id": 3, "thai": "เผ็ดนิดหน่อย", "xie": "配逆诺", "chinese": "辣一点点", "level": 1},
            {"id": 4, "thai": "ห่อกลับบ้าน", "xie": "豁嘎半", "chinese": "打包带走", "level": -1},
        ],
        "tag": "泰国点餐",
        # 只换声音（2026-12-18）：演员念错的词，人声起止（相对 raw/clipN 秒）→ scripts/dub_words.py
        "dub": _dub([(1, 6.28, 6.58, "เผ็ด"), (2, 1.26, 1.94, "ไม่เผ็ด"), (3, 1.54, 2.88, "เผ็ดนิดหน่อย"), (4, 1.66, 4.08, "ห่อกลับบ้าน", [(1.68, 2.24), (2.70, 3.18), (3.26, 4.08)])]),
        "notes": "曼谷街头青木瓜沙拉摊女老板；点餐单小票卡 + 辣椒刻度（3 根 / 0 根 / 1 根 / 打包袋）",
    },
    "thai-1000-19-near": {
        "comp": "DoubaoRoad", "n": 4, "card_top": 1160, "slug": "thai_1000_19_near",
        "title": "泰国人说很近其实还要走很远",
        "hook": ("泰国人说很近", "其实很远"), "brand": "泰语千词 · 问路不迷路",
        "hook_vo": "泰国人说很近，其实还要走很远！",
        "outro_vo": "记住这四个词，在泰国问路不迷路！泰语千词，在泰国生活够用了。",
        "cards": [
            {"id": 1, "thai": "ใกล้", "xie": "盖", "chinese": "近", "icon": "near"},
            {"id": 2, "thai": "ไกล", "xie": "该", "chinese": "远", "icon": "far"},
            {"id": 3, "thai": "ตรงไป", "xie": "东掰", "chinese": "直走", "icon": "straight"},
            {"id": 4, "thai": "เลี้ยว", "xie": "溜", "chinese": "拐弯", "icon": "turn"},
        ],
        "tag": "泰国问路",
        # 只换声音（2026-12-18）：演员念错的词，人声起止（相对 raw/clipN 秒）→ scripts/dub_words.py
        "dub": _dub([(1, 4.62, 5.46, "ใกล้"), (2, 1.34, 2.06, "ไกล"), (3, 1.58, 2.80, "ตรงไป"), (4, 1.36, 2.10, "เลี้ยว")]),
        "notes": "曼谷巷口摩的大哥；蓝底路牌卡 + 每词一个路标图（近/远/直走/拐弯）+ 顶部里程桩",
    },
    "thai-1000-20-hot": {
        "comp": "DoubaoHeat", "n": 4, "card_top": 1170,
        # 第 2 张她举着小风扇凑到画面左边、第 4 张冰杯在右边 → 吉祥物第 2 张站右边，其余左边（人脸检测只管脸，管不了道具）
        "mascot_side": {1: "L", 2: "R", 3: "L", 4: "L"}, "slug": "thai_1000_20_hot",
        "title": "泰国人喊热死了有四种说法",
        "hook": ("在泰国", "热死了怎么说"), "brand": "泰语千词 · 热天说泰语",
        "hook_vo": "在泰国，热死了怎么说？",
        "outro_vo": "学会这四个词，泰国的夏天也能聊！泰语千词，在泰国生活够用了。",
        "cards": [
            {"id": 1, "thai": "ร้อน", "xie": "隆", "chinese": "热", "temp": 0.72},
            {"id": 2, "thai": "ร้อนมาก", "xie": "隆马", "chinese": "太热了", "temp": 1.0},
            {"id": 3, "thai": "หนาว", "xie": "闹", "chinese": "冷", "temp": 0.18},
            {"id": 4, "thai": "น้ำแข็ง", "xie": "喃康", "chinese": "冰块", "temp": 0.0},
        ],
        "tag": "泰国天气",
        # 只换声音（2026-12-18）：演员念错的词，人声起止（相对 raw/clipN 秒）→ scripts/dub_words.py
        "dub": _dub([(1, 5.14, 5.66, "ร้อน"), (2, 5.24, 6.22, "ร้อนมาก"), (3, 1.76, 2.52, "หนาว"), (4, 1.10, 2.10, "น้ำแข็ง")]),
        "notes": "曼谷轻轨站台上班族女生；顶部温度计指针随词走（热/太热/冷/冰），卡片底色跟着变",
    },
    "thai-1000-21-unwell": {
        "comp": "DoubaoPharmacy", "n": 4, "card_top": 1170, "slug": "thai_1000_21_unwell",
        "title": "泰国人说不舒服不一定是生病",
        "hook": ("说不舒服", "不一定是病"), "brand": "泰语千词 · 药房里的泰语",
        "hook_vo": "泰国人说不舒服，不一定是生病哦！",
        "outro_vo": "不舒服、安心、累、吃饱，这四个词都很常用！泰语千词，在泰国生活够用了。",
        "cards": [
            {"id": 1, "thai": "ไม่สบาย", "xie": "麦沙掰", "chinese": "不舒服"},
            {"id": 2, "thai": "สบายใจ", "xie": "沙掰灾", "chinese": "安心"},
            {"id": 3, "thai": "เหนื่อย", "xie": "女哎", "chinese": "累"},
            {"id": 4, "thai": "อิ่ม", "xie": "音", "chinese": "吃饱了"},
        ],
        "tag": "泰语日常",
        # 只换声音（2026-12-18）：演员念错的词，人声起止（相对 raw/clipN 秒）→ scripts/dub_words.py
        "dub": _dub([(1, 4.94, 5.62, "ไม่สบาย"), (2, 3.70, 5.14, "สบายใจ", [(3.70, 4.10), (4.38, 5.14)]),
                (3, 1.82, 3.04, "เหนื่อย"), (4, 1.42, 1.92, "อิ่ม", "edge"), (4, 2.76, 3.28, "อิ่ม", "edge")]),
        "notes": "曼谷社区药房店员；药签卡 + 顶部四格泡罩药板，讲完一个词按出一粒",
    },
    "thai-1000-24-insult": {
        "comp": "DoubaoInsult", "n": 5, "card_top": 1290, "slug": "thai_1000_24_insult",
        "title": "泰国人骂人的话听懂别乱用",
        "hook": ("泰国人骂人", "听懂才知道"), "brand": "泰语千词 · 听懂别乱用",
        "hook_vo": "泰国人骂人的话，听懂了才知道他在骂你！",
        "outro_vo": "听懂就好，可千万别乱用哦！泰语千词，在泰国生活够用了。",
        "cards": [
            {"id": 1, "thai": "แรด", "xie": "赖", "chinese": "三八"},
            {"id": 2, "thai": "ปัญญาอ่อน", "xie": "班雅嗡", "chinese": "白痴"},
            {"id": 3, "thai": "สารเลว", "xie": "沙辽", "chinese": "王八蛋"},
            {"id": 4, "thai": "ไปตายซะ", "xie": "拜呆撒", "chinese": "去死吧"},
            {"id": 5, "thai": "หุบปาก", "xie": "乎巴", "chinese": "闭嘴"},
            {"id": 6, "thai": "บ้า", "xie": "霸", "chinese": "疯子"},
            {"id": 7, "thai": "หน้าด้าน", "xie": "那但", "chinese": "脸皮厚"},
            {"id": 8, "thai": "หน้าไม่อาย", "xie": "那麦艾", "chinese": "不要脸"},
        ],
        "tag": "泰语骂人",
        # 豆包在第 2、4 段自己烧了字幕（中文 + 乱码泰文，在她胸口 y≈860–1085），只在这两段额外去掉
        "extra_delogo": {2: "delogo=x=200:y=860:w=320:h=225", 4: "delogo=x=200:y=860:w=320:h=225"},
        # 只换声音（2026-12-18）：演员念错的词，人声起止（相对 raw/clipN 秒）→ scripts/dub_words.py
        "dub": _dub([(1, 7.72, 8.30, "แรด"), (2, 1.26, 2.42, "ปัญญาอ่อน"), (2, 7.00, 7.98, "สารเลว"), (3, 1.44, 2.56, "ไปตายซะ"),
                (3, 7.50, 8.20, "หุบปาก"), (4, 1.68, 2.44, "บ้า"), (4, 7.22, 7.90, "หน้าด้าน"),
                (5, 1.60, 2.54, "หน้าไม่อาย"), (5, 2.80, 4.08, "หน้าไม่อาย", [(2.80, 3.30), (3.66, 4.08)])]),
        "notes": "曼谷公寓沙发女生；消音条卡（黑条滑开露出泰语）+ 顶部 8 张黄牌，讲完一句亮一张",
    },
    # ── 2026-12-19：Ep25–27。三集都是旧提示词（给了演员中文谐音）拍的，演员的泰语不可靠 → 不重拍，
    #    演员念的每一段泰语都换声音（Ep27 clip3/4 是原文提示词拍的，但 verify_pronunciation 判 FAIL，一并换）。
    #    起止 = htdemucs 人声轨 10ms 能量包络 + whisper 分段解码（zh/th）逐段核过，尾音拖到 -40dB 以下。
    "thai-1000-25-massage": {
        "comp": "DoubaoMassage", "n": 4, "card_top": 1170, "slug": "thai_1000_25_massage",
        "title": "泰国按摩店进门这样点",
        "hook": ("泰国按摩店", "进门这样点"), "brand": "泰语千词 · 按摩店里会点单",
        "hook_vo": "在泰国按摩店，进门怎么点才不出错？",
        "outro_vo": "学会这四个词，在泰国按摩不用再比划！泰语千词，在泰国生活够用了。",
        "cards": [
            {"id": 1, "thai": "นวดแผนไทย", "xie": "怒盼泰", "chinese": "泰式按摩"},
            {"id": 2, "thai": "นวดน้ำมัน", "xie": "怒喃曼", "chinese": "精油按摩"},
            {"id": 3, "thai": "นวดเท้า", "xie": "怒套", "chinese": "足底按摩"},
            {"id": 4, "thai": "ผ่อนคลาย", "xie": "盆开", "chinese": "放松"},
        ],
        "tag": "泰国按摩",
        # 豆包在第 1 段（4.95–6.25s，乱码泰文 หวุ้นบันไม่）和第 4 段（2.08–3.30s，「盆klai」）烧了字幕，只在那几帧去掉
        "extra_delogo": {1: "delogo=x=90:y=895:w=550:h=170:enable='between(t,4.95,6.25)'",
                         4: "delogo=x=265:y=915:w=190:h=90:enable='between(t,2.08,3.30)'"},
        # 第 3 段她把「怒 套」念了两遍，两遍都换；逐音节对口型
        "dub": _dub([(1, 5.00, 5.96, "นวดแผนไทย"), (2, 1.08, 2.04, "นวดน้ำมัน"),
                (3, 1.14, 1.94, "นวดเท้า", [(1.14, 1.40), (1.54, 1.94)]), (3, 3.20, 4.38, "นวดเท้า", [(3.20, 3.64), (3.92, 4.38)]),
                (4, 2.16, 2.94, "ผ่อนคลาย")]),
        "notes": "曼谷泰式按摩店女按摩师；竹帘卷下的柚木服务单 + 顶部按摩床小人（全身/手臂抹油/脚底/放松波纹逐个亮）",
    },
    "thai-1000-26-fruit": {
        "comp": "DoubaoFruit", "n": 4, "card_top": 1190, "slug": "thai_1000_26_fruit", "actor": "male",
        # 第 3、4 段他左手举着芒果（画面左侧胸前）→ 吉祥物站右边
        "mascot_side": {3: "R", 4: "R"},
        "title": "泰国水果摊这四个词最好用",
        "hook": ("泰国水果摊", "四个词够用"), "brand": "泰语千词 · 水果摊上会挑",
        "hook_vo": "在泰国水果摊，这四个词一定用得上。",
        "outro_vo": "这四个词记住了，在泰国买水果不用比划！泰语千词，在泰国生活够用了。",
        "cards": [
            {"id": 1, "thai": "ทุเรียน", "xie": "图连", "chinese": "榴莲"},
            {"id": 2, "thai": "มังคุด", "xie": "芒库", "chinese": "山竹"},
            {"id": 3, "thai": "มะม่วงสุก", "xie": "妈蒙速", "chinese": "熟芒果"},
            {"id": 4, "thai": "หวานมาก", "xie": "完马", "chinese": "好甜"},
        ],
        "tag": "泰国水果",
        # 第 4 段 หวานมาก 只有 0.44s、紧接着就是「好甜」→ Niwat 用 +10% 语速合成，atempo 1.25 封顶后不压到普通话
        "dub": _dub([(1, 5.36, 5.90, "ทุเรียน"), (2, 1.26, 1.80, "มังคุด"), (3, 3.54, 4.32, "มะม่วงสุก"),
                (4, 3.22, 3.66, "หวานมาก", "male@+10%")]),
        "notes": "曼谷街边水果摊男摊主；夹在绳上晃动的牛皮纸价签 + 右上角吊秤（榴莲最沉、山竹最轻，好甜时换成甜度表打到底）",
    },
    "thai-1000-27-money": {
        "comp": "DoubaoMoney", "n": 4, "card_top": 1160, "slug": "thai_1000_27_money", "actor": "male",
        # 他一直用左手比划（指窗口、按键、举钞票、举小票），都在画面左侧 → 吉祥物全程站右边
        "mascot_side": {1: "R", 2: "R", 3: "R", 4: "R"},
        # 种子标题「这四个词都带个能」不对：ใบเสร็จ 里没有 เงิน → 改成只说换钱、取钱（两个确实带 เงิน）
        "title": "泰语的钱念能换钱取钱都用它",
        "hook": ("泰语里的钱", "就念「能」"), "brand": "泰语千词 · 换钱取钱不慌",
        "hook_vo": "在泰国花钱，这几个词里都有一个「能」的音！",
        "outro_vo": "这四个词学会了，在泰国花钱心里有数！泰语千词，在泰国生活够用了。",
        "cards": [
            {"id": 1, "thai": "แลกเงิน", "xie": "勒能", "chinese": "换钱"},
            {"id": 2, "thai": "ถอนเงิน", "xie": "通能", "chinese": "取钱"},
            {"id": 3, "thai": "เงินสด", "xie": "能索", "chinese": "现金"},
            {"id": 4, "thai": "ใบเสร็จ", "xie": "拜色", "chinese": "收据"},
        ],
        "tag": "泰国换钱",
        # 第 2 段他念成「通 能 能」（多一个能，嘴型在动）→ ถอนเงิน 逐音节 + 再补一个 เงิน；第 3 段 เงินสด 念了两遍
        "dub": _dub([(1, 5.06, 5.70, "แลกเงิน"), (2, 1.22, 2.22, "ถอนเงิน", [(1.22, 1.68), (1.80, 2.22)]), (2, 2.32, 2.72, "เงิน"),
                (3, 2.10, 2.70, "เงินสด"), (3, 3.98, 4.60, "เงินสด"), (4, 1.54, 2.28, "ใบเสร็จ")]),
        "notes": "曼谷商场货币兑换窗口男生；打印口吐出的热敏小票（词里的 เงิน 用泰铢绿框出）+ 顶部 LED 汇率屏「เงิน = 钱」四格逐个亮",
    },
    "thai-1000-28-mood": {
        "comp": "DoubaoMood", "n": 4, "card_top": 1180, "slug": "thai_1000_28_mood",
        "title": "泰国人说心情这四个词最常用",
        "hook": ("泰国人的心情", "就这四个词"), "brand": "泰语千词 · 心情说得出口",
        "hook_vo": "泰国人说心情，这四个词最常用！",
        "outro_vo": "这四个心情词学会了吗？和泰国朋友聊天用得上！泰语千词，在泰国生活够用了。",
        "cards": [
            {"id": 1, "thai": "เบื่อ", "xie": "补阿", "chinese": "好无聊"},
            {"id": 2, "thai": "เหงา", "xie": "熬", "chinese": "寂寞"},
            {"id": 3, "thai": "เครียด", "xie": "克利亚", "chinese": "压力好大"},
            {"id": 4, "thai": "คิดถึง", "xie": "吉疼", "chinese": "想念"},
        ],
        "tag": "泰语聊天",
        "dub": _dub([(1, 5.04, 5.73, "เบื่อ"), (2, 4.25, 4.78, "เหงา"), (3, 5.44, 5.91, "เครียด"),
                (4, 1.29, 2.10, "คิดถึง", [(1.29, 1.53), (1.66, 2.10)])]),
        "notes": "雨天曼谷咖啡馆女生；起雾的窗玻璃上用手指写出泰语词、笔画往下淌水 + 顶部一杯拿铁，拉花表情随四种心情变",
    },
}


VOICE_CHAIN = ("[1:a]highpass=f=95,afftdn=nf=-28:nr=8[v];[2:a]volume=0.08[bg];"
               "[v][bg]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=9[a]")


def dub_vocals(proj: Path, ep: dict, durs: list[float], vocals: Path, dub_words) -> Path:
    """有 dub 配置就在人声轨上把念错的词换掉，返回新的人声 wav；没有就原样返回。"""
    if not ep.get("dub"):
        return vocals
    starts = [0.0]
    for d in durs:
        starts.append(starts[-1] + d)
    out = proj / "assets/dub/vocals_dub.wav"
    out.parent.mkdir(parents=True, exist_ok=True)
    dubs = ep["dub"]
    if ep.get("actor") == "male":     # 男演员：不用女声 app 录音 / Premwadee，直接 Niwat 男声（行里写了 src 的照行里的）
        dubs = [{**d, "src": d.get("src") or "male"} for d in dubs]
    rep = dub_words.apply(proj, dubs, starts, vocals, out)
    for r in rep:
        print(f"  dub #{r['k']} clip{r['clip']} {r['th']} ← {r['source']}  tempo {r['tempo']}"
              f"（想要 {r['tempo_wanted']}）  超出 {r['overrun']}s  残留 {r['residual_db']}dB", flush=True)
    return out


def run(*args: str):
    subprocess.run(list(args), check=True)


def dur(p: Path) -> float:
    return float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
        capture_output=True, text=True, check=True).stdout.strip())


def stash(p: Path, pid: str):
    """不 rm：旧中间产物挪进 projects/_scratch_discard/<pid>/<时间>/。"""
    if not p.exists():
        return
    dst = DISCARD / pid / time.strftime("%Y%m%d_%H%M%S") / p.name
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(p), str(dst))


def main() -> int:
    # 2026-12-18 用户：发音必须校验 —— 有 FAIL 的段不许出片，除非显式 --allow-pron-fail
    sys.path.insert(0, str(REPO / "scripts"))
    import verify_pronunciation
    import real_mascot
    import dub_words
    # 已经在 EPS[pid]["dub"] 里换了声音的 FAIL 不再拦；没被盖住的 FAIL 照旧拒绝构建
    dubs0 = EPS.get(sys.argv[1], {}).get("dub", [])
    pj = REPO / "projects" / sys.argv[1] / "artifacts/pron_check.json"
    if dubs0 and pj.exists() and "--allow-pron-fail" not in sys.argv and not verify_pronunciation.is_stale(sys.argv[1]):
        left = [(c["clip"], i["expect"]) for c in json.loads(pj.read_text(encoding="utf-8"))["clips"]
                for i in c.get("items", []) if i["status"] == "FAIL" and not dub_words.covered(dubs0, c["clip"], i["span"])]
        if not left:
            print(f"[发音校验] FAIL 全部已用 dub 换声音（{len(dubs0)} 处），放行", flush=True)
            sys.argv.append("--allow-pron-fail")
    sys.argv = verify_pronunciation.gate(sys.argv[1], sys.argv)
    visual_only = "--visual-only" in sys.argv
    with_mascot = "--no-mascot" not in sys.argv
    pos = [a for a in sys.argv[1:] if not a.startswith("--")]
    pid = pos[0]
    ver = pos[1] if len(pos) > 1 else "v1"
    ep = EPS[pid]
    proj = REPO / "projects" / pid
    pub = proj / "composition/public"
    for d in ("artifacts", "assets/segs", "qa_frames", "renders",
              "composition/public/app", "composition/public/music", "composition/public/video"):
        (proj / d).mkdir(parents=True, exist_ok=True)

    # script_seed：补上卡片（保留原有字段）
    seed_p = proj / "script_seed.json"
    seed = json.loads(seed_p.read_text(encoding="utf-8")) if seed_p.exists() else {"pid": pid}
    seed.update({"series": SERIES, "title": ep["title"], "cards": ep["cards"]})
    seed_p.write_text(json.dumps(seed, ensure_ascii=False, indent=1), encoding="utf-8")

    raw_clips = [proj / f"assets/raw/clip{i}.mp4" for i in range(1, ep["n"] + 1)]
    for p in raw_clips:
        if not p.exists():
            raise SystemExit(f"缺素材：{p}")

    segs, durs = [], []
    broll_out = pub / "video/broll.mp4"
    outro_len = dur(OUTRO_MP3) + 0.6
    if visual_only:
        for i in range(1, ep["n"] + 1):
            seg = proj / f"assets/segs/clip{i}.mp4"
            if not seg.exists() or not broll_out.exists():
                raise SystemExit(f"--visual-only 需要上一次的 {seg} 和 {broll_out}")
            durs.append(dur(seg))
        total = dur(proj / "assets/segs/concat_raw.mp4")
    for i, src in enumerate([] if visual_only else raw_clips, 1):
        out = proj / f"assets/segs/clip{i}.mp4"
        run("ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
            "-vf", ",".join(filter(None, [DELOGO, ep.get("extra_delogo", {}).get(i), f"scale=1080:1920:flags=lanczos,fps={FPS}"])),
            "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k", str(out))
        segs.append(out)
        durs.append(dur(out))

    if not visual_only:
        lst = proj / "assets/segs/list.txt"
        lst.write_text("".join(f"file '{p}'\n" for p in segs), encoding="utf-8")
        raw_concat = proj / "assets/segs/concat_raw.mp4"
        run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(raw_concat))
        total = dur(raw_concat)

        raw_wav = proj / "assets/segs/raw_audio.wav"
        run("ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_concat), "-vn", "-ar", "44100", "-ac", "2", str(raw_wav))
        demucs_dir = proj / "assets/demucs"
        stash(demucs_dir, pid)
        print("→ htdemucs 人声分离降噪中...", flush=True)
        run(sys.executable, "-m", "demucs", "-n", "htdemucs", "--two-stems=vocals", "-o", str(demucs_dir), str(raw_wav))
        vocals = demucs_dir / "htdemucs/raw_audio/vocals.wav"
        no_vocals = demucs_dir / "htdemucs/raw_audio/no_vocals.wav"

        vocals = dub_vocals(proj, ep, durs, vocals, dub_words)
        run("ffmpeg", "-y", "-loglevel", "error",
            "-i", str(raw_concat), "-i", str(vocals), "-i", str(no_vocals),
            "-filter_complex", VOICE_CHAIN,
            "-map", "0:v", "-map", "[a]",
            "-c:v", "copy", "-c:a", "aac", "-ar", "44100", "-b:a", "192k", "-shortest", str(broll_out))

        shutil.copy2(ICON, pub / "app/app_icon.png")
        # 字体：M1/M2/Ep13 漏拷导致系统字体兜底
        if (pub / "fonts").exists():
            stash(pub / "fonts", pid)
        shutil.copytree(REPO / "projects/_shared/fonts", pub / "fonts")
        shutil.copy2(REPO / "projects/_shared/CjkFonts.tsx", proj / "composition/CjkFonts.tsx")
        run("ffmpeg", "-y", "-loglevel", "error", "-i", str(BGM), "-t", f"{total + 0.5:.2f}",
            "-af", f"loudnorm=I=-14:TP=-2,afade=t=in:d=0.4,afade=t=out:st={total - 1.8:.2f}:d=1.8",
            "-ar", "44100", "-b:a", "192k", str(pub / "music/bgm.mp3"))

    win = json.loads((proj / "artifacts/windows.json").read_text(encoding="utf-8"))
    assert len(win["cards"]) == len(ep["cards"]), "windows.json 卡片数与配置不符"
    starts = [0.0]
    for d in durs:
        starts.append(starts[-1] + d)
    outro_start = total
    shutil.copy2(OUTRO_MP3, pub / "music/outro.mp3")
    # 末帧定格盖品牌片尾
    ext = proj / "assets/segs/broll_ext.mp4"
    if not visual_only:
        run("ffmpeg", "-y", "-loglevel", "error", "-i", str(broll_out),
        "-vf", f"tpad=stop_mode=clone:stop_duration={outro_len:.2f}",
        "-af", f"apad=pad_dur={outro_len:.2f}", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", str(ext))
        shutil.move(str(ext), str(broll_out))
    elif ep.get("dub"):
        # --visual-only 也要带上换过的声音：画面流原样拷贝，音轨从 demucs 两轨 + dub 重新混（和完整构建同一条链）
        dm = proj / "assets/demucs/htdemucs/raw_audio"
        if not (dm / "vocals.wav").exists():
            raise SystemExit(f"--visual-only + dub 需要上一次的 {dm}/vocals.wav")
        vocals = dub_vocals(proj, ep, durs, dm / "vocals.wav", dub_words)
        full = dur(broll_out)
        run("ffmpeg", "-y", "-loglevel", "error", "-i", str(broll_out), "-i", str(vocals), "-i", str(dm / "no_vocals.wav"),
            "-filter_complex", VOICE_CHAIN.replace("[a]", f",apad=whole_dur={full:.3f}[a]"),
            "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-ar", "44100", "-b:a", "192k",
            "-t", f"{full:.3f}", str(ext))
        stash(broll_out, pid)
        shutil.move(str(ext), str(broll_out))
    total = outro_start + outro_len

    cards = []
    for c, w in zip(ep["cards"], win["cards"]):
        off = starts[w["clip"] - 1]
        cards.append({**c, "dur": round(w["end"] - w["start"], 3),
                      "start": round(off + w["start"], 3), "end": round(off + w["end"], 3),
                      "th": [round(off + w["th"][0], 3), round(off + w["th"][1], 3)],
                      "zh": [round(off + w["zh"][0], 3), round(off + w["zh"][1], 3)]})
    t1, t2 = ep["hook"]
    props = {
        "totalFrames": round(total * FPS),
        "broll": "video/broll.mp4",
        "bgm": {"src": "music/bgm.mp3", "gain": 0.035},
        "outroAudio": "music/outro.mp3",
        "brand": ep["brand"],
        "hook": {"start": 0.0, "dur": win["hook_end"], "t1": t1, "t2": t2, "end": win["hook_end"]},
        "cards": cards,
        "outro": {"start": round(outro_start, 3), "dur": round(outro_len, 3), "line1": "泰语千词", "line2": "在泰国生活够用了"},
        "review_timeline": [{"start": 0.0, "label": f"开场：{t1}{t2}"}]
                           + [{"start": c["start"], "label": f"{c['id']}. {c['thai']} 「{c['xie']}」 {c['chinese']}"} for c in cards]
                           + [{"start": round(outro_start, 3), "label": "片尾：泰语千词 / 在泰国生活够用了"}],
    }
    real_mascot.install(proj, "thai")     # index.tsx 总是 import RealMascot；--no-mascot 只是不写 props.mascot
    if with_mascot:
        props["mascot"] = real_mascot.plan(
            broll_out, [{"id": c["id"], "start": c["start"], "end": c["end"], "speak": c["th"],
              "side": ep.get("mascot_side", {}).get(c["id"])} for c in cards],
            card_top=ep.get("card_top", 1150), lang="thai", hide_at=outro_start,
            report=proj / "artifacts/mascot_plan.json")
    comp = ep["comp"]
    (proj / "composition/props.json").write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    (proj / "composition/index.tsx").write_text(real_mascot.wrap_index(comp), encoding="utf-8")
    (proj / "project.json").write_text(json.dumps(
        {"version": "1.0", "project_id": pid, "title": ep["title"], "pipeline_type": "video-edit"},
        ensure_ascii=False, indent=2), encoding="utf-8")
    (proj / "artifacts/script.json").write_text(json.dumps({
        "version": "1.0", "project_id": pid,
        "sections": [{"id": "hook", "text": ep["hook_vo"]}]
                    + [{"id": f"c{c['id']:02d}", "text": f"{c['thai']}（{c['xie']}）：{c['chinese']}"} for c in cards]
                    + [{"id": "outro", "text": ep["outro_vo"]}],
        "metadata": {"series": SERIES, "title": ep["title"]},
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    tags = TAGS_BASE + [ep["tag"]]
    words = "、".join(f"{c['thai']} {c['chinese']}" for c in ep["cards"])
    lead = {"thai-1000-24-insult": "听懂就好，可千万别乱用：",
            "thai-1000-27-money": "เงิน（能）就是钱："}.get(pid, "")
    body = f"{ep['title']}\n{lead}{words}。记得收藏（本视频由AI生成）。\n" + " ".join(f"#{t}" for t in tags)
    (proj / "artifacts/publish.json").write_text(json.dumps({
        "series_id": 1, "series_name": "泰语千词", "sub_series": "趣味泰语", "slug": ep["slug"],
        "title": ep["title"], "desc": body, "tags": tags, "ai_generated": True, "publish_copy": body,
        "wechat_copy": f"{ep['title']} " + " ".join(f"#{t}" for t in tags),
        "idea_notes": f"豆包 Seedance 单人口播 {pid}（{ep['n']}段×10秒）；{ep['notes']}",
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    chk = subprocess.run([sys.executable, str(REPO / "scripts/check_screen_text.py"), pid], capture_output=True, text=True)
    print(chk.stdout.strip())
    if chk.returncode != 0:
        raise SystemExit(chk.stderr or "check_screen_text failed")

    out_mp4 = proj / f"renders/{ep['slug']}_{ver}.mp4"
    if out_mp4.exists():
        stash(out_mp4, pid)
    run("npx", "--prefix", str(REPO / "remotion-composer"), "remotion", "render",
        str(proj / "composition/index.tsx"), comp, str(out_mp4),
        "--props", str(proj / "composition/props.json"),
        "--public-dir", str(pub),
        "--codec", "h264", "--crf", "18", "--pixel-format", "yuv420p", "--concurrency", "4")
    print(f"  → 成片: {out_mp4}", flush=True)

    if with_mascot:
        real_mascot.check(proj)
    for name, ts in [("cover", 0.0)] + [(f"card{c['id']}", c["zh"][0] + 0.4) for c in cards] + [("outro", outro_start + 1.5)]:
        run("ffmpeg", "-y", "-loglevel", "error", "-ss", str(ts), "-i", str(out_mp4), "-vframes", "1",
            str(proj / f"qa_frames/{name}.jpg"))
    shutil.copy2(proj / "qa_frames/cover.jpg", proj / "artifacts/_poster.jpg")
    run(sys.executable, str(REPO / "scripts/build_review_page.py"), pid)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
