#!/usr/bin/env python3
"""按品红标记切录屏：每个字母一段（起标记结束 → 止标记开始）。"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
raw, ids, out = sys.argv[1], sys.argv[2].split(','), sys.argv[3]
b = subprocess.run(['ffmpeg', '-v', 'error', '-i', raw, '-vf', 'fps=30,scale=8:8,format=rgb24', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
f = np.frombuffer(b, np.uint8).reshape(-1, 192).reshape(-1, 64, 3).mean(1)
m = (f[:, 0] > 180) & (f[:, 1] < 70) & (f[:, 2] > 180)
seg, s = [], None
for i, x in enumerate(list(m)+[False]):
    if x and s is None: s = i
    if not x and s is not None: seg.append((s/30, i/30)); s = None
import os   # DROP=6：机器卡顿丢了某个起标记时，把落单的那一个标记序号去掉（ids 里也去掉那个字母，另外重录）
seg = [x for k, x in enumerate(seg) if str(k) not in os.environ.get('DROP', '').split(',')]
assert len(seg) == 2*len(ids), seg
for k, i in enumerate(ids):
    a, z = seg[2*k][1]+.05, seg[2*k+1][0]-.05
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-ss', f'{a:.3f}', '-t', f'{z-a:.3f}', '-an', '-r', '30', '-vf', 'scale=886:-2', '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', f'{out}/{i}.mp4'], check=True)
    print(i, round(z-a, 2), '秒')
# 起笔＝第一处画面变化；出分＝变化最大的一帧（版面整体下移）
rp = Path.home()/'projects/AlphabetLearningFramework/apps/_qa/build/integration_response_data.json'
val = (json.loads(rp.read_text()) if rp.exists() else {}) or {}
val.update(dict(a.split('=') for a in sys.argv[4:]))   # 手工补：ko_kai=92%
for i in ids:
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{out}/{i}.mp4', '-vf', 'scale=222:480,format=gray', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    g = np.frombuffer(b, np.uint8).reshape(-1, 480, 222).astype(np.int16)[:, 40:]
    d = (np.abs(np.diff(g, axis=0)) > 40).sum((1, 2)); k = int(d.argmax()); st = int(np.argmax(d[8:] > 3))+8
    assert st < k, (i, st, k)
    Path(out, i+'.json').write_text(json.dumps(dict(draw=round(st/30, 2), score=round((k+1)/30, 2), value=val[i]))); print(i, st/30, (k+1)/30, val[i])
