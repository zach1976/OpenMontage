"""1054/1055：删「讲解后再念一遍＋跟读空档」，旁白与画面同剪，配乐重铺（不跳接），片尾换规范版。"""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); from subtract_bgm import *
import soundfile as sf
i = int(sys.argv[1]); dry = '--dry' in sys.argv; W = ROOT / 'projects/_review/opt1224'; K = W / f'work/{i}'; K.mkdir(parents=True, exist_ok=True); A = ROOT / 'projects/thai-signboard-real-202611'
p = json.loads((A / f'composition/ep{i - 1040}/props.json').read_text()); src = A / f'assets/library_old_bgm_{i}.mp4'; lib = {v['id']: v['file_path'] for v in json.load(open('/private/tmp/claude-501/s/511229673480/scratchpad/live.json'))}[i]
mix, tune = dec(src), dec(OLD); n = len(mix); env, sp = env_cards(p, n); pad = lambda x: np.pad(x, (0, n - len(x))); env, sp = pad(env), pad(sp)
M, info = fit(mix, tune, env, (~sp) & (env > .05)); nar = mix - M; print(i, info)
b = SR // 50; m = n // b; e = 10 * np.log10((nar[:m * b] ** 2).reshape(m, b, 2).mean((1, 2)) + 1e-12); on = e > -42
def segs(a, z):
    out = []; k = int(a * 50)
    while k < int(z * 50):
        if on[k]:
            j = k
            while j < int(z * 50) and on[j:j + 9].any(): j += 1
            if (j - k) >= 6: out.append((k / 50, j / 50))
            k = j
        k += 1
    return out
cuts = []
for it in p['items']:
    for w, x in zip(it['breakdown'], it['wordTimings']):
        if not w.get('drill'): continue
        s = segs(x['start'] - .05, x['end']); gap = x['end'] - s[-1][1]; d1, d2 = s[0][1] - s[0][0], s[-1][1] - s[-1][0]
        print(w['chinese'], 'th1 %.2f th2 %.2f 空档 %.2f 段数 %d 删 %.2f' % (d1, d2, gap, len(s), x['end'] - .12 - s[-2][1] - .2), '' if abs(d1 - d2) < .25 and gap > .6 else '← 核对'); cuts.append((round((s[-2][1] + .2) * 30) / 30, round((x['end'] - .12) * 30) / 30))
q = segs(0, p['outroStart']); G = .24 if i == 1054 else .30
for (a0, a1), (b0, b1) in zip(q, q[1:]):   # 句间停顿收到 0.3 秒；已删的跟读段跳过
    if b0 - a1 > G + .1 and not any(a1 < z and b0 > a for a, z in cuts): cuts.append((round((a1 + G * .6) * 30) / 30, round((b0 - G * .4) * 30) / 30))
cuts.sort(); D = p['durationSeconds']; keep = []; t = 0
for a, z in cuts: keep.append((t, a)); t = z
keep.append((t, n / SR)); new = sum(z - a for a, z in keep); print('原', round(n / SR, 1), '→', round(new, 1))
if dry: sys.exit()
fade = int(.012 * SR); parts = []; spn = []
for a, z in keep:
    q = nar[round(a * SR):round(z * SR)].copy(); r = np.linspace(0, 1, fade)[:, None]; q[:fade] *= r; q[-fade:] *= r[::-1]; parts.append(q); spn.append(sp[round(a * SR):round(z * SR)])
N = np.concatenate(parts); sp2 = np.concatenate(spn); L = len(N); bgm = looped(dec(NEW), L); v = np.where(sp2, .5, 1.); ker = np.ones(SR // 5) / (SR // 5); v = np.convolve(v, ker, 'same') * np.interp(np.arange(L) / SR, [0, 1, L / SR - 2.2, L / SR], [0, 1, 1, 0])
rms = lambda x: np.sqrt((x ** 2).mean()); spk = rms(N[sp2]); bgm *= spk * 10 ** (-20 / 20) / rms(bgm); out = N + bgm * v[:, None]; sf.write(K / 'a.wav', np.clip(out, -.99, .99), SR)
osn = round((p['outroStart'] - sum(z - a for a, z in cuts)) * 30) / 30; dur = round(L / SR * 30) / 30
SP = [(5, 8.6) if i == 1054 else (6.8, 10.4), (75 if i == 1054 else 73.4, osn)]; Z = '1+' + '+'.join(f'{A}*between(on,{a*30:.0f},{b*30:.0f})*sin(PI*(on/30-{a})/{b-a:.4f})' for A, (a, b) in zip((.04, .05), SP))
fc = f'[0:v]split={len(keep)}' + ''.join(f'[s{k}]' for k in range(len(keep))) + ';' + ''.join(f'[s{k}]trim={a:.4f}:{z:.4f},setpts=PTS-STARTPTS[v{k}];' for k, (a, z) in enumerate(keep)) + ''.join(f'[v{k}]' for k in range(len(keep))) + f"concat=n={len(keep)}:v=1,eq=gamma=1.18:saturation=1.08,scale=2160:3840,zoompan=z='{Z}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)*.42':d=1:s=1080x1920:fps=30[b];[1:v]setpts=PTS-STARTPTS+{osn}/TB[o];[b][o]overlay=eof_action=pass:enable='gte(t,{osn})',format=yuv420p[v]"
subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', lib, '-i', str(W / 'work/out7/mute.mp4'), '-i', str(K / 'a.wav'), '-filter_complex', fc, '-map', '[v]', '-map', '2:a', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', '48000', '-c:v', 'libx264', '-crf', '18', '-preset', 'fast', '-threads', '4', '-c:a', 'aac', '-b:a', '256k', '-t', f'{dur}', '-movflags', '+faststart', str(W / f'{i}.mp4')], check=True)
json.dump(dict(cuts=cuts, outro=osn, dur=dur), open(K / 'cuts.json', 'w')); print('完成', i, dur)
