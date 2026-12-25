"""验收 projects/_review/bgm16/<id>.mp4：旧曲残留 / 新曲在场 / 旁白对齐 / 画面 md5 / 响度。"""
import re, sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from subtract_bgm_batch import *
S4 = 4000; NF = 1 << 21
def low(p): return np.frombuffer(subprocess.check_output(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', str(p), '-vn', '-ac', '1', '-ar', str(S4), '-f', 'f32le', '-']), 'f4')
FT = {k: np.fft.rfft(low(p), NF) for k, p in (('old', OLD), ('new', NEW))}
def z(x, k):
    r = []
    for s in np.linspace(1, len(x) / S4 - 21, 9):
        q = x[int(s * S4):int((s + 20) * S4)]; G = FT[k] * np.conj(np.fft.rfft(q * np.hanning(len(q)), NF)); c = np.abs(np.fft.irfft(G / (np.abs(G) + 1e-6 * np.abs(G).max()), NF)); r.append(c.max() / c.std())
    return round(float(max(r)), 1)
def md5(p): return subprocess.check_output(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', str(p), '-map', '0:v:0', '-c', 'copy', '-f', 'md5', '-'], text=True).strip()
def one(i):
    src, dst = L / JOBS[i][0], OUT / f'{i}.mp4'; a, b = low(src), low(dst); n = min(len(a), len(b)); N = 1 << 20
    c = np.fft.irfft(np.fft.rfft(b[:n], N) * np.conj(np.fft.rfft(a[:n], N)), N); k = int(np.argmax(c)); k -= N if k > N // 2 else 0
    e = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-i', str(dst), '-vn', '-af', 'ebur128=peak=true:framelog=quiet', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return i, '旧曲', z(a, 'old'), '→', z(b, 'old'), '新曲', z(b, 'new'), '错位ms', k / S4 * 1000, '画面一致', md5(src) == md5(dst), 'LUFS', re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1], '峰值', re.findall(r'Peak:\s+(-?[\d.]+)', e)[-1], '时长差', round((len(b) - len(a)) / S4, 3)
if __name__ == '__main__':
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as e:
        for r in e.map(one, map(int, sys.argv[1:] or JOBS)): print(*r, flush=True)
