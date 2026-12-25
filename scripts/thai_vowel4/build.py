#!/usr/bin/env python3
"""「一个元音四个词」：build.py <videopublisher id>（117/582/583/584 旧元音片重做；零费用：中文 edge-tts 晓晓，泰语用 app 现成 AI 录音）"""
import hashlib, json, subprocess, sys, time
from pathlib import Path
import numpy as np, soundfile as sf
HERE = Path(__file__).resolve().parent; R = HERE.parent.parent; H = Path.home()/'projects'; ALF = H/'AlphabetLearningFramework'; APP = H/'learn_thai/assets/audio'
CH = {x['id']: x for x in json.loads((ALF/'assets/data/languages/thai/characters.json').read_text())}
EP = {
 117: dict(vid='sara_ii', ch='อี', cover=['泰语的好和年', '押同一个韵'], hook='好，有，年，颜色。泰语里，全押一个韵。', mouth='smile', tip='嘴角往两边拉开，像说衣服的衣，声音拉长。', tipS='嘴角拉开 念长', at='它戴在字母的头顶上。', atS='戴在头顶',
   words=[('ดี', '好', 'icons/thumbs-up-light.svg', '#0E8F74'), ('มี', '有', 'icons/wrapped-gift.svg', '#D6336C'), ('ปี', '年', 'icons/tear-off-calendar.svg', '#1C7ED6'), ('สี', '颜色', 'icons/artist-palette.svg', '#E8590C')]),
 582: dict(vid='sara_uu', ch='อู', cover=['泰语猪蛇螃蟹', '押同一个韵'], hook='猪，蛇，螃蟹。泰语里，全押一个韵。', mouth='o', tip='嘴唇收圆，往前送，像说乌鸦的乌，声音拉长。', tipS='嘴唇收圆 念长', at='它挂在字母的脚下。', atS='挂在脚下',
   words=[('หมู', '猪', 'icons/pig-face.svg', '#C2255C'), ('งู', '蛇', 'art/ngo_ngu.png', '#F08C00'), ('ปู', '螃蟹', 'draw:crab', '#1971C2'), ('ดู', '看', 'draw:eyes', '#2F9E44')]),
 583: dict(vid='sara_oo', ch='โอ', cover=['泰语说几点钟', '先发这个音'], hook='泰语说几点钟，要先会发这个音。', mouth='half', tip='嘴唇收圆，比乌张开一点，像说喔，声音拉长。', tipS='嘴唇半圆 念长', at='它站在字母的左边。', atS='站在左边',
   words=[('โมง', '点钟', 'icons/alarm-clock.svg', '#C92A2A'), ('โต', '大', 'art/cho_chang.png', '#2B8A3E'), ('โลก', '世界', 'icons/globe-showing-asia-australia.svg', '#6741D9'), ('โง่', '笨', 'icons/woozy-face.svg', '#1864AB')]),
 584: dict(vid='sara_ai_maimalai', ch='ไอ', cover=['泰语的鸡和火', '都带爱的音'], hook='鸡，火，木头。泰语里，都带着爱的音。', mouth='open', tip='先把嘴张大，再往两边收，就像说中文的爱。', tipS='先张大 再收', at='它站在字母的左边。', atS='站在左边',
   words=[('ไก่', '鸡', 'art/ko_kai.png', '#1F7A4D'), ('ไฟ', '火', 'icons/fire.svg', '#1E3A8A'), ('ไม้', '木头', 'icons/wood.svg', '#5C940D'), ('ไป', '去', 'icons/airplane.svg', '#E8590C')])}
