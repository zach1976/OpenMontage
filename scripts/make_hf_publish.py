#!/usr/bin/env python3
"""泰语高频词（hfx-17 起的新词）补 artifacts/publish.json —— 生成器只给越南语写了，泰语漏了（2026-12-18 入库时发现）。

    python3 scripts/make_hf_publish.py thai-1000-hfx-17-bok [...]

标题 = 封面两行连起来（只许中文数字 6–16 字，push 脚本还会再查一遍）；
文案格式照 hfx-01：标题 / 一句点题 / 三组【组名】泰语 中文 · … / 收尾句 / 话题。
"""
import json, re, sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TAGS = "#泰语 #泰语学习 #泰语千词 #泰语入门 #泰国生活 #在泰华人"

for pid in sys.argv[1:]:
    proj = REPO / "projects" / pid
    d = json.loads((proj / "composition/props.json").read_text(encoding="utf-8"))
    w, po = d["word"], d["poster"]
    title = po["t1"] + po["t2"]
    assert re.fullmatch(r"[一-鿿0-9]{6,16}", title), f"{pid} 标题不合规：{title}"
    lines = [title, f"{title}：{w['th']}（谐音「{w['xie']}」，{w['zh']}）"]
    for p in d["pages"]:
        lines.append(f"【{p['title']}】")
        lines.append(" · ".join(f"{r['th']} {r['zh']}" for r in p["rows"]))
    lines.append("每条都配了中文谐音，泰语按词分开，跟着念一遍就记住了。")
    copy = "\n".join(lines) + "\n\n" + TAGS
    slug = "thai_high_freq_" + pid.split("-", 4)[-1].replace("-", "_")
    out = {"series_id": 1, "sub_series": "高频词", "slug": slug, "title": title,
           "publish_copy": copy, "wechat_copy": f"{title} {TAGS}"}
    (proj / "artifacts/publish.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{pid:30} {slug:32} {title}")
