#!/usr/bin/env python3
"""2026-12-18 用户批准的三组泰语新选题（15 条）：身体字 5 + 反义词新五对 5 + 泰国小名第二批 5。

选题与数据依据见 projects/_review/topics_1218.md。零成本：edge-tts、本地 Remotion、Wikimedia、
泰语字母 app 的吉祥物图。**只渲染、出审片页，不入库**（入库要用户看过点头，push 时带 --user-approved）。

规矩（都在下面的断言里把关，不是靠自觉）：
  · 教的泰语一律出自 thai1000 词库：要么是词条，要么是某条例句的真子串；分段显示必须能拼回原词
  · 旁白中文不夹泰文（中文 TTS 念不了）；标题只许中文数字 6–16 字；封面两行合计 ≤12 字且含「泰国」
  · 不出现 下载/搜索/商店/免费/真人发音/评论区/app
  · 片长 ≤60 秒

    python3 scripts/build_thai_1218.py setup  [pid...]   # 建项目、写 script/publish、拷素材
    python3 scripts/build_thai_1218.py tts    [pid...]   # edge-tts 串行合成（集间 sleep）
    python3 scripts/build_thai_1218.py sync   [pid...]   # 共享组件同步进各集（改完 _shared/s1218 后）
    python3 scripts/build_thai_1218.py props  [pid...]   # 排时间轴
    python3 scripts/build_thai_1218.py render [pid...]   # 串行渲染

2026-12-18 二轮（用户审片后）：
  · 陪读吉祥物：反义词 / 小名两组也挂上（props.buddy → Chassis1218.Buddy，站位由各系列 buddySpot 给）
  · 小名集「叫 X 的孩子」肖像：NICK 条目加 kids=[文件名...]，图放 _shared/kids/thai/（AI 生成，
    ChatGPT 网页版 scripts/chatgpt_cdp.py 出，提示词同目录 prompts/），由来那段自动排一排肖像卡，
    publish.json 自动 ai_generated=true。新的一集只要出 2–3 张图、加一行 kids 即可。
  · 旁白说到什么画面就放什么：PICS 表（按关键词在旁白里的位置定出现时刻），图在 _shared/photos1218/
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PROJ = REPO / "projects"
SHARED = PROJ / "_shared"
LIB = Path.home() / "projects/lang1000/backups/sync_words/thai1000_20260716_131042_all.json"
FONT_SRC = PROJ / "thai-1000-nickname-06-order" / "composition" / "public" / "fonts"
APP_ICON = PROJ / "thai-1000-nickname-06-order" / "composition" / "public" / "app" / "app_icon.png"
OUTRO_AUDIO = PROJ / "thai-1000-nickname-06-order" / "assets" / "audio" / "s07_outro_zh_x.mp3"
OUTRO_TEXT = "泰语千词，在泰国生活够用了。"
BGM = {"body": PROJ / "thai-1000-hfx-17-bok/composition/public/music/bgm.mp3",
       "antonym": PROJ / "thai-1000-dialogue-01-ao/assets/music/bgm.mp3",
       "nick": PROJ / "thai-1000-nickname-06-order/composition/public/music/bgm.mp3"}
BGM_TARGET_DB = -13.8
TITLE_RE = re.compile(r"^[一-鿿0-9]{6,16}$")
BANNED = ["下载", "搜索", "商店", "免费", "真人", "原生", "评论", "app", "App", "APP"]
THAI_RE = re.compile(r"[฀-๿]")
FPS = 30


def P(t, zh=None, hi=False):
    d = {"t": t, "hi": hi}
    if zh:
        d["zh"] = zh
    return d


def C(th, parts, xie, zh, narr, note, kind="comp", side=None, src=None):
    return dict(th=th, parts=parts, xie=xie, zh=zh, narr=narr, note=note, kind=kind, side=side, src=src)


# ═════════════════════════════ 泰语身体字（新系列）══════════════════════════════
# 吉祥物女孩站在一侧，身体部位上亮光圈；合成词从那个部位长出来。
# 分段的小字释义只在拆出来的那一段本身是词库词条/例句词元时才写（否则留空，不编）。
BODY = [
 dict(pid="thai-body-01-jai", device="heart", word=dict(th="ใจ", zh="心", xie="宅"),
      title="泰国人的情绪全挂在心上", poster=("泰国人的情绪", "全挂在心上"), badge="泰语身体字 · 心",
      hook="泰国人的喜怒哀乐，全挂在心上。",
      pose="wai", anchor=(0.66, 0.45), side="R",
      skin=dict(deep="#1A0710", mid="#3A0F22", light="#561733", accent="#FF6F91", accentSoft="#FFB3C4",
                paper="#FBEFF2", paperDim="rgba(251,239,242,0.5)", onAccent="#2A0613",
                posterGlow="#FF6F91", posterStroke="#2A0613", plaqueInk="#3A0F22", layout="center"),
      cards=[
        C("ใจ", [P("ใจ", hi=True)], "宅", "心", "心。说情绪，先说这个字。", "心情\n都从这个字出发", kind="base"),
        C("เข้าใจ", [P("เข้า", "进"), P("ใจ", "心", True)], "靠宅", "懂", "进到心里，就是懂。", "进＋心＝懂"),
        C("ตกใจ", [P("ตก", "掉"), P("ใจ", "心", True)], "多宅", "吓一跳", "心往下一掉，就是吓一跳。", "掉＋心＝吓一跳"),
        C("พอใจ", [P("พอ", "够"), P("ใจ", "心", True)], "坡宅", "满意", "心里够了，就是满意。", "够＋心＝满意"),
        C("เสียใจ", [P("เสีย", "坏"), P("ใจ", "心", True)], "夏宅", "难过", "心坏了，就是难过。", "坏＋心＝难过"),
        C("ใจดี", [P("ใจ", "心", True), P("ดี", "好")], "宅底", "善良", "心好，就是人好、善良。", "心＋好＝善良"),
      ],
      recap=dict(line1="一个心字", rule="懂 · 吓 · 满意 · 难过 · 善良")),
 dict(pid="thai-body-02-naa", device="frames", word=dict(th="หน้า", zh="脸", xie="那"),
      title="泰语窗户和屏幕里都藏着脸", poster=("泰国人的窗户", "藏着一张脸"), badge="泰语身体字 · 脸",
      hook="窗户和屏幕，都藏着一张脸。",
      pose="speak", anchor=(0.55, 0.31), side="L",
      skin=dict(deep="#05161A", mid="#0C2C33", light="#13424B", accent="#7FE0D0", accentSoft="#C8F2EA",
                paper="#EEF8F6", paperDim="rgba(238,248,246,0.5)", onAccent="#05211D",
                posterGlow="#7FE0D0", posterStroke="#05211D", plaqueInk="#0C2C33", layout="frame"),
      cards=[
        C("หน้า", [P("หน้า", hi=True)], "那", "脸", "脸。五个词都从脸开始。", "五个词\n都从这张脸开始", kind="base"),
        C("หน้าต่าง", [P("หน้า", "脸", True), P("ต่าง")], "那当", "窗户", "窗户，房子朝外的脸。", "房子朝外\n的那张脸"),
        C("หน้าจอ", [P("หน้า", "脸", True), P("จอ")], "那佐", "屏幕", "屏幕，手机的脸。", "手机的那张脸"),
        C("แต่งหน้า", [P("แต่ง"), P("หน้า", "脸", True)], "当那", "化妆", "化妆。打扮的就是脸。", "打扮的就是脸"),
        C("หน้าผาก", [P("หน้า", "脸", True), P("ผาก")], "那趴", "额头", "额头。脸的最上面。", "脸的最上面"),
        C("หน้าบึ้ง", [P("หน้า", "脸", True), P("บึ้ง")], "那崩", "板着脸", "板着脸，不高兴。", "不高兴的脸"),
      ],
      recap=dict(line1="一张脸", rule="窗户 · 屏幕 · 化妆 · 额头 · 板着脸")),
 dict(pid="thai-body-03-hua", device="crown", word=dict(th="หัว", zh="头", xie="华"),
      title="泰国人的笑和洋葱都带个头", poster=("泰国人的笑", "也带个头"), badge="泰语身体字 · 头",
      hook="泰国人的笑和洋葱，都带个头。",
      pose="listen", anchor=(0.5, 0.17), side="R",
      skin=dict(deep="#17120A", mid="#2E2512", light="#46381A", accent="#F4B942", accentSoft="#FBDC97",
                paper="#FBF4E4", paperDim="rgba(251,244,228,0.5)", onAccent="#2A1D04",
                posterGlow="#F4B942", posterStroke="#2A1D04", plaqueInk="#2E2512", layout="left"),
      cards=[
        C("หัว", [P("หัว", hi=True)], "华", "头", "头。下面五个词都顶着它。", "五个词\n都顶着这个头", kind="base"),
        C("หัวเราะ", [P("หัว", "头", True), P("เราะ")], "华喽", "笑", "笑，第一个音就是头。", "笑也带个头"),
        C("หัวหอม", [P("หัว", "头", True), P("หอม", "香")], "华轰", "洋葱", "头加香，就是洋葱。", "头＋香＝洋葱"),
        C("หัวใจ", [P("หัว", "头", True), P("ใจ", "心")], "华宅", "心脏", "头加心，就是心脏。", "头＋心＝心脏"),
        C("หัวมุม", [P("หัว", "头", True), P("มุม")], "华门", "拐角", "拐角，路口转弯的地方。", "路口转弯的地方"),
        C("ปวดหัว", [P("ปวด", "疼"), P("หัว", "头", True)], "普华", "头疼", "疼加头，就是头疼。", "疼＋头＝头疼"),
      ],
      recap=dict(line1="一个头字", rule="笑 · 洋葱 · 心脏 · 拐角 · 头疼")),
 dict(pid="thai-body-04-mue", device="hand", word=dict(th="มือ", zh="手", xie="么"),
      title="泰国人的手套就是手的袋子", poster=("泰国人的手套", "是手的袋子"), badge="泰语身体字 · 手",
      hook="泰国人的手套，就是手的袋子。",
      pose="wave", anchor=(0.16, 0.33), side="R",
      skin=dict(deep="#0B0C24", mid="#181A44", light="#252966", accent="#FF8A65", accentSoft="#FFC4B0",
                paper="#F2F1FB", paperDim="rgba(242,241,251,0.5)", onAccent="#2A0E05",
                posterGlow="#FF8A65", posterStroke="#160A24", plaqueInk="#181A44", layout="split"),
      cards=[
        C("มือ", [P("มือ", hi=True)], "么", "手", "手。一根手指一个词。", "五根手指\n一根一个词", kind="base"),
        C("ถุงมือ", [P("ถุง", "袋子"), P("มือ", "手", True)], "通么", "手套", "袋子加手，就是手套。", "袋子＋手＝手套"),
        C("มือถือ", [P("มือ", "手", True), P("ถือ", "拿着")], "么特", "手机", "手里拿着的，就是手机。", "手＋拿着＝手机"),
        C("นิ้วมือ", [P("นิ้ว"), P("มือ", "手", True)], "纽么", "手指", "手指，手上的指头。", "手上的指头"),
        C("ข้อมือ", [P("ข้อ"), P("มือ", "手", True)], "阔么", "手腕", "手腕，戴手链的地方。", "戴手链的地方"),
        C("ฝีมือ", [P("ฝี"), P("มือ", "手", True)], "菲么", "手艺", "手艺。夸师傅就用它。", "夸师傅手艺好"),
      ],
      recap=dict(line1="一只手", rule="手套 · 手机 · 手指 · 手腕 · 手艺")),
 dict(pid="thai-body-05-taa", device="chart", word=dict(th="ตา", zh="眼睛", xie="达"),
      title="泰国人的眼镜睫毛都带个眼", poster=("泰国人的眼镜", "都带个眼"), badge="泰语身体字 · 眼",
      hook="泰国人的眼镜和睫毛，都带着眼睛。",
      pose="thumbs", anchor=(0.51, 0.28), side="L",
      skin=dict(deep="#EDE6D6", mid="#F6F1E6", light="#FFFDF7", accent="#C8312B", accentSoft="#E46A5F",
                paper="#1B1A17", paperDim="rgba(27,26,23,0.55)", onAccent="#FFF6EC",
                posterGlow="#E46A5F", posterStroke="#1B1A17", plaqueInk="#1B1A17", layout="band", lightBg=True),
      cards=[
        C("ตา", [P("ตา", hi=True)], "达", "眼睛", "眼睛。下面四个词都有它。", "下面四个词\n都有它", kind="base"),
        C("แว่นตา", [P("แว่น"), P("ตา", "眼睛", True)], "万达", "眼镜", "眼镜，戴在眼睛上。", "戴在眼睛上"),
        C("ขนตา", [P("ขน"), P("ตา", "眼睛", True)], "孔达", "睫毛", "睫毛，眼睛上的毛。", "眼睛上的毛"),
        C("น้ำตา", [P("น้ำ", "水"), P("ตา", "眼睛", True)], "南达", "眼泪", "水加眼睛，就是眼泪。", "水＋眼睛＝眼泪"),
        C("หน้าตา", [P("หน้า", "脸"), P("ตา", "眼睛", True)], "那达", "相貌", "脸加眼睛，就是相貌。", "脸＋眼睛＝相貌"),
      ],
      recap=dict(line1="一双眼睛", rule="眼镜 · 睫毛 · 眼泪 · 相貌")),
]

# ═════════════════════════════ 反义词新五对 ══════════════════════════════════
# 每个词：词本身两遍 + 跟读；再给词组（必须是该词例句的真子串）两遍 + 跟读。
ANT = [
 dict(pid="thai-antonym-19-suk-dip", device="ripe", pair=(("สุก", "熟"), ("ดิบ", "生")),
      title="泰国人说熟牛排和熟芒果同一个字", poster=("泰国人说熟", "只用一个字"), badge="泰语反义词 · 熟和生",
      hook="泰国人说熟牛排、熟芒果，用的是同一个字。",
      skin=dict(deep="#0B1A0E", mid="#17331C", light="#22492A", accent="#FFC93C", accentSoft="#FFE29A",
                paper="#F4F8EE", paperDim="rgba(244,248,238,0.5)", onAccent="#2B2002",
                posterGlow="#FFC93C", posterStroke="#1A1402", plaqueInk="#17331C", layout="center"),
      cards=[
        C("สุก", [P("สุก", hi=True)], "素", "熟", "熟。牛排熟了，芒果熟了，都是它。", "牛排熟 · 芒果熟", kind="word", side="L"),
        C("สุกมาก", [P("สุก", hi=True), P("มาก", "很")], "素马", "全熟", "牛排要全熟，就说这个。", "牛排要全熟", kind="chunk", side="L"),
        C("มะม่วงสุก", [P("มะม่วง", "芒果"), P("สุก", hi=True)], "吗忙素", "熟芒果", "熟芒果，甜的那种。", "甜的那种", kind="chunk", side="L"),
        C("ดิบ", [P("ดิบ", hi=True)], "滴", "生", "生。没熟、没煮，都是它。", "没熟 · 没煮", kind="word", side="R"),
        C("มะม่วงดิบ", [P("มะม่วง", "芒果"), P("ดิบ", hi=True)], "吗忙滴", "生芒果", "生芒果，酸的那种。", "酸的那种", kind="chunk", side="R"),
        C("กินดิบได้", [P("กิน", "吃"), P("ดิบ", hi=True), P("ได้", "能")], "金滴代", "能生吃", "可以生吃，比如黄瓜。", "黄瓜可以生吃", kind="chunk", side="R"),
      ],
      recap=dict(line1="熟和生", rule="一对词 · 两头用")),
 dict(pid="thai-antonym-20-nak-bao", device="scale", pair=(("หนัก", "重"), ("เบา", "轻")),
      # 2026-12-18 用户：「画面和旁白需要一致起来，现在差别有点大」—— 旧版标题说按摩喊轻喊重，
      # 卡上却在讲提包、下雨；旁白「包很重、雨很大」「力气小、声音小」画面上又只有一架天平。
      # 现在：钩子与标题就照实说「提包、下雨、按摩」三件事；单字卡只讲「沉 / 不沉」（画面＝天平），
      # 词组卡说到包就是包、说到雨就是雨、说到按摩就是按摩（实拍，见 PICS），叠词卡演「叠起来」。
      title="泰国人提包下雨按摩都说轻重", poster=("泰国人说轻重", "就这一对词"), badge="泰语反义词 · 重和轻",
      hook="提包、下雨、按摩，泰国人说轻说重，就靠这一对词。",
      skin=dict(deep="#0A1220", mid="#15233A", light="#203454", accent="#D9B26B", accentSoft="#EDD6A6",
                paper="#EEF2F8", paperDim="rgba(238,242,248,0.5)", onAccent="#231A08",
                posterGlow="#D9B26B", posterStroke="#1A1408", plaqueInk="#15233A", layout="split"),
      cards=[
        C("หนัก", [P("หนัก", hi=True)], "纳", "重", "重。很沉的东西，就用它。", "东西很沉", kind="word", side="L"),
        C("หนักมาก", [P("หนัก", hi=True), P("มาก", "很")], "纳马", "很重", "很重，这个包很重。", "这个包很重", kind="chunk", side="L"),
        C("ฝนตกหนัก", [P("ฝน"), P("ตก", "落下"), P("หนัก", hi=True)], "分多纳", "雨很大", "雨下很大，泰语也说重。", "雨大也说重", kind="chunk", side="L"),
        C("เบา", [P("เบา", hi=True)], "包", "轻", "轻。不沉的东西，就用它。", "东西不沉", kind="word", side="R"),
        C("เบาหน่อย", [P("เบา", hi=True), P("หน่อย", "一点")], "包内", "轻一点", "轻一点。按摩嫌重，就这么说。", "按摩嫌重就说", kind="chunk", side="R"),
        C("เบาๆ", [P("เบาๆ", hi=True)], "包包", "轻轻地", "轻轻地，叠起来说更软。", "叠起来更软", kind="chunk", side="R"),
      ],
      recap=dict(line1="重和轻", rule="提包 · 下雨 · 按摩")),
 dict(pid="thai-antonym-21-piak-haeng", th_voice="th-TH-NiwatNeural",  # Premwadee 对本集词组固定不出音频，整集泰语换男声以免一集两个声音
      device="rain", pair=(("เปียก", "湿"), ("แห้ง", "干")),
      title="泰国雨季最常挂嘴边的湿和干", poster=("泰国雨季", "湿和干"), badge="泰语反义词 · 湿和干",
      hook="泰国雨季，最常挂在嘴边的，就是湿和干。",
      skin=dict(deep="#061321", mid="#0D2640", light="#173A5E", accent="#F2C14E", accentSoft="#F8DE9C",
                paper="#EAF3FB", paperDim="rgba(234,243,251,0.5)", onAccent="#2A1F04",
                posterGlow="#5FB2F0", posterStroke="#061321", plaqueInk="#0D2640", layout="band"),
      cards=[
        C("เปียก", [P("เปียก", hi=True)], "撇", "湿", "湿。淋了雨，就是它。", "淋了雨", kind="word", side="L"),
        C("ยังเปียกอยู่", [P("ยัง", "还"), P("เปียก", hi=True), P("อยู่")], "样撇优", "还是湿的", "衣服仍然是湿的。", "衣服没晾干", kind="chunk", side="L"),
        C("จะเปียก", [P("จะ"), P("เปียก", hi=True)], "匝撇", "会淋湿", "带把伞，不然会淋湿。", "带伞 不然会淋湿", kind="chunk", side="L"),
        C("แห้ง", [P("แห้ง", hi=True)], "夯", "干", "干燥的干。衣服干了，嘴唇干，都是它。", "衣服干 · 嘴唇干", kind="word", side="R"),
        C("เป่าผมให้แห้ง", [P("เป่า"), P("ผม"), P("ให้"), P("แห้ง", hi=True)], "抛蓬嗨夯", "把头发吹干", "把头发吹干。", "理发店常听到", kind="chunk", side="R"),
        C("แห้งมาก", [P("แห้ง", hi=True), P("มาก", "很")], "夯马", "很干燥", "很干燥。", "皮肤很干燥", kind="chunk", side="R"),
      ],
      recap=dict(line1="湿和干", rule="下雨 · 晾衣 · 吹头发")),
 dict(pid="thai-antonym-22-ruai-jon", th_voice="th-TH-NiwatNeural",  # Premwadee 对本集词组固定不出音频，整集泰语换男声以免一集两个声音
      device="coins", pair=(("รวย", "有钱"), ("จน", "穷")),
      title="泰国人聊贫富就用这两个字", poster=("泰国人聊贫富", "就两个字"), badge="泰语反义词 · 富和穷",
      hook="泰国人聊贫富，就用这两个字。",
      skin=dict(deep="#101214", mid="#1F2328", light="#2E343B", accent="#E9C46A", accentSoft="#F4E0AE",
                paper="#F3F1EC", paperDim="rgba(243,241,236,0.5)", onAccent="#2A2005",
                posterGlow="#E9C46A", posterStroke="#1A1505", plaqueInk="#1F2328", layout="left"),
      cards=[
        C("รวย", [P("รวย", hi=True)], "瑞", "有钱", "有钱。", "有钱", kind="word", side="L"),
        C("คนรวย", [P("คน", "人"), P("รวย", hi=True)], "空瑞", "有钱人", "人加有钱，就是有钱人。", "人＋有钱", kind="chunk", side="L"),
        C("รวยมาก", [P("รวย", hi=True), P("มาก", "很")], "瑞马", "很有钱", "很有钱。", "很有钱", kind="chunk", side="L"),
        C("จน", [P("จน", hi=True)], "中", "穷", "穷。", "穷", kind="word", side="R"),
        C("จนแต่มีความสุข", [P("จน", hi=True), P("แต่มี", "但有"), P("ความสุข", "快乐")], "中呆米宽苏", "穷但快乐", "虽然穷，但是很快乐。", "穷 但是很快乐", kind="chunk", side="R"),
        C("จนน้ำตาไหล", [P("จน", hi=True), P("น้ำตาไหล", "流泪")], "中南达莱", "直到流泪", "这个字也当直到用，笑到流眼泪。", "也当「直到」", kind="chunk", side="R"),
      ],
      recap=dict(line1="富和穷", rule="一个字还当「直到」")),
 dict(pid="thai-antonym-23-muet-sawang", th_voice="th-TH-NiwatNeural",  # Premwadee 对本集词组固定不出音频，整集泰语换男声以免一集两个声音
      device="switch", pair=(("มืด", "暗"), ("สว่าง", "亮")),
      title="泰国人天黑天亮这样说", poster=("泰国人说", "天黑天亮"), badge="泰语反义词 · 暗和亮",
      hook="泰国人说天黑、说亮堂，就用这一对词。",
      skin=dict(deep="#05070F", mid="#0D1226", light="#172042", accent="#FFD166", accentSoft="#FFE6A8",
                paper="#F1F3FA", paperDim="rgba(241,243,250,0.5)", onAccent="#2A1E02",
                posterGlow="#FFD166", posterStroke="#1A1302", plaqueInk="#0D1226", layout="frame"),
      cards=[
        C("มืด", [P("มืด", hi=True)], "末", "暗", "暗。天黑了，屋里没灯，都是它。", "天黑 · 没灯", kind="word", side="L"),
        C("มืดแล้ว", [P("มืด", hi=True), P("แล้ว", "了")], "末劳", "天黑了", "外面已经黑了。", "外面已经黑了", kind="chunk", side="L"),
        C("ข้างนอกมืด", [P("ข้างนอก", "外面"), P("มืด", hi=True)], "康诺末", "外面黑", "外面黑。夜市这时候才热闹。", "夜市这才热闹", kind="chunk", side="L"),
        C("สว่าง", [P("สว่าง", hi=True)], "萨汪", "亮", "亮。开了灯，亮堂堂，就是它。", "开灯 · 亮堂", kind="word", side="R"),
        C("สว่างมาก", [P("สว่าง", hi=True), P("มาก", "很")], "萨汪马", "很亮", "这个房间很亮。", "这个房间很亮", kind="chunk", side="R"),
      ],
      recap=dict(line1="暗和亮", rule="一关一开")),
 dict(pid="thai-antonym-24-khao-ok", device="gate", pair=(("เข้า", "进"), ("ออก", "出")),
      query="ทางออก sign",   # 第一条即 File:ทางออก.jpg（Hippietrail，CC0）——泰国真实的「出口」牌
      title="泰国商场门口这两个字别看反", poster=("泰国商场门口", "别看反"), badge="泰语反义词 · 进和出",
      hook="泰国商场门口，这两个字千万别看反。",
      skin=dict(deep="#06161A", mid="#0E2A30", light="#173E46", accent="#3FE0A8", accentSoft="#A6F2D6",
                paper="#EEF7F4", paperDim="rgba(238,247,244,0.5)", onAccent="#03241A",
                posterGlow="#3FE0A8", posterStroke="#04140F", plaqueInk="#0E2A30", layout="center"),
      cards=[
        C("เข้า", [P("เข้า", hi=True)], "靠", "进", "进。走进去，就是它。", "走进去", kind="word", side="L"),
        C("ทางเข้า", [P("ทาง", "方向"), P("เข้า", hi=True)], "汤靠", "入口", "入口。商场、停车场、地铁站，门口都写着它。", "商场 · 地铁站", kind="chunk", side="L"),
        C("เชิญเข้ามา", [P("เชิญ", "请"), P("เข้า", hi=True), P("มา", "来")], "称靠妈", "请进来", "请进来，招呼客人进门。", "招呼客人进门", kind="chunk", side="L"),
        C("ออก", [P("ออก", hi=True)], "奥", "出", "出。走出去，就是它。", "走出去", kind="word", side="R"),
        C("ทางออก", [P("ทาง", "方向"), P("ออก", hi=True)], "汤奥", "出口", "出口。找出口，就认这几个字。", "找出口认它", kind="chunk", side="R"),
        C("ออกจากบ้าน", [P("ออก", hi=True), P("จาก", "从"), P("บ้าน", "家")], "奥扎班", "出门", "出门，就是从家里出去。", "从家里出去", kind="chunk", side="R"),
      ],
      recap=dict(line1="进和出", rule="看牌子 · 别走反")),
]

# ═════════════════════════════ 泰国小名第二批 ══════════════════════════════════
# 一集一个小名：名字本身 + 这个词在日常里还会在哪儿听到（词库例句里的真子串）+ 一段由来。
# 由来只说已有来源支撑的：骗鬼说（Phuket News / Thai With Grace，点名 Moo）、
# 小名多一两个音节（Cultural Atlas）、出生前就定（nickname-04 research）、水果小名普遍。
NICK = [
 dict(pid="thai-nickname-07-muu", device="stickers", query="domestic pig piglet",
      title="在泰国叫小猪的人特别多", poster=("泰国叫小猪的", "人特别多"), badge="泰国小名 · 小猪",
      hook="在泰国，叫小猪的人特别多。",
      skin=dict(deep="#1E0A0E", mid="#3B1420", light="#552033", accent="#FF9DB0", accentSoft="#FFD0DA",
                paper="#FFF1F4", paperDim="rgba(255,241,244,0.5)", onAccent="#3A0A16",
                posterGlow="#FF9DB0", posterStroke="#2A070F", plaqueInk="#3B1420", layout="center"),
      cards=[
        C("หมู", [P("หมู", hi=True)], "木", "猪", "猪。泰国最常见的小名之一，胖乎乎的娃就这么叫。", "最常见的小名之一", kind="name"),
        C("หมูกรอบ", [P("หมู", hi=True), P("กรอบ", "脆")], "木国", "脆皮猪肉", "脆皮猪肉。点菜时也天天听到。", "点菜也天天听到", kind="chunk"),
        C("หมูสับ", [P("หมู", hi=True), P("สับ")], "木萨", "猪肉末", "猪肉末，打抛饭里就有。", "打抛饭里就有", kind="chunk"),
        C("ชื่ออะไร", [P("ชื่อ", "名字"), P("อะไร", "什么")], "处阿莱", "叫什么名字", "叫什么名字？问小名也用这一句。", "问小名也用这句", kind="chunk"),
      ],
      reveal=dict(narr="为什么叫猪？以前泰国人怕恶灵抢走漂亮的婴儿，就故意起个不起眼的名字，猪就是其中一个。这个名字跟着人一辈子，所以在泰国，叫小猪的大人一点也不少。",
                  line1="为什么叫猪", beats=["怕恶灵抢走漂亮娃\n故意起个不起眼的", "名字跟着人一辈子\n大人也叫小猪"],
                  rule="叫小猪，是疼爱")),
 dict(pid="thai-nickname-08-kung", device="tags", query="Macrobrachium rosenbergii",   # 罗氏虾（用户 12-18 指定）
      kids=["kid_kung_01.png", "kid_kung_02.png", "kid_kung_03.png"],
      title="泰国女生小名叫虾一点不奇怪", poster=("泰国女生小名", "叫虾不奇怪"), badge="泰国小名 · 虾",
      hook="泰国女生小名叫虾，一点也不奇怪。",
      skin=dict(deep="#04171A", mid="#0A2C31", light="#114047", accent="#FF8A70", accentSoft="#FFC2B3",
                paper="#EEF8F7", paperDim="rgba(238,248,247,0.5)", onAccent="#3A0F05",
                posterGlow="#FF8A70", posterStroke="#04171A", plaqueInk="#0A2C31", layout="left"),
      cards=[
        C("กุ้ง", [P("กุ้ง", hi=True)], "共", "虾", "虾。泰国很常见的小名。", "很常见的小名", kind="name"),
        C("ต้มยำกุ้ง", [P("ต้มยำ"), P("กุ้ง", hi=True)], "东央共", "冬阴功汤", "冬阴功汤，最后那个音就是虾。", "最后那个音是虾", kind="chunk"),
        C("น่ารัก", [P("น่ารัก", hi=True)], "那拉", "可爱", "可爱。叫虾的女生，听着就可爱。", "听着就可爱", kind="chunk"),
      ],
      reveal=dict(narr="泰国小名多半只有一两个音节，好喊、好记。虾就一个音，街对面一喊就应。而且小名常常在出生前就定好了，跟着人一辈子。",
                  line1="为什么是虾", beats=["一两个音节\n好喊好记", "出生前就定好\n跟着人一辈子"],
                  rule="一个音，一喊就应")),
 dict(pid="thai-nickname-09-puu", device="sideways", query="Scylla serrata",   # 青蟹（用户 12-18 指定）
      kids=["kid_puu_01.png", "kid_puu_02.png", "kid_puu_03.png"],
      title="泰国人小名叫螃蟹有什么讲究", poster=("泰国人小名", "叫螃蟹"), badge="泰国小名 · 螃蟹",
      hook="泰国人小名叫螃蟹，有什么讲究？",
      skin=dict(deep="#0A1024", mid="#152048", light="#1F2E63", accent="#FF6B4A", accentSoft="#FFB09E",
                paper="#F7F1E6", paperDim="rgba(247,241,230,0.5)", onAccent="#3A0D03",
                posterGlow="#FF6B4A", posterStroke="#0A1024", plaqueInk="#152048", layout="split"),
      cards=[
        C("ปู", [P("ปู", hi=True)], "布", "螃蟹", "螃蟹。泰国常见的小名。", "常见的小名", kind="name"),
        C("ปูเดินข้างๆ", [P("ปู", hi=True), P("เดิน", "走"), P("ข้างๆ", "旁")], "布登康康", "螃蟹横着走", "螃蟹横着走。", "横着走", kind="chunk"),
        C("ริมทะเล", [P("ริม"), P("ทะเล", "海")], "林塔雷", "海边", "海边，螃蟹的家。", "螃蟹的家", kind="chunk"),
        C("ผมชื่อ", [P("ผม"), P("ชื่อ", "名字")], "蓬处", "我叫", "我叫。男生介绍自己，这样开头。", "男生自我介绍", kind="chunk"),
      ],
      reveal=dict(narr="讲究在哪？以前泰国人怕恶灵抢走孩子，故意起动物的名字，恶灵听了没兴趣。动物名在泰国不算贬义，大象、青蛙、螃蟹，都有人叫。",
                  line1="讲究在哪", beats=["故意起动物名\n骗过恶灵", "动物名不算贬义\n大象青蛙都有"],
                  rule="螃蟹，也是疼爱")),
 dict(pid="thai-nickname-10-som", device="wedges", query="orange fruit sliced citrus",
      title="泰国人小名叫橙子听着就甜", poster=("泰国小名叫橙子", "听着就甜"), badge="泰国小名 · 橙子",
      hook="泰国人小名叫橙子，听着就甜。",
      skin=dict(deep="#0A170C", mid="#14301A", light="#1E4626", accent="#FF9F1C", accentSoft="#FFD08A",
                paper="#F6F8EE", paperDim="rgba(246,248,238,0.5)", onAccent="#2E1A02",
                posterGlow="#FF9F1C", posterStroke="#1E1102", plaqueInk="#14301A", layout="frame"),
      cards=[
        C("ส้ม", [P("ส้ม", hi=True)], "送", "橙子", "橙子。泰国最常见的女孩小名之一。", "最常见的女孩小名", kind="name"),
        C("สีส้ม", [P("สี", "颜色"), P("ส้ม", hi=True)], "西送", "橙色", "颜色加橙子，就是橙色。", "颜色＋橙子", kind="chunk"),
        C("ส้มโอ", [P("ส้ม", hi=True), P("โอ")], "送欧", "柚子", "柚子，也带这个字。", "柚子也带它", kind="chunk"),
        C("ส้มตำ", [P("ส้ม", hi=True), P("ตำ")], "送当", "青木瓜沙拉", "青木瓜沙拉，开头也是它。", "开头也是它", kind="chunk"),
      ],
      reveal=dict(narr="水果小名在泰国很普遍，橙子、西瓜、莲雾都有人叫。水果又甜又常见，家家都认识，喊出来还讨喜。",
                  line1="为什么是水果", beats=["橙子 西瓜 莲雾\n都是小名", "又甜又常见\n喊出来讨喜"],
                  rule="一叫，就是甜的")),
 dict(pid="thai-nickname-11-mii", th_voice="th-TH-NiwatNeural",  # Premwadee 对本集词组固定不出音频，整集泰语换男声以免一集两个声音
      device="honeycomb", query="Asiatic black bear",
      title="泰国男生小名叫熊很常见", poster=("泰国男生", "小名叫熊"), badge="泰国小名 · 熊",
      hook="泰国男生小名叫熊，很常见。",
      skin=dict(deep="#160E06", mid="#2C1C0C", light="#432A12", accent="#F6B024", accentSoft="#FBD889",
                paper="#FBF3E6", paperDim="rgba(251,243,230,0.5)", onAccent="#2A1902",
                posterGlow="#F6B024", posterStroke="#1E1203", plaqueInk="#2C1C0C", layout="band"),
      cards=[
        C("หมี", [P("หมี", hi=True)], "米", "熊", "熊。壮实的男孩，常被这么叫。", "壮实的男孩", kind="name"),
        C("ชอบกิน", [P("ชอบ", "喜欢"), P("กิน", "吃")], "绰金", "爱吃", "爱吃。", "爱吃", kind="chunk"),
        C("น้ำผึ้ง", [P("น้ำ", "水"), P("ผึ้ง")], "南蓬", "蜂蜜", "蜂蜜。熊最爱吃蜂蜜。", "熊最爱吃的", kind="chunk"),
      ],
      reveal=dict(narr="动物小名在泰国不是取笑。壮就叫熊，胖就叫胖。小名跟着人一辈子，六十岁的老板，同事照样当面叫他熊。",
                  line1="叫熊是取笑吗", beats=["壮就叫熊\n胖就叫胖", "跟着人一辈子\n老板也叫熊"],
                  rule="不是取笑，是亲昵")),
]

SERIES = {"body": ("泰语身体字", BODY), "antonym": ("反义词", ANT), "nick": ("泰国小名", NICK)}
ALL = {e["pid"]: (k, e) for k, (_, eps) in SERIES.items() for e in eps}


# ───────────────────── 旁白说到什么，画面就放什么（2026-12-18 用户）─────────────────────
# 「芒果使用更为真实的照片，说牛排的时候需要使用牛排的照片，旁白的文字和图片一定要一致」
# 每张卡：[(图, 旁白里的关键词, 图上小字)]，出现时刻 = 关键词在旁白里的位置（按字数比例落到这段中文配音上）。
# 图都是 Wikimedia Commons 实拍，存在 _shared/photos1218/，署名在同目录 credits.json。
PHOTO_DIR = SHARED / "photos1218"
PICS = {
 "thai-antonym-19-suk-dip": dict(
    cards={1: [("steak_cooked.jpg", "牛排", "熟牛排"), ("mango_ripe.jpg", "芒果", "熟芒果")],
           2: [("steak_cooked.jpg", "牛排", "全熟牛排")],
           3: [("mango_ripe.jpg", "熟芒果", "熟芒果")],
           4: [("mango_green.jpg", "没熟", "没熟"), ("beef_raw.jpg", "没煮", "没煮")],
           5: [("mango_green.jpg", "生芒果", "生芒果")],
           6: [("cucumber.jpg", "黄瓜", "黄瓜")]},
    recap={"L": "mango_ripe.jpg", "R": "mango_green.jpg"},
    cover=["steak_cooked.jpg", "mango_ripe.jpg"]),
 "thai-antonym-20-nak-bao": dict(
    cards={2: [("bag_heavy.jpg", "包", "包很重")],
           3: [("rain_heavy.jpg", "雨", "大雨")],
           5: [("thai_massage.jpg", "按摩", "按摩")]},
    twin={6},
    cover=["bag_heavy.jpg", "rain_heavy.jpg", "thai_massage.jpg"]),
}
KIDS_DIR = SHARED / "kids/thai"   # AI 生成（ChatGPT 网页版），不是真实儿童照片；提示词在同目录 prompts/


# ───────────────────────────── 词库核对 ─────────────────────────────
def load_lib():
    d = json.loads(LIB.read_text())
    entries = {x["target_text"] for x in d}
    sents = [x["example_sentence_target"] or "" for x in d]
    toks = set()
    for x in d:
        try:
            for b in json.loads(x["example_word_breakdown"] or "[]"):
                toks.add(b["t"])
        except Exception:
            pass
    return entries, sents, toks


def where(th, lib):
    entries, sents, _ = lib
    if th in entries:
        return "词条"
    hit = next((s for s in sents if th in s), None)
    return f"例句子串：{hit}" if hit else None


def validate(series, e, lib):
    errs = []
    t = e["title"]
    if not TITLE_RE.match(t):
        errs.append(f"标题不合规 {t}")
    t1, t2 = e["poster"]
    if "泰国" not in t1 + t2:
        errs.append("封面没有「泰国」")
    if len(t1) + len(t2) > 12:
        errs.append(f"封面超 12 字 {t1}{t2}")
    text_all = " ".join([t, t1, t2, e["hook"], e["badge"]] +
                        [c["narr"] + c["note"] + c["zh"] for c in e["cards"]] +
                        ([e["reveal"]["narr"]] + e["reveal"]["beats"] if "reveal" in e else []))
    for b in BANNED:
        if b in text_all:
            errs.append(f"禁词 {b}")
    if THAI_RE.search(e["hook"]) or any(THAI_RE.search(c["narr"]) for c in e["cards"]):
        errs.append("中文旁白里夹了泰文")
    for c in e["cards"]:
        w = where(c["th"], lib)
        if not w:
            errs.append(f"{c['th']} 不在词库")
        c["src"] = w
        if "".join(p["t"] for p in c["parts"]) != c["th"]:
            errs.append(f"分段拼不回原词 {c['th']}")
        for p in c["parts"]:
            if p.get("zh") and not (p["t"] in lib[0] or p["t"] in lib[2] or p["t"] in ("ใจ",)):
                errs.append(f"分段释义无出处 {p['t']}={p['zh']}")
        for ln in c["note"].split("\n"):
            if len(ln) > 12:
                errs.append(f"note 超 12 字 {ln}")
    if errs:
        raise SystemExit(f"{e['pid']}：\n  " + "\n  ".join(errs))


# ───────────────────────────── setup ─────────────────────────────
def normalize_bgm(src: Path, dst: Path):
    out = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src), "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    adj = BGM_TARGET_DB - float(re.search(r"mean_volume:\s*(-?[\d.]+)", out).group(1))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af", f"volume={adj:.2f}dB",
                    "-b:a", "192k", str(dst)], check=True)


def fetch_photo(query: str, dst: Path, discard: Path) -> dict | None:
    sys.path.insert(0, str(REPO))
    from tools.video.stock_sources.wikimedia import WikimediaSource
    from tools.video.stock_sources.base import SearchFilters
    w = WikimediaSource()
    try:
        cands = w.search(query, SearchFilters(kind="image", per_page=8))
    except Exception as ex:
        print("  Wikimedia 检索失败：", ex)
        return None
    for c in cands:
        discard.mkdir(parents=True, exist_ok=True)
        att = Path(tempfile.mkdtemp(dir=discard))
        orig, proc = att / "original", att / dst.name
        try:
            w.download(c, orig)
            if orig.exists() and orig.stat().st_size > 40000:
                subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(orig), "-vf",
                                "scale=1080:-2,eq=saturation=0.9:contrast=1.04", "-frames:v", "1", str(proc)], check=True)
                proc.replace(dst)
                return dict(query=query, source_url=c.source_url, title=getattr(c, "title", ""),
                            license=getattr(c, "license", ""), author=getattr(c, "author", ""))
        except Exception:
            continue
    return None


def copy_extras(pid: str, e: dict):
    """吉祥物（三组都要，2026-12-18 用户：新一批每条都要有动画人物）、按旁白配的实拍、孩子肖像。幂等。"""
    pub = PROJ / pid / "composition/public"
    (pub / "mascot").mkdir(parents=True, exist_ok=True)
    for png in (SHARED / "mascot/thai").glob("*.png"):
        if png.stem != "sheet" and not (pub / "mascot" / png.name).exists():
            shutil.copy2(png, pub / "mascot" / png.name)
    if pid in PICS:
        (pub / "img").mkdir(exist_ok=True)
        pk = PICS[pid]
        for f in ({f for v in pk.get("cards", {}).values() for f, _, _ in v} | set(pk.get("cover", []))
                  | set((pk.get("recap") or {}).values())):
            shutil.copy2(PHOTO_DIR / f, pub / "img" / f)
    if e.get("kids"):
        (pub / "kids").mkdir(exist_ok=True)
        for f in e["kids"]:
            shutil.copy2(KIDS_DIR / f, pub / "kids" / f)


def setup(pid: str, lib):
    series, e = ALL[pid]
    validate(series, e, lib)
    proj = PROJ / pid
    comp = proj / "composition"
    pub = comp / "public"
    for d in ("artifacts", "renders", "assets/audio", "composition/public/audio", "composition/public/music",
              "composition/public/app", "composition/public/fonts"):
        (proj / d).mkdir(parents=True, exist_ok=True)
    for name in ("Chassis1218.tsx", "Body.tsx", "Antonym.tsx", "Nick.tsx", "index.tsx"):
        shutil.copy2(SHARED / "s1218" / name, comp / name)
    shutil.copy2(SHARED / "Poster.tsx", comp / "Poster.tsx")
    shutil.copy2(SHARED / "CjkFonts.tsx", comp / "CjkFonts.tsx")
    for f in (SHARED / "fonts").glob("*.woff2"):
        if not (pub / "fonts" / f.name).exists():
            shutil.copy2(f, pub / "fonts" / f.name)
    for n in ("Sarabun-Bold.ttf", "Sarabun-Regular.ttf"):
        shutil.copy2(FONT_SRC / n, pub / "fonts" / n)
    shutil.copy2(APP_ICON, pub / "app" / "app_icon.png")
    bgm = pub / "music" / "bgm.mp3"
    if not bgm.exists():
        normalize_bgm(BGM[series], bgm)
    # 片尾那句各集一模一样，直接沿用小名 06 的成品音频（文本一致），不再打接口
    out_audio = proj / "assets/audio/outro_zh_x.mp3"
    if not out_audio.exists():
        shutil.copy2(OUTRO_AUDIO, out_audio)
    copy_extras(pid, e)
    if series == "nick" or e.get("query"):
        (pub / "img").mkdir(exist_ok=True)
        ph = pub / "img/photo.jpg"
        if not ph.exists():
            cr = fetch_photo(e["query"], ph, proj / "assets/photo_discard")
            if cr:
                (proj / "artifacts/photo_credit.json").write_text(json.dumps(cr, ensure_ascii=False, indent=2))
            print("  配图", "有" if ph.exists() else "无")

    label = SERIES[series][0] if series != "antonym" else "泰语反义词"
    units, sections = [], []
    units.append(dict(id="hook_zh", section="hook", lang="zh", text=e["hook"]))
    sections.append(dict(id="hook", label="封面 · 第一帧", text=e["hook"]))
    cards_meta = []
    for i, c in enumerate(e["cards"], 1):
        sid = f"c{i:02d}"
        units += [dict(id=f"{sid}_zh", section=sid, lang="zh", text=c["narr"]),
                  dict(id=f"{sid}_th", section=sid, lang="th", text=c["th"], display="{text}（读两遍 + 跟读）")]
        sections.append(dict(id=sid, label=f"词卡 · {c['zh']}", text=f"{c['narr']} {c['th']}（读两遍 + 跟读）",
                             source_ref=c["src"]))
        cards_meta.append({k: c[k] for k in ("th", "parts", "xie", "zh", "note", "kind", "side", "src")} | {"sec": sid})
    if "reveal" in e:
        units.append(dict(id="reveal_zh", section="reveal", lang="zh", text=e["reveal"]["narr"]))
        sections.append(dict(id="reveal", label="由来", text=e["reveal"]["narr"]))
    units.append(dict(id="outro_zh", section="outro", lang="zh", text=OUTRO_TEXT))
    sections.append(dict(id="outro", label="片尾", text=OUTRO_TEXT))
    meta = dict(series=series, device=e["device"], label=label, badge=e["badge"],
                poster=dict(t1=e["poster"][0], t2=e["poster"][1]), skin=e["skin"], cards=cards_meta,
                recap=e.get("recap"), reveal=e.get("reveal"),
                word=e.get("word"), pair=e.get("pair"),
                mascot=dict(pose=e["pose"], anchor=e["anchor"], side=e["side"]) if series == "body" else None,
                tts=dict(engine="edge", voices={"zh": "zh-CN-XiaoxiaoNeural", "th": e.get("th_voice", "th-TH-PremwadeeNeural")},
                         rates={"th": "-30%"}),
                tts_units=units,
                source_of_truth="教的泰语全部出自 thai1000 词库（词条或例句真子串，见各卡 src）；谐音为本集按音节撰写。")
    (proj / "artifacts/script.json").write_text(json.dumps(
        {"version": "1.0", "project_id": pid, "title": f"泰语千词 · {label} · {e['title']}",
         "sections": sections, "metadata": meta}, ensure_ascii=False, indent=1))
    (proj / "project.json").write_text(json.dumps(
        {"version": "1.0", "project_id": pid, "title": f"泰语千词 · {label} · {e['title']}",
         "pipeline_type": "animated-explainer"}, ensure_ascii=False, indent=1))
    (proj / "artifacts/edit_decisions.json").write_text(json.dumps(
        {"version": "1.0", "project_id": pid, "render_runtime": "remotion", "composition_mode": "atelier",
         "renderer_family": "bespoke",
         "bespoke": {"entry": str(comp / "index.tsx"), "composition_id": "Ep1218",
                     "props_path": str(comp / "props.json"), "public_dir": str(pub), "crf": 18,
                     "art_direction": f"装置 {e['device']}；底 {e['skin']['deep']} / 强色 {e['skin']['accent']}"}},
        ensure_ascii=False, indent=1))
    listing = "\n".join(f"{c['th']}（谐音 {c['xie']}）＝ {c['zh']}" for c in e["cards"])
    sub = {"body": "泰语身体字", "antonym": "反义词", "nick": "泰国小名"}[series]
    tags = {"body": "#泰语 #泰语学习 #泰语入门 #泰国生活 #身体部位",
            "antonym": "#泰语 #泰语学习 #泰语反义词 #泰国生活 #泰语入门",
            "nick": "#泰语 #泰语学习 #泰国小名 #泰国生活 #在泰华人"}[series]
    credits = "配音 edge-tts（免费）；画面程序化生成；吉祥物为泰语千词自有形象"
    if pid in PICS:
        cr = json.loads((PHOTO_DIR / "credits.json").read_text())
        used = sorted({f for v in PICS[pid].get("cards", {}).values() for f, _, _ in v} | set(PICS[pid].get("cover", []))
                      | set((PICS[pid].get("recap") or {}).values()))
        credits += "；实拍 Wikimedia Commons：" + "；".join(f"{cr[f]['author']}（{cr[f]['license']}）{cr[f]['source_url']}" for f in used)
    if e.get("kids"):
        credits += "；片中孩子肖像为 AI 生成（ChatGPT），不是真实儿童"
    pc = proj / "artifacts/photo_credit.json"
    if pc.exists():
        pcd = json.loads(pc.read_text())
        credits += f"；配图 Wikimedia Commons：{pcd.get('author', '')}{('（' + pcd['license'] + '）') if pcd.get('license') else ''}{pcd.get('source_url', '')}"
    hook_line = e["hook"].rstrip("。？")
    copy = f"{e['title']}\n{hook_line}\n{listing}\n先听两遍，再跟着念。\n\n{tags}"
    for b in BANNED:
        assert b not in copy, (pid, b)
    (proj / "artifacts/publish.json").write_text(json.dumps(
        {"series_id": 1, "sub_series": sub, "slug": pid.replace("-", "_"), "title": e["title"],
         "publish_copy": copy, "wechat_copy": f"{e['title']} {tags}", "credits": credits,
         "idea_notes": "2026-12-18 选题（topics_1218.md）；待用户审片，未入库"
                       + ("；含 AI 生成的孩子肖像" if e.get("kids") else ""),
         "ai_generated": bool(e.get("kids"))}, ensure_ascii=False, indent=1))
    print(f"✓ setup {pid}")


# ───────────────────────────── tts ─────────────────────────────
APP_AUDIO = Path.home() / "projects/lang1000-account-card/apps/thai1000/assets/audio"
TH_TEMPO = 0.78   # app 里的 Azure 录音是常速；edge 那边泰语 -30%，放慢到接近的听感


def _missing(pid):
    s = json.loads((PROJ / pid / "artifacts/script.json").read_text())
    f = PROJ / pid / "artifacts/_audio_durations.json"
    have = json.loads(f.read_text()) if f.exists() else {}
    return [u for u in s["metadata"]["tts_units"] if u["id"] not in have]


def _fill_th(pid, u, how):
    """edge-tts 的 Premwadee 对部分泰语文本固定不出音频（lessons-learned 2026-12-04，不是限流）。
    补法按顺序：① thai1000 app 自带的 Azure Premwadee 录音（同一个音色，零费用）；
    ② edge-tts Niwat（男声，100% 能出）。只补 Premwadee 合不出来的那几段。"""
    from synth_narration import TRIM_AND_NORM  # type: ignore
    out = PROJ / pid / "assets/audio" / f"{u['id']}_x.mp3"
    h = hashlib.md5(u["text"].encode()).hexdigest()[:12]
    src = next((APP_AUDIO / f"{h}_{k}.mp3" for k in ("word", "sentence") if (APP_AUDIO / f"{h}_{k}.mp3").exists()), None)
    if how == "app" and src:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af", f"atempo={TH_TEMPO},{TRIM_AND_NORM}",
                        "-ar", "44100", "-b:a", "128k", str(out)], check=True)
        return "app"
    if how == "niwat":
        raw = out.with_name(f"{u['id']}_niwat_raw.mp3")
        r = subprocess.run(["edge-tts", "--voice", "th-TH-NiwatNeural", "--rate=-30%", "--text", u["text"],
                            "--write-media", str(raw)], capture_output=True, text=True, timeout=60)
        if r.returncode == 0 and raw.exists() and raw.stat().st_size > 1000:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", TRIM_AND_NORM,
                            "-ar", "44100", "-b:a", "128k", str(out)], check=True)
            return "niwat"
    return None


def tts(pid: str):
    sys.path.insert(0, str(REPO / "scripts"))
    run = lambda: subprocess.run([sys.executable, str(REPO / "scripts/synth_narration.py"), pid],
                                 capture_output=True, text=True)
    log = PROJ / pid / "artifacts/tts_fallback.json"
    used = json.loads(log.read_text()) if log.exists() else {}
    for attempt in range(3):
        r = run()
        miss = _missing(pid)
        if not miss:
            break
        male = "Niwat" in json.loads((PROJ / pid / "artifacts/script.json").read_text())["metadata"]["tts"]["voices"]["th"]
        for u in miss:
            if u["lang"] == "th" and attempt >= 1 and not male:
                got = _fill_th(pid, u, "app") or (attempt >= 2 and _fill_th(pid, u, "niwat"))
                if got:
                    used[u["id"]] = dict(text=u["text"], source=got)
        time.sleep(15 * (attempt + 1))
    r = run()   # 记时长 + 同步到 public/audio
    if used:
        log.write_text(json.dumps(used, ensure_ascii=False, indent=1))
    miss = _missing(pid)
    print(f"{pid}: 缺 {len(miss)} {[u['id'] for u in miss]}  补位 {used}")
    return not miss


# ───────────────────────────── props ─────────────────────────────
def mascot_ar(pub: Path) -> dict:
    from PIL import Image
    ar = {}
    for png in (pub / "mascot").glob("*.png"):
        im = Image.open(png)
        ar[png.stem] = round(im.width / im.height, 4)
    return ar


def props(pid: str):
    series, e = ALL[pid]
    proj = PROJ / pid
    s = json.loads((proj / "artifacts/script.json").read_text())
    m = s["metadata"]
    D = json.loads((proj / "artifacts/_audio_durations.json").read_text())
    speak, scenes = [], []
    t = 0.0
    hook_at = 0.4
    hook_dur = hook_at + D["hook_zh"] + 0.7
    speak.append([hook_at, hook_at + D["hook_zh"]])
    scenes.append(dict(start=0.0, label=f"封面 · {m['poster']['t1']}{m['poster']['t2']}"))
    t = hook_dur
    cards = []
    for i, c in enumerate(m["cards"], 1):
        sid = c["sec"]
        zd, td = D[f"{sid}_zh"], D[f"{sid}_th"]
        zhAt = 0.25
        thAt = zhAt + zd + 0.2
        th2At = thAt + td + 0.4
        followAt = th2At + td + 0.1
        followDur = max(0.9, td + 0.2)      # 跟读空档按词长走
        dur = followAt + followDur + 0.25
        for a, d in ((zhAt, zd), (thAt, td), (th2At, td)):
            speak.append([round(t + a, 3), round(t + a + d, 3)])
        cards.append(dict(id=sid, order=i, kind=c["kind"], side=c.get("side"), start=round(t, 3), dur=round(dur, 3),
                          th=c["th"], parts=c["parts"], xie=c["xie"], zh=c["zh"], note=c["note"],
                          thAudio=f"audio/{sid}_th_x.mp3", zhAudio=f"audio/{sid}_zh_x.mp3",
                          thAt=round(thAt, 3), th2At=round(th2At, 3), followAt=round(followAt, 3),
                          followDur=round(followDur, 3), zhAt=round(zhAt, 3)))
        scenes.append(dict(start=round(t, 3), label=f"{c['th']} · {c['zh']}"))
        t += dur
    # 收束
    rc_start = t
    audio, items = [], []
    if series == "nick":
        rv = m["reveal"]
        at = 0.5
        audio.append(dict(src="audio/reveal_zh_x.mp3", at=at))
        speak.append([round(t + at, 3), round(t + at + D["reveal_zh"], 3)])
        c1 = cards[0]
        at2 = at + D["reveal_zh"] + 0.5
        audio.append(dict(src=c1["thAudio"], at=round(at2, 3)))
        speak.append([round(t + at2, 3), round(t + at2 + D["c01_th"], 3)])
        rdur = at2 + D["c01_th"] + 1.3
        recap = dict(start=round(t, 3), dur=round(rdur, 3), line1=rv["line1"], rule=rv["rule"], beats=rv["beats"],
                     audio=audio, items=[dict(th=c1["th"], zh=c1["zh"], xie=c1["xie"], at=round(at2, 3))],
                     beatAt=[0.5 + D["reveal_zh"] * k / len(rv["beats"]) for k in range(len(rv["beats"]))])
        scenes.append(dict(start=round(t, 3), label="由来"))
    else:
        if series == "body":
            pick = [c for c in cards if c["kind"] != "base"]
        else:
            pick = [c for c in cards if c["kind"] == "word"]
        at = 0.4
        for c in pick:
            td = D[f"{c['id']}_th"]
            audio.append(dict(src=c["thAudio"], at=round(at, 3)))
            items.append(dict(th=c["th"], zh=c["zh"], xie=c["xie"], at=round(at, 3)))
            speak.append([round(t + at, 3), round(t + at + td, 3)])
            at += td + (0.2 if series == "body" else 0.5)
        rdur = at + 0.7
        rc = m["recap"]
        recap = dict(start=round(t, 3), dur=round(rdur, 3), line1=rc["line1"], rule=rc["rule"], beats=[],
                     audio=audio, items=items)
        scenes.append(dict(start=round(t, 3), label="连读一遍"))
    t += recap["dur"]
    od = D["outro_zh"]
    outro = dict(start=round(t, 3), dur=round(0.3 + od + 1.2, 3), audio="audio/outro_zh_x.mp3", audioAt=0.3,
                 line1="", line2="泰语千词", cta="在泰国生活够用了")
    speak.append([round(t + 0.3, 3), round(t + 0.3 + od, 3)])
    scenes.append(dict(start=round(t, 3), label="片尾"))
    t += outro["dur"]
    total = round(t, 3)
    assert total <= 60.0, f"{pid} 片长 {total}s 超 60 秒"
    pub = proj / "composition/public"
    copy_extras(pid, e)
    pk = PICS.get(pid, {})
    for c, src in zip(cards, m["cards"]):
        i = c["order"]
        narr = next(cc["narr"] for cc in e["cards"] if cc["th"] == c["th"])
        zd = D[f"{c['id']}_zh"]
        if i in pk.get("cards", {}):
            pics = []
            for f, kw, cap in pk["cards"][i]:
                pos = narr.index(kw)
                # 关键词就在句首 → 卡一出来就给图；否则等旁白念到它再出（念「熟。」时还不该有牛排）
                at = 0.0 if pos <= 1 else c["zhAt"] + zd * pos / len(narr) - 0.1
                pics.append(dict(src=f"img/{f}", at=round(max(0.0, at), 3), cap=cap))
            c["pics"] = pics
        if i in pk.get("twin", set()):
            c["twin"] = True
    out = dict(fps=FPS, width=1080, height=1920, totalSeconds=total, totalFrames=int(round(total * FPS)),
               series=series, device=m["device"], label=m["label"], skin=m["skin"],
               word=m.get("word"),
               pair=({"L": {"th": m["pair"][0][0], "zh": m["pair"][0][1]},
                      "R": {"th": m["pair"][1][0], "zh": m["pair"][1][1]}} if m.get("pair") else None),
               hook=dict(start=0.0, dur=round(hook_dur, 3), audio="audio/hook_zh_x.mp3", audioAt=hook_at,
                         poster=m["poster"], badge=m["badge"]),
               cards=cards, recap=recap, outro=outro, bgm=dict(file="music/bgm.mp3", volume=0.085),
               speak=speak, scenes=scenes)
    if pk.get("cover"):
        out["coverPics"] = [f"img/{f}" for f in pk["cover"]]
    if pk.get("recap"):
        out["recapPics"] = {k: f"img/{v}" for k, v in pk["recap"].items()}
    if e.get("kids"):
        out["kids"] = [f"kids/{f}" for f in e["kids"]]
    if series != "body":
        out["buddy"] = dict(ar=mascot_ar(pub))
    if series == "body":
        mm = m["mascot"]
        out["mascot"] = dict(pose=mm["pose"], ar=mascot_ar(pub), anchor=mm["anchor"], anchorPose=mm["pose"], side=mm["side"])
    if (pub / "img/photo.jpg").exists():
        out["photo"] = "img/photo.jpg"
    (proj / "composition/props.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(f"✓ props {pid}  {total:.1f}s")


# ───────────────────────────── render ─────────────────────────────
def render(pid: str):
    proj = PROJ / pid
    vers = [int(mm.group(1)) for p in proj.glob("renders/*_v*.mp4") if (mm := re.search(r"_v(\d+)\.mp4$", p.name))]
    out = proj / "renders" / f"{pid.replace('-', '_')}_v{max(vers, default=0) + 1}.mp4"
    r = subprocess.run(["npx", "--prefix", str(REPO / "remotion-composer"), "remotion", "render",
                        str(proj / "composition/index.tsx"), "Ep1218", str(out),
                        "--props", str(proj / "composition/props.json"),
                        "--public-dir", str(proj / "composition/public"),
                        "--codec", "h264", "--crf", "18", "--pixel-format", "yuv420p", "--concurrency", "3"],
                       cwd=REPO, capture_output=True, text=True, timeout=2400)
    if r.returncode != 0 or not out.exists():
        print(r.stderr[-1500:])
        raise SystemExit(f"✗ render {pid}")
    print(f"✓ render {pid} → {out.name}")
    return out


def main():
    cmd = sys.argv[1]
    allow = "--allow-pron-fail" in sys.argv
    pids = [a for a in sys.argv[2:] if not a.startswith("--")] or list(ALL)
    if cmd == "setup":
        lib = load_lib()
        for p in pids:
            setup(p, lib)
    elif cmd == "check":
        lib = load_lib()
        for p in pids:
            validate(*ALL[p], lib)
            print("ok", p, [c["src"][:4] for c in ALL[p][1]["cards"]])
    elif cmd == "tts":
        for i, p in enumerate(pids):
            print(f"== tts {p}")
            ok = tts(p)
            if not ok:
                print(f"✗ {p} 仍有缺段")
            if i < len(pids) - 1:
                time.sleep(8)
    elif cmd == "sync":
        # 只把共享组件同步进各集 composition/（不动 script/publish）；改完 _shared/s1218 就跑一次
        for p in pids:
            comp = PROJ / p / "composition"
            for name in ("Chassis1218.tsx", "Body.tsx", "Antonym.tsx", "Nick.tsx", "index.tsx"):
                shutil.copy2(SHARED / "s1218" / name, comp / name)
            copy_extras(p, ALL[p][1])
            print("synced", p)
    elif cmd == "props":
        for p in pids:
            props(p)
    elif cmd == "render":
        # 2026-12-18 用户：泰语发音必须校验 —— 配音单元有 FAIL 就不渲染，除非 --allow-pron-fail
        sys.path.insert(0, str(REPO / "scripts"))
        import verify_pronunciation
        for p in pids:
            verify_pronunciation.gate(p, [p] + (["--allow-pron-fail"] if allow else []))
            render(p)


if __name__ == "__main__":
    main()
