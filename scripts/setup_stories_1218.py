#!/usr/bin/env python3
"""2026-12-18 用户批的三个 AI 真人小剧情：剧本 + 分镜 + 豆包片段配置 + 审读页，一次生成。

    python3 scripts/setup_stories_1218.py            # 写各项目的 script_seed.json / shot_list.json / doubao_clips.json + 审读页
    python3 scripts/setup_stories_1218.py --check    # 只做词库核对，不写文件

1. thai-1000-story-landlord   泰国房东只说了三句话我就搬走了（POV 租客，固定泰女=房东，5 段）
2. thai-1000-maipenrai-01…05  泰国女孩说没关系其实有五种意思（每集一种意思，固定泰女，每集 2 段）
3. viet-1000-story-bama       越南人喊爸妈我以为在数数（POV 访客，固定越女=西贡朋友，5 段）

规矩（都写进 script_seed.json）：
- 外文台词逐句核 lang1000 词库：要么是词条，要么是某条例句的原文子串；Ba / Má 两个字另记一条说明。
- 片段只拍人物表演，画外（镜头这边）的外语台词、教学关键词、内心独白全部后期配：
  POV 泰语 edge-tts th-TH-NiwatNeural、POV 越南语 vi-VN-NamMinhNeural、中文独白 zh-CN-YunxiNeural，
  词卡读音用 app 现成录音（lang1000/apps/<app>/assets/audio/<md5(词)[:12]>_word*.mp3），零费用。
- 片尾卡一出现，人物不再说话，只放品牌口播。
- 不生成任何视频；排队交给 scripts/doubao_funny_batch.sh（06:30 / 11:50 定时）。
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pron_prompt  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
HOME = Path.home()
LIB = {
    "th": HOME / "projects/lang1000/backups/sync_words/thai1000_20260716_131042_all.json",
    "vi": HOME / "projects/lang1000/backups/sync_words/viet1000_20260711_002314_all.json",
}
APP_AUDIO = {
    "th": HOME / "projects/lang1000/apps/thai1000/assets/audio",
    "vi": HOME / "projects/lang1000/apps/viet1000/assets/audio",
}
VOICE = {"zh_vo": "zh-CN-YunxiNeural", "th_pov": "th-TH-NiwatNeural", "vi_pov": "vi-VN-NamMinhNeural",
         "th_actor_fallback": "th-TH-PremwadeeNeural", "vi_actor_fallback": "vi-VN-HoaiMyNeural"}
BRAND = {"th": ("泰语千词，在泰国生活够用了", "projects/_shared/brand_outro/thai1000_brand_outro_short.mp3（剪辑时用 edge-tts Xiaoxiao 生成，只念这一句）"),
         "vi": ("越南语千词，在越南生活够用了", "projects/_shared/brand_outro/viet1000_brand_outro_short.mp3（已有）")}

# 豆包片段提示词：通用头尾（POV 版）。doubao_run_funny.py 读 doubao_clips.json 的 head / tail。
HEAD_TH = ("台词与口型（全程自然清晰的原声直出，无背景音乐；只有画面里这一个人开口，镜头这边的人不出声，"
           "动作描述里写了「不说话」的时段她必须闭嘴；泰语台词直接用标准泰语念引号里的泰文原文，"
           "发音清晰、语速慢一点、声调准确，口型完全同步）：\n")  # 2026-12-18 用户：不要给人物谐音
HEAD_VI = ("台词与口型（全程自然清晰的原声直出，无背景音乐；只有画面里这一个人开口，镜头这边的人不出声，"
           "动作描述里写了「不说话」的时段她必须闭嘴；越南语用清晰地道的南方越南语，普通话标准清晰，口型完全同步）：\n")
TAIL_POV = ("要求：第一人称主观视角（POV）手持镜头，镜头就是对面那位中国人的眼睛，画面里不出现这个人的脸和身体（最多露出一只手），"
            "全程单镜头不切镜，人物长相发型服装与参考图保持100%一致，表情生动自然，画面无任何字幕、文字、水印、贴纸。")


def L(who, lang, text, zh, how, xie="", units=None, at=None, note=""):
    """一行台词。how: actor=演员同期声 / pov=画外后期配 / vo=中文内心独白。"""
    return {k: v for k, v in dict(who=who, lang=lang, text=text, zh=zh, how=how, xie=xie, units=units,
                                   at=at, note=note).items() if v not in ("", None)}


# ─────────────────────────────── 1. 房东 ───────────────────────────────
LANDLORD = {
    "pid": "thai-1000-story-landlord",
    "lang": "th",
    "title": "泰国房东只说了三句话我就搬走了",
    "series": "泰语千词 · 趣味泰语（AI 真人小剧情）",
    "sub_series": "趣味泰语",
    "cast": "固定泰女＝年轻女房东（镜头＝中国租客，全程不露脸）；泰男未用",
    "cast_role": "thai_female",
    "anchor_scene": ("她是曼谷老公寓的年轻女房东，穿浅杏色短袖针织开衫配米白色长裙，黑色长发半扎，手里拿着一串钥匙，"
                     "站在一扇打开的白色房门口，身后是一间窄小的出租房（单人床、旧空调、窗外电线杆），白天自然光，肤色白皙偏暖"),
    "char": ("延续参考图中完全相同的泰国年轻女房东（肤色白皙偏暖、黑色长发半扎、浅杏色短袖针织开衫配米白色长裙），"
             "在曼谷一栋老公寓里。竖屏 9:16 真人短视频，10秒，自然实拍质感，画面无任何字幕、文字、水印、贴纸。"),
    "cover": {"t1": "泰国房东三句话", "t2": "我就搬走了"},
    "target_len": "约 100 秒（上限 2:40）",
    "words": ["ห้องน้ำ", "แพง", "ช่วย", "ค่าไฟ", "ขยะ", "ย้ายออก"],
    "scenes": [
        {"id": "s1", "name": "开门", "clip": "clip1",
         "action": "白门打开，房东合十行礼、请进、张开双臂展示小房间。全程不说话，只笑。",
         "prompt": ("0到4秒：（第一人称主观视角）白色房门从里面打开，她探出身来，双手合十微微低头行礼，笑眯眯地看着镜头，不说话。\n"
                    "4到10秒：她侧身伸手做「请进」的手势，镜头慢慢往前走进窄小的出租房，她走到单人床边，张开双臂展示房间，一脸得意的微笑，不说话。"),
         "lines": [L("我（独白）", "zh", "在曼谷看房。房东小姐姐，人特别好。", "", "vo", at="0.3s"),
                   L("我（独白）", "zh", "她一共只说了三句话——我就搬走了。", "", "vo", at="5.0s")],
         "card": None},
        {"id": "s2", "name": "第一句 · 厕所", "clip": "clip2",
         "action": "她歪头听租客提问（0–3 秒闭嘴留给画外问句），然后笑着往地板一指：超市在楼下。耸肩。",
         "prompt": ("0到3秒：她站在单人床边，歪着头认真地看着镜头，像在听对方提问，轻轻点头，不说话。\n"
                    "3到10秒：她笑眯眯地用手指往下指了指地板，用标准泰语（清晰、慢一点、声调准确）说“ซูเปอร์มาร์เก็ตอยู่ชั้นล่าง”，"
                    "说完耸耸肩，一脸理所当然的微笑。"),
         "lines": [L("我（画外）", "th", "ห้องน้ำอยู่ที่ไหน", "洗手间在哪里？", "pov", xie="哄 喃 优 替 菜", at="0.4s",
                     note="教学关键词 ห้องน้ำ 在这一句里，整句后期配，干净"),
                   L("房东", "th", "ซูเปอร์มาร์เก็ตอยู่ชั้นล่าง", "超市在楼下。", "actor", xie="苏 波 马 给 优 产 朗", at="3.2s"),
                   L("我（独白）", "zh", "我问厕所在哪。她说——超市在楼下。", "", "vo"),
                   L("我（独白）", "zh", "意思是：房间里，没有厕所。", "", "vo")],
         "card": {"word": "ห้องน้ำ", "zh": "洗手间", "xie": "哄 喃", "sub": "ห้องน้ำอยู่ที่ไหน · 厕所在哪",
                  "vo": "看房第一句，先问洗手间在哪。", "audio": "app 词条录音 ×2"}},
        {"id": "s3", "name": "第二句 · 电费", "clip": "clip3",
         "action": "她掏出电费单晃到镜头前，心疼地说这个月电费很贵；回头指着滴水的旧空调摊手。",
         "prompt": ("0到6秒：她从口袋里掏出一张电费单，递到镜头前晃了晃，皱着眉做出心疼的表情，用标准泰语（清晰、慢一点、声调准确）说“เดือนนี้ค่าไฟแพงมาก”。\n"
                    "6到10秒：她回头指了指墙上那台正在滴水的旧空调，无奈地摊开双手，不说话。"),
         "lines": [L("房东", "th", "เดือนนี้ค่าไฟแพงมาก", "这个月电费很贵。", "actor", xie="登 尼 卡 菲 旁 马", at="0.5s",
                     note="แพง 若发音不准，按 app 录音盖掉这一个词"),
                   L("我（画外）", "th", "ทำไมแพงจัง", "为什么这么贵？", "pov", xie="谈 麦 旁 江", at="6.4s"),
                   L("我（独白）", "zh", "我还没住进来，她先告诉我：这个月电费，很贵。", "", "vo"),
                   L("我（独白）", "zh", "那台空调，一直在滴水。", "", "vo")],
         "card": {"word": "แพง", "zh": "贵", "xie": "旁", "sub": "ค่าไฟ · 电费",
                  "vo": "在泰国租公寓，电费单价要先问清楚。", "audio": "app 词条录音 แพง ×2、ค่าไฟ ×1"}},
        {"id": "s4", "name": "第三句 · 垃圾", "clip": "clip4",
         "action": "她拎起一大袋黑垃圾袋甜甜地递过来：帮忙扔一下。画面下方的手愣愣接过，她合十道谢。",
         "prompt": ("0到6秒：她从门后拎起一大袋鼓鼓的黑色垃圾袋，笑得甜甜的，把袋子递到镜头前，用标准泰语（清晰、慢一点、声调准确）说“ช่วยเอาขยะไปทิ้งด้วย”。\n"
                    "6到10秒：画面下方伸出一只手愣愣地接过垃圾袋，她双手合十开心地点头微笑，不说话。"),
         "lines": [L("房东", "th", "ช่วยเอาขยะไปทิ้งด้วย", "帮忙把垃圾扔掉。", "actor", xie="催 凹 卡 亚 拜 挺 堆", at="0.6s",
                     note="ช่วย 若发音不准，按 app 录音盖掉这一个词"),
                   L("我（独白）", "zh", "合同还没签。我先帮她，扔了垃圾。", "", "vo")],
         "card": {"word": "ช่วย", "zh": "帮忙", "xie": "催", "sub": "ขยะ · 垃圾",
                  "vo": "放在句首，就是请你帮个忙。", "audio": "app 词条录音 ช่วย ×2、ขยะ ×1"}},
        {"id": "s5", "name": "搬走（字卡）", "clip": None,
         "action": "黑底字卡 + 行李箱轮子声：「第二天 / 我搬走了」，下方词条 ย้ายออก 搬出。",
         "prompt": "",
         "lines": [L("我（独白）", "zh", "第二天，我就搬走了。搬到了对面那栋楼。", "", "vo")],
         "card": {"word": "ย้ายออก", "zh": "搬出", "xie": "崖 奥", "sub": "",
                  "vo": "", "audio": "app 词条录音 ×1"}},
        {"id": "s6", "name": "反转 · 又是她", "clip": "clip5",
         "action": "对面那栋楼的木门打开——还是她。一愣，然后熟练地笑、合十、请进：房间非常干净。",
         "prompt": ("0到10秒：（第一人称主观视角）另一栋楼的走廊，浅绿色墙面、深棕色木门、门边一盆绿植。木门从里面打开，"
                    "还是参考图里这位女房东，同样的衣服。她看到镜头先是一愣，随即露出灿烂又熟练的笑容，双手合十，"
                    "伸手做「请进」的手势，用标准泰语（清晰、慢一点、声调准确）说“ห้องพักสะอาดมาก”。"),
         "lines": [L("房东", "th", "ห้องพักสะอาดมาก", "房间非常干净。", "actor", xie="哄 帕 沙 阿 马", at="3.0s"),
                   L("我（独白）", "zh", "开门的……还是她。", "", "vo"),
                   L("我（独白）", "zh", "原来这条街的楼，都是她家的。", "", "vo")],
         "card": None},
        {"id": "s7", "name": "复盘 + 片尾", "clip": None,
         "action": "复盘卡：三句话各一行（泰文按词分开 + 中文）；然后片尾卡：app 图标 + 泰语千词 / 在泰国生活够用了。片尾卡出现后人物不再说话。",
         "prompt": "",
         "lines": [L("品牌口播", "zh", BRAND["th"][0], "", "vo", note="片尾卡出现后只放这一句")],
         "card": {"word": "", "zh": "", "xie": "", "sub": "超市在楼下 / 电费很贵 / 帮忙扔垃圾", "vo": "", "audio": "app 录音连读三句关键词"}},
    ],
}

# ─────────────────────────────── 2. 没关系 ×5 ───────────────────────────────
MPR_CHAR = ("延续参考图中完全相同的泰国女生（肤色白皙偏暖、黑色长发，服装与场景同参考图），"
            "竖屏 9:16 真人短视频，10秒，自然实拍质感，画面无任何字幕、文字、水印、贴纸。")
MPR_SERIES = "泰语千词 · 趣味泰语（没关系的五种意思）"
MPR_METER = ["真没事", "客气", "生气了", "心疼你", "别说了"]


def mpr(n, slug, meaning, title, cover, scene, clip1, clip2, lines1, lines2, cue, vo_hook, vo_end, look):
    return {
        "pid": f"thai-1000-maipenrai-0{n}",
        "slug": slug, "lang": "th", "title": title, "series": MPR_SERIES, "sub_series": "趣味泰语",
        "meaning": meaning,
        "cast": "固定泰女（镜头＝中国男生，全程不露脸）；泰男未用",
        "cast_role": "thai_female", "anchor_scene": scene, "char": MPR_CHAR,
        "cover": cover, "target_len": "约 40 秒", "words": ["ไม่เป็นไร"], "look": look,
        "scenes": [
            {"id": "s1", "name": "情境", "clip": "clip1", "action": clip1[0], "prompt": clip1[1],
             "lines": [L("我（独白）", "zh", vo_hook, "", "vo", at="0.2s（封面帧上）")] + lines1, "card": None},
            {"id": "s2", "name": "后续", "clip": "clip2", "action": clip2[0], "prompt": clip2[1],
             "lines": lines2, "card": None},
            {"id": "s3", "name": "语气卡", "clip": None,
             "action": f"定格 + 语气卡：五种意思排成一条刻度，这一集停在「{meaning}」，下面一行判断线索。",
             "prompt": "",
             "lines": [L("我（独白）", "zh", vo_end, "", "vo")],
             "card": {"word": "ไม่เป็นไร", "zh": f"没关系 → {meaning}", "xie": "麦 奔 莱", "sub": cue,
                      "vo": "", "audio": "app 词条录音 ×2（标准读音）；剧情里保留演员的语气"}},
            {"id": "s4", "name": "片尾", "clip": None, "action": "片尾卡：app 图标 + 泰语千词 / 在泰国生活够用了。人物不再说话。",
             "prompt": "", "lines": [L("品牌口播", "zh", BRAND["th"][0], "", "vo")], "card": None},
        ],
    }


MPR = [
    mpr(1, "real", "真没事", "泰国女孩笑着说没关系是真没事", {"t1": "泰国女孩的没关系", "t2": "是真没事"},
        "曼谷街边咖啡店的木桌旁坐着，穿白色短袖T恤配牛仔背带裤，黑发扎高马尾，桌上一杯橙色的泰式奶茶，午后阳光，肤色白皙偏暖",
        ("画面下方的手碰翻她的泰式奶茶；她吓一跳，随即噗嗤笑出来，连连摆手：没关系没关系。",
         "0到2.5秒：（第一人称主观视角）镜头往前一晃，画面下方一只手不小心碰倒了她桌上的泰式奶茶，奶茶洒在木桌上，她吓了一跳往后一缩，不说话。\n"
         "2.5到10秒：她看看桌面，又抬头看镜头，噗嗤笑出声，连连摆手，语气轻快上扬地用标准泰语（清晰、慢一点、声调准确）说“ไม่เป็นไร，ไม่เป็นไร”，笑得眼睛弯弯。"),
        ("她抽纸巾随手擦两下，冲镜头竖大拇指：没问题。端起剩下半杯喝一口，耸肩。",
         "0到10秒：她抽出纸巾随手擦了两下桌面，抬头冲镜头竖起大拇指，笑着用标准泰语（清晰、慢一点、声调准确）说“ไม่มีปัญหา”，"
         "然后端起剩下的半杯奶茶喝了一口，满不在乎地耸耸肩微笑。"),
        [L("我（画外）", "th", "ขอโทษ", "对不起！", "pov", xie="靠 托", at="1.2s"),
         L("她", "th", "ไม่เป็นไร ไม่เป็นไร", "没关系，没关系。", "actor", xie="麦 奔 莱", at="2.7s", units=["ไม่เป็นไร", "ไม่เป็นไร"])],
        [L("她", "th", "ไม่มีปัญหา", "没问题。", "actor", xie="麦 米 半 哈", at="3.0s")],
        "笑着说 · 语调上扬 · 连说两遍",
        "碰翻了她的奶茶。她说——没关系。",
        "笑着说、连说两遍、手在摆。这个没关系，是真的没事。",
        "暖橙 + 奶白，奶茶渍做转场"),
    mpr(2, "polite", "客气", "泰国女孩说没关系其实是客气", {"t1": "泰国人的没关系", "t2": "有时是客气"},
        "曼谷夜市小吃摊前站着，穿浅蓝色碎花短袖衬衫，黑色长发披肩，暖黄灯串背景，肤色白皙偏暖",
        ("她弯腰捡起「我」掉的手机双手递来；我说谢谢，她礼貌地合十：没关系。",
         "0到5秒：（第一人称主观视角）她弯腰从地上捡起一部手机，双手递到镜头前，不说话。\n"
         "5到10秒：画面下方的手接过手机，她礼貌地微笑，双手合十微微点头，语气平稳温和地用标准泰语（清晰、慢一点、声调准确）说“ไม่เป็นไร”。"),
        ("我递一袋芒果谢她，她笑着推回来、摇头摆手：没关系没关系（不用了），挥手走进人群。",
         "0到10秒：画面下方的手递过去一袋芒果想送给她，她笑着轻轻把袋子推回来，连连摇头摆手，客气地用标准泰语（清晰、慢一点、声调准确）说“ไม่เป็นไร，ไม่เป็นไร”，"
         "然后挥挥手转身走进夜市人群。"),
        [L("我（画外）", "th", "ขอบคุณครับ", "谢谢！", "pov", xie="叩 坤 卡", at="5.3s"),
         L("她", "th", "ไม่เป็นไร", "不客气。", "actor", xie="麦 奔 莱", at="6.5s")],
        [L("她", "th", "ไม่เป็นไร ไม่เป็นไร", "不用了，不用了。", "actor", xie="麦 奔 莱", at="2.0s", units=["ไม่เป็นไร", "ไม่เป็นไร"])],
        "语调平稳 · 微笑 · 双手合十",
        "她帮我捡了手机。我说谢谢，她说——没关系。",
        "这里的没关系，就是不客气。再推回来一次，就是不用了。",
        "夜市灯串暖黄 + 靛蓝，合十手势做刻度指针"),
    mpr(3, "angry", "生气了", "泰国女友冷冷说没关系是生气了", {"t1": "泰国女友说没关系", "t2": "是生气了"},
        "曼谷暖色调泰式餐厅靠窗的餐桌旁坐着，穿酒红色无袖连衣裙，黑发披肩，戴小珍珠耳环，桌上摆着没动过的菜和两杯水，傍晚，肤色白皙偏暖",
        ("约会迟到。她抱着手臂看窗外、看表；我道歉，她转头看一眼，又平又冷：没关系。马上转回去。",
         "0到3秒：她双手抱在胸前坐在餐桌旁，侧脸看着窗外，抬手看了一眼手表，不说话。\n"
         "3到10秒：她慢慢转过头看了镜头一眼，面无表情，语气又平又冷地用标准泰语（清晰、慢一点、声调准确）说“ไม่เป็นไร”，说完立刻把脸转回窗外。"),
        ("我说别生我的气；她拿菜单挡住半张脸，挤出假笑，一字一顿：没——关——系。啪地合上菜单。",
         "0到3秒：她仍然抱着手臂看着窗外，不说话。\n"
         "3到10秒：她拿起菜单挡住半张脸，只露出眼睛冷冷地瞥了镜头一下，挤出一个很假的微笑，一字一顿慢慢地用标准泰语（清晰、慢一点、声调准确）说“ไม่เป็นไร”，然后啪地合上菜单。"),
        [L("我（画外）", "th", "ขอโทษครับ ผมมาสาย", "抱歉，我迟到了。", "pov", xie="靠 托 卡 朋 妈 赛", at="0.8s"),
         L("她", "th", "ไม่เป็นไร", "没关系。", "actor", xie="麦 奔 莱", at="4.5s")],
        [L("我（画外）", "th", "อย่าโกรธฉันเลยนะ", "别生我的气了。", "pov", xie="亚 果 产 了 那", at="0.6s"),
         L("她", "th", "ไม่เป็นไร", "没——关——系。", "actor", xie="麦 奔 莱", at="4.0s")],
        "语调平冷 · 不看你 · 手抱在胸前",
        "约会迟到两个小时。她说——没关系。",
        "语调平、不看你、手抱在胸前。这个没关系，是你完了。",
        "酒红 + 冷灰，表盘秒针做刻度"),
    mpr(4, "care", "心疼你", "泰国女孩轻声说没关系是心疼你", {"t1": "泰国女孩的没关系", "t2": "是心疼你"},
        "深夜曼谷公寓客厅的沙发旁站着，暖黄台灯，穿浅灰色宽松家居针织衫，黑发松松挽起，双手端着一碗冒热气的汤面，肤色白皙偏暖",
        ("我加班回来说好累；她放下碗走近，轻拍我的肩，声音很软：没关系，别担心。",
         "0到3.5秒：她端着汤面站在沙发旁看着镜头，眼神里带着担心，不说话。\n"
         "3.5到10秒：她轻轻放下碗，走近镜头，伸手温柔地拍了拍画面下方那个人的肩膀（只露出肩膀），声音很轻很软地用标准泰语（清晰、慢一点、声调准确）说“ไม่เป็นไร，ไม่ต้องห่วง”。"),
        ("她把热汤面递过来，歪头笑：先吃饭吧。在旁边坐下陪着。",
         "0到10秒：她把那碗冒着热气的汤面递到镜头前，歪着头温柔地笑，用标准泰语（清晰、慢一点、声调准确）说“กินข้าวก่อนนะ”，然后在旁边坐下，安静地陪着。"),
        [L("我（画外）", "th", "ทำงานทั้งวัน เหนื่อยมาก", "工作了一整天，好累。", "pov", xie="谈 安 堂 万，内 马", at="0.6s"),
         L("她", "th", "ไม่เป็นไร ไม่ต้องห่วง", "没关系，别担心。", "actor", xie="麦 奔 莱，麦 东 混", at="4.2s",
           units=["ไม่เป็นไร", "ไม่ต้องห่วง"])],
        [L("她", "th", "กินข้าวก่อนนะ", "先吃饭吧。", "actor", xie="金 考 跟 那", at="1.5s")],
        "声音放轻 · 拍拍肩 · 后面跟一句别担心",
        "加班到半夜，我说好累。她说——没关系。",
        "声音放轻、拍拍肩、再跟一句别担心。这个没关系，是心疼你。",
        "台灯暖琥珀 + 深夜蓝，汤面热气做刻度"),
    mpr(5, "drop", "别说了", "泰国同事说没关系是不想再聊", {"t1": "泰国同事说没关系", "t2": "是别说了"},
        "曼谷写字楼明亮的茶水间，靠在台边，穿白色衬衫配深蓝色西装马甲，黑发低马尾，脖子上挂着工牌，手里拿着一个马克杯，肤色白皙偏暖",
        ("我第三遍解释为什么没去她的生日会；她从耐心变无奈，抬手掌示意打住，飞快地：没关系没关系。",
         "0到3.5秒：她靠在茶水间台边端着马克杯，听着镜头这边说话，表情从耐心慢慢变成有点无奈，不说话。\n"
         "3.5到10秒：她抬起一只手掌示意打住，笑着快速地用标准泰语（清晰、慢一点、声调准确）说“ไม่เป็นไร，ไม่เป็นไร”，同时摆摆手，意思是别再说了。"),
        ("她放下杯子拎起包，爽朗一笑：一起去吃饭吧？往门口走，回头招手。",
         "0到10秒：她放下马克杯，拿起包，露出爽朗的笑容，冲镜头歪歪头，用标准泰语（清晰、慢一点、声调准确）说“ไปกินข้าวด้วยกันไหม”，"
         "说完就往茶水间门口走，回头招手示意跟上。"),
        [L("我（画外）", "th", "ขอโทษครับ", "对不起……", "pov", xie="靠 托 卡", at="0.5s"),
         L("她", "th", "ไม่เป็นไร ไม่เป็นไร", "没关系，没关系。", "actor", xie="麦 奔 莱", at="4.0s", units=["ไม่เป็นไร", "ไม่เป็นไร"])],
        [L("她", "th", "ไปกินข้าวด้วยกันไหม", "一起去吃饭吧？", "actor", xie="拜 金 考 堆 甘 埋", at="2.0s")],
        "说得快 · 手一摆 · 马上换话题",
        "没去她的生日会，我解释到第三遍。",
        "说得快、手一摆、马上换话题。这个没关系，是这事翻篇了。",
        "办公室冷白 + 便利贴黄，手掌「打住」做刻度"),
]

# ─────────────────────────────── 3. 爸妈 ───────────────────────────────
BAMA = {
    "pid": "viet-1000-story-bama",
    "lang": "vi",
    "title": "越南人喊爸妈我以为在数数",
    "series": "越南语千词 · 趣味越南语（AI 真人小剧情）",
    "sub_series": "趣味越南语",
    "cast": "固定越女＝西贡朋友（镜头＝中国访客，全程不露脸）；越男未用；她的爸妈只闻其名不出镜",
    "cast_role": "viet_female",
    "anchor_scene": ("胡志明市一栋老式街屋的绿色铁门前，门口停着一辆摩托车，她穿淡黄色短袖棉麻衬衫配白色长裤，黑色长发披肩，"
                     "傍晚暖光，是热情好客的西贡女生"),
    "char": ("延续参考图中完全相同的越南女生（黑色长发披肩、淡黄色短袖棉麻衬衫配白色长裤），在胡志明市她自己家里。"
             "竖屏 9:16 真人短视频，10秒，自然实拍质感，画面无任何字幕、文字、水印、贴纸。"),
    "cover": {"t1": "越南人喊爸妈", "t2": "我以为在数数"},
    "target_len": "约 95 秒（上限 2:00）",
    "words": ["Ba", "má", "Bốn", "Bố mẹ"],
    "scenes": [
        {"id": "s1", "name": "进门", "clip": "clip1",
         "action": "她从绿色铁门里跑出来开门，挥手：你好！请进来。",
         "prompt": ("0到10秒：（第一人称主观视角）她从绿色铁门里跑出来拉开门，开心地朝镜头挥手，用南方越南语热情地说：“Xin chào! Mời bạn vào bên trong.”，"
                    "然后侧身伸手请镜头进门。"),
         "lines": [L("我（独白）", "zh", "第一次去西贡朋友家吃饭。越南语单词，我背了三个月。", "", "vo", at="0.2s（封面帧上）"),
                   L("朋友", "vi", "Xin chào!", "你好！", "actor", at="1.5s"),
                   L("朋友", "vi", "Mời bạn vào bên trong.", "请进来。", "actor", at="3.0s")],
         "card": None},
        {"id": "s2", "name": "她喊爸妈", "clip": "clip2",
         "action": "客厅（全家福、神台）。她回头一笑，转身朝厨房双手拢嘴大喊：Ba! Má! 停一秒，再喊一遍。",
         "prompt": ("0到3秒：（第一人称主观视角）她领着镜头走进客厅（木质家具、墙上挂着全家福、神台上有香炉），回头冲镜头笑了笑，不说话。\n"
                    "3到10秒：她转身朝厨房方向，双手拢在嘴边大声喊：“Ba! Má!”，停一秒，又更大声地喊一遍：“Ba! Má!”"),
         "lines": [L("朋友", "vi", "Ba! Má!", "爸！妈！（南方说法）", "actor", at="3.5s / 6.5s", units=["Ba", "má"],
                     note="教学关键词，若口音不对按 app 南音录音盖掉"),
                   L("我（独白）", "zh", "Ba……三？Má……脸颊？", "", "vo", note="定格 2 秒念"),
                   L("我（独白）", "zh", "她在……数数？", "", "vo")],
         "card": {"word": "Ba · má", "zh": "三 · 脸颊（词库里的意思）", "xie": "", "sub": "我背过的：Ba＝三　má＝脸颊",
                  "vo": "", "audio": "app 词条录音 Ba、má 各一遍"}},
        {"id": "s3", "name": "我接了个四", "clip": "clip3",
         "action": "画外的我顺口接一句 Bốn（四）。她愣住，随即捂嘴笑弯腰，用普通话解释：南方人叫爸爸就是 Ba，叫妈妈就是 Má。",
         "prompt": ("0到2秒：她愣了一下，睁大眼睛看着镜头，不说话。\n"
                    "2到10秒：她突然捂着嘴笑弯了腰，然后指了指厨房，用普通话笑着说：“不是数数啦！我们南方人，叫爸爸就是 Ba，叫妈妈就是 Má！”"),
         "lines": [L("我（独白）", "zh", "我顺口接了一个——", "", "vo", note="放在本段开头之前"),
                   L("我（画外）", "vi", "Bốn?", "四？", "pov", at="0.2s"),
                   L("朋友", "zh", "不是数数啦！我们南方人，叫爸爸就是 Ba，叫妈妈就是 Má！", "", "actor", at="2.5s")],
         "card": None},
        {"id": "s4", "name": "脸颊也是 má", "clip": "clip4",
         "action": "饭桌摆满家常菜。她拉开椅子：请坐这里。坐下后戳戳自己的脸颊：Má；再指厨房：Má！笑：一样的字！",
         "prompt": ("0到5秒：（第一人称主观视角）一张摆满家常菜的餐桌（酸鱼汤、炸春卷、米饭），她笑着拉开一把椅子，用南方越南语说：“Mời bạn ngồi xuống đây.”\n"
                    "5到10秒：她坐下后调皮地用手指戳了戳自己的脸颊说：“Má.”，又指了指厨房说：“Má!”，然后用普通话笑着说：“一样的字！”"),
         "lines": [L("朋友", "vi", "Mời bạn ngồi xuống đây.", "请坐这里。", "actor", at="1.0s"),
                   L("朋友", "vi", "Má.", "脸颊。", "actor", at="5.5s", units=["má"]),
                   L("朋友", "vi", "Má!", "妈！", "actor", at="7.0s", units=["má"]),
                   L("朋友", "zh", "一样的字！", "", "actor", at="8.3s"),
                   L("我（独白）", "zh", "脸颊是 má，妈妈也是 má。同一个字，同一个声调。", "", "vo")],
         "card": {"word": "Ba · Má", "zh": "爸 · 妈（南方）", "xie": "", "sub": "北方：Bố · Mẹ",
                  "vo": "北方人说 Bố、Mẹ，南方人说 Ba、Má。", "audio": "app 南音录音 Ba、má；Bố mẹ 用 app 南音或 edge-tts HoaiMy（北音）"}},
        {"id": "s5", "name": "反转 · 我妈来电", "clip": "clip5",
         "action": "我的手机响：中国老妈视频来电。我接起「喂，妈！」——她眼睛一亮：Má？！你们也叫 Má！",
         "prompt": ("0到3秒：（第一人称主观视角）画面下方一只手举着一部正在响铃的手机，屏幕背对镜头看不到内容，她好奇地探头看过来，不说话。\n"
                    "3到10秒：她听到镜头这边说话后眼睛一亮，惊喜地指着手机，用越南语说：“Má?!”，接着用普通话开心地说：“你们也叫 Má！”，笑得前仰后合。"),
         "lines": [L("我（画外）", "zh", "喂，妈！", "", "pov", at="1.8s", note="中文，用独白同一个声音"),
                   L("朋友", "vi", "Má?!", "妈？！", "actor", at="3.6s", units=["má"]),
                   L("朋友", "zh", "你们也叫 Má！", "", "actor", at="5.0s"),
                   L("我（独白）", "zh", "绕了一大圈。西贡的妈，和我们的妈，只差一个声调。", "", "vo")],
         "card": None},
        {"id": "s6", "name": "复盘 + 片尾", "clip": None,
         "action": "复盘卡：南方 Ba / Má ⇄ 北方 Bố / Mẹ（呼应南北口音系列），再一行「Ba 也是三 · má 也是脸颊」；然后片尾卡。片尾卡出现后人物不再说话。",
         "prompt": "",
         "lines": [L("品牌口播", "zh", BRAND["vi"][0], "", "vo", note="片尾卡出现后只放这一句")],
         "card": {"word": "", "zh": "", "xie": "", "sub": "南 Ba · Má ⇄ 北 Bố · Mẹ", "vo": "", "audio": "app 南音 Ba、má 各一遍"}},
    ],
}

STORIES = [LANDLORD] + MPR + [BAMA]


# ─────────────────────────────── 词库核对 ───────────────────────────────
def load_lib(lang):
    d = json.loads(LIB[lang].read_text(encoding="utf-8"))
    return d


def norm(s, lang):
    s = re.sub(r"[!?.,，。！？…“”\"]", "", s).strip()
    return s.lower() if lang == "vi" else s


def check_unit(u, lang, lib):
    nu = norm(u, lang)
    for e in lib:
        t = e["target_text"]
        parts = [norm(p, lang) for p in re.split(r"\s*/\s*", t)]
        if nu == norm(t, lang) or nu in parts:
            return {"unit": u, "match": "词条", "entry": t, "entry_zh": e["chinese_translation"]}
    for e in lib:
        ex = e.get("example_sentence_target") or ""
        if nu and nu in norm(ex, lang):
            return {"unit": u, "match": "例句子串", "entry": e["target_text"], "example": ex,
                    "example_zh": e.get("example_sentence_chinese")}
    return {"unit": u, "match": "✗ 未找到"}


SPECIAL = {
    "ba": "词库「Ba」释义是「三（3）」。南方口语 Ba＝爸 不在词库释义里——这正是本片的笑点：同一个字，访客只背过「三」。",
    "má": "词库「má」释义是「脸颊」。南方口语 Má＝妈 不在词库释义里——同一个字同一个声调（sắc），本片的反转就靠它。",
}


def app_audio(word, lang, south=False):
    h = hashlib.md5(word.encode()).hexdigest()[:12]
    d = APP_AUDIO[lang]
    names = [f"{h}_word_south.mp3", f"{h}_word.mp3"] if south else [f"{h}_word.mp3", f"{h}_word_south.mp3"]
    for n in names:
        if (d / n).exists():
            return str((d / n).relative_to(HOME / "projects"))
    return ""


def verify(story, libs):
    lang = story["lang"]
    rows, bad = [], 0
    for sc in story["scenes"]:
        for ln in sc["lines"]:
            if ln["lang"] not in ("th", "vi"):
                continue
            units = ln.get("units") or [ln["text"]]
            res = [check_unit(u, ln["lang"], libs[ln["lang"]]) for u in units]
            for r in res:
                if r["match"].startswith("✗"):
                    bad += 1
                sp = SPECIAL.get(norm(r["unit"], "vi")) if ln["lang"] == "vi" else None
                if sp:
                    r["note"] = sp
            rows.append({"scene": sc["id"], "who": ln["who"], "text": ln["text"], "zh": ln["zh"], "how": ln["how"], "checks": res})
    words = []
    for w in story["words"]:
        r = check_unit(w, lang, libs[lang])
        if r["match"].startswith("✗"):
            bad += 1
        # 只按这个词本身找 app 录音（例句子串命中的 entry 是别的词，不能拿它的录音）
        r["app_audio"] = (app_audio(w, lang, south=(lang == "vi" and w in ("Ba", "má", "Bố mẹ")))
                          or f"无 app 录音 → edge-tts {VOICE[lang + '_actor_fallback']}")
        if lang == "vi" and norm(w, "vi") in SPECIAL:
            r["note"] = SPECIAL[norm(w, "vi")]
        words.append(r)
    return rows, words, bad


def overdub_plan(story):
    lang = story["lang"]
    plan = []
    for sc in story["scenes"]:
        for ln in sc["lines"]:
            if ln["how"] == "pov":
                v = VOICE["zh_vo"] if ln["lang"] == "zh" else VOICE[f"{ln['lang']}_pov"]
                plan.append({"scene": sc["id"], "clip": sc["clip"], "text": ln["text"], "at": ln.get("at"),
                             "source": f"edge-tts {v}", "why": "画外（镜头这边）的人不出镜，台词全部后期配"})
            elif ln["how"] == "actor" and ln["lang"] in ("th", "vi"):
                plan.append({"scene": sc["id"], "clip": sc["clip"], "text": ln["text"], "at": ln.get("at"),
                             "source": f"保留演员同期声；关键词发音不准 → app 录音盖词，整句不行 → edge-tts {VOICE[lang + '_actor_fallback']}",
                             "why": "Whisper 逐句核；Ep19 出过 ใกล้ 念成 ไกล"})
    return plan


def write_project(story, rows, words):
    pid = story["pid"]
    proj = REPO / "projects" / pid
    (proj / "assets/raw").mkdir(parents=True, exist_ok=True)
    (proj / "assets/prompts").mkdir(parents=True, exist_ok=True)
    pj = proj / "project.json"
    if not pj.exists():
        pj.write_text(json.dumps({"version": "1.0", "project_id": pid, "title": story["title"], "pipeline_type": "video-edit"},
                                 ensure_ascii=False, indent=2), encoding="utf-8")
    seed = {
        "pid": pid, "title": story["title"], "series": story["series"], "sub_series": story["sub_series"],
        "ai_generated": True, "cast": story["cast"], "cast_role": story["cast_role"],
        "producer": "豆包 Seedance 2.0 Fast 10s × N（scripts/doubao_run_funny.py，排在 scripts/doubao_funny_batch.sh）",
        "target_len": story["target_len"], "cover": story["cover"],
        "words": words, "line_check": rows,
        "lib": {k: str(v.relative_to(HOME / "projects")) for k, v in LIB.items()},
        "rules": ["外文台词：词条或例句原文子串（line_check 逐句记录）",
                  "画外台词、内心独白、词卡读音全部后期配（零费用）",
                  "片尾卡出现后人物不说话，只放品牌口播：" + BRAND[story["lang"]][0],
                  "成片交审片页，用户点头后 push --user-approved 入库（publish.json ai_generated=true）"],
        "queued": "2026-12-18 Claude 排进 doubao_funny_batch.sh（Ep29 之后）",
    }
    if "meaning" in story:
        seed["meaning"] = story["meaning"]
        seed["umbrella_title"] = "泰国女孩说没关系其实有五种意思"
    (proj / "script_seed.json").write_text(json.dumps(seed, ensure_ascii=False, indent=1), encoding="utf-8")
    shots = {
        "pid": pid, "title": story["title"], "voices": VOICE, "brand": BRAND[story["lang"]],
        "scenes": story["scenes"], "overdub_plan": overdub_plan(story), "look": story.get("look", ""),
    }
    (proj / "shot_list.json").write_text(json.dumps(shots, ensure_ascii=False, indent=1), encoding="utf-8")
    clips = [{"name": sc["clip"], "lines": pron_prompt.to_native(sc["prompt"])} for sc in story["scenes"] if sc["clip"]]
    # 2026-12-18 用户：「不要给人物谐音」—— 演员提示词里出现中文谐音写法就不写出 doubao_clips.json
    bad = [(c["name"], pron_prompt.has_homophone(c["lines"])) for c in clips if pron_prompt.has_homophone(c["lines"])]
    assert not bad and not pron_prompt.has_homophone(HEAD_TH), f"{pid} 提示词里还有谐音写法：{bad}"
    cfg = {"char": story["char"], "head": HEAD_VI if story["lang"] == "vi" else HEAD_TH, "tail": TAIL_POV, "clips": clips}
    (proj / "doubao_clips.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    (proj / "anchor_scene.txt").write_text(story["anchor_scene"] + "\n", encoding="utf-8")


# ─────────────────────────────── 审读页 ───────────────────────────────
def e(s):
    return html.escape(str(s or ""))


def anchor_img(pid):
    a = REPO / "projects" / pid / "assets/raw/anchor.png"
    if not a.exists():
        return "<div class='anc none'>定妆照待出</div>"
    src = (REPO / "projects" / pid / "assets/raw/anchor_source.txt")
    cap = src.read_text(encoding="utf-8").strip() if src.exists() else ""
    return f"<figure class='anc'><img src='../{e(pid)}/assets/raw/anchor.png' alt=''><figcaption>{e(cap)}</figcaption></figure>"


def page(results):
    total_clips = sum(1 for s in STORIES for sc in s["scenes"] if sc["clip"])
    cards = []
    for s, rows, words, bad in results:
        n = sum(1 for sc in s["scenes"] if sc["clip"])
        sc_html = []
        for sc in s["scenes"]:
            ls = []
            for ln in sc["lines"]:
                cls = {"actor": "actor", "pov": "pov", "vo": "vo"}[ln["how"]]
                tag = {"actor": "同期声", "pov": "画外·后配", "vo": "独白·后配"}[ln["how"]]
                foreign = ln["lang"] in ("th", "vi")
                ls.append(
                    f"<div class='ln {cls}'><span class='who'>{e(ln['who'])}<i>{tag}</i></span>"
                    f"<span class='tx'>{'<b lang=' + ln['lang'] + '>' + e(ln['text']) + '</b>' if foreign else e(ln['text'])}"
                    f"{'<em>' + e(ln.get('xie')) + '</em>' if ln.get('xie') else ''}"
                    f"{'<u>' + e(ln['zh']) + '</u>' if ln.get('zh') else ''}"
                    f"{'<small>' + e(ln.get('at')) + '</small>' if ln.get('at') else ''}"
                    f"{'<small class=nt>' + e(ln.get('note')) + '</small>' if ln.get('note') else ''}</span></div>")
            card = ""
            if sc.get("card"):
                c = sc["card"]
                card = (f"<div class='card'><span>字卡</span> <b>{e(c['word'])}</b> {e(c['zh'])} "
                        f"{'· 谐音「' + e(c['xie']) + '」' if c.get('xie') else ''} {('· ' + e(c['sub'])) if c.get('sub') else ''}"
                        f"{('<br>旁白：' + e(c['vo'])) if c.get('vo') else ''}<br><small>读音：{e(c['audio'])}</small></div>")
            clip = f"<span class='clip'>{e(sc['clip'])} · 10s</span>" if sc["clip"] else "<span class='clip post'>后期</span>"
            prm = (f"<details><summary>豆包提示词（时间轴）</summary><pre>{e(sc['prompt'])}</pre></details>" if sc["prompt"] else "")
            sc_html.append(f"<div class='sc'><div class='sch'>{clip}<h4>{e(sc['name'])}</h4></div>"
                           f"<p class='act'>{e(sc['action'])}</p>{''.join(ls)}{card}{prm}</div>")
        chk = []
        for r in rows:
            for c in r["checks"]:
                ok = not c["match"].startswith("✗")
                src = c.get("example") or c.get("entry") or ""
                chk.append(f"<tr class='{'ok' if ok else 'bad'}'><td>{e(r['scene'])}</td><td>{e(r['who'])}</td><td lang='{s['lang']}'>{e(c['unit'])}</td>"
                           f"<td>{e(c['match'])}</td><td lang='{s['lang']}'>{e(src)}</td><td>{e(c.get('note', ''))}</td></tr>")
        ws = " · ".join(f"<b lang='{s['lang']}'>{e(w['unit'])}</b>（{e(w.get('entry_zh') or w.get('example_zh') or '')}）" for w in words)
        cards.append(
            f"<section id='{e(s['pid'])}'><header>"
            f"{anchor_img(s['pid'])}<h2>{e(s['title'])}</h2>"
            f"<div class='meta'><span>{e(s['pid'])}</span><span>{n} 段豆包 10s</span><span>目标 {e(s['target_len'])}</span>"
            f"<span>封面：{e(s['cover']['t1'])} / {e(s['cover']['t2'])}</span>"
            f"{'<span>视觉：' + e(s.get('look')) + '</span>' if s.get('look') else ''}</div>"
            f"<p class='cast'>{e(s['cast'])}</p><p class='words'>教的词：{ws}</p></header>"
            f"{''.join(sc_html)}"
            f"<details class='chk'><summary>词库核对 {'全部通过' if not bad else str(bad) + ' 处未通过'}</summary>"
            f"<table><tr><th>场</th><th>谁</th><th>台词单元</th><th>结果</th><th>出处</th><th>备注</th></tr>{''.join(chk)}</table></details></section>")
    nav = "".join(f"<a href='#{e(s['pid'])}'>{e(s['title'])}</a>" for s in STORIES)
    return f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><title>12-18 三个真人小剧情 · 剧本与分镜</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{{--ink:#1d1b18;--mut:#6d665c;--line:#e4ddd0;--bg:#f7f3ea;--card:#fffdf8;--acc:#b5532c;--pov:#2c6e8f;--vo:#6b5b95}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.65 -apple-system,"PingFang SC","Noto Sans Thai",sans-serif}}
.wrap{{max-width:1080px;margin:0 auto;padding:32px 24px 80px}}
h1{{font-size:26px;margin:0 0 6px}}.lead{{color:var(--mut);margin:0 0 18px}}
nav{{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 24px}}nav a{{font-size:13px;padding:4px 10px;border:1px solid var(--line);border-radius:999px;color:var(--ink);text-decoration:none;background:var(--card)}}
.sum{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 20px;margin-bottom:28px}}
.sum table{{width:100%;border-collapse:collapse;font-size:14px}}.sum td,.sum th{{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top}}
section{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px 24px;margin:0 0 28px}}
section h2{{margin:0 0 8px;font-size:21px}}header{{overflow:hidden}}.anc{{float:right;width:150px;margin:0 0 10px 18px}}.anc img{{width:150px;border-radius:10px;display:block}}.anc figcaption{{font-size:11px;color:var(--mut)}}.anc.none{{font-size:12px;color:var(--mut);border:1px dashed var(--line);padding:30px 10px;text-align:center;border-radius:10px}}.meta{{display:flex;flex-wrap:wrap;gap:6px}}.meta span{{font-size:12px;background:#efe8da;padding:2px 8px;border-radius:6px}}
.cast,.words{{margin:8px 0 0;color:var(--mut);font-size:14px}}
.sc{{border-top:1px dashed var(--line);padding:14px 0 6px}}.sch{{display:flex;align-items:center;gap:10px}}.sch h4{{margin:0;font-size:16px}}
.clip{{font:12px ui-monospace,Menlo,monospace;background:var(--acc);color:#fff;padding:2px 8px;border-radius:5px}}.clip.post{{background:#9a9183}}
.act{{margin:6px 0 8px;color:#3d3830}}
.ln{{display:grid;grid-template-columns:120px 1fr;gap:10px;padding:3px 0}}.who{{font-size:13px;color:var(--mut)}}.who i{{display:block;font-style:normal;font-size:11px}}
.ln.pov .who{{color:var(--pov)}}.ln.vo .who{{color:var(--vo)}}
.tx b{{font-size:19px;font-weight:600;margin-right:8px}}.tx em{{font-style:normal;color:var(--acc);margin-right:8px}}.tx u{{text-decoration:none;margin-right:8px}}
.tx small{{color:var(--mut);margin-right:8px}}.tx small.nt{{color:#8a5a00}}
.card{{margin:8px 0;padding:8px 12px;background:#f3ede1;border-left:3px solid var(--acc);border-radius:6px;font-size:14px}}.card span{{font-size:11px;color:var(--acc)}}
details{{margin:6px 0}}summary{{cursor:pointer;color:var(--mut);font-size:13px}}pre{{white-space:pre-wrap;background:#f1ece2;padding:10px;border-radius:8px;font-size:13px}}
.chk table{{width:100%;border-collapse:collapse;font-size:13px}}.chk td,.chk th{{border-bottom:1px solid var(--line);padding:4px 6px;text-align:left;vertical-align:top}}
tr.bad td{{background:#fbe3dc}}
</style></head><body><div class="wrap">
<h1>三个 AI 真人小剧情 · 剧本、分镜与排队</h1>
<p class="lead">2026-12-18 · 共 {len(STORIES)} 条片子、{total_clips} 段豆包 10 秒片段 · 只排队、没出片 · 成片仍要你审过才入库</p>
<nav>{nav}</nav>
<div class="sum"><table>
<tr><th>片子</th><th>段数</th><th>出片</th><th>排队位置</th></tr>
<tr><td>泰国房东只说了三句话我就搬走了</td><td>5</td><td rowspan="3">豆包（06:30 / 11:50 定时，两个号轮换）</td><td rowspan="3">doubao_funny_batch.sh 里 Ep25–29 之后，依次：房东 → 没关系 01–05 → 爸妈</td></tr>
<tr><td>泰国女孩说没关系其实有五种意思（5 集）</td><td>2 × 5</td></tr>
<tr><td>越南人喊爸妈我以为在数数</td><td>5</td></tr>
</table>
<p style="margin:10px 0 0;font-size:14px;color:#3d3830">怎么读：<b>同期声</b>＝演员在片段里说；<b>画外·后配</b>＝镜头这边的「我」，不出镜，后期用 edge-tts 配；<b>独白·后配</b>＝中文内心独白。教学关键词另做字卡，读音用 app 现成录音。演员泰语念不准时，只把关键词用 app 录音盖掉。</p>
<p style="margin:10px 0 0;font-size:14px;color:#3d3830"><b>额度估算</b>：豆包两个号合计每天实际出 4–10 段（12-13～15 常有一个号超时不出片，12-18 出了 10 段）。
前面还排着 Ep27 2 段 + Ep28、Ep29 各 4 段，约 1–2 天；这 20 段再要 2–4 天。预计 12-21～12-24 拍齐，泰语如有重拍再加 1 天。
没走 Flow：Flow 队列 V06–V15 共 60 段，按每天 4 段要排到 1 月初。</p>
<p style="margin:10px 0 0;font-size:14px;color:#3d3830"><b>风险</b>：
① 豆包念泰语（声调、长句）不稳 —— 演员只拿泰文原文（2026-12-18 起不给谐音）+ verify_pronunciation.py 逐段 Whisper 校验 + 关键词后期盖 app 录音 + 大字卡兜底；
② POV「镜头这边不出声」豆包可能不听，片段里冒出第二个人声 —— 画外台词的时段在提示词里留了「不说话」空档，剪辑时有声就压掉；
③ 没关系系列五集同一个人同一个词，小红书有「模板化」判罚前科 —— 五集场景、服装、配色、刻度装置各不相同，发布时拉开间隔；
④ Ba＝爸、Má＝妈 的南方义不在 viet1000 释义里（词库是 三、脸颊）—— 字串本身是词条，笑点就是这个错位，已在核对表里注明，你看是否接受；
⑤ 越南那集的「她的爸妈」只被喊、不出镜，靠反转收尾；越男、泰男都没用上（单定妆照最稳）。</p></div>
{''.join(cards)}
</div></body></html>"""


def main() -> int:
    libs = {k: load_lib(k) for k in LIB}
    results, bad_all = [], 0
    for s in STORIES:
        rows, words, bad = verify(s, libs)
        bad_all += bad
        results.append((s, rows, words, bad))
        print(f"{s['pid']}: 台词单元 {sum(len(r['checks']) for r in rows)}，教学词 {len(words)}，未通过 {bad}")
        for r in rows:
            for c in r["checks"]:
                if c["match"].startswith("✗"):
                    print("   ✗", r["scene"], c["unit"])
        for w in words:
            if w["match"].startswith("✗"):
                print("   ✗ 词", w["unit"])
    if "--check" in sys.argv:
        return 1 if bad_all else 0
    if bad_all:
        print("有未通过的台词，不写文件")
        return 1
    for s, rows, words, _ in results:
        write_project(s, rows, words)
    out = REPO / "projects/_review/stories_1218.html"
    out.write_text(page(results), encoding="utf-8")
    print("✓ 审读页", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
