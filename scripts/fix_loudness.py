"""音量异常的库存片：整体增减到 −15.5 LUFS（只做固定增益＋限峰，不压缩），画面直接拷贝。输出 projects/_review/opt1224/。"""
import json, re, subprocess, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
R = Path(__file__).resolve().parent.parent; OUT = R / 'projects/_review/opt1224'
def lufs(p):
    e = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-i', str(p), '-vn', '-af', 'ebur128=peak=true:framelog=quiet', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1]), float(re.findall(r'Peak:\s+(-?[\d.]+)', e)[-1])
V = {v['id']: v for v in json.load(open(sys.argv[1]))}
def one(i):
    p = V[i]['file_path']; a = lufs(p); d = OUT / f'{i}.mp4'
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-i', p, '-map', '0:v:0', '-map', '0:a:0', '-c:v', 'copy', '-af', f'volume={-15.5 - a[0]:.2f}dB,alimiter=limit=0.8:level=false', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', str(d)], check=True)
    return i, V[i]['title'], a, '→', lufs(d)
with ThreadPoolExecutor(2) as e:
    for r in e.map(one, map(int, sys.argv[2:])): print(*r, flush=True)
