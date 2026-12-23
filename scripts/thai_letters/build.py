#!/usr/bin/env python3
"""「每天写会一个泰语字母」一集的完整构建（零费用）。用法：build.py ko_kai [--render]
旁白 edge-tts 晓晓；字母名用 app 现成录音（AI 合成）；笔顺用 app 的 strokes.json；录屏来自 record_writing.sh。"""
import hashlib, json, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np, soundfile as sf
HERE = Path(__file__).resolve().parent; R = HERE.parent.parent; H = Path.home()/'projects'
cid = sys.argv[1]; sys.path.insert(0, str(HERE)); import write_data as WD
no = WD.ORDER.index(cid)
def episode():
    if cid == 'ko_kai': return json.loads((HERE/'episodes.json').read_text())[cid]
    ch = next(x for x in json.loads((H/'AlphabetLearningFramework/assets/data/languages/thai/characters.json').read_text()) if x['id'] == cid)
    d = WD.D[cid]; wd = ch['exampleWord']; nm = ch['character']+'อ '+wd; zh = WD.ZH.get(cid) or d[1].replace('泰文的', '').replace('泰文', '')
    say = [['hook', 'zh', d[4], .35], ['name', 'zh', '它的名字叫', .12], ['name', 'name', nm, .35], ['name', 'zh', '后面这个', .1], ['name', 'word', wd, .12], ['name', 'zh', f'就是{zh}。'+d[5], .45]]
    say += [['write', 'zh', ('跟我写。' if i == 0 else '')+x, .5 if i == 2 else .2] for i, x in enumerate(d[6])]
    lead = '小心写错。' if d[9][0][0] in ('part0', 'mirror') else '别和它写混。' if len(d[9]) == 1 else '有两个字母长得像它。'
    say += [['wrong', 'zh', (lead if i == 0 else '')+x[2], .45 if i == len(d[9])-1 else .3] for i, x in enumerate(d[9])]
    say += [['app', 'zh', WD.APP[no % 4], 1.5], ['recall', 'zh', WD.REC[no % 3], .2], ['recall', 'name', nm, 1.7], ['recall', 'name', nm, .6], ['outro', 'zh', '学习泰语，从学泰语字母开始。', 1.6]]
    return dict(pid=f'thai-letter-write-{no+1:02d}-{cid.replace("_", "-")}', letter=ch['character'], word=wd, zh=zh, cover=[d[1], d[2]], title=d[3], palette=WD.PAL[d[0]],
        word_audio='AlphabetLearningFramework/apps/thai/assets/audio/thai/words/'+hashlib.md5(wd.encode()).hexdigest()[:12]+'_word.mp3', say=say, marks=d[7], segs=d[8], wrongs=[dict(path=a, label=b) for a, b, _ in d[9]])
E = episode()
P = R/'projects'/E['pid']; C = P/'composition'; U = C/'public'; A = P/'artifacts'; V = P/'assets/audio'; SH = R/'projects/_shared/thai_letters'
for d in (U, A, V, P/'renders'): d.mkdir(parents=True, exist_ok=True)
run = lambda *a: subprocess.run([str(x) for x in a], check=True, capture_output=True, timeout=120)
TRIM = 'silenceremove=start_periods=1:start_threshold=-50dB:detection=peak,areverse,silenceremove=start_periods=1:start_silence=0.05:start_threshold=-50dB:detection=peak,areverse,loudnorm=I=-16:TP=-1.5:LRA=11'
def voice(l, x):
    if l == 'name': raw = H/f'learn_thai/assets/audio/{cid}.mp3'
    elif l == 'word': raw = H/E['word_audio']
    else:
        raw = V/(hashlib.md5(x.encode()).hexdigest()[:10]+'.mp3')
        for i in range(5):
            if raw.exists() and raw.stat().st_size > 1000: break
            try: run('edge-tts', '--voice', 'zh-CN-XiaoxiaoNeural', '--rate=+8%', '--text', x, '--write-media', raw)
            except subprocess.SubprocessError: time.sleep(4+4*i)
    w = V/(f'{l}_{raw.stem}.wav')
    if not w.exists(): run('ffmpeg', '-y', '-i', raw, '-af', TRIM, '-ar', 48000, '-ac', 1, w)
    return w
