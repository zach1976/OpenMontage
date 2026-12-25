#!/usr/bin/env python3
"""把 renders/_hook.mp4（新封面开头）接到库里旧片上：join_hook.py <vp id>…  → projects/_review/opt1224/<id>.mp4；声音原样拷贝。"""
import glob, json, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]; W = R/'projects/_review/opt1224'; V = {v['id']: v for v in json.load(open('/private/tmp/claude-501/s/511229673480/scratchpad/videos.json'))}
slug = {}
for f in glob.glob(str(R/'projects/thai-letter-*/artifacts/publish.json')): slug[json.load(open(f))['title']] = Path(f).parents[1]
for i in map(int, sys.argv[1:]):
    o = W/f'{i}.mp4'; P = slug[V[i]['title']]; h = P/'renders/_hook.mp4'; old = V[i]['file_path']
    if o.exists(): continue
    if not h.exists(): print('缺开头', i, P.name); continue
    n = int(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', str(h)]).decode().strip().strip(','))
    t = W/f'{i}.part.mp4'
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', str(h), '-i', old, '-filter_complex', f'[0:v]setpts=PTS-STARTPTS,format=yuv420p,setsar=1[a];[1:v]trim=start_frame={n},setpts=PTS-STARTPTS,format=yuv420p,setsar=1[b];[a][b]concat=n=2:v=1[v]', '-map', '[v]', '-map', '1:a', '-c:a', 'copy', '-c:v', 'h264_videotoolbox', '-b:v', '9M', '-r', '30', '-movflags', '+faststart', str(t)], check=True); t.rename(o); print('接好', i, P.name, n, flush=True)