i = int(sys.argv[1]); E = EP[i]; pid = f'thai-vowel4-{i}'; P = R/'projects'/pid; C = P/'composition'; A = P/'artifacts'; V = P/'assets/audio'
for d in (C/'public', A, V, P/'renders'): d.mkdir(parents=True, exist_ok=True)
run = lambda *a: subprocess.run([str(x) for x in a], check=True, capture_output=True, timeout=120, stdin=subprocess.DEVNULL)
TRIM = 'silenceremove=start_periods=1:start_threshold=-50dB:detection=peak,areverse,silenceremove=start_periods=1:start_silence=0.05:start_threshold=-50dB:detection=peak,areverse,loudnorm=I=-16:TP=-1.5:LRA=11'
def last_part(src):
    y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(src), '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32); n = 960
    e = 20*np.log10(np.sqrt((y[:len(y)//n*n].reshape(-1, n)**2).mean(1))+1e-6) > -50; on = np.flatnonzero(e); seg = np.split(on, np.flatnonzero(np.diff(on) > 3)+1); assert len(seg) == 2, (src, [len(q) for q in seg]); q = seg[-1]; return y[max(0, q[0]-1)*n:(q[-1]+2)*n]
def voice(l, x):
    h = hashlib.md5((l+x).encode()).hexdigest()[:10]; raw, f = V/f'{l}_{h}.mp3', V/f'{l}_{h}.wav'
    if f.exists(): return f
    if l == 'zh':
        for k in range(5):
            try: run('edge-tts', '--voice', 'zh-CN-XiaoxiaoNeural', '--rate=+8%', '--text', x, '--write-media', raw); assert raw.stat().st_size > 1000; break
            except (subprocess.SubprocessError, AssertionError): time.sleep(4+4*k)
    elif x == E['ch']:
        if 'ai_mai' in E['vid']: raw = APP/(CH[E['vid']]['soundAudioKey']+'.mp3')
        else: raw = raw.with_suffix('.raw.wav'); sf.write(raw, last_part(APP/f"{E['vid']}.mp3"), 48000)
    else: n = hashlib.md5(x.encode()).hexdigest()[:12]+'_word.mp3'; raw = APP/n if (APP/n).exists() else ALF/'apps/thai/assets/audio/thai/words'/n; assert raw.exists(), x
    run('ffmpeg', '-y', '-i', raw, '-af', TRIM, '-ar', 48000, '-ac', 1, f); return f
SAY = [('hook', 'zh', E['hook'], .45, 'hook'), ('vowel', 'zh', '这个音，念', .1, 'v0'), ('vowel', 'th', E['ch'], .3, 'v1'), ('vowel', 'zh', E['tip'], .2, 'tip'), ('vowel', 'th', E['ch'], .9, 'v2'), ('vowel', 'zh', E['at'], .4, 'at')]
for k, (th, zh, _, _) in enumerate(E['words']): SAY += [(f'w{k}', 'zh', zh+'。', .2, f'z{k}'), (f'w{k}', 'th', th, .45, f'a{k}'), (f'w{k}', 'th', th, None, f'b{k}')]
SAY += [('recap', 'zh', '四个连起来念。', .25, 'go')]+[('recap', 'th', w[0], .28 if k < 3 else .3, f'r{k}') for k, w in enumerate(E['words'])]+[('recap', 'zh', '到你了。', 3.6, 'you'), ('outro', 'zh', '学习泰语，从学泰语字母开始。', 1.3, 'out')]
rows, t = [], .2
for sc, l, x, g, k in SAY:
    f = voice(l, x); d = sf.info(f).duration; rows.append(dict(sc=sc, l=l, x=x, s=round(t, 3), e=round(t+d, 3), k=k, f=f.name)); t += d+(max(.9, d+.35) if g is None else g)
END = round(t, 2); ids = list(dict.fromkeys(r['sc'] for r in rows)); cut = [0]+[round(next(r['s'] for r in rows if r['sc'] == q)-.15, 3) for q in ids[1:]]+[END]
scenes = [dict(id=q, s=cut[k], e=cut[k+1]) for k, q in enumerate(ids)]; T = {r['k']: r for r in rows}
SR = 48000; N = int(END*SR); vo, fx, bed = np.zeros(N), np.zeros(N), np.zeros(N); tt = lambda d: np.arange(int(d*SR))/SR
def put(B, y, at, g=1.): a = max(0, int(at*SR)); y = y[:max(0, N-a)]; B[a:a+len(y)] += y*g
for r in rows: put(vo, sf.read(V/r['f'])[0], r['s'])
def pluck(f, d=.7): t = tt(d); return (np.sin(2*np.pi*f*t)+.4*np.sin(4*np.pi*f*t)*np.exp(-t*8)+.15*np.sin(6*np.pi*f*t)*np.exp(-t*14))*np.exp(-t*6)*np.minimum(1, t/.004)
def shake(): t = tt(.06); return np.random.default_rng(3).standard_normal(len(t))*np.exp(-t*70)
base = {117: 392, 582: 349.23, 583: 440, 584: 415.3}[i]; ch4 = [[0, 4, 7], [-3, 0, 4], [5, 9, 12], [7, 11, 14]]; bt = .25
for k in range(int(END/bt)):
    c = ch4[k//8 % 4]; m = k % 8
    if m in (0, 3, 6): put(bed, pluck(base/2*2**(c[0]/12), 1), k*bt, .8)
    if m in (1, 2, 4, 5, 7): put(bed, pluck(base*2**(c[(k*2) % 3]/12)), k*bt, .45)
    if m % 2: put(bed, shake(), k*bt, .10)
bed *= 10**(-13.8/20)/np.sqrt((bed**2).mean())*.10; bed *= np.minimum(1, (END-np.arange(N)/SR)/1.5)
pop = lambda: (lambda t: np.sin(2*np.pi*(300*t+900*t*t*6))*np.exp(-t*22))(tt(.18))
for k in range(4): put(fx, pop(), scenes[2+k]['s'], .3)
for k in range(8): put(fx, pluck(1318, .2), T['you']['e']+.2+k*.4, .05)
mix = vo+bed+fx; mix /= max(1, np.abs(mix).max()/.89); sf.write(V/'mix.wav', mix, SR); run('ffmpeg', '-y', '-i', V/'mix.wav', '-af', 'loudnorm=I=-15:TP=-1.5:LRA=9', '-ar', 48000, '-b:a', '192k', C/'public/mix.mp3')
props = dict(id=i, total=END, totalSeconds=END, frames=round(END*30), ch=E['ch'], cover=E['cover'], mouth=E['mouth'], tipS=E['tipS'], atS=E['atS'], words=[dict(th=a, zh=b, pic=c, col=d) for a, b, c, d in E['words']], scenes=scenes, rows=[{q: r[q] for q in ('sc', 'l', 'x', 's', 'e', 'k')} for r in rows],
  pal=dict(ink='#2B160A', main='#5B32B4', second='#5B32B4', pale='#EEE', bg='#FFF6E0', grid='#EADFC8'), outro=dict(line='学习泰语，从', brand='学泰语字母', tail='开始'))
(C/'props.json').write_text(json.dumps(props, ensure_ascii=False, indent=1))
(A/'script.json').write_text(json.dumps(dict(version='1.0', title=''.join(E['cover']), total_duration_seconds=END, sections=[dict(id=s['id'], label=s['id'], text='\n'.join(r['x'] for r in rows if r['sc'] == s['id']), start_seconds=s['s'], end_seconds=s['e']) for s in scenes], metadata=dict(tts_units=[dict(id=r['k'], section=r['sc'], lang=r['l'], text=r['x']) for r in rows])), ensure_ascii=False, indent=1))
[(V/f"{r['k']}_x.mp3").exists() or run('ffmpeg', '-y', '-i', V/r['f'], V/f"{r['k']}_x.mp3") for r in rows if r['l'] == 'th']
print(pid, END, [(s['id'], round(s['e']-s['s'], 1)) for s in scenes])
