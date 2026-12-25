"""旁白原件已清理时换垫乐：按波形减掉已知旧曲 → 得到干净旁白 → 供铺新曲。"""
import subprocess, numpy as np
from pathlib import Path
from scipy.signal import fftconvolve
SR = 48000
ROOT = Path(__file__).resolve().parent.parent
OLD = ROOT / 'projects/_shared/music/learning_cards_bgm.mp3'
NEW = ROOT / 'projects/_shared/music/flow_sunny_day.mp3'
def dec(p):
    b = subprocess.check_output(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', str(p), '-vn', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'])
    return np.frombuffer(b, 'f4').reshape(-1, 2).astype('f8')
def env_cards(p, n):
    """ThaiLearningCards 的垫乐音量：说话 .032 / 空档 .075，逐画面帧取值，首 1 秒淡入、末 2.2 秒淡出。"""
    t = np.arange(int(n / SR * 30) + 2) / 30; D = p['durationSeconds']
    rs = p.get('speechRanges') or [{'start': i['start'], 'end': i['end']} for i in p['items']]
    sp = np.zeros(len(t), bool)
    for r in rs: sp |= (t >= r['start'] - .1) & (t <= r['end'] + .1)
    v = np.where(sp, .032, .075) * (p.get('musicGain') or 1) * np.interp(t, [0, 1, D - 2.2, D], [0, 1, 1, 0])
    return np.repeat(v, SR // 30)[:n], np.repeat(sp, SR // 30)[:n]
def frac(x, d):
    f = np.fft.rfftfreq(len(x)); return np.fft.irfft(np.fft.rfft(x, axis=0) * np.exp(-2j * np.pi * f * d)[:, None], len(x), axis=0)
def looped(tune, n): return np.tile(tune, (n // len(tune) + 2, 1))[:n]
def fit(mix, tune, env, quiet):
    """在没人说话的段落里求对齐与增益。返回 (垫乐分量, 信息)。"""
    n = len(mix); L = looped(tune, n) * env[:, None]; w = quiet[:, None]
    a, b = (mix * w).mean(1), (L * w).mean(1); N = 1 << int(np.ceil(np.log2(2 * n)))
    c = np.fft.irfft(np.fft.rfft(a, N) * np.conj(np.fft.rfft(b, N)), N); k = int(np.argmax(c)); k = k - N if k > N // 2 else k
    y0, y1, y2 = c[k - 1], c[k], c[(k + 1) % N]; d = k + .5 * (y0 - y2) / (y0 - 2 * y1 + y2)
    M = frac(np.pad(L, ((SR, SR), (0, 0))), d)[SR:-SR]
    g = float(((mix * M) * w).sum() / ((M * M) * w).sum())
    r = mix - g * M; db = lambda z: 10 * np.log10(((z * w) ** 2).sum() / (w.sum() * 2) + 1e-20)
    return g * M, dict(delay=round(d, 2), gain=round(g, 4), gap_before=round(db(mix), 1), gap_after=round(db(r), 1))
