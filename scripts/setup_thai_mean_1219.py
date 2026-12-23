#!/usr/bin/env python3
"""趣味泰语「泰国人说这4句其实在……」豆包真人版 5 集（2026-12-19 用户批的选题，reports/topics_selling_1219.html）。

格式对标已发的爆款 thai-1000-flow-02-refuse（婉拒）/ 04-coquettish（撒娇）/ 05-sarcasm（吵架软刀子）：
4 句泰国人嘴上说的话 → 字面意思 vs 真实意思。豆包 4×10s 单人口播（同 thai-1000-28-mood 的 doubao_clips 写法）。

硬规则（脚本里有断言）：
- 每句泰语必须是 thai1000 词库词条，或某条例句的原文子串；出处写进 script_seed.json 的 word_check。
- 不许和 flow-02/04/05 已教过的句子重复（含互为子串）。
- 演员提示词只给泰文原文，不给中文谐音（pron_prompt.has_homophone 必须为空）。
  画面上给观众看的谐音（xie）只存在 script_seed.json，剪辑时上卡，不进提示词。

    python3 scripts/setup_thai_mean_1219.py            # 生成 / 校验（已有 doubao_clips.json 的不覆盖）
    python3 scripts/setup_thai_mean_1219.py --force    # 覆盖（只在还没开拍时用）
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pron_prompt

REPO = Path(__file__).resolve().parent.parent
CORPUS = Path("/Users/zhenyusong/projects/lang1000/backups/sync_words/thai1000_20260716_131042_all.json")
PUBLISHED = ["thai-1000-flow-02-refuse", "thai-1000-flow-04-coquettish", "thai-1000-flow-05-sarcasm"]
NATIVE = pron_prompt.NATIVE_TH
FRAME = "竖屏 9:16 真人出镜短视频，10秒，单镜头中景手持微动，自然实拍质感，画面无任何字幕、文字、水印、贴纸。"

# 每句：th 泰文 / lit 字面 / real 真实意思（卡片用）/ say 演员的普通话解释（≤16 字，10 秒内说得完）/ act 动作 / xie 画面谐音
EPISODES = [
    {
        "pid": "thai-1000-30-angry", "ep": "Ep30", "title": "泰国人说这4句其实在生气",
        "role": "thai_female", "who": "她",
        "cast": "固定泰女 · 曼谷公寓卧室床边（雾霾蓝针织开衫）",
        "scene": "雾霾蓝针织开衫、黑色长发自然披肩，坐在曼谷公寓卧室的床边，身后暖色台灯和浅色窗帘，傍晚室内暖光",
        "char": "延续参考图中完全相同的泰国女生（肤色白皙偏暖、黑色长发自然披肩、雾霾蓝针织开衫），坐在同一间曼谷公寓卧室的床边，"
                "身后暖色台灯和浅色窗帘柔和虚化，傍晚室内暖光。",
        "hook": ("面向镜头、似笑非笑地", "泰国人说这四句，其实在生气！"),
        "outro": ("忍不住笑出来，看着镜头", "听到这四句，赶紧去哄吧！"),
        "lines": [
            {"th": "ไม่มีอะไร", "lit": "没什么", "real": "事儿大了", "xie": "麦米阿莱",
             "say": "说没事，其实事儿大了！", "act": "双臂抱胸、把脸别开"},
            {"th": "ก็ได้", "lit": "行吧", "real": "一点都不行", "xie": "果代",
             "say": "说行吧，其实一点都不行！", "act": "耸耸肩、语气冷淡"},
            {"th": "ไม่ต้อง", "lit": "不用了", "real": "还没消气", "xie": "麦东",
             "say": "说不用了，其实是还没消气！", "act": "摆摆手、把头扭开"},
            {"th": "ไปเลย", "lit": "你走吧", "real": "真走就完了", "xie": "掰勒",
             "say": "说你走吧，你真走就完了！", "act": "指了指门口、瞪着镜头"},
        ],
    },
    {
        "pid": "thai-1000-31-care", "ep": "Ep31", "title": "泰国人说这4句其实在关心你",
        "role": "thai_male", "who": "他",
        "cast": "固定泰男 · 深夜公寓开放式厨房（灰色连帽卫衣）",
        "scene": "灰色连帽卫衣、清爽黑色短发，靠在深夜曼谷公寓开放式厨房的台边，手里端着一杯温水，身后暖黄吊灯",
        "char": "延续参考图中完全相同的泰国男生（肤色白皙偏暖、清爽黑色短发、灰色连帽卫衣），靠在同一间曼谷公寓开放式厨房的台边，"
                "身后暖黄吊灯和木色橱柜柔和虚化，深夜室内暖光。",
        "hook": ("面向镜头温和地笑着", "泰国人说这四句，其实在关心你！"),
        "outro": ("温柔地笑着看镜头", "听到这四句，心里暖暖的吧！"),
        "lines": [
            {"th": "กินข้าวหรือยัง", "lit": "吃饭了吗", "real": "惦记你", "xie": "金考勒样",
             "say": "问你吃了没，其实是惦记你！", "act": "靠在台边、关切地看着镜头"},
            {"th": "ดื่มน้ำเยอะๆ นะ", "lit": "多喝水哦", "real": "泰国版多喝热水", "xie": "等喃耶耶纳",
             "say": "多喝水哦，泰国版多喝热水！", "act": "把手里的水杯递向镜头"},
            {"th": "ขับรถระวังนะ", "lit": "开车小心", "real": "到了报平安", "xie": "卡罗拉旺纳",
             "say": "开车小心，其实是到了报个平安！", "act": "晃了晃手里的车钥匙"},
            {"th": "กลับบ้านกี่โมง", "lit": "几点回家", "real": "想你了", "xie": "嘎半给蒙",
             "say": "问几点回家，其实是想你了！", "act": "看了看手表、轻轻一笑"},
        ],
    },
    {
        "pid": "thai-1000-32-complain", "ep": "Ep32", "title": "泰国人说这4句其实在抱怨",
        "role": "thai_female", "who": "她",
        "cast": "固定泰女 · 曼谷夜市小吃摊（白色亚麻衬衫）",
        "scene": "白色亚麻短袖衬衫、黑色长发扎成低马尾，站在曼谷夜市小吃摊前，手里拿着一把小纸扇，身后暖黄灯串和摊位",
        "char": "延续参考图中完全相同的泰国女生（肤色白皙偏暖、黑色长发扎成低马尾、白色亚麻短袖衬衫、手里拿着一把小纸扇），"
                "站在同一个曼谷夜市小吃摊前，身后暖黄灯串和热闹摊位柔和虚化，夜晚暖光。",
        "hook": ("面向镜头笑眯眯地", "泰国人笑着说这四句，其实在抱怨！"),
        "outro": ("扇着扇子笑着看镜头", "泰国人吐槽，都是笑着说的！"),
        "lines": [
            {"th": "ร้อนมาก", "lit": "好热", "real": "快开空调", "xie": "隆马",
             "say": "说好热，其实是快开空调！", "act": "用小纸扇使劲扇风"},
            {"th": "เค็มไปหน่อย", "lit": "有点咸", "real": "不好吃", "xie": "肯拜诺",
             "say": "说有点咸，其实是不好吃！", "act": "尝了一口小吃、礼貌地笑"},
            {"th": "ทำไมแพงจัง", "lit": "怎么这么贵", "real": "想砍价", "xie": "汤麦砰江",
             "say": "问怎么这么贵，其实是想砍价！", "act": "看着摊位价目牌挑眉"},
            {"th": "รถติดมาก", "lit": "堵车好严重", "real": "我又迟到了", "xie": "罗滴马",
             "say": "说堵车好严重，其实是我又迟到了！", "act": "看着手机无奈叹气"},
        ],
    },
    {
        "pid": "thai-1000-33-hurry", "ep": "Ep33", "title": "泰国人说这4句其实在催你",
        "role": "thai_male", "who": "他",
        "cast": "固定泰男 · 曼谷商场门口等人（浅蓝牛仔衬衫）",
        "scene": "浅蓝牛仔衬衫、清爽黑色短发，站在曼谷商场门口等人，手腕上戴着手表，身后玻璃幕墙和来往行人",
        "char": "延续参考图中完全相同的泰国男生（肤色白皙偏暖、清爽黑色短发、浅蓝牛仔衬衫、手腕上戴着手表），站在同一个曼谷商场门口等人，"
                "身后玻璃幕墙和来往行人柔和虚化，傍晚自然光。",
        "hook": ("面向镜头、有点着急地", "泰国人很少说快点，这四句就是在催你！"),
        "outro": ("笑着冲镜头招手", "听到这四句，赶紧动起来！"),
        "lines": [
            {"th": "กี่โมงแล้ว", "lit": "几点了", "real": "你快点", "xie": "给蒙辽",
             "say": "问几点了，其实是你快点！", "act": "抬起手腕看手表"},
            {"th": "อยู่ที่ไหน", "lit": "你在哪", "real": "我等半天了", "xie": "尤替乃",
             "say": "问你在哪，其实是我等半天了！", "act": "把手机贴在耳边打电话"},
            {"th": "ห้านาทีแล้ว", "lit": "五分钟了", "real": "再不来我走了", "xie": "哈那替辽",
             "say": "五分钟了，再不来我就走了！", "act": "指着手表、皱眉"},
            {"th": "ดึกแล้ว", "lit": "很晚了", "real": "该回家了", "xie": "嘚辽",
             "say": "说很晚了，其实是该回家了！", "act": "看了看天色、伸个懒腰"},
        ],
    },
    {
        "pid": "thai-1000-34-polite", "ep": "Ep34", "title": "泰国人说这4句其实在客套",
        "role": "thai_female", "who": "她",
        "cast": "固定泰女 · 曼谷写字楼茶水间（米色西装外套）",
        "scene": "米色西装外套、黑色长发自然披肩，站在曼谷写字楼的茶水间，手里端着一杯咖啡，身后落地窗和绿植",
        "char": "延续参考图中完全相同的泰国女生（肤色白皙偏暖、黑色长发自然披肩、米色西装外套、手里端着一杯咖啡），站在同一间曼谷写字楼茶水间，"
                "身后落地窗、城市天际线和绿植柔和虚化，白天明亮自然光。",
        "hook": ("面向镜头、笑得很得体", "泰国人说这四句，其实是客套！"),
        "outro": ("眨眨眼看镜头", "这些客套话，听听就好！"),
        "lines": [
            {"th": "สบายดีไหม", "lit": "你好吗", "real": "只是打招呼", "xie": "沙掰低麦",
             "say": "问你好吗，其实只是打招呼！", "act": "端着咖啡、笑着点头"},
            {"th": "เก่งมาก", "lit": "好厉害", "real": "客气夸你", "xie": "耿马",
             "say": "夸你好厉害，你才说了一句泰语！", "act": "放下杯子轻轻鼓掌"},
            {"th": "อร่อยมาก", "lit": "很好吃", "real": "给主人面子", "xie": "阿洛马",
             "say": "说很好吃，主人家的面子要给！", "act": "尝了一口点心、笑着点头"},
            {"th": "แล้วเจอกัน", "lit": "回头见", "real": "没约时间", "xie": "辽遮甘",
             "say": "说回头见，其实根本没约时间！", "act": "笑着挥手道别"},
        ],
    },
]

ORD = ["第一句", "第二句", "第三句", "第四句"]


def load_corpus() -> list[dict]:
    return json.loads(CORPUS.read_text(encoding="utf-8"))


# 指定出处例句（多条例句都含这句时，挑意思最贴的那条；仍要求原文子串）
SRC_HINT = {"อยู่ที่ไหน": "ตอนนี้คุณอยู่ที่ไหน", "รถติดมาก": "ตอนเย็นรถติดมาก"}


def find_source(th: str, corpus: list[dict]) -> dict:
    """词条优先；否则取第一条把它当原文子串含进去的例句。找不到返回 {}。"""
    key = th.replace(" ", "")
    hint = SRC_HINT.get(th)
    for e in corpus:
        if (e.get("target_text") or "").replace(" ", "") == key:
            return {"source": f"词条：{e['target_text']} / {e['chinese_translation']}",
                    "example": e.get("example_sentence_target") or "", "entry_id": e["id"]}
    for e in corpus:
        ex = e.get("example_sentence_target") or ""
        if hint and ex != hint:
            continue
        if th in ex:
            return {"source": f"例句子串：{ex}（{e.get('example_sentence_chinese') or ''}；词条 {e['target_text']}）",
                    "example": ex, "entry_id": e["id"]}
    return {}


def published_phrases() -> list[str]:
    out = []
    for pid in PUBLISHED:
        plan = json.loads((REPO / "projects" / pid / "script_plan.json").read_text(encoding="utf-8"))
        out += [c["thai"].replace(" ", "") for c in plan["cards"]]
    return out


def clip_lines(ep: dict) -> list[dict]:
    who = ep["who"]
    clips = []
    for i, ln in enumerate(ep["lines"]):
        say = (f"{who}{ln['act']}，说普通话：“{ORD[i]}，” 接着{NATIVE}“{ln['th']}，”"
               f"停顿半秒用普通话解释：“{ln['say']}”")
        if i == 0:
            act, text = ep["hook"]
            lines = f"0到3.5秒：{who}{act}说普通话：“{text}”\n3.5到10秒：{say}"
        elif i == 3:
            act, text = ep["outro"]
            lines = f"0到6秒：{say}\n6到10秒：{who}{act}说普通话：“{text}”"
        else:
            lines = f"0到10秒：{say}"
        clips.append({"name": f"clip{i + 1}", "lines": lines})
    return clips


def main() -> int:
    force = "--force" in sys.argv
    corpus = load_corpus()
    used = published_phrases()
    bad = 0
    for ep in EPISODES:
        proj = REPO / "projects" / ep["pid"]
        checks = []
        for ln in ep["lines"]:
            src = find_source(ln["th"], corpus)
            if not src:
                print(f"✗ {ep['pid']} {ln['th']} 不在词库（既非词条也非例句子串）")
                bad += 1
                continue
            k = ln["th"].replace(" ", "")
            dup = [u for u in used if k in u or u in k]
            if dup:
                print(f"✗ {ep['pid']} {ln['th']} 与已发 flow-02/04/05 重复：{dup}")
                bad += 1
            checks.append({"th": ln["th"], "xie": ln["xie"], "zh": ln["lit"], "real": ln["real"], **src})
        clips = clip_lines(ep)
        for c in clips:
            hit = pron_prompt.has_homophone(f"{ep['char']}\n{pron_prompt.HEAD_TH}{c['lines']}")
            if hit:
                print(f"✗ {ep['pid']} {c['name']} 提示词有谐音写法：{hit}")
                bad += 1
        if bad:
            continue
        seed = {
            "ep": ep["ep"], "pid": ep["pid"], "title": ep["title"],
            "words": [ln["th"] for ln in ep["lines"]],
            "cast": ep["cast"], "role": ep["role"], "anchor_scene": ep["scene"],
            "series": "泰语千词 · 趣味泰语",
            "theme": "泰国人说这4句其实在……（对标 flow-02 婉拒 / 04 撒娇 / 05 吵架）",
            "hook_zh": ep["hook"][1],
            "word_check": {ep["pid"]: checks},
            "dup_check": f"与 {', '.join(PUBLISHED)} 的 12 句无重复（含互为子串）",
            "queued": "2026-12-19 Claude 排进 doubao_funny_batch.sh（Ep29 之后）",
        }
        proj.mkdir(parents=True, exist_ok=True)
        (proj / "assets/raw").mkdir(parents=True, exist_ok=True)
        (proj / "script_seed.json").write_text(json.dumps(seed, ensure_ascii=False, indent=1), encoding="utf-8")
        cp = proj / "doubao_clips.json"
        if cp.exists() and not force:
            print(f"· {ep['pid']} doubao_clips.json 已存在，不覆盖（要覆盖加 --force）")
        else:
            cp.write_text(json.dumps({"char": f"{ep['char']}{FRAME}", "clips": clips}, ensure_ascii=False, indent=1),
                          encoding="utf-8")
        print(f"✓ {ep['pid']}  {ep['title']}  " + " / ".join(f"{c['th']}" for c in checks))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
