#!/usr/bin/env python3
"""「每天分清两个泰语字母」一集：build.py <a-b> [--draft]（零费用；旁白 edge-tts，字母名与单词用 app 现成 AI 录音）"""
import hashlib, json, subprocess, sys, time
from pathlib import Path
import numpy as np, soundfile as sf
HERE = Path(__file__).resolve().parent; R = HERE.parent.parent; H = Path.home()/'projects'; sys.path.insert(0, str(HERE))
from pairs import PAIRS, ORDER
key = sys.argv[1]; E = PAIRS[key]; ids = key.split('-'); no = ORDER.index(key); ALF = H/'AlphabetLearningFramework/assets/data/languages/thai'
CH = {x['id']: x for x in json.loads((ALF/'characters.json').read_text())}; ST = json.loads((ALF/'strokes.json').read_text())['strokes']
pid = f"thai-letter-pair-{no+1:02d}-{key.replace('_', '')}"; P = R/'projects'/pid; C = P/'composition'; U = C/'public'; A = P/'artifacts'; V = P/'assets/audio'
for d in (U, A, V, P/'renders'): d.mkdir(parents=True, exist_ok=True)
run = lambda *a: subprocess.run([str(x) for x in a], check=True, capture_output=True, timeout=120)
TRIM = 'silenceremove=start_periods=1:start_threshold=-50dB:detection=peak,areverse,silenceremove=start_periods=1:start_silence=0.05:start_threshold=-50dB:detection=peak,areverse,loudnorm=I=-16:TP=-1.5:LRA=11'
a, b = E['zh']; q0, q1 = QZ = [[1, 0], [0, 1]][no % 2]; o = E['word']['of']; w = E['word']
SAY = [('hook', 'zh', E['hook'], .3), ('guess', 'zh', ['先自己认一认。', '先别急，自己猜一猜。', '给你两秒，猜猜看。'][no % 3], 2.0),
 ('meet', 'zh', f'左边，是{a}。', .12), ('meet', 'n0', ids[0], .35), ('meet', 'zh', f'右边，是{b}。', .12), ('meet', 'n1', ids[1], .45),
 ('diff', 'zh', f"差别，就在{E['part']}。", .3), ('diff', 'zh', E['diff'][0], .35), ('diff', 'zh', E['diff'][1], .6),
 ('write', 'zh', '两个都写一遍。'+E['write'][0], .5), ('write', 'zh', E['write'][1], .7),
 ('quiz', 'zh', '现在考你，这是谁？', 1.5), ('quiz', f'n{q0}', ids[q0], .45), ('quiz', 'zh', '这个呢？', 1.4), ('quiz', f'n{q1}', ids[q1], .5),
 ('word', 'zh', w.get('ask', '这个词，开头是谁？'), 1.5), ('word', 'zh', f'是{E["zh"][o]}。', .2), ('word', 'word', w['th'], .25), ('word', 'zh', f"意思是{w['zh']}。", .5),
 ('app', 'zh', ['在手机上练。选错了，会再考你一次。', '分不清，就在手机上多练几题。', '在手机上做题，选错的，会再考一遍。'][no % 3], 1.6), ('outro', 'zh', '学习泰语，从学泰语字母开始。', 1.6)]
def voice(l, x):
    if l in ('n0', 'n1'): raw = H/f'learn_thai/assets/audio/{x}.mp3'
    elif l == 'word': raw = H/'learn_thai/assets/audio'/(hashlib.md5(x.encode()).hexdigest()[:12]+'_word.mp3')
    else:
        raw = V/(hashlib.md5(x.encode()).hexdigest()[:10]+'.mp3')
        for i in range(5):
            if raw.exists() and raw.stat().st_size > 1000: break
            try: run('edge-tts', '--voice', 'zh-CN-XiaoxiaoNeural', '--rate=+8%', '--text', x, '--write-media', raw)
            except subprocess.SubprocessError: time.sleep(4+4*i)
    f = V/f'{l}_{raw.stem}.wav'
    if not f.exists(): run('ffmpeg', '-y', '-i', raw, '-af', TRIM, '-ar', 48000, '-ac', 1, f)
    return f
