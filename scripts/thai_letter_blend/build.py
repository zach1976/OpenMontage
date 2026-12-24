#!/usr/bin/env python3
"""「每天用字母拼一个音」一集：build.py <id>（零费用；中文 edge-tts 晓晓，泰语用 app 现成录音）"""
import hashlib, json, subprocess, sys, time
from pathlib import Path
import numpy as np, soundfile as sf
HERE = Path(__file__).resolve().parent; R = HERE.parent.parent; H = Path.home()/'projects'; sys.path.insert(0, str(HERE))
from blends import BLENDS, ORDER, PARTS
key = sys.argv[1]; E = BLENDS[key]; no = ORDER.index(key); ALF = H/'AlphabetLearningFramework/assets/data/languages/thai'
CH = {x['id']: x for x in json.loads((ALF/'characters.json').read_text())}; ST = json.loads((ALF/'strokes.json').read_text())['strokes']
pid = f'thai-letter-blend-{no+1:02d}-{key}'; P = R/'projects'/pid; C = P/'composition'; U = C/'public'; A = P/'artifacts'; V = P/'assets/audio'
for d in (U, A, V, P/'renders'): d.mkdir(parents=True, exist_ok=True)
run = lambda *a: subprocess.run([str(x) for x in a], check=True, capture_output=True, timeout=120)
TRIM = 'silenceremove=start_periods=1:start_threshold=-50dB:detection=peak,areverse,silenceremove=start_periods=1:start_silence=0.05:start_threshold=-50dB:detection=peak,areverse,loudnorm=I=-16:TP=-1.5:LRA=11'
APP = H/'learn_thai/assets/audio'
def part(src, last):   # 字母名录音按静音切段：辅音取第一段（ปอ），元音取最后一段（อู）
    y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(src), '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
    n = 960; e = 20*np.log10(np.sqrt((y[:len(y)//n*n].reshape(-1, n)**2).mean(1))+1e-6) > -50; on = np.flatnonzero(e); seg = np.split(on, np.flatnonzero(np.diff(on) > 3)+1)
    cut = dict(fo_fan=.62, mo_ma=.50, so_suea=.635, do_dek=.50, bo_baimai=.53).get(Path(src).stem)   # 两个音节连着的，切点按频谱量过
    if cut: z = y[int(seg[0][0]*n):int(cut*48000)].copy(); z[-1440:] *= np.linspace(1, 0, 1440); return z
    assert len(seg) == 2, (src, [len(q) for q in seg]); q = seg[-1 if last else 0]; return y[max(0, q[0]-1)*n:(q[-1]+2)*n]
def voice(l, x):   # zh＝晓晓；th 一律 app 现成录音（同一个 AI 声音）
    h = hashlib.md5((l+x).encode()).hexdigest()[:10]; raw, f = V/f'{l}_{h}.mp3', V/f'{l}_{h}.wav'
    if f.exists(): return f
    if l == 'zh':
        tmp = raw.with_suffix('.part.mp3')
        for i in range(5):
            if raw.exists() and raw.stat().st_size > 1000: break
            try: run('edge-tts', '--voice', 'zh-CN-XiaoxiaoNeural', '--rate=+8%', '--text', x, '--write-media', tmp); assert tmp.stat().st_size > 1000; tmp.rename(raw)
            except (subprocess.SubprocessError, AssertionError): time.sleep(4+4*i)
    elif x == CH[E['cons']]['character']+'อ': raw = raw.with_suffix('.raw.wav'); sf.write(raw, part(APP/f"{E['cons']}.mp3", False), 48000)
    elif x == CH[E['vowel']]['character'] and 'ai_mai' in E['vowel']: raw = APP/(CH[E['vowel']]['soundAudioKey']+'.mp3')   # 这两个的字母名是「ไอ ไม้มลาย」全名，只要音就用 sounds/
    elif x == CH[E['vowel']]['character']: raw = raw.with_suffix('.raw.wav'); sf.write(raw, part(APP/f"{E['vowel']}.mp3", True), 48000)
    else: n = hashlib.md5(x.encode()).hexdigest()[:12]+'_word.mp3'; raw = APP/n if (APP/n).exists() else H/'AlphabetLearningFramework/apps/thai/assets/audio/thai/words'/n; assert raw.exists(), x
    run('ffmpeg', '-y', '-i', raw, '-af', TRIM, '-ar', 48000, '-ac', 1, f.with_suffix('.part.wav')); f.with_suffix('.part.wav').rename(f); return f
SAY = [(sc, l, CH[E['cons']]['character']+'อ' if x == 'C' else CH[E['vowel']]['character'] if x == 'V' else x, g, k) for sc, l, x, g, k in E['say']]
if '--voice' in sys.argv: [voice(l, x) for _, l, x, _, _ in SAY]; print('旁白好', key); sys.exit()
rows, t = [], .25
for sc, l, x, g, k in SAY:
    f = voice(l, x); d = sf.info(f).duration; rows.append(dict(sc=sc, l=l, x=x, s=round(t, 3), e=round(t+d, 3), k=k, f=f.name)); t += d+g
END = round(t, 2); sid = list(dict.fromkeys(r['sc'] for r in rows)); cut = [0]+[round(next(r['s'] for r in rows if r['sc'] == i)-.15, 3) for i in sid[1:]]+[END]
NAME = dict(hook='封面', a='第一块', b='第二块', join='放哪里', blend='拼起来', mean='跟读', swap='换一块', app='手机上写', outro='片尾')
scenes = [dict(id=i, s=cut[k], e=cut[k+1], start=cut[k], end=cut[k+1], label=NAME[i]) for k, i in enumerate(sid)]; S = {s['id']: s for s in scenes}; T = {r['k']: r for r in rows}
# 音轨：八音盒垫乐；积木相碰的「嗒」
SR = 48000; N = int(END*SR); vo, fx, bed = np.zeros(N), np.zeros(N), np.zeros(N); tt = lambda d: np.arange(int(d*SR))/SR
def put(B, y, at, g=1.): i = max(0, int(at*SR)); y = y[:max(0, N-i)]; B[i:i+len(y)] += y*g
for r in rows: put(vo, sf.read(V/r['f'])[0], r['s'])
def box(f, d=1.1): t = tt(d); return (np.sin(2*np.pi*f*t)+.5*np.sin(2*np.pi*2.76*f*t)*np.exp(-t*9)+.2*np.sin(2*np.pi*5.4*f*t)*np.exp(-t*18))*np.exp(-t*4)*np.minimum(1, t/.002)
SC = [x*2**([0, -3, 2, 4, -1][no % 5]/12) for x in (392, 440, 493.88, 587.33, 659.25, 783.99)]; Q = [0, 3, 4, 3, 5, 4, 3, 1, 2, 3, 1, 0, None, 1, 0, None]; bt = .28
for k in range(int(END/bt)):
    if Q[k % 16] is not None: put(bed, box(SC[Q[k % 16]]), k*bt, .45)
    if k % 4 == 0: put(bed, box(SC[[0, 4, 1, 3][k//8 % 4]]/4, 1.6), k*bt, .7)
bed *= 10**(-13.8/20)/np.sqrt((bed**2).mean())*.10; bed *= np.minimum(1, (END-np.arange(N)/SR)/1.5)
def clack(): t = tt(.12); return (np.sin(2*np.pi*620*t)+.7*np.sin(2*np.pi*1430*t))*np.exp(-t*55)
for k in ('a', 'b'): put(fx, clack(), T[k]['s']+.1, .22)
put(fx, clack(), T['join']['e']+.05, .3); put(fx, clack(), T['r3']['s']-.05, .3); [put(fx, clack(), T[k]['s']+.45, .22) for k in ('s1', 's2') if k in T]
if 'fin' in T: put(fx, clack(), T['fin']['s']+.75, .3)
ding = box(1046, 1)+box(1568, 1); [put(fx, ding, T[k]['s'], .05) for k in ('mean', 's1z', 's2w') if k in T]
tk = clack()*.5; [put(fx, tk, x+.15+k*.4, .14) for x, y in (((T['s2']['e'], T['s2w']['s']),) if 's2' in T else ()) for k in range(int((y-x)/.4))]
rj = R/f"projects/_shared/thai_letters/rec/{E['vowel']}.json"; rj = rj if rj.exists() or '--draft' not in sys.argv else rj.with_name('sara_uu.json'); meta = json.loads(rj.read_text()); a = S['app']['s']; D = S['app']['e']-a
rate = max(1., (meta['score']-meta['draw']+.4)/(D-2)); at = a+(meta['score']-meta['draw']+.4)/rate; put(fx, ding, at, .06)
mix = vo+bed+fx; mix /= max(1, np.abs(mix).max()/.89); sf.write(V/'mix.wav', mix, SR); run('ffmpeg', '-y', '-i', V/'mix.wav', '-af', 'loudnorm=I=-15:TP=-1.5:LRA=9', '-ar', 48000, '-b:a', '192k', U/'mix.mp3')
W = lambda n, d: (A/n).write_text(json.dumps(d, ensure_ascii=False, indent=1)); g = lambda i: dict(id=i, ch=CH[i]['character'], path=ST[i]['canvasPaths']); fin = lambda f: None if not f else dict(slot='above', text=f[5:]) if f.startswith('tone') else dict(slot='final', path=ST[f]['canvasPaths'])
TL = [dict(id=s['id'], label=s['label'], thai='', start=s['s'], end=s['e'], title=s['label'], sub='', text='\n'.join(r['x'] for r in rows if r['sc'] == s['id']), credit='') for s in scenes]
props = dict(id=key, total=END, totalSeconds=END, frames=round(END*30), cons=g(E['cons']), vowel=g(E['vowel']), parts=[dict(slot=sl, path=ST[E['vowel']]['canvasPaths'] if ix is None else [ST[E['vowel']]['canvasPaths'][q] for q in ix]) for sl, ix in PARTS[E['vowel']]], final=fin(E['final']), mouth=E['mouth'], variant=no % 2, word=E['word'], zh=E['zh'], pic=E['pic'], name=E['name'], where=E['where'], pal=E['pal'], swaps=[dict(s, g=g(s['cons']), fg=fin(s.get('final', E['final']))) for s in E['swaps']],
  scenes=scenes, rows=[{k: r[k] for k in ('sc', 'l', 'x', 's', 'e', 'k')} for r in rows], rec=dict(from_=max(0, meta['draw']-.4), rate=round(rate, 3), scoreAt=round(at, 2), score=meta['value']), poster=dict(t1=E['cover'][0], t2=E['cover'][1]), outro=dict(line='学习泰语，从', brand='学泰语字母', tail='开始'), review_timeline=TL)
(C/'props.json').write_text(json.dumps(props, ensure_ascii=False, indent=1))
W('script.json', dict(version='1.0', title=E['title'], total_duration_seconds=END, sections=[dict(id=x['id'], label=x['label'], text=x['text'], start_seconds=x['start'], end_seconds=x['end'], speaker_directions='中文晓晓；泰语 AI 合成', enhancement_cues=[]) for x in TL], metadata={}))
c, v = CH[E['cons']], CH[E['vowel']]; tg = '#泰语 #学泰语 #泰语字母 #泰语入门 #学泰语字母'
body = f"{c['character']} 加 {v['character']}" + ('' if not E['final'] else '，再加声调符号' if E['final'].startswith('tone') else f"，再加 {CH[E['final']]['character']}") + f"，拼出 {E['word']}，意思是{E['zh']}。" + ('\n换一块再拼：' + '，'.join(f"{s['word']}（{s['zh']}）" for s in E['swaps']) + '。' if E['swaps'] else '') + '\n认识字母，就能自己拼出词来。\n\n插画和配音由AI生成。'
W('publish.json', dict(series_id=3, series_name='学泰语字母', sub_series='每天用字母拼一个音', slug='thai_letter_blend_'+key, title=E['title'], publish_copy=f"{E['title']}\n{body}\n\n{tg}", wechat_copy=f"{E['title']} {tg}", idea_notes=f"每天用字母拼一个音 · {E['word']}", credits='笔顺、泰语录音与部分插画：学泰语字母 app 自有素材；部分小图：Microsoft Fluent Emoji（MIT 许可）；其余插画、垫乐与音效为代码绘制合成', ai_generated=True))
print(pid, END, [(s['id'], round(s['e']-s['s'], 1)) for s in scenes], '录屏倍速', round(rate, 2))
