"""库存优化第五轮：字母系列 81 条封面墙＋四条重做的元音片。"""
import html, shutil, subprocess, json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
src = (Path(__file__).parent / 'build_opt1224c_page.py').read_text(); W = Path(__file__).resolve().parent.parent / 'projects/_review/opt1224'; e = html.escape
V = {v['id']: v for v in json.load(open('/private/tmp/claude-501/s/511229673480/scratchpad/videos.json'))}
T = Path('/Users/zhenyusong/projects/confirm_tools/template.html').read_text(); js = T[T.index('<script>'):].replace(":v1'", ":opt1224g'"); assert 'opt1224g' in js
css = src[src.index('<style>'):src.index('</style>')].replace('{{', '{').replace('}}', '}') + '.w{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:16px 12px;margin:14px 0}.w video{width:100%}.w figcaption{font-size:14px;line-height:1.4}main{max-width:1120px!important}</style>'
rad = lambda n, o: ''.join(f'<label><input type="radio" name="{n}" value="{k}"> {k}. {x}</label>' for k, x in enumerate(o, 1)) + f'<textarea data-k="{n}" rows="2" placeholder="留言（可不填）"></textarea>'
def poster(a): subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-i', str(W / f'{a}.mp4'), '-frames:v', '1', '-vf', 'scale=360:-1', '-q:v', '3', str(W / f'{a}_poster.jpg')], check=True)
G = [('写会', range(1208, 1251)), ('分清', range(1255, 1269)), ('拼音', range(1271, 1295))]; VO = [(117, '好、有、年、颜色'), (582, '猪、蛇、螃蟹、看'), (583, '点钟、大、世界、笨'), (584, '鸡、火、木头、去')]
P = json.load(open(W / 'copy_proposals.json'))
with ThreadPoolExecutor(6) as t: list(t.map(poster, [i for _, r in G for i in r] + [i for i, _ in VO]))
b = '<section><h2>四条元音片：整条重做</h2><p>画面和旁白都是新的。每条一个元音、四个词，讲错的口型已改对，片尾不再念「app」。</p></section>'
for i, ws in VO:
    b += f'<section data-t="元音片 {e(P[str(i)]["title"])}（#{i}）"><h2>{e(P[str(i)]["title"])} <small>#{i}</small></h2><p>教的词：{ws}</p><div class="v"><figure><video src="{i}.mp4" poster="{i}_poster.jpg" controls preload="none"></video><figcaption>新版</figcaption></figure><figure><video src="old_{i}.mp4" controls preload="none" poster="old_{i}_poster.jpg"></video><figcaption>旧版</figcaption></figure></div>{rad(f"v{i}", ["（推荐）通过，换进库", "要改"])}</section>'
for n, r in G:
    b += f'<section data-t="{n}系列 {len(r)} 条"><h2>{n}系列：{len(r)} 条</h2><p>照样片做的新封面和新开头，点一张就能播。</p><div class="w">' + ''.join(f'<figure><video src="{i}.mp4" poster="{i}_poster.jpg" controls preload="none"></video><figcaption>{e(V[i]["title"])}<br>#{i}</figcaption></figure>' for i in r) + f'</div>{rad("g" + str(r[0]), ["（推荐）全部通过，换进库", "个别要改（留言写编号），其余换进库", "都先不换"])}</section>'
(W / 'review5.html').write_text(f'<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>库存优化第五轮</title>\n{css}\n<body><main><h1>库存优化第五轮</h1><p>一共 7 个选择。三条字母样片你已通过，不再重复审。</p>{b}<section><h2>总留言</h2><textarea data-k="all" rows="3"></textarea><p><button id="c">复制结果</button></p></section></main>{js}')
