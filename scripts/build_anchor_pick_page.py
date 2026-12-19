#!/usr/bin/env python3
"""定妆照挑选页（可直接在页面上点选）。2026-12-11 用户：「定妆照你需要让我选的话，需要直接在 html 上可以选择」。

扫各项目 assets/raw/anchor_cand_*.png（wrong_history_* 不列），每集一行，点一张即选中（存 localStorage），
底部「复制选择结果」得到一行文本，例如：
    定妆照选择 thai-1000-18-spicy=anchor_cand_A_1 thai-1000-19-near=anchor_cand_A_0
贴回对话后：
    pbpaste | python3 scripts/apply_anchor_pick.py -

    python3 scripts/build_anchor_pick_page.py OUT.html <project_id> [<project_id> ...] [--open]
"""
from __future__ import annotations

import html
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 2:
        print(__doc__)
        return 2
    out = Path(args[0]).resolve()
    eps = []
    for pid in args[1:]:
        proj = REPO / "projects" / pid
        pre = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--prefix=")), "")
        cands = sorted((proj / "assets/raw").glob(f"anchor_cand_{pre}*.png"))
        title = cast = ""
        for name in ("script_seed.json", "script_plan.json"):
            f = proj / name
            if f.exists():
                d = json.loads(f.read_text(encoding="utf-8"))
                title = d.get("title", title)
                cast = d.get("cast", cast)
                break
        chosen = (proj / "assets/raw/anchor.png").exists()
        eps.append({"pid": pid, "title": title, "cast": cast, "chosen": chosen,
                    "cands": [{"name": c.stem, "src": os.path.relpath(c, out.parent)} for c in cands]})

    rows = []
    for e in eps:
        imgs = "".join(
            f'<figure data-pid="{e["pid"]}" data-name="{c["name"]}"><img src="{html.escape(c["src"])}" loading="lazy">'
            f'<figcaption>{c["name"].replace("anchor_cand_", "")}</figcaption></figure>'
            for c in e["cands"]
        ) or '<p class="empty">还没有候选图</p>'
        done = ' <span class="done">已定过 anchor.png（再选会覆盖）</span>' if e["chosen"] else ""
        rows.append(f'<section><h2>{html.escape(e["pid"])} · {html.escape(e["title"])}{done}</h2>'
                    f'<p class="cast">{html.escape(e["cast"])}</p><div class="grid">{imgs}</div></section>')

    page = f"""<!doctype html><meta charset="utf-8"><title>定妆照挑选</title>
<style>
body{{font-family:-apple-system,"PingFang SC";background:#f4efe7;margin:0;padding:24px 24px 120px;color:#222}}
h1{{font-size:22px;margin:0 0 6px}} h2{{font-size:18px;margin:26px 0 2px}} .cast{{color:#666;margin:0 0 10px}}
.grid{{display:flex;gap:14px;flex-wrap:wrap}}
figure{{margin:0;width:220px;cursor:pointer;border:5px solid transparent;border-radius:12px;background:#fff;padding:4px;position:relative}}
figure img{{width:100%;border-radius:8px;display:block}} figcaption{{text-align:center;font-size:14px;color:#555;padding:4px}}
figure.sel{{border-color:#e0457b;box-shadow:0 6px 18px #e0457b55}}
figure.sel::after{{content:"✓ 选这张";position:absolute;top:10px;left:10px;background:#e0457b;color:#fff;padding:3px 10px;border-radius:14px;font-size:14px}}
.done{{font-size:13px;color:#2f7f68;font-weight:normal}} .empty{{color:#999}}
#bar{{position:fixed;left:0;right:0;bottom:0;background:#222;color:#fff;padding:14px 24px;display:flex;gap:16px;align-items:center}}
#bar button{{font-size:16px;padding:8px 18px;border-radius:8px;border:0;background:#e0457b;color:#fff;cursor:pointer}}
#sum{{flex:1;font-size:14px;opacity:.9}}
</style>
<h1>定妆照挑选：每集点一张，选完点底部「复制选择结果」贴回对话</h1>
<p>点图片即选中（再点取消）；放大看可在新标签打开图片。选择会记在本页，刷新不丢。</p>
{''.join(rows)}
<div id="bar"><span id="sum"></span><button id="copy">复制选择结果</button></div>
<script>
const KEY="anchor_pick:"+location.pathname;
let sel=JSON.parse(localStorage.getItem(KEY)||"{{}}");
const total={len(eps)};
function render(){{
  document.querySelectorAll("figure").forEach(f=>f.classList.toggle("sel",sel[f.dataset.pid]===f.dataset.name));
  const n=Object.keys(sel).length;
  document.getElementById("sum").textContent=`已选 ${{n}}/${{total}} 集　`+Object.entries(sel).map(([p,c])=>p.replace(/^thai-1000-|^viet-1000-/,"")+"="+c.replace("anchor_cand_","")).join("　");
}}
document.querySelectorAll("figure").forEach(f=>f.onclick=e=>{{
  if(e.metaKey||e.ctrlKey){{window.open(f.querySelector("img").src);return;}}
  if(sel[f.dataset.pid]===f.dataset.name) delete sel[f.dataset.pid]; else sel[f.dataset.pid]=f.dataset.name;
  localStorage.setItem(KEY,JSON.stringify(sel)); render();
}});
document.getElementById("copy").onclick=()=>{{
  const t="定妆照选择 "+Object.entries(sel).map(([p,c])=>p+"="+c).join(" ");
  navigator.clipboard.writeText(t).then(()=>{{document.getElementById("copy").textContent="已复制 ✓";setTimeout(()=>document.getElementById("copy").textContent="复制选择结果",1500)}});
}};
render();
</script>"""
    out.write_text(page, encoding="utf-8")
    print(out)
    if "--open" in sys.argv:
        subprocess.run(["open", "-a", "Google Chrome", str(out)])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