if '--voice' in sys.argv: [voice(l, x) for _, l, x, _ in E['say']]; print('旁白好', cid); sys.exit()
rows, t = [], .25
for sc, l, x, g in E['say']:
    w = voice(l, x); d = sf.info(w).duration; rows.append(dict(sc=sc, l=l, x=x, s=round(t, 3), e=round(t+d, 3), f=w.name)); t += d+g
END = round(t, 2); ids = list(dict.fromkeys(r['sc'] for r in rows))
cut = [0]+[round(next(r['s'] for r in rows if r['sc'] == i)-.15, 3) for i in ids[1:]]+[END]
scenes = [dict(id=i, s=cut[k], e=cut[k+1]) for k, i in enumerate(ids)]
S = {s['id']: s for s in scenes}
# 笔顺
ST = json.loads((H/'AlphabetLearningFramework/assets/data/languages/thai/strokes.json').read_text())['strokes']
def sw(P):   # 笔画粗细（归一化）：不能把小圈糊死
    m = .051
    for s in P:
        if len(s) < 50: continue
        q = np.array(s[:45]); w = q.max(0)-q.min(0)
        if np.hypot(*(np.array(s[40:68])-q[0]).T).min() < .03 and w.min() > .02: m = min(m, w.min()*.44)
    return round(float(m), 4)
path = ST[cid]['canvasPaths']; wrongs = []
for w in E['wrongs']:
    if w['path'] == 'smooth':   # ก 去掉鸡嘴
        p = path[0]; q = [[.3585, .6954], [.3585, .55], [.3585, .45]]+p[49:]
        wrongs.append(dict(label=w['label'], paths=[q]))
        wrongs[-1].update(kind='own', sw=.051)
    elif w['path'] == 'part0': wrongs.append(dict(label=w['label'], paths=path[:1], kind='part', sw=sw(path)))
    elif w['path'] == 'mirror': wrongs.append(dict(label=w['label'], paths=[[[1-a, b] for a, b in s] for s in path], kind='mirror', sw=sw(path)))
    else: wrongs.append(dict(label=w['label'], paths=ST[w['path']]['canvasPaths'], kind='own' if cid == 'ko_kai' else 'other', sw=sw(ST[w['path']]['canvasPaths'])))
_c = [0.0]; _f = [p for st in path for p in st]
for si, st in enumerate(path):
    if si: _c.append(_c[-1])
    for a, b in zip(st, st[1:]): _c.append(_c[-1]+float(np.hypot(b[0]-a[0], b[1]-a[1])))
def idx(x):
    if isinstance(x, int): return x % len(_f)
    k, a, b = x.split(':'); return (max if k == 'lo' else min)(range(int(a), int(b)+1), key=lambda i: _f[i][1])
segs = [_c[idx(i)]/_c[-1] for i in E['segs']]; assert 0 < segs[0] < segs[1] < segs[2] == 1, segs
# 音轨：旁白＋自合成拨弦垫乐与音效
SR = 48000; N = int(END*SR); vo = np.zeros(N); fx = np.zeros(N); bed = np.zeros(N)
def put(b, y, at, g=1.0):
    i = int(at*SR); y = y[:max(0, N-i)]; b[i:i+len(y)] += y*g
