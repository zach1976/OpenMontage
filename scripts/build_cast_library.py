#!/usr/bin/env python3
"""人物形象总览 + 选定固定角色（2026-12-11 用户：「把所有的人物形象都放在一起，后续都使用固定的几个人物形象」）。

收三类图，做成一页可点选：
  1. 各项目 assets/raw/anchor.png（豆包/Flow 真人定妆照）
  2. 没有定妆照的真人项目：从最新成片截 3 帧（20% / 45% / 70%）
  3. 插画/卡通角色（bedside、情侣系列角色表、yipeng）

点图 = 选为固定角色，并在图下写一个名字（如「泰·奶茶妹」）。底部「复制选择结果」得到：
    固定角色 <key>=<名字>; <key>=<名字>
贴回对话后由 Claude 存进 projects/_shared/cast/。

    python3 scripts/build_cast_library.py [--open]
"""
from __future__ import annotations

import html
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PROJ = REPO / "projects"
OUT_DIR = PROJ / "_shared/cast"
THUMB = OUT_DIR / "thumbs"
PAGE = OUT_DIR / "cast_library.html"

LIVE_PREFIX = ("thai-1000-flow-", "thai-street-", "viet-street-", "thai-cinema-", "viet-cinema-",
               "thai-1000-catchphrase-", "thai-1000-dialogue-03-water-live", "thai-1000-1", "thai-1000-2",
               "thai-1000-doubao-", "viet-1000-0")


def dur(mp4: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def thumb_img(src: Path, key: str) -> str:
    out = THUMB / f"{key}.jpg"
    if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-vf", "scale=400:-2", "-q:v", "3", str(out)],
                       check=True)
    return out.name


def thumb_frame(mp4: Path, t: float, key: str) -> str:
    out = THUMB / f"{key}.jpg"
    if not out.exists():
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(mp4), "-frames:v", "1",
                        "-vf", "scale=400:-2", "-q:v", "3", str(out)], check=True)
    return out.name


def title_of(proj: Path) -> str:
    for name in ("artifacts/publish.json", "script_seed.json", "doubao_clips.json"):
        f = proj / name
        if f.exists():
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            for k in ("title", "char"):
                if isinstance(d.get(k), str) and d[k]:
                    return d[k][:40]
    return ""


