"""只换垫乐，画面逐帧不变：重渲音轨（wav）→ 与上一版成片的画面封装成新版本。

    python3 scripts/swap_bgm.py <project_id> <组件名> [新曲路径]
"""
import json, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
pid, comp = sys.argv[1:3]
tune = Path(sys.argv[3]) if len(sys.argv) > 3 else ROOT / 'projects/_shared/music/flow_sunny_day.mp3'
P = ROOT / 'projects' / pid
dur = lambda p: float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)], text=True))  # noqa: E731
n = max(int(f.stem.split('_v')[1]) for f in (P / 'renders').glob('final_v*.mp4') if '.' not in f.stem)
old, new, wav = P / f'renders/final_v{n}.mp4', P / f'renders/final_v{n + 1}.mp4', P / 'assets/audio_new_mix.wav'
shutil.copy2(tune, P / 'assets/music/bgm.mp3')
shutil.copy2(tune, P / 'composition/public/audio/bgm.mp3')
for f in (P / 'composition/props.json', P / 'artifacts/props.json'):
    d = json.loads(f.read_text())
    d['bgmFrames'] = int(dur(tune) * d['fps'])
    f.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
subprocess.run(['npx', 'remotion', 'render', str(P / 'composition/index.tsx'), comp, str(wav), f'--props={P / "composition/props.json"}', f'--public-dir={P / "composition/public"}', '--codec=wav', '--concurrency=2', '--timeout=180000', '--log=error'], cwd=ROOT / 'remotion-composer', check=True)
subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-i', str(old), '-i', str(wav), '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', 'volume=2.5dB,alimiter=limit=0.8:level=false', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', str(new)], check=True)
wav.unlink()
shutil.copy2(P / f'renders/cover_v{n}.jpg', P / f'renders/cover_v{n + 1}.jpg')
j = P / 'artifacts/publish.json'
m = json.loads(j.read_text())
m.update(video_path=f'renders/final_v{n + 1}.mp4', cover_path=f'renders/cover_v{n + 1}.jpg')
j.write_text(json.dumps(m, ensure_ascii=False, indent=2) + '\n')
print('done', new, round(dur(old), 2), '→', round(dur(new), 2))
