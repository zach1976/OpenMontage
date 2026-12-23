"""榜单音效（纯合成，零版权）：hit 落锤 / roll 鼓点滚奏 / crash 揭晓镲。"""
import wave
from pathlib import Path
import numpy as np
SR = 44100


def _save(p: Path, x, peak):
    x = x / np.abs(x).max() * peak
    with wave.open(str(p), 'wb') as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())


def make(out: Path, roll_s: dict):
    r = np.random.default_rng(3)
    def boom(n, f0=150, f1=48, k=9):
        t = np.arange(n) / SR
        return np.sin(2 * np.pi * (f1 * t + (f0 - f1) / 30 * (1 - np.exp(-30 * t)))) * np.exp(-k * t)
    n = int(.5 * SR)
    t = np.arange(n) / SR
    _save(out / 'hit.wav', boom(n) + .35 * r.standard_normal(n) * np.exp(-70 * t), .5)
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    hiss = np.diff(r.standard_normal(n + 1))          # 高频噪声 = 镲
    _save(out / 'crash.wav', 1.3 * np.pad(boom(int(.9 * SR), 170, 42, 5), (0, n - int(.9 * SR))) + .42 * hiss * np.exp(-3.2 * t), .62)
    for name, sec in roll_s.items():
        n = int(sec * SR)
        x = np.zeros(n + SR)
        for i, a in enumerate(np.arange(0, sec, 1 / 17)):
            m = int(.16 * SR)
            q = np.arange(m) / SR
            hitx = (np.sin(2 * np.pi * 185 * q) * .7 + r.standard_normal(m) * .5) * np.exp(-28 * q)
            s = int(a * SR)
            x[s:s + m] += hitx * (.25 + .75 * (a / sec) ** 1.5) * (1 if i % 2 else .82)
        _save(out / f'{name}.wav', x[:n], .4)