def main() -> int:
    THUMB.mkdir(parents=True, exist_ok=True)
    groups: dict[str, list[dict]] = {"泰国 · 真人定妆照": [], "越南 · 真人定妆照": [],
                                     "泰国 · 成片截帧（没有定妆照的真人片）": [], "越南 · 成片截帧（没有定妆照的真人片）": [],
                                     "插画 / 卡通角色": []}
    for proj in sorted(p for p in PROJ.iterdir() if p.is_dir() and not p.name.startswith("_")):
        pid = proj.name
        viet = pid.startswith("viet")
        anchor = proj / "assets/raw/anchor.png"
        if anchor.exists():
            key = f"{pid}__anchor"
            groups["越南 · 真人定妆照" if viet else "泰国 · 真人定妆照"].append(
                {"key": key, "src": "thumbs/" + thumb_img(anchor, key), "full": str(anchor), "pid": pid,
                 "label": title_of(proj)})
            continue
        if not pid.startswith(LIVE_PREFIX):
            continue
        renders = sorted((proj / "renders").glob("*.mp4"), key=lambda p: p.stat().st_mtime)
        if not renders:
            continue
        mp4 = renders[-1]
        d = dur(mp4)
        if d <= 0:
            continue
        g = "越南 · 成片截帧（没有定妆照的真人片）" if viet else "泰国 · 成片截帧（没有定妆照的真人片）"
        for i, frac in enumerate((0.2, 0.45, 0.7)):
            key = f"{pid}__f{i}"
            groups[g].append({"key": key, "src": "thumbs/" + thumb_frame(mp4, d * frac, key),
                              "full": f"{mp4}@{d * frac:.1f}s", "pid": pid, "label": title_of(proj) if i == 0 else ""})
    shared = PROJ / "_shared"
    for f in [shared / "bedside/char_src/bedside_char_ref.png", *sorted((shared / "couple-series/assets").glob("*.png")),
              *sorted((shared / "yipeng").glob("*_sheet.jpg"))]:
        if f.exists():
            key = "shared__" + f.stem
            groups["插画 / 卡通角色"].append({"key": key, "src": "thumbs/" + thumb_img(f, key), "full": str(f),
                                          "pid": f.parent.parent.name if f.parent.name in ("char_src", "assets") else f.parent.name,
                                          "label": f.stem})

    secs = []
    for g, items in groups.items():
        if not items:
            continue
        figs = "".join(
            f'<figure data-key="{html.escape(it["key"])}" title="{html.escape(it["full"])}">'
            f'<img src="{html.escape(it["src"])}" loading="lazy">'
            f'<figcaption><b>{html.escape(it["pid"])}</b>{("<br>" + html.escape(it["label"])) if it["label"] else ""}</figcaption>'
            f'<input class="nm" placeholder="给这个角色起名" onclick="event.stopPropagation()"></figure>'
            for it in items)
        secs.append(f'<section><h2>{html.escape(g)} <small>{len(items)} 张</small></h2><div class="grid">{figs}</div></section>')

    page = f"""<!doctype html><meta charset="utf-8"><title>人物形象总览</title>
<style>
body{{font-family:-apple-system,"PingFang SC";background:#f4efe7;margin:0;padding:24px 24px 130px;color:#222}}
h1{{font-size:22px;margin:0 0 6px}} h2{{font-size:18px;margin:28px 0 10px}} h2 small{{color:#888;font-weight:normal}}
.grid{{display:flex;gap:12px;flex-wrap:wrap}}
figure{{margin:0;width:190px;cursor:pointer;border:5px solid transparent;border-radius:12px;background:#fff;padding:4px;position:relative}}
figure img{{width:100%;border-radius:8px;display:block}}
figcaption{{font-size:12px;color:#555;padding:4px 2px;word-break:break-all;line-height:1.35}}
.nm{{display:none;width:100%;box-sizing:border-box;font-size:14px;padding:5px;border:1px solid #e0457b;border-radius:6px}}
figure.sel{{border-color:#e0457b;box-shadow:0 6px 18px #e0457b55}} figure.sel .nm{{display:block}}
figure.sel::after{{content:"✓ 固定角色";position:absolute;top:10px;left:10px;background:#e0457b;color:#fff;padding:3px 10px;border-radius:14px;font-size:13px}}
#bar{{position:fixed;left:0;right:0;bottom:0;background:#222;color:#fff;padding:14px 24px;display:flex;gap:16px;align-items:center}}
#bar button{{font-size:16px;padding:8px 18px;border-radius:8px;border:0;background:#e0457b;color:#fff;cursor:pointer}}
#sum{{flex:1;font-size:14px;opacity:.9}}
</style>
<h1>人物形象总览：点选要固定使用的角色，并起个名字</h1>
<p>点图片 = 选为固定角色（再点取消），选中后图下出现输入框写名字（例如「泰·奶茶妹」「越·咖啡哥」）。鼠标停在图上可看原图路径。选择存在本页，刷新不丢。选完点底部「复制选择结果」贴回对话。</p>
{''.join(secs)}
<div id="bar"><span id="sum"></span><button id="copy">复制选择结果</button></div>
<script>
const KEY="cast_pick:"+location.pathname;
let sel=JSON.parse(localStorage.getItem(KEY)||"{{}}");
const figs=[...document.querySelectorAll("figure")];
function save(){{localStorage.setItem(KEY,JSON.stringify(sel));render();}}
function render(){{
  figs.forEach(f=>{{const k=f.dataset.key,on=k in sel;f.classList.toggle("sel",on);
    const i=f.querySelector(".nm");if(on&&document.activeElement!==i)i.value=sel[k];}});
  const n=Object.keys(sel).length;
  document.getElementById("sum").textContent=n?`已选 ${{n}} 个：`+Object.entries(sel).map(([k,v])=>v||k.split("__")[0]).join("、"):"还没选";
}}
figs.forEach(f=>{{
  f.addEventListener("click",()=>{{const k=f.dataset.key;if(k in sel)delete sel[k];else sel[k]="";save();}});
  f.querySelector(".nm").addEventListener("input",e=>{{sel[f.dataset.key]=e.target.value.trim();localStorage.setItem(KEY,JSON.stringify(sel));render();}});
}});
document.getElementById("copy").onclick=()=>{{
  const t="固定角色 "+Object.entries(sel).map(([k,v])=>`${{k}}=${{v||"未命名"}}`).join("; ");
  navigator.clipboard.writeText(t).then(()=>{{document.getElementById("copy").textContent="已复制 ✓";setTimeout(()=>document.getElementById("copy").textContent="复制选择结果",1500);}});
}};
render();
</script>"""
    PAGE.write_text(page, encoding="utf-8")
    total = sum(len(v) for v in groups.values())
    print(f"{PAGE}  ({total} 张)", {k: len(v) for k, v in groups.items()})
    if "--open" in sys.argv:
        subprocess.run(["open", "-a", "Google Chrome", str(PAGE)])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
