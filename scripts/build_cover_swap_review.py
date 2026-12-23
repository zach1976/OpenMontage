#!/usr/bin/env python3
"""越南口头禅 1188–1191 换 ChatGPT 封面 / 底图后的前后对比审片页（2026-12-22）。

    python3 scripts/build_cover_swap_review.py [--open]
产物：projects/_review/viet_catch_covers_1222.html（旧版 | 新版并排，每条选 换 / 不换 + 备注，可复制结论）。
"""
import html
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "projects/_review/viet_catch_covers_1222.html"
# (id, 项目, slug, 旧版, 新版, 标题, 已排档期〔平台时间，泰国时间〕)
ROWS = [
    (1188, "viet-catch-1219-01-comfort", "viet_catchphrase_1219_comfort", "v1", "v2", "越南人安慰人就这12句", "12-28 傍晚：抖音、小红书"),
    (1189, "viet-catch-1219-02-refuse", "viet_catchphrase_1219_refuse", "v1", "v2", "越南人拒绝人就这12句", "12-30 傍晚：抖音、小红书、视频号"),
    (1190, "viet-catch-1219-03-ok", "viet_catchphrase_1219_ok", "v2", "v3", "越南人说好有12种", "01-01 傍晚：抖音、小红书、视频号"),
    (1191, "viet-catch-1219-04-complain", "viet_catchphrase_1219_complain", "v1", "v2", "越南人抱怨起来就这12句", "01-02 傍晚：抖音、小红书（视频号没排上）"),
]


def main():
    cards = ""
    for vid, pid, slug, old, new, title, sched in ROWS:
        vs = ""
        for lab, v in (("旧版（已排期的就是它）", old), ("新版", new)):
            f = REPO / f"projects/{pid}/renders/{slug}_{v}.mp4"
            assert f.exists(), f
            vs += f'<figure><figcaption>{lab} · {v}</figcaption><video controls preload="metadata" src="../{pid}/renders/{f.name}#t=0.001"></video></figure>'
        cards += (f'<article data-id="{vid}"><h2>#{vid} {html.escape(title)}</h2><p>已排：{sched}</p><div class="pair">{vs}</div>'
                  f'<div class="v"><label><input type="radio" name="r{vid}" value="换新版">换新版</label>'
                  f'<label><input type="radio" name="r{vid}" value="保留旧版">保留旧版</label><textarea placeholder="备注（可空）"></textarea></div></article>')
    OUT.write_text(f'''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>越南口头禅 · 新旧封面对比</title><style>
:root{{color-scheme:light dark;--bg:#f4f2ee;--card:#fff;--ink:#1d1d1f;--mute:#6b6b6b}}@media(prefers-color-scheme:dark){{:root{{--bg:#151515;--card:#222;--ink:#eee;--mute:#a5a5a5}}}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 -apple-system,PingFang SC,sans-serif}}header{{position:sticky;top:0;z-index:2;background:var(--bg);padding:14px 20px;border-bottom:1px solid #8884}}
h1{{font-size:19px;margin:0 0 4px}}h2{{font-size:17px;margin:0}}p{{margin:2px 0 10px;color:var(--mute)}}main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,560px),1fr));gap:18px;padding:18px 20px}}
article{{background:var(--card);border-radius:14px;padding:16px}}.pair{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}figure{{margin:0;min-width:0}}figcaption{{font-size:13px;margin-bottom:4px}}video{{width:100%;aspect-ratio:9/16;background:#000;border-radius:8px}}
.v{{display:flex;flex-wrap:wrap;gap:14px;margin-top:10px}}textarea{{width:100%;box-sizing:border-box;min-height:36px}}button{{padding:8px 16px;border:0;border-radius:8px;background:#a8323c;color:#fff;font-weight:700;cursor:pointer}}</style>
<header><h1>越南口头禅 4 集 · 新旧封面对比</h1><p>声音、台词、片长都没变，只换了封面和教学卡底图。选「换新版」＝要把已排好的档删掉重排。</p><button id="c">复制结论</button> <span id="m"></span></header><main>{cards}</main><script>
const K="viet-catch-covers-1222",A=[...document.querySelectorAll("article")];let s={{}};try{{s=JSON.parse(localStorage.getItem(K)||"{{}}")}}catch(e){{}}
A.forEach(a=>{{const d=s[a.dataset.id]=s[a.dataset.id]||{{}},t=a.querySelector("textarea");t.value=d.n||"";const w=()=>{{try{{localStorage.setItem(K,JSON.stringify(s))}}catch(e){{}}}};
a.querySelectorAll("input").forEach(i=>{{i.checked=i.value===d.v;i.onchange=()=>{{d.v=i.value;w()}}}});t.oninput=()=>{{d.n=t.value;w()}};
const v=[...a.querySelectorAll("video")];v.forEach(x=>x.onplay=()=>document.querySelectorAll("video").forEach(o=>o!==x&&o.pause()))}});
document.getElementById("c").onclick=()=>navigator.clipboard.writeText("越南口头禅封面\\n"+A.map(a=>{{const d=s[a.dataset.id];return "#"+a.dataset.id+" "+(d.v||"未选")+(d.n?" · "+d.n:"")}}).join("\\n")).then(()=>document.getElementById("m").textContent="已复制",()=>document.getElementById("m").textContent="复制失败，请手动选")
</script></html>''', encoding="utf-8")
    print(OUT)
    if "--open" in sys.argv:
        subprocess.run(["open", "-a", "Google Chrome", str(OUT)])


main()
