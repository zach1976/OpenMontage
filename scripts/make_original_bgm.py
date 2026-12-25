"""自作垫乐（纯代码合成，没有任何版权方可认领）→ projects/_shared/music/original_<name>.mp3

2026-12-24：学习卡片那首 learning_cards_bgm.mp3 被 YouTube 认领（Guitar Corporate Motivation / Elite Alliance Music），
超过 60 秒的 Shorts 全球封禁。新片超过 60 秒一律用这里的曲子。

    python3 scripts/make_original_bgm.py
"""
import subprocess, wave
from pathlib import Path
import numpy as np

SR = 44100
OUT = Path(__file__).resolve().parent.parent / 'projects/_shared/music'
hz = lambda m: 440 * 2 ** ((m - 69) / 12)  # noqa: E731
rng = np.random.default_rng(1224)


def pluck(m, sec, bright=.5):
    """拨弦：加法合成，高次谐波衰减更快。"""
    t = np.arange(int(sec * SR)) / SR
    x = sum(np.sin(2 * np.pi * hz(m) * k * (1 + 2e-4 * k * k) * t) * bright ** (k - 1) * np.exp(-(2.6 + 1.7 * k) * t) for k in range(1, 8))
    return x * np.minimum(1, t / .003) * np.minimum(1, (sec - t) / .03)


def bell(m, sec):
    """马林巴：基音 + 四倍频短促敲击。"""
    t = np.arange(int(sec * SR)) / SR
    return (np.sin(2 * np.pi * hz(m) * t) * np.exp(-5 * t) + .28 * np.sin(2 * np.pi * hz(m) * 3.93 * t) * np.exp(-17 * t)) * np.minimum(1, t / .002) * np.minimum(1, (sec - t) / .03)


def bass(m, sec):
    t = np.arange(int(sec * SR)) / SR
    return (np.sin(2 * np.pi * hz(m) * t) + .3 * np.sin(4 * np.pi * hz(m) * t)) * np.exp(-2.2 * t) * np.minimum(1, t / .008) * np.minimum(1, (sec - t) / .04)


def song(name, bpm, key, prog, tunes, order):
    """prog: 每小节 (根音级, 三和弦半音)；tunes: 段名 → 8 小节旋律，每小节 8 个八分音符（None 休止）；order: 段落顺序。"""
    e = 60 / bpm / 2
    n = int(len(order) * 8 * 8 * e * SR)
    L, R = np.zeros(n + 3 * SR), np.zeros(n + 3 * SR)

    def put(x, at, g, pan=0.):
        s = int(at * SR)
        L[s:s + len(x)] += x * g * (1 - max(0, pan))
        R[s:s + len(x)] += x * g * (1 + min(0, pan))
    bar = 0
    for sec_i, sec in enumerate(order):
        for b in range(8):
            t0 = bar * 8 * e
            root, tri = prog[b % len(prog)]
            ch = [key + root + x for x in tri]
            for i in (0, 3, 4, 6) if sec != 'break' else (0, 4):
                put(bass(ch[0] - 12, e * 2.4), t0 + i * e, .34 if i == 0 else .2)
            pat = [0, 2, 1, 2, 3, 2, 1, 2] if sec_i % 2 == 0 else [0, 1, 2, 3, 2, 1, 2, 1]
            tones = [ch[0], ch[1], ch[2], ch[0] + 12]
            for i in range(8):                       # 分解和弦，微微人性化
                put(pluck(tones[pat[i]] + 12, 1.1), t0 + i * e + rng.uniform(0, .008), .2 * (1.15 if i % 4 == 0 else .85), -.35)
            if sec != 'break':
                for i in (2, 6):                     # 反拍轻扫
                    for k, m in enumerate(ch):
                        put(pluck(m + 24, .35, .35), t0 + i * e + k * .012, .07, .4)
                for i in range(8):                   # 沙锤
                    q = int(.05 * SR)
                    put(np.diff(rng.standard_normal(q + 1)) * np.exp(-np.arange(q) / SR * 90), t0 + (i + (.08 if i % 2 else 0)) * e, .035 if i % 2 else .018, .25)
            for i, m in enumerate(tunes.get(sec, [[None] * 8] * 8)[b]):
                if m is not None:
                    put(bell(key + 12 + m, .9), t0 + i * e, .3, .12)
            bar += 1
    y = np.stack([L, R])
    y[:, :3 * SR] += y[:, n:n + 3 * SR]              # 尾音叠回开头：首尾无缝循环
    y = y[:, :n]
    for dly, g in ((.031, .16), (.047, .12), (.073, .08)):   # 小房间
        y = y + g * np.roll(y[::-1], int(dly * SR), axis=1)
    y = np.tanh(y / np.abs(y).max() * 1.1) * .8
    wav = OUT / f'{name}.wav'
    OUT.mkdir(parents=True, exist_ok=True)
    with wave.open(str(wav), 'wb') as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((y.T * 32767).astype('<i2').tobytes())
    mp3 = OUT / f'{name}.mp3'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(wav), '-af', 'loudnorm=I=-14:TP=-2,aresample=44100', '-b:a', '192k', str(mp3)], check=True)
    wav.unlink()
    print(mp3, round(n / SR, 1), 's')


_ = None
MAJ, MIN = (0, 4, 7), (0, 3, 7)
if __name__ == '__main__':
    # 晒太阳：G 大调，轻快散步感
    song('original_sunny_walk', 112, 55, [(0, MAJ), (5, MAJ), (9, MIN), (7, MAJ), (0, MAJ), (2, MIN), (5, MAJ), (7, MAJ)], {
        'A': [[7, _, 4, _, 7, 9, _, _], [9, _, 5, _, 4, _, _, _], [4, _, 9, _, 12, _, 9, _], [11, _, 7, _, _, _, _, _],
              [12, _, 7, _, 4, 7, _, _], [9, _, 5, 2, _, _, 5, _], [9, 7, 5, _, 4, _, 2, _], [2, _, _, 7, _, _, _, _]],
        'B': [[_, _, 12, 11, _, 7, _, _], [_, _, 9, 12, _, 9, _, _], [_, _, 12, 9, _, 4, _, _], [_, _, 11, 14, _, 11, _, _],
              [16, _, 14, 12, _, _, 7, _], [14, _, 9, _, 5, _, _, _], [12, _, 9, _, 5, 9, _, _], [11, _, 14, _, 7, _, _, _]]},
         ['break', 'A', 'B', 'A', 'break', 'B'])
