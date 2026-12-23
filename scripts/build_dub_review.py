#!/usr/bin/env python3
"""只换声音的审听页：每个被换掉的泰语词一行，点一下跳到那里播（前 0.8 秒起、后 0.6 秒停），可切到上一版同一时刻对比。

    python3 scripts/build_dub_review.py <页面名> <pid>... [--open]
    python3 scripts/build_dub_review.py funny_dub_1218 thai-1000-18-spicy thai-1000-19-near ... --open
    可选：--title=页面标题  --lead=说明（HTML）  --old-label=对比版的按钮名（默认「上一版」；新集没有上一版时
          check 拿 assets/segs/concat_raw.mp4 当对比，写「演员原声」）
    每集再加一行整条视频的「通过 / 打回」+ 备注，跟逐词结论一起进「复制审核结论」。

读 artifacts/dub_check.json（dub_words.py check 的结果，含新旧成片路径）和 pron_check.json（换之前 whisper 听到的）。
"""
from __future__ import annotations

import html
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "projects/_review"


def e(v) -> str:
    return html.escape(str(v))


def before_heard(pid: str, clip: int, span) -> tuple[str, str]:
    pj = REPO / "projects" / pid / "artifacts/pron_check.json"
    if not pj.exists():
        return "", ""
    for c in json.loads(pj.read_text(encoding="utf-8"))["clips"]:
        if c["clip"] != f"clip{clip}":
            continue
        for i in c.get("items", []):
            if i["span"][0] < span[1] and i["span"][1] > span[0]:
                return i.get("heard", ""), i["status"]
    return "", ""