for r in rows: put(vo, sf.read(V/r['f'])[0], r['s'])
tt = lambda d: np.arange(int(d*SR))/SR
def pluck(f, d=.9): t = tt(d); return (np.sin(2*np.pi*f*t)+.35*np.sin(4*np.pi*f*t)+.12*np.sin(8*np.pi*f*t)*np.exp(-t*20))*np.exp(-t*5)*np.minimum(1, t/.004)
SC = [261.63, 293.66, 329.63, 392, 440, 523.25, 587.33]; PAT = [0, 2, 4, 3, 5, 4, 2, 3, 1, 3, 4, 6, 5, 3, 2, 1]; bt = .3
if no: _k = 2**([0, 2, -2, 3, 5, -3][no % 6]/12); SC = [f*_k for f in SC]; PAT = np.roll(PAT, no*3 % 16)[::1 if no % 2 else -1].tolist(); bt = [.3, .27, .33, .29][no % 4]
for k in range(int(END/bt)):
    if k % 8 != 7: put(bed, pluck(SC[PAT[k % 16]]), k*bt, .55 if k % 4 == 0 else .35)
    if k % 8 == 0: put(bed, pluck(SC[[0, 4, 3, 1][k//8 % 4]]/2, 1.8), k*bt, .8)
bed *= 10**(-13.8/20)/np.sqrt((bed**2).mean())*.10; bed *= np.minimum(1, (END-np.arange(N)/SR)/1.5)
rng = np.random.default_rng(5); t = tt(.35); wh = np.convolve(rng.standard_normal(len(t)), np.ones(12)/12, 'same')*np.sin(np.pi*t/.35)**2
for s in scenes[1:]: put(fx, wh, s['s']-.12, .12)
t = tt(.3); buzz = np.sign(np.sin(2*np.pi*150*t))*np.exp(-t*9); ding = pluck(1046, 1.2)+pluck(1318, 1.2)
WR = [r for r in rows if r['sc'] == 'wrong']
for r in WR: put(fx, buzz, r['s']+(r['e']-r['s'])*.62, .05)
mj = SH/f'rec/{cid}.json'; mj = mj if mj.exists() or '--draft' not in sys.argv else SH/'rec/ko_kai.json'; meta = json.loads(mj.read_text())   # draw / score：录屏内的秒数
a = S['app']['s']; recDur = S['app']['e']-a
rate = max(1.0, (meta['score']-meta['draw']+.4)/(recDur-2.0)); score_at = a+(meta['score']-meta['draw']+.4)/rate
put(fx, ding, score_at, .09)
mix = vo+bed+fx; mix /= max(1, np.abs(mix).max()/.89); sf.write(V/'mix.wav', mix, SR); sf.write(V/'bed.wav', bed+fx, SR)
run('ffmpeg', '-y', '-i', V/'mix.wav', '-af', 'loudnorm=I=-15:TP=-1.5:LRA=9', '-ar', 48000, '-b:a', '192k', U/'mix.mp3')
NAME = dict(hook='封面', name='名字', write='跟着写', wrong='别写错', app='手机上写', recall='跟读', outro='片尾')
props = dict(id=cid, total=END, frames=round(END*30), letter=E['letter'], word=E['word'], zh=E['zh'], pal=E['palette'], path=path, sw=sw(path), variant=no % 3, wrongs=wrongs, marks=E['marks'], segs=segs,
    scenes=[dict(s_, start=s_['s'], end=s_['e'], label=NAME[s_['id']]) for s_ in scenes], totalSeconds=END, rows=[{k: r[k] for k in ('sc', 'l', 'x', 's', 'e')} for r in rows], rec=dict(from_=max(0, meta['draw']-.4), rate=round(rate, 3), scoreAt=round(score_at, 2), score=meta['value']),
    poster=dict(t1=E['cover'][0], t2=E['cover'][1]), outro=dict(line='学习泰语，从', brand='学泰语字母', tail='开始'))
props['review_timeline'] = [dict(id=s['id'], label=NAME[s['id']], thai='', start=s['s'], end=s['e'], title=NAME[s['id']], sub='', text='\n'.join(r['x'] for r in rows if r['sc'] == s['id']), credit='') for s in scenes]
W = lambda n, d: (A/n).write_text(json.dumps(d, ensure_ascii=False, indent=1))
W('script.json', dict(version='1.0', title=E['title'], total_duration_seconds=END, sections=[dict(id=x['id'], label=x['label'], text=x['text'], start_seconds=x['start'], end_seconds=x['end'], speaker_directions='晓晓；泰语为 app 现成 AI 录音', enhancement_cues=[]) for x in props['review_timeline']], metadata={}))
(C/'props.json').write_text(json.dumps(props, ensure_ascii=False, indent=1)); print('时长', END, [(s['id'], round(s['e']-s['s'], 1)) for s in scenes], '录屏倍速', round(rate, 2))

hk = E['say'][0][2]; wr = ''.join(r['x'] for r in rows if r['sc'] == 'wrong')
body = f"{E['letter']}，读作“{E['letter']}อ {E['word']}”，意思是{E['zh']}。\n{hk}\n{wr}\n跟着写一遍，再读一遍。\n\n插画和配音由AI生成。"
tg = '#泰语 #学泰语 #泰语字母 #泰语入门 #学泰语字母'
W('publish.json', dict(series_id=3, series_name='学泰语字母', sub_series='每天写会一个泰语字母', slug=f'thai_letter_write_{cid}', title=E['title'], publish_copy=f"{E['title']}\n{body}\n\n{tg}", wechat_copy=f"{E['title']} {tg}", idea_notes=f"每天写会一个泰语字母 · {E['letter']} {E['word']}", credits='插画、字母录音、笔顺：学泰语字母 app 自有素材；垫乐与音效为代码合成', ai_generated=True))