rows, t = [], .25
for sc, l, x, g in SAY:
    f = voice(l, x); d = sf.info(f).duration; rows.append(dict(sc=sc, l=l, x=x if l in ('zh', 'word') else CH[x]['ttsText'], s=round(t, 3), e=round(t+d, 3), f=f.name)); t += d+g
END = round(t, 2); sid = list(dict.fromkeys(r['sc'] for r in rows)); cut = [0]+[round(next(r['s'] for r in rows if r['sc'] == i)-.15, 3) for i in sid[1:]]+[END]
NAME = dict(hook='封面', guess='先认一认', meet='揭晓', diff='差在哪', write='各写一遍', quiz='考考你', word='放进词里', app='手机上练', outro='片尾')
scenes = [dict(id=i, s=cut[k], e=cut[k+1], start=cut[k], end=cut[k+1], label=NAME[i]) for k, i in enumerate(sid)]; S = {s['id']: s for s in scenes}
def sw(P):   # 笔画粗细：不把小圈糊死（同写会系列）
    m = .051
    for s in P:
        if len(s) < 50: continue
        q = np.array(s[:45]); z = q.max(0)-q.min(0)
        if np.hypot(*(np.array(s[40:68])-q[0]).T).min() < .03 and z.min() > .02: m = min(m, z.min()*.44)
    return round(float(m), 4)
