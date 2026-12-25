"""库存优化第六轮：字母系列 81 条封面墙＋四条重做的元音片。"""
import html, shutil, subprocess, json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
src = (Path(__file__).parent / 'build_opt1224c_page.py').read_text(); W = Path(__file__).resolve().parent.parent / 'projects/_review/opt1224'; e = html.escape
V = {v['id']: v for v in json.load(open('/private/tmp/claude-501/s/511229673480/scratchpad/live.json'))}
T = Path('/Users/zhenyusong/projects/confirm_tools/template.html').read_text(); js = T[T.index('<script>'):].replace(":v1'", ":opt1224h'"); assert 'opt1224h' in js
css = src[src.index('<style>'):src.index('</style>')].replace('{{', '{').replace('}}', '}') + '.w{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:16px 12px;margin:14px 0}.w video{width:100%}.w figcaption{font-size:14px;line-height:1.4}main{max-width:1120px!important}</style>'
rad = lambda n, o: ''.join(f'<label><input type="radio" name="{n}" value="{k}"> {k}. {x}</label>' for k, x in enumerate(o, 1)) + f'<textarea data-k="{n}" rows="2" placeholder="留言（可不填）"></textarea>'
def poster(a): subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-i', str(W / f'{a}.mp4'), '-frames:v', '1', '-vf', 'scale=360:-1', '-q:v', '3', str(W / f'{a}_poster.jpg')], check=True)
HF = [684, 685, 686, 688, 689, 690, 691, 692, 989, 990]; ZN = [591, 622, 637, 588, 503, 505]
def old(i): subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-i', V[i]['file_path'], '-c', 'copy', '-movflags', '+faststart', str(W / f'old_{i}.mp4')], check=True); poster(f'old_{i}')
with ThreadPoolExecutor(6) as t: list(t.map(poster, HF + ZN)); list(t.map(old, HF + ZN))
NOTE = {688: '旧片有两组小标题贴反了（「走·出发」下面是去吃、去买），新版画面和旁白都已改对。'}
b = ''
for h, I in (('高频词 10 条', HF), ('禅意与谚语 6 条', ZN)):
    b += f'<section><h2>{h}</h2><p>画面全部重做，声音没动（注明的除外）。</p></section>'
    for i in I: b += f'<section data-t="{e(V[i]["title"])}（#{i}）"><h2>{e(V[i]["title"])} <small>#{i}</small></h2>' + (f'<p>{NOTE[i]}</p>' if i in NOTE else '') + f'<div class="v"><figure><video src="{i}.mp4" poster="{i}_poster.jpg" controls preload="none"></video><figcaption>新版</figcaption></figure><figure><video src="old_{i}.mp4" poster="old_{i}_poster.jpg" controls preload="none"></video><figcaption>旧版</figcaption></figure></div>{rad(f"v{i}", ["（推荐）通过，换进库", "要改", "用旧版"])}</section>'
(W / 'review6.html').write_text(f'<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>库存优化第六轮</title>\n{css}\n<body><main><h1>库存优化第六轮</h1><p>一共 16 条，新版旧版并排。这批做完，缺图的片子就都补齐了。</p>{b}<section><h2>总留言</h2><textarea data-k="all" rows="3"></textarea><p><button id="c">复制结果</button></p></section></main>{js}')