SRC_LABEL = {"app": "app 录音（Azure Premwadee 女声）", "edge-premwadee": "edge-tts Premwadee 女声",
             "edge-niwat": "edge-tts Niwat 男声"}


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opt = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    name, pids = args[0], args[1:]
    blocks, total = [], 0
    for pid in pids:
        proj = REPO / "projects" / pid
        chk = json.loads((proj / "artifacts/dub_check.json").read_text(encoding="utf-8"))
        title = json.loads((proj / "artifacts/publish.json").read_text(encoding="utf-8")).get("title", pid)
        new = os.path.relpath(REPO / chk["render"], OUT)
        old = os.path.relpath(REPO / chk["old"], OUT) if chk.get("old") else ""
        rows = [f"""<tr data-id="{e(pid)}#video" data-name="{e('整条视频 ' + title)}" class="vid">
<td colspan="6"><b>整条视频</b> <small>{e(Path(chk['render']).name)}</small></td>
<td><label><input type="radio" name="{e(pid)}#video" value="通过"> 通过</label>
<label><input type="radio" name="{e(pid)}#video" value="打回"> 打回</label>
<input class="note" placeholder="备注"></td></tr>"""]
        for r in chk["items"]:
            total += 1
            hid = f"{pid}#{r['k']}"
            bh, bs = before_heard(pid, r["clip"], r["clip_span"])
            a = r["after"]
            t0, t1 = r["mute"]
            tempo = r["tempo"] if isinstance(r["tempo"], (int, float)) else "/".join(map(str, r["tempo"])) + "（逐音节）"
            rows.append(f"""<tr data-id="{e(hid)}" data-name="{e(pid + ' ' + r['th'])}">
<td><button class="go" data-t0="{t0}" data-t1="{t1}">▶ {t0:.2f}s</button></td>
<td class="th">{e(r['th'])}</td>
<td>{e(SRC_LABEL.get(r['source'], r['source']))}<br><small>tempo {e(tempo)}</small></td>
<td><small>换前听到</small> {e(bh)} <span class="st {e(bs)}">{e(bs)}</span><br>
<small>换后听到</small> {e(a['heard'])} <span class="st {e(a['status'])}">{e(a['status'])}</span><br>
<small>干净源单听</small> {e(r.get('src_whisper', {}).get('heard', ''))} <span class="st {e(r.get('src_whisper', {}).get('status', ''))}">{e(r.get('src_whisper', {}).get('status', ''))}</span></td>
<td><small>与对比版相关</small> {e(r.get('corr_vs_old'))}<br><small>段外对照</small> {e(r.get('corr_outside'))}</td>
<td><small>边缘跳变比</small> {e(r['click_ratio'])}</td>
<td><label><input type="radio" name="{e(hid)}" value="通过"> 通过</label>
<label><input type="radio" name="{e(hid)}" value="要改"> 要改</label>
<input class="note" placeholder="备注"></td></tr>""")
        blocks.append(f"""<section data-pid="{e(pid)}"><h2>{e(title)} <small>{e(pid)}</small></h2>
<div class="player"><video controls preload="auto" src="{e(new)}" data-new="{e(new)}" data-old="{e(old)}"></video>
<div class="ab"><button class="ver on" data-v="new">新版（换声）{e(Path(chk['render']).stem.split('_')[-1])}</button>
<button class="ver" data-v="old">{e(opt.get('old-label', '上一版 ' + (Path(chk['old']).stem.split('_')[-1] if chk.get('old') else '')))}</button>
<label><input type="checkbox" class="stop" checked> 播完这个词自动停</label></div></div>
<table><tr><th>跳转</th><th>泰文</th><th>换成的声音</th><th>whisper</th><th>原声残留</th><th>爆音</th><th>结论</th></tr>
{''.join(rows)}</table></section>""")
    page = f"""<!DOCTYPE html><html lang="zh"><head><meta charset="utf-8"><title>{e(opt.get('title', '趣味泰语 · 只换声音审听'))} {total} 处</title>
<style>
body{{font:15px/1.5 -apple-system,"PingFang SC",sans-serif;background:#14161a;color:#e8e6e1;margin:0;padding:24px 32px 120px}}
h1{{font-size:22px}} h2{{font-size:18px;margin:36px 0 10px}} h2 small{{color:#888;font-weight:400}}
.lead{{color:#b9b4a8;max-width:980px}}
section{{border-top:1px solid #333;padding-top:6px}}
.player{{float:left;width:300px;margin-right:24px;position:sticky;top:12px}}
video{{width:300px;border-radius:8px;background:#000}}
.ab{{margin-top:6px;display:flex;gap:6px;flex-wrap:wrap;align-items:center}}
button{{background:#2a2d33;color:#e8e6e1;border:1px solid #444;border-radius:6px;padding:4px 10px;cursor:pointer}}
button.on{{background:#c8a24a;color:#111;border-color:#c8a24a}}
table{{border-collapse:collapse;overflow:hidden}} td,th{{padding:7px 10px;border-bottom:1px solid #2b2b2b;vertical-align:top;text-align:left}}
th{{color:#999;font-weight:500;font-size:13px}} td.th{{font-size:22px;color:#ffd77a}}
small{{color:#8d8a83}} .st{{font-size:12px;padding:1px 6px;border-radius:4px;background:#333}}
.st.FAIL{{background:#7a2626}} .st.WARN{{background:#6b5520}} .st.PASS{{background:#24572f}}
section::after{{content:"";display:block;clear:both}}
.note{{width:150px;background:#1d1f24;color:#ddd;border:1px solid #444;border-radius:4px;margin-top:4px}}
tr.playing{{background:#262a22}} tr.vid td{{background:#1f2420;border-bottom:2px solid #444}}
#bar{{position:fixed;left:0;right:0;bottom:0;background:#1b1d22;border-top:1px solid #333;padding:12px 32px;display:flex;gap:12px}}
#bar textarea{{flex:1;height:44px;background:#111;color:#ddd;border:1px solid #444;border-radius:6px}}
#copy{{font-size:16px;padding:8px 18px;background:#c8a24a;color:#111}}
</style></head><body>
<h1>{e(opt.get('title', '趣味泰语 Ep18–24 · 演员念错的泰语只换声音'))}（{total} 处）</h1>
<p class="lead">{opt.get('lead', '画面、吉祥物、片尾都没动，')}只在演员念泰语的那一小段把原声压掉，换成干净的发音；背景乐和环境声连续不断。
点「▶」跳到这个词前 0.8 秒播放，勾着「自动停」会在词后 0.6 秒停下。「{e(opt.get('old-label', '上一版'))}」切到换声之前的版本，停在同一时刻，方便对比。<br>
<b>whisper 一栏只作参考</b>：单个泰语短词 whisper 本来就常听偏 —— 同样的干净录音单独拿去听，ใกล้ 也会被写成 ปลาย。
{opt.get('corr-note', '真正要看的是「与对比版相关」：越接近 0，说明原声越干净地被换掉了（段外对照应接近 1）。')}</p>
{''.join(blocks)}
<div id="bar"><textarea id="all" placeholder="总的留言"></textarea><button id="copy">复制审核结论</button></div>
<script>
const KEY={json.dumps(name)};
const S=JSON.parse(localStorage.getItem(KEY)||"{{}}");
function save(){{localStorage.setItem(KEY,JSON.stringify(S))}}
document.querySelectorAll("tr[data-id]").forEach(tr=>{{
  const id=tr.dataset.id, st=S[id]||{{}};
  tr.querySelectorAll("input[type=radio]").forEach(r=>{{if(st.v===r.value)r.checked=true;
    r.onchange=()=>{{(S[id]=S[id]||{{}}).v=r.value;save()}}}});
  const n=tr.querySelector(".note"); n.value=st.n||""; n.oninput=()=>{{(S[id]=S[id]||{{}}).n=n.value;save()}};
}});
const all=document.getElementById("all"); all.value=S.__all||""; all.oninput=()=>{{S.__all=all.value;save()}};
document.querySelectorAll("section").forEach(sec=>{{
  const v=sec.querySelector("video"); let stopAt=null;
  v.addEventListener("timeupdate",()=>{{if(stopAt!==null&&sec.querySelector(".stop").checked&&v.currentTime>=stopAt){{v.pause();stopAt=null}}}});
  sec.querySelectorAll(".go").forEach(b=>b.onclick=()=>{{
    sec.querySelectorAll("tr").forEach(t=>t.classList.remove("playing")); b.closest("tr").classList.add("playing");
    v.currentTime=Math.max(0,+b.dataset.t0-0.8); stopAt=+b.dataset.t1+0.6; v.play()}});
  sec.querySelectorAll(".ver").forEach(b=>b.onclick=()=>{{
    const src=b.dataset.v==="new"?v.dataset.new:v.dataset.old; if(!src)return;
    const t=v.currentTime, playing=!v.paused; v.src=src;
    v.addEventListener("loadedmetadata",()=>{{v.currentTime=t; if(playing)v.play()}},{{once:true}});
    sec.querySelectorAll(".ver").forEach(x=>x.classList.toggle("on",x===b))}});
}});
document.getElementById("copy").onclick=function(){{
  const L=[{json.dumps(opt.get('title', '趣味泰语 只换声音') + ' 审听结论', ensure_ascii=False)}];
  document.querySelectorAll("tr[data-id]").forEach(tr=>{{const s=S[tr.dataset.id]||{{}};
    const g=tr.querySelector(".go"); L.push(`- ${{tr.dataset.name}}${{g?"（"+g.textContent.trim()+"）":""}}：${{s.v||"未定"}}${{s.n?"，"+s.n:""}}`)}});
  if(S.__all)L.push("总留言："+S.__all);
  navigator.clipboard.writeText(L.join("\\n")); this.textContent="已复制";
}};
</script></body></html>"""
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{name}.html"
    out.write_text(page, encoding="utf-8")
    print(out)
    if "--open" in sys.argv:
        subprocess.run(["open", "-a", "Google Chrome", str(out)])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
