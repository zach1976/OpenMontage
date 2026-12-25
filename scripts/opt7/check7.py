"""第二轮自检：音轨与旧版一致 / 时长 / 静止画面 / 亮度 / 分辨率。"""
import json, subprocess, sys, re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
W = Path(__file__).resolve().parents[2] / 'projects/_review/opt1224'; V = {v['id']: v for v in json.load(open('/private/tmp/claude-501/s/511229673480/scratchpad/live.json'))}
def sh(*a): r = subprocess.run(a, capture_output=True, text=True, stdin=subprocess.DEVNULL); return r.stdout + r.stderr
def one(i):
    n = W / f'{i}.mp4'; o = W / f'work/{i}/audio.m4a' if str(i).startswith('816') else W / '776_audio.m4a' if i == 776 else (W / f'library_old_{i}.mp4' if (W / f'library_old_{i}.mp4').exists() else Path(V[i]['file_path'] if i in V else ''))
    md = lambda f: sh('ffmpeg', '-v', 'error', '-i', str(f), '-map', '0:a', '-c', 'copy', '-f', 'md5', '-').strip()
    P = lambda f, e: sh('ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', e, '-of', 'csv=p=0', str(f)).strip()
    d = float(P(n, 'format=duration')); do = float(sh('ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(o)))
    fz = [float(x) for x in re.findall(r'freeze_duration: ([\d.]+)', sh('ffmpeg', '-i', str(n), '-vf', 'fps=10,scale=270:-1,freezedetect=n=0.0008:d=1.5', '-an', '-f', 'null', '-'))]
    y = [float(x) for x in re.findall(r'YAVG=([\d.]+)', sh('ffmpeg', '-i', str(n), '-vf', 'fps=1,scale=180:-1,signalstats,metadata=print:key=lavfi.signalstats.YAVG', '-an', '-f', 'null', '-'))]
    ok = md(n) == md(o) and abs(d - do) < .2 and P(n, 'stream=width,height') == '1080,1920' and not fz
    return f"{'✓' if ok else '✗'} {i} 音轨一致={md(n) == md(o)} 时长差={d - do:.2f} 静止={fz} 亮度中位={sorted(y)[len(y) // 2]:.0f} {P(n, 'stream=width,height')}"
if __name__ == '__main__':
    with ThreadPoolExecutor(4) as t:
        for r in t.map(one, [int(x) if x.isdigit() else x for x in sys.argv[1:]]): print(r, flush=True)
