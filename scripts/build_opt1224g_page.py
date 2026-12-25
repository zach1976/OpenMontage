"""库存优化第七轮：14 条（816 拆两条，共 15 支）新旧并排。"""
import html, subprocess, json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
src = (Path(__file__).parent / 'build_opt1224c_page.py').read_text(); W = Path(__file__).resolve().parent.parent / 'projects/_review/opt1224'; e = html.escape
V = {v['id']: v for v in json.load(open('/private/tmp/claude-501/s/511229673480/scratchpad/live.json'))}
T = Path('/Users/zhenyusong/projects/confirm_tools/template.html').read_text(); js = T[T.index('<script>'):].replace(":v1'", ":opt1224r7'"); assert 'opt1224r7' in js
css = src[src.index('<style>'):src.index('</style>')].replace('{{', '{').replace('}}', '}') + 'pre{white-space:pre-wrap;font:15px/1.6 inherit;background:#f4f6f8;border-radius:8px;padding:10px 14px}main{max-width:1120px!important}</style>'
rad = lambda n, o: ''.join(f'<label><input type="radio" name="{n}" value="{k}"> {k}. {x}</label>' for k, x in enumerate(o, 1)) + f'<textarea data-k="{n}" rows="2" placeholder="留言（可不填）"></textarea>'
D = lambda f: float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)]))
def poster(a): subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-i', str(W / f'{a}.mp4'), '-frames:v', '1', '-vf', 'scale=360:-1', '-q:v', '3', str(W / f'{a}_poster.jpg')], check=True)
def old(i): subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-i', V[i]['file_path'], '-c', 'copy', '-movflags', '+faststart', str(W / f'old_{i}.mp4')], check=True); poster(f'old_{i}')
I = [719, 736, 1138, 825, 750, 1093, 1094, 1099, 877, 878, 1039]; S = [1054, 1055]; C = json.load(open(W / 'copy816.json'))
with ThreadPoolExecutor(4) as t: list(t.map(poster, [*I, *S, '816a', '816b'])); list(t.map(old, [*I, *S, 816]))
fig = lambda a, c: f'<figure><video src="{a}.mp4" poster="{a}_poster.jpg" controls preload="none"></video><figcaption>{c} · {D(W / f"{a}.mp4"):.0f} 秒</figcaption></figure>'
NOTE = {825: '标题里的「第3期」不合规则，通过后标题改成「泰国情侣吵架后怎么和好」。', 750: '旧片用的歌手现场视频，原件已经不在了，也没留下地址，所以没能像方案里说的保留，改成每句配一张实景图。', 736: '每个词把不发音的字母变灰、圈出来。', 719: '用方糖多少来表示「多」和「少」。'}
sec = lambda i, vids, note, o: f'<section data-t="{e(V[i]["title"])}（#{i}）"><h2>{e(V[i]["title"])} <small>#{i}</small></h2>' + (f'<p>{note}</p>' if note else '') + f'<div class="v">{vids}</div>{rad(f"v{i}", o)}</section>'
O = ['（推荐）通过，换进库', '要改', '用旧版']
b = '<section><h2>一、只改画面，11 条</h2><p>声音没动，片尾多余的字都去掉了。</p></section>' + ''.join(sec(i, fig(i, '新版') + fig(f'old_{i}', '旧版'), NOTE.get(i), O) for i in I)
b += '<section><h2>二、火锅招牌两条，剪短</h2><p>删掉每个词讲解后的那遍重复跟读，再把句子之间的长停顿收短，才压到 90 秒以内。讲解一个字没删，结尾对着整张海报再读一遍也还在。</p></section>' + ''.join(sec(i, fig(i, '新版') + fig(f'old_{i}', '旧版'), '', O) for i in S)
cp = ''.join(f'<p><b>{k}</b></p><pre>{e(C[x])}</pre>' for k, x in (('上条的标题和文案', '816a'), ('下条的标题和文案', '816b')))
b += '<section><h2>三、真心相合，拆成两条</h2></section>' + sec(816, fig('816a', '上条') + fig('816b', '下条') + fig('old_816', '旧版'), '每条讲两句歌词，逐词讲全，最后原速跟唱。原来的慢速合唱是四句连着的，拆开后去掉了。上条替换原来的 #816，下条作为新视频入库。', ['（推荐）两条都通过，按上面的文案入库', '要改', '用旧版，不拆']).replace('</div><label>', f'</div>{cp}<label>', 1)
(W / 'review7.html').write_text(f'<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>库存优化第七轮</title>\n{css}\n<body><main><h1>库存优化第七轮</h1><p>最后 14 条，新版旧版并排。这轮通过后，这批库存就都优化完了。</p>{b}<section><h2>总留言</h2><textarea data-k="all" rows="3"></textarea><p><button id="c">复制结果</button></p></section></main>{js}')
