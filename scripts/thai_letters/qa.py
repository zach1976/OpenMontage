"""成片检查：qa.py id…（每条一行；多条 3 路并行）。
规格 1080x1920/30fps/有声/时长一致 · 静止>3 秒 · 平均亮度 · 响度 · 每段配音高出垫乐 ≥6dB（相对判据）· 第 0 帧不空"""
import sys, json, subprocess as sp, re, numpy as np, soundfile as sf
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from write_data import ORDER
PJ = Path(__file__).resolve().parents[2]/'projects'
def one(c):
    P = PJ/c if c.startswith('thai-') else next(PJ.glob('thai-letter-pair-*-'+c.replace('_',''))) if '-' in c else PJ/f"thai-letter-write-{ORDER.index(c)+1:02d}-{c.replace('_','-')}"; pr = json.loads((P/'composition/props.json').read_text()); bad = []
    v = max(P.glob('renders/*_v*.mp4'), key=lambda f: f.stat().st_mtime, default=None)
    if not v: return c, ['没有成片'], ''
    st = json.loads(sp.run(['ffprobe','-v','error','-show_streams','-of','json',v],capture_output=True).stdout)['streams']; vs = next(s for s in st if s['codec_type']=='video')
    if (vs['width'],vs['height'],vs['r_frame_rate']) != (1080,1920,'30/1'): bad.append('规格')
    if not any(s['codec_type']=='audio' for s in st): bad.append('无声轨')
    if abs(float(vs['duration'])-pr['total'])>.15: bad.append(f"时长 {vs['duration']} vs {pr['total']}")
    if v.stat().st_mtime < (P/'composition/props.json').stat().st_mtime: bad.append('成片比数据旧')
    f = np.frombuffer(sp.run(['ffmpeg','-v','error','-i',v,'-an','-vf','fps=2,scale=270:480:flags=area,format=gray','-f','rawvideo','-'],capture_output=True).stdout,np.uint8).reshape(-1,480,270).astype(np.int16)
    ch = list((np.abs(f[1:]-f[:-1])>10).mean((1,2)))+[1]; s0 = None; still = 0
    for i,x in enumerate(ch):
        if x < .006: s0 = i if s0 is None else s0
        elif s0 is not None: still = max(still,(i-s0)/2); s0 = None
    if still > 3: bad.append(f'静止 {still}s')
    if f.mean() < 150: bad.append('偏暗')
    if f[0].std() < 8: bad.append('封面空')
    e = sp.run(['ffmpeg','-nostats','-i',v,'-vn','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr
    L = float(re.findall(r'I:\s+(-?[\d.]+) LUFS',e)[-1]); K = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS',e)[-1])
    if not -17.5 < L < -13 or K > -.5: bad.append(f'响度 {L}/{K}')
    a = np.frombuffer(sp.run(['ffmpeg','-v','error','-i',v,'-vn','-ac','1','-ar','16000','-f','f32le','-'],capture_output=True).stdout,np.float32); db = lambda s,e: 20*np.log10(np.sqrt((a[int(s*16000):int(e*16000)]**2).mean())+1e-9)
    R = pr['rows']; gaps = [(x['e']+.15,y['s']-.15) for x,y in zip(R,R[1:]) if y['s']-x['e']>.6]; base = np.median([db(*g) for g in gaps]); lo = min(db(r['s'],r['e'])-base for r in R)
    if lo < 6: bad.append(f'有段配音没响 +{lo:.1f}dB')
    return c, bad, f"{v.name} {pr['total']}s 静止{still} 亮{f.mean():.0f} {L}LUFS/{K} 配音最低+{lo:.0f}dB"
if __name__ == '__main__':
    n = 0
    with ThreadPoolExecutor(3) as ex:
        for c,b,i in ex.map(one, sys.argv[1:]): n += bool(b); print('✗' if b else '✓', c, i, ' '.join(b), flush=True)
    sys.exit(n > 0)
