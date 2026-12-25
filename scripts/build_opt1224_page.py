import html, json, shutil, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent; W = R / 'projects/_review/opt1224'; e = html.escape
V = {v['id']: v for v in json.load(open('/private/tmp/claude-501/s/511229673480/scratchpad/videos.json'))}
T = Path('/Users/zhenyusong/projects/confirm_tools/template.html').read_text(); js = T[T.index('<script>'):].replace(":v1'", ":opt1224a'")
js = js.replace("||'未选'", "||'未选'")
S = {924: '泰国海鲜', 901: '泰式按摩', 904: '五种没关系'}
def radio(n, opts): return ''.join(f'<label><input type="radio" name="{n}" value="{k}"> {k}. {o}</label>' for k, o in enumerate(opts, 1))
note = lambda k, t='留言（可不填）': f'<textarea data-k="{k}" rows="1" placeholder="{t}"></textarea>'
b = ''
for n, (i, t) in enumerate(S.items(), 1):
    if not (W / f'old_{i}.mp4').exists(): shutil.copy2(V[i]['file_path'], W / f'old_{i}.mp4')
    b += f'<section data-t="样片{n} {t}（#{i}）"><h2>样片{n}：{t}</h2><div class="v"><figure><video src="old_{i}.mp4" controls preload="metadata"></video><figcaption>旧版</figcaption></figure><figure><video src="{i}.mp4" controls preload="metadata"></video><figcaption><b>新版</b></figcaption></figure></div>' + radio(f's{i}', ['（推荐）通过', '要改，写在留言里', '不如旧版，保留旧版']) + note(f's{i}') + '</section>'
b += '<section data-t="其余旧模板片"><h2>其余 22 条同类词卡片，照这个样子做吗？</h2><p>旁白不动，只换画面。每条要出 3 张图，做完再给你审，这一步不会发布。</p>' + radio('rest', ['（推荐）照样片铺开', '先改样片，再定']) + note('rest') + '</section>'
b += '<section data-t="缺文件的 #467"><h2>#467《在越南迷路了这6句能问到路》怎么处理？</h2><p>本机没有这条的成片，内容和已经发布的 #466 相同。</p>' + radio('x467', ['（推荐）不再发，从待发里撤下。还需要在对话里说一句：「撤下 467」', '先留着']) + note('x467') + '</section>'
b += '<h1 class="h">29 条标题和文案</h1><p>文案只删了引导去主页、去评论区的句子，标题按改后的写。没选就算没定，不会动。</p><p><button type="button" id="all">29 条全选「用新的」</button></p>'
for i, c in json.load(open(W / 'copy_proposals.json')).items():
    same = c['title'] == c['old_title']
    b += f'<section class="c" data-t="标题文案 #{i}《{e(c["old_title"])}》→《{e(c["title"])}》"><p>#{i}　<s>{e(c["old_title"])}</s><br><b>{e(c["title"])}</b>{"（标题不变，只改文案）" if same else ""}</p><details><summary>看改后的文案</summary><pre>{e(c["copy"])}</pre></details>' + radio(f't{i}', ['用新的', '用旧的', '另起，写在留言里']) + note(f't{i}') + '</section>'
(W / 'review.html').write_text(f'''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>库存优化第一轮 审片</title>
<style>body{{margin:0;font:17px/1.6 -apple-system,"PingFang SC",sans-serif;color:#1f2933}}main{{max-width:900px;margin:auto;padding:32px 20px}}h1{{font-size:34px;line-height:1.25;margin:0 0 8px}}h1.h{{margin-top:56px}}h2{{font-size:23px;margin:0 0 10px}}section{{border-top:1px solid #d9dee4;padding:22px 0}}section.c{{padding:12px 0}}.c label{{display:inline-block;margin-right:18px}}.v{{display:flex;gap:20px;flex-wrap:wrap}}figure{{margin:0}}video{{width:300px;aspect-ratio:9/16;background:#000;border-radius:8px}}figcaption{{text-align:center}}label{{display:block;padding:4px 0}}textarea{{box-sizing:border-box;width:100%;font:inherit;padding:8px;border:1px solid #8a96a3;border-radius:8px}}button{{font:inherit;padding:8px 20px}}pre{{white-space:pre-wrap;font:15px/1.6 inherit;background:#f4f6f8;padding:12px;border-radius:8px}}s{{color:#5b6773}}</style>
<body><main><h1>库存优化第一轮</h1><p>先看三条样片的新旧对比，再定标题和文案。声音和旧版是同一条，只换了画面。</p>{b}
<section><h2>总留言</h2><textarea data-k="all" rows="3"></textarea><p><button id="c">复制结果</button></p></section></main>{js.replace("</script>", "document.getElementById('all').onclick=()=>{document.querySelectorAll('section.c input[value=\"1\"]').forEach(x=>x.checked=true);document.dispatchEvent(new Event('input'))};</script>")}''')
print('ok')
