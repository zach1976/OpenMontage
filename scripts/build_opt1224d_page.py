"""库存优化第四轮：字母系列三条样片＋四条元音片＋缺图怎么办。"""
import html, shutil, subprocess, json
from pathlib import Path
src = (Path(__file__).parent / 'build_opt1224c_page.py').read_text(); W = Path(__file__).resolve().parent.parent / 'projects/_review/opt1224'; e = html.escape
V = {v['id']: v for v in json.load(open('/private/tmp/claude-501/s/511229673480/scratchpad/videos.json'))}
T = Path('/Users/zhenyusong/projects/confirm_tools/template.html').read_text(); js = T[T.index('<script>'):].replace(":v1'", ":opt1224f'"); assert 'opt1224f' in js
css = src[src.index('<style>'):src.index('</style>')].replace('{{', '{').replace('}}', '}') + '</style>'
rad = lambda n, o: ''.join(f'<label><input type="radio" name="{n}" value="{k}"> {k}. {x}</label>' for k, x in enumerate(o, 1)) + f'<textarea data-k="{n}" rows="1" placeholder="留言（可不填）"></textarea>'
def vid(i, new='新版'):
    if not (W / f'old_{i}.mp4').exists(): shutil.copy2(V[i]['file_path'], W / f'old_{i}.mp4')
    for a in (f'{i}', f'old_{i}'): subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-i', str(W / f'{a}.mp4'), '-frames:v', '1', '-vf', 'scale=540:-1', '-q:v', '3', str(W / f'{a}_poster.jpg')], check=True)
    return ''.join(f'<figure><video src="{a}.mp4" poster="{a}_poster.jpg" controls preload="none"></video><figcaption>{c}</figcaption></figure>' for a, c in ((f'{i}', new), (f'old_{i}', '旧版')))
b = '<section><h2>字母系列：三条样片</h2><p>只换了封面和开头约 3 秒，后面的教学画面和全部声音没动。</p></section>'
for i, k, n in ((1207, '写会', 44), (1254, '分清', 15), (1269, '拼音', 25)):
    b += f'<section data-t="{k}系列样片 {e(V[i]["title"])}（#{i}）"><h2>{k}：{e(V[i]["title"])} <small>#{i}</small></h2><p>通过后，这个系列 {n} 条都照这个样子做。</p><div class="v">{vid(i)}</div>{rad(f"v{i}", ["（推荐）通过，全系列照做", "要改"])}</section>'
b += '<section><h2>四条元音片</h2><p>补上了空白的开头，前 4.5 秒是新片头，后面没动。按你选的「照旧发」。</p></section>'
for i, t in ((117, '泰语的好和年都靠这个音'), (582, '泰语的猪蛇螃蟹押一个韵'), (583, '泰语说几点钟先发这个音'), (584, '泰语的鸡和火都带爱的音')):
    b += f'<section data-t="元音片 {t}（#{i}）"><h2>{t} <small>#{i}</small></h2><div class="v">{vid(i)}</div>{rad(f"v{i}", ["（推荐）通过，换进库", "要改"])}</section>'
b += f'<section data-t="还缺图的 16 条怎么出图"><h2>还有 16 条缺图，怎么出？</h2><p>高频词 10 条、禅意和谚语 6 条，共要 56 张图。Codex 每周额度已用到 88%，你要求留 10%，所以我停了。网页版 ChatGPT 出图是不是扣同一份额度，我不能确定。额度 12 月 30 日晚重置。这 16 条在库里照旧保留，不影响现在的排期。</p>{rad("img", ["（推荐）等 12 月 30 日额度重置后再出图", "现在就用 ChatGPT 网页接着出，额度用过 90% 也可以", "不等图，用现有的角色和图标做简单版"])}</section>'
(W / 'review4.html').write_text(f'<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>库存优化第四轮</title>\n{css}\n<body><main><h1>库存优化第四轮：字母系列和元音片</h1><p>一共 8 个选择。</p>{b}<section><h2>总留言</h2><textarea data-k="all" rows="3"></textarea><p><button id="c">复制结果</button></p></section></main>{js}')
