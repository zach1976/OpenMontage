"""库存优化第二轮审片页：22 条词卡片 + #924 一字修正 + 3 条音量修正。只看新版，旧版点开才加载。"""
import html, json, shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from restyle_old_cards import JOBS
W = Path(__file__).resolve().parent.parent / 'projects/_review/opt1224'; e = html.escape
V = {v['id']: v for v in json.load(open('/private/tmp/claude-501/s/511229673480/scratchpad/videos.json'))}
tit = {int(k): v['title'] for k, v in json.load(open(W / 'copy_proposals.json')).items()}; tit[776] = '在泰国坐车先会这十个词'
X = {776: '开场白也重配了：原来说「路上出事故」，但教的都是坐车的词。标题一起改成《在泰国坐车先会这十个词》。', 915: '路牌重画了一套。', 916: '路牌重画了一套，警示牌改成泰国真实的黄色菱形。', 917: '路牌重画了一套。', 924: '上一轮你已通过，这次只改一处：หอย 的谐音从「海」改成「火伊」。', 782: '开场白提到「被虫咬」，正文没有教虫咬的词，封面只写了过敏。'}
for i in (760, 778, 779, 781, 782): X[i] = '谐音全部重写，旧的念不通。' + X.get(i, '')
T = Path('/Users/zhenyusong/projects/confirm_tools/template.html').read_text(); js = T[T.index('<script>'):].replace(":v1'", ":opt1224b'"); assert 'opt1224b' in js
ORDER = [i for i in JOBS if i not in (901, 904, 924)] + [924]; AUD = [871, 877, 878]; b = ''
def card(n, i, note):
    global b
    if not (W / f'old_{i}.mp4').exists(): shutil.copy2(V[i]['file_path'], W / f'old_{i}.mp4')
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-i', str(W / f'{i}.mp4'), '-frames:v', '1', '-vf', 'scale=540:-1', '-q:v', '3', str(W / f'{i}_poster.jpg')], check=True)
    t = tit.get(i, V[i]['title'])
    b += f'<section class="k" data-t="{n} {e(t)}（#{i}）"><h2>{n}. {e(t)} <small>#{i}</small></h2><video src="{i}.mp4" poster="{i}_poster.jpg" controls preload="none"></video><p>{e(note)}</p><details><summary>看旧版</summary><video src="old_{i}.mp4" controls preload="none"></video></details>' + ''.join(f'<label><input type="radio" name="v{i}" value="{k}"> {k}. {o}</label>' for k, o in ((1, '（推荐）通过，换进库'), (2, '要改'))) + f'<textarea data-k="v{i}" rows="1" placeholder="留言（可不填）"></textarea></section>'
for n, i in enumerate(ORDER, 1): card(n, i, X.get(i, ''))
b += '</div><h1 class="h">只调音量的 3 条</h1><p>画面没动，只把声音调到和其他片子一样大。</p><div class="g">'
for n, i in enumerate(AUD, len(ORDER) + 1): card(n, i, '')
(W / 'review2.html').write_text(f'''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>库存优化第二轮 审片</title>
<style>body{{margin:0;font:17px/1.6 -apple-system,"PingFang SC",sans-serif;color:#1f2933}}main{{max-width:1080px;margin:auto;padding:32px 20px}}h1{{font-size:34px;line-height:1.25;margin:0 0 8px}}h1.h{{margin-top:56px}}h2{{font-size:20px;line-height:1.4;margin:0 0 10px}}small{{color:#5b6773;font-weight:400}}.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:40px 28px;margin-top:28px}}video{{width:100%;aspect-ratio:9/16;background:#000;border-radius:8px}}label{{display:block;padding:4px 0}}textarea{{box-sizing:border-box;width:100%;font:inherit;padding:8px;border:1px solid #8a96a3;border-radius:8px}}button{{font:inherit;padding:8px 20px}}summary{{padding:4px 0;cursor:pointer}}</style>
<body><main><h1>库存优化第二轮</h1><p>照你通过的样片做的。除了标明的地方，声音都没动。通过的会替换库里的旧版，发布时间不变。</p><p><button type="button" id="all">全部选「通过」</button></p><div class="g">{b}</div>
<section><h2>总留言</h2><textarea data-k="all" rows="3"></textarea><p><button id="c">复制结果</button></p></section></main>{js.replace("</script>", "document.getElementById('all').onclick=()=>{document.querySelectorAll('section.k input[value=\"1\"]').forEach(x=>x.checked=true);document.dispatchEvent(new Event('input'))};</script>")}''')
print('ok', len(ORDER) + len(AUD))
