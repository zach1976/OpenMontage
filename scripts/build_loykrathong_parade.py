#!/usr/bin/env python3
"""清迈水灯节游行实拍短片（2026-11-25 用户手机原片）：Apple 转 SDR → 剪掉遮挡 → 调色降噪 → 自合成配乐 → 片尾。"""
import json, subprocess, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[1]
P = ROOT / 'projects/thai-loykrathong-parade-202611'
SRC = P / 'assets/video/source_sdr.mov'
ORIG = Path('/Users/zhenyusong/Downloads/IMG_6070.MOV')
ICON = ROOT / 'projects/thai-1000-song-15-sky-lantern/composition/public/app/app_icon.png'
OUT = P / 'renders/final_v1.mp4'
ZH = ('/System/Library/Fonts/Hiragino Sans GB.ttc', 2)
SR, FPS = 48000, 30
# 名称, 入, 出, 放慢倍数, 放大, 裁切x(0左-1右), 裁切y(0上-1下)
SHOTS = [('cover', 6.55, 8.20, 1.75, 1.08, .5, .72), ('wide', 0.20, 3.10, 1.0, 1.0, .5, .5),
         ('push', 3.10, 5.10, 1.25, 1.0, .5, .5), ('wave', 9.65, 11.25, 1.9, 1.2, .95, .35)]
OUTRO = 2.0


def ff(*a): subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *map(str, a)], check=True)


def font(n): return ImageFont.truetype(ZH[0], n, index=ZH[1])


def text(d, y, s, n, fill, stroke, sw):
    f = font(n); w = d.textlength(s, font=f)
    d.text(((1080 - w) / 2, y), s, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke, anchor='lt')


def overlays():
    im = Image.new('RGBA', (1080, 1920)); a = np.zeros((1920, 1080), np.float32)
    yy = np.arange(1920)[:, None]
    a += 135 * np.exp(-((yy - 1150) / 130.0) ** 2)
    arr = np.zeros((1920, 1080, 4), np.uint8); arr[..., 0] = 34; arr[..., 1] = 8; arr[..., 2] = 16; arr[..., 3] = a.astype(np.uint8)
    im = Image.fromarray(arr); d = ImageDraw.Draw(im)
    text(d, 1014, '范冰冰现身', 116, '#FFF6E2', '#4A1020', 7)
    text(d, 1137, '泰国水灯节', 116, '#FFD97E', '#4A1020', 7)
    im.save(P / 'assets/title.png')
    im = Image.new('RGBA', (1080, 1920)); d = ImageDraw.Draw(im)
    text(d, 300, '清迈 · 水灯节游行', 46, '#FFF6E2', '#2A0A14', 5)
    text(d, 366, '2026.11.25', 36, '#FFD97E', '#2A0A14', 4); im.save(P / 'assets/tag.png')
    im = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ic = Image.open(ICON).convert('RGB').resize((340, 340), Image.LANCZOS)
    m = Image.new('L', (1360, 1360)); ImageDraw.Draw(m).rounded_rectangle((0, 0, 1359, 1359), 304, fill=255)
    im.paste(ic, (370, 520), m.resize((340, 340), Image.LANCZOS))
    d.rounded_rectangle((370, 520, 709, 859), 76, outline='#FFD97E', width=4)
    text(d, 930, '泰语千词', 100, '#FFF6E2', '#2A0A14', 5); text(d, 1085, '在泰国生活够用了', 56, '#FFD97E', '#2A0A14', 4)
    im.save(P / 'assets/outro.png')


