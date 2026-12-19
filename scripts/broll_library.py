#!/usr/bin/env python3
"""可重复使用的镜头库（空镜 + 豆包真人片段）。用户 2026-11-27：「需要建立可以重复利用的空镜头的库」。

库在 projects/_shared/broll/：
  raw/<clip_id>.mp4        原片（豆包 10s 一段 / Coverr 实拍）
  shots/<clip_id>_sNN.mp4  按场景切点切开的单个镜头（首尾各让 0.08s，避开切点上的半帧）
  thumbs/<shot_id>.jpg     镜头中间一帧
  index.json               {"clips": {...}, "shots": {...}}
  index.html               本地总览页（按语言 / 有无人物 / 标签筛选，悬停播放）

    python3 scripts/broll_library.py add <mp4> --id th_nightmarket_pair --lang th --people pair \
        --tags 夜市,吃饭,夜景 --source doubao [--prompt prompts/x.txt] [--note "..."]
    python3 scripts/broll_library.py find --lang th --people none --tag 街头
    python3 scripts/broll_library.py page            # 重建 index.html

people 取值：none（纯空镜，任何片子都能垫）/ pair / single / crowd —— 有人物的镜头只适合同一组人物的片子。
lang 取值：th / vn / any（自然风光、无地域特征）。
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import shutil
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LIB = REPO / "projects/_shared/broll"
INDEX = LIB / "index.json"
EDGE = 0.08
MIN_SHOT = 1.0


def load() -> dict:
    return json.loads(INDEX.read_text()) if INDEX.exists() else {"clips": {}, "shots": {}}


def save(ix: dict):
    INDEX.write_text(json.dumps(ix, ensure_ascii=False, indent=1))


def dur(p: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True).stdout)


def cuts(p: Path, thr: float = 0.3) -> list[float]:
    r = subprocess.run(["ffmpeg", "-i", str(p), "-vf", f"select='gt(scene,{thr})',showinfo", "-f", "null", "-"],
                       capture_output=True, text=True)
    return [float(x) for x in re.findall(r"pts_time:([0-9.]+)", r.stderr)]


def add(a):
    src = Path(a.mp4).resolve()
    ix = load()
    cid = a.id
    if cid in ix["clips"] and not a.force:
        raise SystemExit(f"{cid} 已在库里（--force 覆盖）")
    for d in ("raw", "shots", "thumbs"):
        (LIB / d).mkdir(parents=True, exist_ok=True)
    raw = LIB / "raw" / f"{cid}.mp4"
    if src != raw:
        shutil.copy2(src, raw)
    D = dur(raw)
    bounds = [0.0] + [c for c in cuts(raw) if 0.5 < c < D - 0.5] + [D]
    tags = [t for t in (a.tags or "").split(",") if t]
    ix["shots"] = {k: v for k, v in ix["shots"].items() if v["clip"] != cid}
    n = 0
    for s, e in zip(bounds, bounds[1:]):
        s2, e2 = s + (EDGE if s > 0 else 0), e - (EDGE if e < D else 0)
        if e2 - s2 < MIN_SHOT:
            continue
        n += 1
        sid = f"{cid}_s{n:02d}"
        out = LIB / "shots" / f"{sid}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{s2:.3f}", "-to", f"{e2:.3f}", "-i", str(raw),
                        "-an", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(out)], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{(e2 - s2) / 2:.2f}", "-i", str(out),
                        "-frames:v", "1", "-vf", "scale=240:-1", str(LIB / "thumbs" / f"{sid}.jpg")], check=True)
        ix["shots"][sid] = dict(clip=cid, file=f"shots/{sid}.mp4", thumb=f"thumbs/{sid}.jpg", src=[round(s2, 2), round(e2, 2)],
                                dur=round(e2 - s2, 2), lang=a.lang, people=a.people, tags=tags, note="", used_in=[])
    ix["clips"][cid] = dict(file=f"raw/{cid}.mp4", dur=round(D, 2), lang=a.lang, people=a.people, tags=tags,
                            source=a.source, prompt=(Path(a.prompt).read_text().strip() if a.prompt else ""),
                            note=a.note or "", watermark=a.source == "doubao", added=dt.date.today().isoformat(),
                            cuts=[round(x, 2) for x in bounds[1:-1]])
    save(ix)
    print(f"✓ {cid}: {D:.1f}s → {n} 个镜头")
    page()


def find(a):
    ix = load()
    for sid, s in sorted(ix["shots"].items()):
        if a.lang and s["lang"] not in (a.lang, "any"):
            continue
        if a.people and s["people"] != a.people:
            continue
        if a.tag and a.tag not in s["tags"] and a.tag not in ix["clips"][s["clip"]].get("note", ""):
            continue
        print(f"{sid:34s} {s['dur']:5.1f}s  {s['lang']:3s} {s['people']:6s} {','.join(s['tags'])}  {LIB / s['file']}")


def page(*_):
    ix = load()
    cards = []
    for sid, s in sorted(ix["shots"].items()):
        c = ix["clips"][s["clip"]]
        cards.append(f'<figure data-lang="{s["lang"]}" data-people="{s["people"]}" data-tags="{html.escape(" ".join(s["tags"]))}">'
                     f'<video src="{s["file"]}" poster="{s["thumb"]}" muted loop playsinline preload="none"></video>'
                     f'<figcaption><b>{sid}</b><br>{s["dur"]}s · {s["lang"]} · {s["people"]}<br>{html.escape("、".join(s["tags"]))}'
                     f'{"<br><i>豆包水印</i>" if c.get("watermark") else ""}</figcaption></figure>')
    (LIB / "index.html").write_text(f'''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>镜头库</title><style>
:root{{--bg:#f6f5f2;--fg:#1d1d1f;--mut:#6b6b70;--card:#fff;--line:#e3e1dc}}
@media (prefers-color-scheme:dark){{:root{{--bg:#151517;--fg:#ececee;--mut:#9a9aa1;--card:#1f1f23;--line:#33333a}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 -apple-system,"PingFang SC",sans-serif}}
header{{padding:16px;position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--line);z-index:2}}
h1{{font-size:20px;margin:0 0 8px}} select,input{{font:inherit;margin-right:8px;padding:4px 6px}}
main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px;padding:16px}}
figure{{margin:0;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}}
video{{width:100%;aspect-ratio:9/16;object-fit:cover;display:block;background:#000}}
figcaption{{padding:6px 8px;font-size:12px;color:var(--mut)}} figcaption b{{color:var(--fg)}}
</style><header><h1>镜头库 · {len(ix["shots"])} 个镜头 / {len(ix["clips"])} 段原片</h1>
<select id="l"><option value="">全部语言</option><option>th</option><option>vn</option><option>any</option></select>
<select id="p"><option value="">有无人物</option><option>none</option><option>pair</option><option>single</option><option>crowd</option></select>
<input id="t" placeholder="标签"></header><main>{"".join(cards)}</main>
<script>
const f=()=>{{const l=document.getElementById('l').value,p=document.getElementById('p').value,t=document.getElementById('t').value.trim();
document.querySelectorAll('figure').forEach(e=>e.style.display=((!l||e.dataset.lang===l||e.dataset.lang==='any')&&(!p||e.dataset.people===p)&&(!t||e.dataset.tags.includes(t)))?'':'none')}};
['l','p','t'].forEach(i=>document.getElementById(i).addEventListener('input',f));
document.querySelectorAll('video').forEach(v=>{{v.onmouseenter=()=>v.play();v.onmouseleave=()=>v.pause()}});
</script></html>''')


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add")
    p.add_argument("mp4"); p.add_argument("--id", required=True); p.add_argument("--lang", required=True, choices=["th", "vn", "any"])
    p.add_argument("--people", required=True, choices=["none", "pair", "single", "crowd"]); p.add_argument("--tags", default="")
    p.add_argument("--source", default="doubao"); p.add_argument("--prompt"); p.add_argument("--note"); p.add_argument("--force", action="store_true")
    p.set_defaults(f=add)
    p = sub.add_parser("find")
    p.add_argument("--lang"); p.add_argument("--people"); p.add_argument("--tag"); p.set_defaults(f=find)
    p = sub.add_parser("page"); p.set_defaults(f=page)
    a = ap.parse_args()
    a.f(a)