L = [dict(id=i, ch=CH[i]['character'], word=CH[i]['exampleWord'], zh=z, path=ST[i]['canvasPaths'], bg=E['bg'][k], stripe=E['stripe'][k], main=E['main'][k], tag=E['tag'][k]) for k, (i, z) in enumerate(zip(ids, E['zh']))]
SW = min(sw(x['path']) for x in L)
# 差别在哪：共用比例、底边对齐后，各自离对方最远的那一处（相对底边中点的归一化坐标）
def norm(P): q = np.array([p for s in P for p in s]); return q-[(q[:, 0].min()+q[:, 0].max())/2, q[:, 1].max()]
nn = [norm(x['path']) for x in L]
def far(p, q): d = np.hypot(p[:, None, 0]-q[None, :, 0], p[:, None, 1]-q[None, :, 1]).min(1); i = d.argmax(); return p[np.hypot(*(p-p[i]).T) < .1].mean(0), d.max()
if E.get('focus') == 'loop': F = [n[:40].mean(0) for n in nn]   # 起笔的小圈
elif E.get('focus') == 'b': F = [far(nn[1], nn[0])[0]]*2
elif E.get('focus'): F = [np.array([n[:, 0].min()+np.ptp(n[:, 0])*E['focus'][0], n[:, 1].min()+np.ptp(n[:, 1])*E['focus'][1]]) for n in nn[1:]]*2
else: (f0, d0), (f1, d1) = far(nn[0], nn[1]), far(nn[1], nn[0]); F = [f1 if d0 < .6*d1 else f0, f0 if d1 < .6*d0 else f1]
# 音轨
SR = 48000; N = int(END*SR); vo, fx, bed = np.zeros(N), np.zeros(N), np.zeros(N); tt = lambda d: np.arange(int(d*SR))/SR
def put(B, y, at, g=1.): i = max(0, int(at*SR)); y = y[:max(0, N-i)]; B[i:i+len(y)] += y*g
for r in rows: put(vo, sf.read(V/r['f'])[0], r['s'])
def mar(f, d=.5): t = tt(d); return (np.sin(2*np.pi*f*t)+.3*np.sin(2*np.pi*3.93*f*t)*np.exp(-t*22))*np.exp(-t*9)*np.minimum(1, t/.003)   # 木琴：一问一答
K = 2**([0, 3, -2, 5, 2][no % 5]/12); SC = [K*x for x in (293.66, 349.23, 392, 440, 523.25, 587.33)]; Q = [0, 2, 3, None, 5, 3, 2, None, 1, 2, 4, None, 3, 2, 0, None]; bt = .24
for k in range(int(END/bt)):
    n = Q[k % 16]
    if n is not None: put(bed, mar(SC[n]*(2 if k//16 % 2 and k % 16 > 7 else 1)), k*bt, .5)
    if k % 4 == 0: put(bed, mar(SC[[0, 2, 1, 3][k//8 % 4]]/2, .9), k*bt, .8)
bed *= 10**(-13.8/20)/np.sqrt((bed**2).mean())*.10; bed *= np.minimum(1, (END-np.arange(N)/SR)/1.5)
tick = mar(1200, .12); ding = mar(1046, .9)+mar(1568, .9); by = lambda s: [r for r in rows if r['sc'] == s]
def count(x, y):
    for k in range(int((y-x)/.4)): put(fx, tick, x+.15+k*.4, .10)
count(by('guess')[0]['e'], S['guess']['e']); q = by('quiz'); wd = by('word')
for i, j in ((0, 1), (2, 3)): count(q[i]['e'], q[j]['s']-.1); put(fx, ding, q[j]['s']-.08, .07)
count(wd[0]['e'], wd[1]['s']-.1); put(fx, ding, wd[1]['s']-.08, .07)
for r in by('meet')[::2]: put(fx, ding, r['s'], .05)
rj = R/f'projects/_shared/thai_letters/quiz/{key}.json'
rec = json.loads(rj.read_text()) if rj.exists() else dict(dur=6, wrong=1, right=4) if '--draft' in sys.argv else sys.exit('缺录屏')
rec['rate'] = round(max(1., rec['dur']/(S['app']['e']-S['app']['s']-.1)), 3)
mix = vo+bed+fx; mix /= max(1, np.abs(mix).max()/.89); sf.write(V/'mix.wav', mix, SR); run('ffmpeg', '-y', '-i', V/'mix.wav', '-af', 'loudnorm=I=-15:TP=-1.5:LRA=9', '-ar', 48000, '-b:a', '192k', U/'mix.mp3')
W = lambda n, d: (A/n).write_text(json.dumps(d, ensure_ascii=False, indent=1))
TL = [dict(id=s['id'], label=s['label'], thai='', start=s['s'], end=s['e'], title=s['label'], sub='', text='\n'.join(r['x'] for r in rows if r['sc'] == s['id']), credit='') for s in scenes]
props = dict(id=key, pid=pid, total=END, totalSeconds=END, frames=round(END*30), L=L, sw=SW, part=E['part'], focus=[[round(float(v), 4) for v in f] for f in F], quiz=QZ, variant=no % 3, word=w, scenes=scenes, rows=[{k: r[k] for k in ('sc', 'l', 'x', 's', 'e')} for r in rows], rec=rec,
  pal=dict(ink='#2B1D10', main=E['main'][0], second='#2B1D10', pale='#EFE6D6'), poster=dict(t1=E['cover'][0], t2=E['cover'][1]), outro=dict(line='学习泰语，从', brand='学泰语字母', tail='开始'), review_timeline=TL)
(C/'props.json').write_text(json.dumps(props, ensure_ascii=False, indent=1))
W('script.json', dict(version='1.0', title=E['title'], total_duration_seconds=END, sections=[dict(id=x['id'], label=x['label'], text=x['text'], start_seconds=x['start'], end_seconds=x['end'], speaker_directions='晓晓；泰语为 app 现成 AI 录音', enhancement_cues=[]) for x in TL], metadata={}))
tg = '#泰语 #学泰语 #泰语字母 #泰语入门 #学泰语字母'; x, y = L
body = f"{x['ch']} 是{a}，{y['ch']} 是{b}。\n差别就在{E['part']}：{''.join(E['diff'])}\n{w['th']}（{w['zh']}），开头就是{E['zh'][o]}。\n\n插画和配音由AI生成。"
W('publish.json', dict(series_id=3, series_name='学泰语字母', sub_series='每天分清两个泰语字母', slug='thai_letter_pair_'+key.replace('-', '_'), title=E['title'], publish_copy=f"{E['title']}\n{body}\n\n{tg}", wechat_copy=f"{E['title']} {tg}", idea_notes=f"每天分清两个泰语字母 · {x['ch']} / {y['ch']}", credits='插画、字母录音、笔顺：学泰语字母 app 自有素材；垫乐与音效为代码合成', ai_generated=True))
print(pid, END, [(s['id'], round(s['e']-s['s'], 1)) for s in scenes], '录屏倍速', rec['rate'])