def music(total):
    n = int((total + 2) * SR); L = np.zeros(n); R = np.zeros(n); rng = np.random.default_rng(7)
    def add(sig, t, g, pan=.5):
        i = int(t * SR); k = min(len(sig), n - i)
        if k > 0:
            L[i:i+k] += sig[:k] * g * np.cos(pan * np.pi / 2); R[i:i+k] += sig[:k] * g * np.sin(pan * np.pi / 2)
    def pluck(f, dur=1.8, bright=.55):                       # 扬琴：双弦 Karplus-Strong，分数延迟用两弦微调
        out = np.zeros(int(dur * SR))
        for det in (.9985, 1.0015):
            N = int(round(SR / (f * det))); buf = rng.uniform(-1, 1, N)
            for _ in range(3): buf = bright * buf + (1 - bright) * np.roll(buf, 1)
            buf -= buf.mean(); y = np.zeros(len(out)); per = buf
            for s in range(0, len(y), N):
                e = min(N, len(y) - s); y[s:s+e] = per[:e]
                per = .9965 * .5 * (per + np.roll(per, 1)) * (1 - .0015)
            out += y
        return out / (np.abs(out).max() + 1e-9)
    def tone(f, dur, partials, dec):
        t = np.arange(int(dur * SR)) / SR
        return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * dec * (1 + .5 * k)) for k, (r, a) in enumerate(partials))
    b = 60 / 92; mid = lambda m: 440 * 2 ** ((m - 69) / 12)
    G = {'1': 67, '2': 69, '3': 71, '5': 74, '6': 76, 'h': 79, 'H': 81, 'l': 64, 'k': 62}   # G 五声
    mel = '5-65 3-23 5--- 6-5- h-65 3-56 5--- --23 5-65 3-21 2--- 3-5- 6-53 2-12 1--- 5---'.split()
    t = .0
    for bar in mel * 2:
        for k, c in enumerate(bar):
            if c != '-' and t < total - .6:
                add(pluck(mid(G[c])), t + rng.uniform(0, .008), .34 if k else .42, .42)
                if k == 0: add(pluck(mid(G[c] - 12), bright=.4), t + .01, .16, .58)
            t += b / 2
        if t > total: break
    roots = [43, 40, 47 - 12 + 0, 43, 40, 38, 43, 43]
    t = 0; i = 0
    while t < total - 1:
        r = roots[i % 8] + 12
        add(pluck(mid(r), 2.4, .3), t, .30, .5); add(pluck(mid(r + 7), 1.8, .3), t + b, .15, .55)
        if i % 2 == 0: add(tone(98, 4.5, [(1, 1), (1.51, .5), (2.02, .4), (2.74, .25)], 1.1), t, .16, .5)   # 锣
        add(tone(3100, .5, [(1, 1), (1.48, .6), (2.1, .3)], 9), t + b, .022, .7)                            # 小钹
        drum = tone(110, .3, [(1, 1), (1.6, .3)], 14); add(drum, t, .18); add(drum, t + 1.5 * b, .10); i += 1; t += 2 * b
    ir = rng.standard_normal((int(1.8 * SR), 2)) * np.exp(-np.arange(int(1.8 * SR)) / SR * 3.6)[:, None]
    from scipy.signal import fftconvolve, butter, sosfilt
    ir = sosfilt(butter(2, [250, 5500], 'band', fs=SR, output='sos'), ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0))
    x = np.stack([L, R], 1); x = x + .30 * np.stack([fftconvolve(x[:, c], ir[:, c])[:n] for c in (0, 1)], 1)
    x = x[:int(total * SR)]; x /= np.abs(x).max() / .8
    fo = int(1.4 * SR); x[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
    with wave.open(str(P / 'assets/music/khim_original.wav'), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())


def main():
    overlays(); parts = []; t0 = 0; marks = {}
    grade = 'hqdn3d=1.6:1.2:4:4,eq=gamma=1.10:contrast=1.04:saturation=1.05,colorbalance=rm=.015:bm=.02,unsharp=5:5:0.45:5:5:0'
    for name, a, e, slow, z, cx, cy in SHOTS:
        out = P / f'assets/video/{name}.mp4'
        mi = f'minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:vsbmc=1,' if slow > 1.05 else f'fps={FPS},'
        dur = (e - a) * slow
        ff('-ss', a, '-to', e, '-i', SRC, '-an', '-vf', f'setpts={slow}*(PTS-STARTPTS),{mi}{grade},scale={int(1080*z)//2*2}:-2:flags=lanczos,'
           f'crop=1080:1920:(iw-1080)*{cx}:(ih-1920)*{cy},tpad=stop_mode=clone:stop_duration=1,trim=duration={dur:.3f},setpts=PTS-STARTPTS',
           '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', out)
        parts.append(out); marks[name] = (t0, t0 + dur); t0 += dur
    last = P / 'assets/video/outro.mp4'
    ff('-f', 'lavfi', '-i', f'gradients=s=1080x1920:c0=0x3a0f22:c1=0x12060c:x0=540:y0=0:x1=540:y1=1920:d={OUTRO}:r={FPS}:speed=0.00001',
       '-t', OUTRO, '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', last)
    parts.append(last); marks['outro'] = (t0, t0 + OUTRO); total = t0 + OUTRO; music(total)
    inp = sum([['-i', str(p)] for p in parts], [])
    n = len(parts); v = ''.join(f'[{i}:v]setsar=1,fps={FPS}[v{i}];' for i in range(n)) + ''.join(f'[v{i}]' for i in range(n)) + f'concat=n={n}:v=1:a=0[b];'
    w0, w1 = marks['wide']; o0 = marks['outro'][0]; c1 = marks['cover'][1]
    v += (f"[{n}:v]format=rgba,fade=t=out:st={c1-.45}:d=0.35:alpha=1[t];[{n+1}:v]format=rgba,fade=t=in:st={w0+.1}:d=0.3:alpha=1,fade=t=out:st={w1-.4}:d=0.35:alpha=1[g];"
          f"[{n+2}:v]format=rgba,fade=t=in:st={o0}:d=0.3:alpha=1[o];"
          f"[b][t]overlay=enable='lt(t,{c1})'[x];[x][g]overlay=enable='between(t,{w0},{w1})'[y];[y][o]overlay=enable='gte(t,{o0})',format=yuv420p[vo];"
          f"[{n+3}:a]loudnorm=I=-16:TP=-1.5:LRA=9,aresample={SR}[m];[{n+4}:a]atrim=0:{total},highpass=f=250,volume=-21dB,afade=t=in:d=0.4,afade=t=out:st={o0-.3}:d=0.8,apad[amb];"
          f"[m][amb]amix=inputs=2:normalize=0:duration=first,volume=1dB,aresample=192000,alimiter=limit=0.63:level=false,aresample=48000[ao]")
    ff(*inp, *sum([['-loop', '1', '-framerate', FPS, '-t', total, '-i', P / f'assets/{x}.png'] for x in ('title', 'tag', 'outro')], []),
       '-i', P / 'assets/music/khim_original.wav', '-i', ORIG, '-filter_complex', v, '-map', '[vo]', '-map', '[ao]', '-t', total, '-map_metadata', '-1', '-map_chapters', '-1',
       '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
       '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', OUT)
    ff('-i', OUT, '-frames:v', 1, '-q:v', 2, P / 'renders/cover_v1.jpg')
    title = '范冰冰现身清迈水灯节游行'
    pub = {'series_id': 1, 'sub_series': '泰国见闻', 'slug': 'thai_loykrathong_parade_2026', 'title': title,
           'publish_copy': f'{title}\n2026年11月25日晚，清迈水灯节花车游行现场实拍。一身兰纳风金色盛装，坐在花车上向路边的人挥手。\n水灯节的泰语是 ลอยกระทง，读作「洛伊嘎通」，意思是放水灯。\n\n#清迈 #水灯节 #范冰冰 #泰国 #泰语千词',
           'wechat_copy': '', 'idea_notes': '用户手机实拍，非 AI 画面；配乐为程序自合成', 'credits': '实拍：用户手机；配乐：自合成',
           'video_path': 'renders/final_v1.mp4', 'cover_path': 'renders/cover_v1.jpg'}
    (P / 'artifacts/publish.json').write_text(json.dumps(pub, ensure_ascii=False, indent=2))
    (P / 'artifacts/edit.json').write_text(json.dumps({'shots': SHOTS, 'marks': marks, 'total': total, 'cost_usd': 0}, ensure_ascii=False, indent=2))
    print(total, marks)


main()
