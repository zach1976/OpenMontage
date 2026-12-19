#!/usr/bin/env python3
"""旧版本成片删除确认页（zachs_app_base.md §8.3：复杂确认做成本地 HTML）。

输入：old_renders.json（path / project / latest / size / referenced）+ Drive 校验结果。
页面：按项目分组，每组两个勾选框（未被引用的旧版本 / 被发布记录引用过的旧版本），默认都不勾；
每组可填回复，底部总留言；「复制结果」整理成可独立读懂的纯文本；状态存 localStorage。

    python3 scripts/build_old_renders_page.py <old_renders.json> <check_ok:0|1> <out.html>
"""
import collections
import html
import json
import sys

src, ok, out = sys.argv[1], sys.argv[2] == "1", sys.argv[3]
rows = json.load(open(src))
by = collections.defaultdict(list)
for r in rows:
    by[r["project"]].append(r)
mb = lambda n: f"{n / 1e6:.0f} MB"
groups = sorted(by.items(), key=lambda kv: -sum(r["size"] for r in kv[1]))
tot = sum(r["size"] for r in rows)
data = []
for pid, L in groups:
    un = [r for r in L if not r["referenced"]]
    rf = [r for r in L if r["referenced"]]
    data.append(dict(pid=pid, un=[r["path"] for r in un], rf=[r["path"] for r in rf],
                     un_size=sum(r["size"] for r in un), rf_size=sum(r["size"] for r in rf),
                     latest=sorted({r["latest"] for r in L})))

cards = []
for i, d in enumerate(data):
    def lst(ps):
        return "".join(f"<li>{html.escape(p.split('/renders/')[-1])}</li>" for p in ps)
    opt_un = (f'<label class="opt"><input type="checkbox" data-k="{i}:un"> 删除本地 <b>{len(d["un"])}</b> 个未被引用的旧版本'
              f'（{mb(d["un_size"])}）</label><details><summary>文件列表</summary><ul>{lst(d["un"])}</ul></details>') if d["un"] else ""
    opt_rf = (f'<label class="opt warn"><input type="checkbox" data-k="{i}:rf"> 也删除 <b>{len(d["rf"])}</b> 个被发布记录引用过的旧版本'
              f'（{mb(d["rf_size"])}）<span class="tag">可能是实际发出去的那一版</span></label>'
              f'<details><summary>文件列表</summary><ul>{lst(d["rf"])}</ul></details>') if d["rf"] else ""
    cards.append(f'''<section class="card"><h3>{html.escape(d["pid"])}</h3>
<p class="keep">保留的最新版：{html.escape("、".join(d["latest"][:4]))}{" 等" if len(d["latest"]) > 4 else ""}</p>
{opt_un}{opt_rf}<textarea data-n="{i}" placeholder="这一项的备注（可空）"></textarea></section>''')

