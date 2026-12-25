"""把 1224 审计出的 16 条片的旧曲减掉、铺新曲；画面流直接拷贝。
    python3 scripts/subtract_bgm_batch.py <video_id> ...    输出 projects/_review/bgm16/<id>.mp4（不动库文件）"""
import json, re, sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from subtract_bgm import *
P, L, OUT = ROOT / 'projects', Path('/Users/zhenyusong/projects/lang1000/marketing/video'), ROOT / 'projects/_review/bgm16'
TS = {i: ('series_signboard/thai_signboard_real_%02d.mp4' % (i - 1040), 'thai-signboard-real-202611/composition/ep%02d' % (i - 1040), 'cards') for i in (1042, 1046, 1047, 1048, 1049, 1050, 1052, 1054, 1055)}
JOBS = {**TS, 1140: ('vietnamese/series_signboard/viet_signboard_real_03.mp4', 'viet-signboard-real-202612/composition/ep02', 'cards'),
        1195: ('vietnamese/series_viet_name/viet_name_1219_casual_nickname.mp4', 'viet-nickname-1219-01-casual/composition', 'cards'),
        1101: ('series_high_freq_word/thai_high_freq_duai.mp4', 'thai-1000-duai-5-uses/composition', 'scan'),
        736: ('series_nickname/thai_engname_05_garan.mp4', 'thai-1000-engname-05-garan/composition', 'scan'),
        1003: ('series_textbook/thai_book_jichu_20_r2.mp4', 'thai-book-jichu-20-seasons/composition', 'scan'),
        1252: ('vietnamese/series_misc/viet_chat_slang_2026.mp4', 'viet-1000-chat-slang-2026/composition', 'scan'),
        1253: ('vietnamese/series_misc/viet_hot10_2026.mp4', 'viet-1000-hot10-2026/composition', 'scan')}
def scan_env(p, n):
    """其余几条的候选音量曲线：(说话前后留边, 说话时压到几成, 首尾淡入淡出秒数)；取空档残留最小的。"""
    t = np.arange(int(n / SR * 30) + 2) / 30; D = p['totalSeconds']; rs = p.get('speak') or []
    sp = np.zeros(len(t), bool)
    for a, b in rs: sp |= (t >= a) & (t <= b)
    for pre, post, k in ((.15, .2, .6), (.2, .3, .5), (0, 0, 1.0)):
        d = np.zeros(len(t), bool)
        for a, b in rs: d |= (t >= a - pre) & (t <= b + post)
        for fi, fo in ((0, 0), (1, 1), (.5, 1), (1, 1.5), (1, 2), (0, 1), (1, 2.2)):
            v = np.where(d, k, 1.) * (np.interp(t, [0, fi], [0, 1]) if fi else 1) * (np.interp(t, [D - fo, D], [1, 0]) if fo else 1)
            yield (pre, k, fi, fo), np.repeat(v, SR // 30)[:n], np.repeat(sp, SR // 30)[:n]
def quiet_mask(mix, sp):
    """没人说话的 0.1 秒块（按电平自动挑，兼顾没有 speak 记录的片）。"""
    b = SR // 10; m = len(mix) // b; e = 10 * np.log10((mix[:m * b] ** 2).reshape(m, b, 2).mean((1, 2)) + 1e-12)
    lo = np.percentile(e, 20) + 3; q = np.repeat(e < lo, b); q = np.pad(q, (0, len(mix) - len(q)))
    return q & ~sp if (q & ~sp).sum() > SR else q
def run(i):
    mp4, comp, kind = JOBS[i]; src = L / mp4; lib = P / comp.split('/')[0] / f'assets/library_old_bgm_{i}.mp4'
    src = lib if lib.exists() else src
    mix, tune, new = dec(src), dec(OLD), dec(NEW); n = len(mix); p = json.loads((P / comp / 'props.json').read_text())
    if kind == 'cards':
        env, sp = env_cards(p, n); env = np.pad(env, (0, n - len(env))); sp = np.pad(sp, (0, n - len(sp))); M, info = fit(mix, tune, env, (~sp) & (env > .05)); tag = 'cards'
    else:
        if 'bgmFrames' in p: tune = np.pad(tune, ((0, max(0, p['bgmFrames'] * 1600 - len(tune))), (0, 0)))[:p['bgmFrames'] * 1600]
        best = None
        for tag_, env_, sp in scan_env(p, n):
            env_ = np.pad(env_, (0, n - len(env_))); sp = np.pad(sp, (0, n - len(sp))); M_, f = fit(mix, tune, env_, quiet_mask(mix, sp))
            if best is None or f['gap_after'] < best[2]['gap_after']: best = (env_, M_, f, tag_)
        env, M, info, tag = best
    voice = mix - M; rms = lambda x: np.sqrt((x ** 2).mean())
    bed = looped(new, n) * env[:, None] * info['gain'] * rms(tune) / rms(new[:n] if len(new) > n else new)
    if kind == 'scan' and tag[3] == 0: f = np.arange(n) / SR; bed *= np.clip((n / SR - f) / 1.5, 0, 1)[:, None]
    out = voice + bed; pk = np.abs(out).max(); out *= min(1, .97 / pk)
    OUT.mkdir(parents=True, exist_ok=True); dst = OUT / f'{i}.mp4'
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-i', str(src), '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-map', '0:v:0', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', str(dst)], input=out.astype('f4').tobytes(), check=True)
    return i, tag, {k: float(v) for k, v in info.items()}, 'peak', round(float(pk), 2)
if __name__ == '__main__':
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as e:
        for r in e.map(run, map(int, sys.argv[1:] or JOBS)): print(*r, flush=True)
