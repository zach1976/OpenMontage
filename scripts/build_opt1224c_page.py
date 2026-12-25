"""库存优化第三轮样片审片页。"""
import html, json, shutil, subprocess
from pathlib import Path
W = Path(__file__).resolve().parent.parent / 'projects/_review/opt1224'; e = html.escape
V = {v['id']: v for v in json.load(open('/private/tmp/claude-501/s/511229673480/scratchpad/videos.json'))}
T = Path('/Users/zhenyusong/projects/confirm_tools/template.html').read_text(); js = T[T.index('<script>'):].replace(":v1'", ":opt1224c'"); assert 'opt1224c' in js
rad = lambda n, o: ''.join(f'<label><input type="radio" name="{n}" value="{k}"> {k}. {x}</label>' for k, x in enumerate(o, 1)) + f'<textarea data-k="{n}" rows="1" placeholder="留言（可不填）"></textarea>'
b = ''
for i, k, t, d, more in ((681, '高频词', '一个看字泰国人用12种', '换亮底。12 条用法各配一张图，底下四格随进度翻开。', '同类还有 10 条'), (592, '禅意', '撑不下去的时候听这句泰语', '从全黑换成日出、绿叶、海滩。圆圈跟着呼吸一张一合。', '同类还有 4 条'), (502, '谚语', '竹篮打水一场空泰国人竟然这样说', '用「一锅辣酱倒进河」的实景讲字面意思，每个词配图。', '同类还有 2 条')):
    if not (W / f'old_{i}.mp4').exists(): shutil.copy2(V[i]['file_path'], W / f'old_{i}.mp4')
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-i', str(W / f'{i}.mp4'), '-frames:v', '1', '-vf', 'scale=540:-1', '-q:v', '3', str(W / f'{i}_poster.jpg')], check=True)
    b += f'<section data-t="{k}样片 {e(t)}（#{i}）"><h2>{k}：{e(t)} <small>#{i}</small></h2><p>{d}{more}，通过后照这个样子做，做完再给你审。</p><div class="v"><figure><video src="{i}.mp4" poster="{i}_poster.jpg" controls preload="none"></video><figcaption>新版</figcaption></figure><figure><video src="old_{i}.mp4" controls preload="metadata"></video><figcaption>旧版</figcaption></figure></div>{rad(f"v{i}", ["（推荐）通过：换进库，同类照做", "这条通过，同类先不做", "要改"])}</section>'
b += f'<section data-t="四条元音片（#117 #582 #583 #584）"><h2>四条元音片怎么处理？</h2><p>《泰语的好和年都靠这个音》《泰语的猪蛇螃蟹押一个韵》《泰语说几点钟先发这个音》《泰语的鸡和火都带爱的音》。</p><p>四条片尾都念了「学泰文字母 app」，有导流风险。后三条还把元音的口型讲成了辅音的发法，讲错了。</p><p>可以点开听第 15 秒和最后 5 秒：</p><video class="s" src="old_582.mp4" controls preload="metadata"></video>{rad("vowel", ["（推荐）先停发，旁白改对后重做再给你审", "停发，不再做", "照旧发"])}</section>'
if not (W / 'old_582.mp4').exists(): shutil.copy2(V[582]['file_path'], W / 'old_582.mp4')
(W / 'review3.html').write_text(f'''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>库存优化第三轮 样片</title>
<style>body{{margin:0;font:17px/1.6 -apple-system,"PingFang SC",sans-serif;color:#1f2933}}main{{max-width:820px;margin:auto;padding:32px 20px}}h1{{font-size:34px;line-height:1.25;margin:0 0 8px}}h2{{font-size:23px;line-height:1.4;margin:0 0 6px}}small{{color:#5b6773;font-weight:400}}section{{border-top:1px solid #d9dee4;padding:26px 0}}.v{{display:flex;gap:24px;flex-wrap:wrap;margin:14px 0}}figure{{margin:0}}figcaption{{text-align:center}}video{{width:320px;max-width:100%;aspect-ratio:9/16;background:#000;border-radius:8px}}video.s{{width:220px}}label{{display:block;padding:4px 0}}textarea{{box-sizing:border-box;width:100%;font:inherit;padding:8px;border:1px solid #8a96a3;border-radius:8px}}button{{font:inherit;padding:8px 20px}}</style>
<body><main><h1>库存优化第三轮：三条样片</h1><p>声音和旧版相同，只换了画面。</p>{b}<section><h2>总留言</h2><textarea data-k="all" rows="3"></textarea><p><button id="c">复制结果</button></p></section></main>{js}''')