page = f'''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>旧版本成片清理</title><style>
:root{{--bg:#f6f5f2;--fg:#1d1d1f;--mut:#6b6b70;--card:#fff;--line:#e3e1dc;--acc:#2a6df4;--warn:#b3261e}}
@media (prefers-color-scheme:dark){{:root{{--bg:#151517;--fg:#ececee;--mut:#9a9aa1;--card:#1f1f23;--line:#33333a;--acc:#7aa5ff;--warn:#ff8a80}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.6 -apple-system,"PingFang SC",sans-serif}}
main{{max-width:860px;margin:0 auto;padding:24px 16px 160px}}
h1{{font-size:22px;margin:0 0 6px}} .sum{{color:var(--mut)}}
.banner{{padding:12px 14px;border-radius:10px;margin:14px 0;background:{"#e6f4ea" if ok else "#fde8e7"};color:#1d1d1f}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin:12px 0}}
.card h3{{margin:0 0 4px;font-size:16px}} .keep{{color:var(--mut);margin:0 0 8px;font-size:13px}}
.opt{{display:block;margin:6px 0}} .warn{{color:var(--warn)}} .tag{{font-size:12px;margin-left:6px;opacity:.85}}
details{{margin:0 0 6px 26px;font-size:13px;color:var(--mut)}} ul{{margin:4px 0;padding-left:18px}}
textarea{{width:100%;box-sizing:border-box;min-height:34px;margin-top:6px;border:1px solid var(--line);border-radius:8px;background:transparent;color:var(--fg);padding:6px 8px;font:inherit}}
.bar{{position:fixed;left:0;right:0;bottom:0;background:var(--card);border-top:1px solid var(--line);padding:10px 16px}}
.bar .in{{max-width:860px;margin:0 auto;display:flex;gap:10px;align-items:flex-start;flex-wrap:wrap}}
.bar textarea{{flex:1 1 300px;margin:0}} button{{font:inherit;padding:8px 16px;border-radius:8px;border:1px solid var(--acc);background:var(--acc);color:#fff;cursor:pointer}}
button.sec{{background:transparent;color:var(--acc)}} #sel{{color:var(--mut);font-size:13px;width:100%}}
</style><main>
<h1>旧版本成片清理</h1>
<p class="sum">{len(rows)} 个旧版本，共 {tot / 1e9:.2f} GB，分布在 {len(data)} 个项目。每个项目的最新版不在清单里，一律保留。</p>
<div class="banner">{"✅ 已全部备份到 Google Drive「OpenMontage备份/renders旧版本/」，并用校验和逐个核对一致。勾选的项删除后可以从 Drive 取回。" if ok else "⚠️ Drive 校验没有全部通过，先不要勾选删除，等我查清楚。"}</div>
<p><button class="sec" id="allun">勾选所有「未被引用」的旧版本</button> <button class="sec" id="none">全部取消</button></p>
{"".join(cards)}
</main>
<div class="bar"><div class="in"><textarea id="note" placeholder="总留言（可空）"></textarea><button id="copy">复制结果</button><div id="sel"></div></div></div>
<script>
const D={json.dumps(data, ensure_ascii=False)};
const KEY="old-renders-cleanup-v1";
const $$=s=>[...document.querySelectorAll(s)];
function save(){{try{{localStorage.setItem(KEY,JSON.stringify({{c:$$("input[data-k]").filter(x=>x.checked).map(x=>x.dataset.k),n:Object.fromEntries($$("textarea[data-n]").map(t=>[t.dataset.n,t.value])),note:document.getElementById("note").value}}))}}catch(e){{}}stat()}}
function load(){{try{{const s=JSON.parse(localStorage.getItem(KEY)||"null");if(!s)return;$$("input[data-k]").forEach(x=>x.checked=s.c.includes(x.dataset.k));$$("textarea[data-n]").forEach(t=>t.value=s.n[t.dataset.n]||"");document.getElementById("note").value=s.note||""}}catch(e){{}}}}
function picked(){{let n=0,b=0;$$("input[data-k]:checked").forEach(x=>{{const[i,k]=x.dataset.k.split(":");n+=D[i][k].length;b+=D[i][k+"_size"]}});return[n,b]}}
function stat(){{const[n,b]=picked();document.getElementById("sel").textContent=`已勾选 ${{n}} 个文件，${{(b/1e9).toFixed(2)}} GB`}}
document.addEventListener("input",save);
document.getElementById("allun").onclick=()=>{{$$("input[data-k$=':un']").forEach(x=>x.checked=true);save()}};
document.getElementById("none").onclick=()=>{{$$("input[data-k]").forEach(x=>x.checked=false);save()}};
document.getElementById("copy").onclick=async e=>{{
  const[n,b]=picked();const L=["【旧版本成片清理 · 确认结果】",`共勾选删除 ${{n}} 个本地文件，${{(b/1e9).toFixed(2)}} GB（均已备份到 Google Drive「OpenMontage备份/renders旧版本/」）。`,""];
  D.forEach((d,i)=>{{const un=document.querySelector(`input[data-k='${{i}}:un']`),rf=document.querySelector(`input[data-k='${{i}}:rf']`),t=document.querySelector(`textarea[data-n='${{i}}']`).value.trim();
    const parts=[];if(d.un.length)parts.push(`未被引用的 ${{d.un.length}} 个：${{un&&un.checked?"删除":"保留"}}`);if(d.rf.length)parts.push(`被引用过的 ${{d.rf.length}} 个：${{rf&&rf.checked?"删除":"保留"}}`);
    if((un&&un.checked)||(rf&&rf.checked)||t)L.push(`- ${{d.pid}}：${{parts.join("；")}}${{t?"。备注："+t:""}}`)}});
  const kept=D.filter((d,i)=>!document.querySelector(`input[data-k='${{i}}:un']`)?.checked&&!document.querySelector(`input[data-k='${{i}}:rf']`)?.checked&&!document.querySelector(`textarea[data-n='${{i}}']`).value.trim()).length;
  L.push("",`其余 ${{kept}} 个项目：全部保留，不删。`);const note=document.getElementById("note").value.trim();if(note)L.push("","总留言："+note);
  const txt=L.join("\\n");try{{await navigator.clipboard.writeText(txt)}}catch(_){{const a=document.createElement("textarea");a.value=txt;document.body.appendChild(a);a.select();document.execCommand("copy");a.remove()}}
  e.target.textContent="已复制";}};
load();stat();
</script></html>'''
open(out, "w").write(page)
print(out)
