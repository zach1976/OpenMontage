#!/usr/bin/env python3
"""第 15 首：BNK48 × TSH48《天灯愿 Sky Lantern Wish》泰语桥段四句 · 清迈天灯节（2026-11-25 用户指令）。

画面全部是豆包生成的天灯节短片（projects/_shared/yipeng/clips），不用官方 MV 画面；声音是官方 MV 原唱。
词卡 = 一盏天灯：听原唱（暗）→ 示范（点着）→ 跟读 → 意思 → 松手升空。

    python3 scripts/build_song15.py [--render]

歌词：官方 MV 简介与官方泰文字幕（sky.th.vtt）。时间：Demucs 人声 + whisper 强制对齐（medium / large-v3-turbo 两模型相差 ≤0.1s）。
"""
from __future__ import annotations

import asyncio
import json
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
PID = 'thai-1000-song-15-sky-lantern'
P = ROOT / 'projects' / PID
PUB = P / 'composition/public'
CLIPS = {k: ROOT / f'projects/_shared/yipeng/clips/{n}.mp4' for k, n in [('A', 'A_release'), ('B', 'B_sky')]}
ORIG = P / 'assets/audio/original.mp3'
URL = 'https://www.youtube.com/watch?v=HpQ9B13uv0w'
FPS = 30
SONG = (186.02, 201.50)

# 官方简介写「สุดปรายฟ้า」，ปราย 是「撒」，「天边」的规范拼写是 ปลายฟ้า → 统一成规范写法（决策日志 s15-spelling）
LINES = [
    {'at': 186.10, 'zh': '如果你的心，不随风动摇', 'chunks': [(186.12, 'ถ้าหากว่า', '塔哈瓦'), (186.84, 'หัวใจ', '华斋'), (187.89, 'เธอ', '特'), (188.28, 'ไม่หวั่นไหว', '麦弯外'), (188.96, 'ไปตามลม', '拜丹隆')]},
    {'at': 189.95, 'zh': '我等候的爱，愿它随灯飘去', 'chunks': [(189.96, 'ความรัก', '宽拉'), (190.38, 'ที่ฉันคอย', '提产阔'), (191.86, 'ขอจง', '考钟'), (192.34, 'ล่องลอย', '龙洛'), (192.78, 'ไปตามโคม', '拜丹空')]},
    {'at': 193.76, 'zh': '光芒闪耀，升到天边', 'chunks': [(193.76, 'แสงประกาย', '散巴该'), (194.42, 'ส่อง', '宋'), (195.00, 'ล่องลอย', '龙洛'), (195.58, 'ขึ้นสูง', '肯松'), (196.56, 'สุดปลายฟ้า', '素摆发')]},
    {'at': 198.08, 'zh': '让爱停在你心里', 'chunks': [(198.08, 'ให้รัก', '海拉'), (198.50, 'มาหยุดไว้', '妈育外'), (199.40, 'ที่ใจเธอ', '提斋特')]},
]
WORDS = [  # (泰语, 谐音, 中文, 中文配音, 原唱起, 止)
    ('หัวใจ', '华斋', '心', '心。', 186.80, 187.88),
    ('ไม่หวั่นไหว', '麦弯外', '不动摇', '不动摇。', 188.22, 189.00),
    ('ตามลม', '丹隆', '随风', '随着风。', 189.10, 189.92),
    ('ความรัก', '宽拉', '爱', '爱。', 189.92, 190.46),
    ('ล่องลอย', '龙洛', '飘荡', '飘荡。', 194.96, 195.64),
    ('ตามโคม', '丹空', '随着天灯', '随着天灯。', 192.92, 193.78),
    ('แสงประกาย', '散巴该', '光芒', '光芒。', 193.74, 194.46),
    ('สุดปลายฟ้า', '素摆发', '天边', '天边。', 196.50, 198.06),
    ('ที่ใจเธอ', '提斋特', '在你心里', '在你心里。', 199.36, 201.20),
]
NARR = {
    'intro_zh': '清迈天灯节，成千上万盏灯，同一刻放飞。这首《天灯愿》唱的是：不敢说的喜欢，交给天灯。',
    'bridge_zh': '九个词，九盏灯，一起放飞。再跟着唱一遍。',
    'outro_zh': '想听懂更多泰语歌，跟着泰语千词学。在泰国生活，够用了。',
}
TH_SAY = {}  # 2026-11-25 Premwadee 对本集 7 个词全部 NoAudioReceived → 全集用 Niwat
EDIT = json.loads((ROOT / 'scripts/song15/edit.json').read_text())   # 镜头表：各段用哪个镜头、从哪到哪


def save(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def dur(path: Path) -> float:
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)], text=True))


def ff(*args: str) -> None:
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *args], check=True)


def film(name: str, shots: list, need: float) -> str:
    """shots: [[clip, in, out, 目标秒], ...]；最后一个镜头补足到 need。"""
    parts, left = [], need
    for k, (c, a, b, d) in enumerate(shots):
        d = left if k == len(shots) - 1 else min(d, left)
        left -= d
        src = dur(CLIPS[c])
        b = min(b, src - .05)
        k_speed = min(max(d / (b - a), .6), EDIT['max_slow'])
        out = P / f'assets/video/{name}_{k}.mp4'
        slow = f'minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:vsbmc=1' if k_speed > 1.05 else f'fps={FPS}'
        ff('-ss', f'{a}', '-to', f'{b}', '-i', str(CLIPS[c]), '-an', '-vf',
           f'{EDIT["pre"]}setpts={k_speed:.4f}*(PTS-STARTPTS),{slow},scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,'
           f'tpad=stop_mode=clone:stop_duration=6,trim=duration={d:.3f},setpts=PTS-STARTPTS', '-c:v', 'libx264', '-crf', '15', '-pix_fmt', 'yuv420p', str(out))
        parts.append(out)
        if left <= 0.01:
            break
    lst = P / f'assets/video/{name}.txt'
    lst.write_text(''.join(f"file '{p}'\n" for p in parts))
    ff('-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', str(PUB / f'video/{name}.mp4'))
    return f'{name}.mp4'


async def synth(path: Path, text: str, lang: str) -> None:
    if path.exists() and path.stat().st_size > 500:
        return
    voice, rates = (('zh-CN-XiaoxiaoNeural', ['-3%', '+0%']) if lang == 'zh' else ('th-TH-NiwatNeural', ['-22%', '-15%']))
    raw, last = path.with_name(path.stem + '_raw.mp3'), None
    for attempt in range(8):
        try:
            await edge_tts.Communicate(text, voice=voice, rate=rates[attempt % 2]).save(str(raw))
            if raw.stat().st_size < 1000:
                raise RuntimeError('empty TTS')
            break
        except Exception as e:  # noqa: BLE001
            last = e
            await asyncio.sleep(min(3 * (attempt + 1), 12))
    else:
        raise RuntimeError(f'TTS 失败：{text}（{last}）')
    ff('-i', str(raw), '-af', 'silenceremove=start_periods=1:start_silence=0.02:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_silence=0.08:start_threshold=-45dB,areverse,loudnorm=I=-16:TP=-1.5', '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '192k', str(path))
    raw.unlink()


async def audio() -> None:
    q = [(P / f'assets/audio/{k}.mp3', v, 'zh') for k, v in NARR.items()]
    for i, (th, _x, _z, say, a, b) in enumerate(WORDS, 1):
        q += [(P / f'assets/audio/w{i:02d}_th.mp3', TH_SAY.get(th, th), 'th'), (P / f'assets/audio/w{i:02d}_zh.mp3', say, 'zh')]
        src = P / f'assets/audio/w{i:02d}_source.mp3'
        ff('-ss', str(a), '-to', str(b), '-i', str(ORIG), '-af', 'afade=t=in:d=0.04,areverse,afade=t=in:d=0.08,areverse', '-c:a', 'libmp3lame', '-b:a', '192k', str(src))
    for row in q:
        await synth(*row)
    for f in (P / 'assets/audio').glob('*.mp3'):
        shutil.copy2(f, PUB / 'audio' / f.name)


def setup() -> None:
    for s in ['video', 'images', 'audio', 'fonts', 'app']:
        (PUB / s).mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / 'projects/thai-1000-song-14-kheedkan/composition/public/fonts/Sarabun-Bold.ttf', PUB / 'fonts/Sarabun-Bold.ttf')
    shutil.copy2(ROOT / 'remotion-composer/public/app/app_icon.png', PUB / 'app/app_icon.png')
    for n in ['Composition.tsx', 'Root.tsx', 'index.tsx']:
        shutil.copy2(ROOT / 'scripts/song15' / n, P / 'composition' / n)
    c, t = EDIT['cover']
    ff('-ss', str(t), '-i', str(CLIPS[c]), '-frames:v', '1', '-vf', f'{EDIT["pre"]}scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920', '-q:v', '2', str(PUB / 'images/cover.jpg'))


def bed() -> None:
    # 词卡段的垫乐：同一首歌间奏（3:21–3:38，无人声）去人声轨，头尾交叉溶解循环；先归一到 −13.8dB 再由 gain 控
    out, src = PUB / 'audio/bed.mp3', P / 'assets/music/interlude.wav'
    if not out.exists():
        x = ';'.join(['[0][0]acrossfade=d=2[a1]', '[a1][0]acrossfade=d=2[a2]', '[a2][0]acrossfade=d=2[a3]', '[a3][0]acrossfade=d=2[o]']).replace('[0]', '[0:a]')
        ff('-i', str(src), '-filter_complex', x, '-map', '[o]', '-c:a', 'libmp3lame', '-b:a', '192k', str(out))


def build() -> dict:
    cur, blocks = 0, []

    def clip(n: str) -> dict:
        return {'file': n, 'dur': dur(PUB / 'audio' / n)}

    def add(b: dict, sec: float, shots: list) -> None:
        nonlocal cur
        b['startFrame'], b['frames'] = cur, max(1, round(sec * FPS))
        b['video'] = film(b['id'], shots, b['frames'] / FPS + .1)
        cur += b['frames']
        blocks.append(b)

    song = SONG[1] - SONG[0]
    add({'id': 'song_open', 'kind': 'song_open', 'songStart': SONG[0], 'songEnd': SONG[1]}, song, EDIT['song_open'])
    n = clip('intro_zh.mp3')
    add({'id': 'intro', 'kind': 'intro', 'nar': n}, n['dur'] + .4, EDIT['intro'])
    for i, (th, xie, zh, *_r) in enumerate(WORDS, 1):
        s, t, z = clip(f'w{i:02d}_source.mp3'), clip(f'w{i:02d}_th.mp3'), clip(f'w{i:02d}_zh.mp3')
        ta = s['dur'] + .2
        fa = ta + t['dur'] + .08
        za = fa + max(.95, t['dur'] + .3)      # 跟读空档按词长走
        add({'id': f'w{i:02d}', 'kind': 'word', 'index': i - 1, 'th': th, 'xie': xie, 'zh': zh, 'source': s, 'thaiAt': round(ta, 3), 'followAt': round(fa, 3), 'zhAt': round(za, 3)},
            za + z['dur'] + 1.0, [EDIT['words'][(i - 1) % len(EDIT['words'])]])
    n = clip('bridge_zh.mp3')
    add({'id': 'bridge', 'kind': 'bridge', 'nar': n}, n['dur'] + .5, EDIT['bridge'])
    add({'id': 'song_replay', 'kind': 'song_replay', 'songStart': SONG[0], 'songEnd': SONG[1]}, song, EDIT['song_replay'])
    n = clip('outro_zh.mp3')
    add({'id': 'outro', 'kind': 'outro', 'nar': n}, n['dur'] + .6, EDIT['outro'])

    bi = {b['id']: b for b in blocks}
    b0, b1 = bi['intro']['startFrame'], bi['song_replay']['startFrame']
    speak = []
    for b in blocks:
        s0 = b['startFrame'] / FPS
        if b.get('nar'):
            speak.append([s0, s0 + b['nar']['dur']])
        if b['kind'] == 'word':
            speak += [[s0, s0 + b['source']['dur']], [s0 + b['thaiAt'], s0 + b['followAt'] - .08], [s0 + b['zhAt'], s0 + b['zhAt'] + .4]]
    lab = {'song_open': '先听原唱', 'intro': '歌曲介绍', 'bridge': '九盏灯一起放', 'song_replay': '跟着唱一遍', 'outro': '片尾'}
    review = [{'id': b['id'], 'label': b.get('th') or lab[b['kind']], 'start': b['startFrame'] / FPS, 'end': (b['startFrame'] + b['frames']) / FPS, 'title': b.get('zh') or lab[b['kind']],
               'text': b.get('zh') or NARR.get(b.get('nar', {}).get('file', '')[:-4]) or lab[b['kind']], 'credit': '画面：豆包 AI 生成' + ('；原唱：BNK48 × TSH48 官方 MV' if b['kind'] in ('song_open', 'song_replay', 'word') else '')} for b in blocks]
    props = {'fps': FPS, 'totalFrames': cur, 'totalSeconds': cur / FPS, 'title': '天灯愿 Sky Lantern Wish',
             'lines': [{'at': l['at'], 'zh': l['zh'], 'th': ' '.join(c[1] for c in l['chunks']), 'chunks': [{'at': a, 'text': t, 'xie': x} for a, t, x in l['chunks']]} for l in LINES],
             'words': [{'th': w[0], 'zh': w[2]} for w in WORDS], 'bed': {'startFrame': b0, 'frames': b1 - b0, 'gain': .085}, 'speak': speak, 'blocks': blocks, 'review_timeline': review}
    save(P / 'composition/props.json', props)
    save(P / 'artifacts/props.json', props)
    save(P / 'artifacts/script.json', {'version': '1.0', 'title': '天灯愿 Sky Lantern Wish｜清迈天灯节学唱泰语歌', 'total_duration_seconds': props['totalSeconds'],
        'sections': [{'id': r['id'], 'label': r['label'], 'text': r['text'], 'start_seconds': r['start'], 'end_seconds': r['end']} for r in review],
        'metadata': {'source_url': URL, 'language': 'th+zh', 'tts': {'zh': 'zh-CN-XiaoxiaoNeural -3%', 'th': 'th-TH-NiwatNeural -22%'}, 'footage': '豆包网页版视频生成（每日免费额度）'}})
    save(P / 'artifacts/research_brief.json', {'version': '1.0', 'topic': '清迈天灯节 × 泰语歌《天灯愿》', 'research_date': str(date.today()),
        'research_summary': '用户要清迈天灯节万人放灯画面配泰语歌做教学。选《天灯愿 Sky Lantern Wish》：BNK48 与 TSH48 2026-01 合作单曲，泰语部分写的就是天灯；取桥段四句（3:06–3:21）。',
        'sources': [{'url': URL, 'title': '【MV full】Sky Lantern Wish (天灯愿) / BNK48 & TSH48', 'used_for': '原唱音频、官方歌词与泰文字幕', 'reliability': 'primary'},
                    {'url': 'https://www.naewna.com/entertain/943955', 'title': 'Naewna', 'used_for': '检索结果：中文名与背景', 'reliability': 'secondary'}]})
    save(P / 'artifacts/decision_log.json', {'version': '1.0', 'project_id': PID, 'decisions': [
        {'decision_id': 's15-song', 'stage': 'proposal', 'category': 'music', 'subject': '歌曲', 'selected': 'sky-lantern-wish', 'reason': '歌词就是天灯节，且为中泰合唱，官方给了泰文歌词', 'user_visible': True,
         'options_considered': [{'option_id': 'sky-lantern-wish', 'label': '天灯愿（BNK48×TSH48）', 'score': 1, 'reason': '题材完全对应'},
                                {'option_id': 'ploi', 'label': 'ปล่อย 放手（Pop Pongkool）', 'score': .6, 'reason': '「放」一语双关，但歌词与天灯无关'},
                                {'option_id': 'loykrathong', 'label': 'รำวงลอยกระทง', 'score': .5, 'reason': '水灯不是天灯，曲风欢快撑不起震撼'}]},
        {'decision_id': 's15-footage', 'stage': 'assets', 'category': 'provider_selection', 'subject': '画面', 'selected': 'doubao', 'reason': '用户指定豆包；用每日免费额度', 'user_visible': True,
         'options_considered': [{'option_id': 'doubao', 'label': '豆包网页版视频生成', 'score': 1, 'reason': '用户指定'}, {'option_id': 'official-mv', 'label': '官方 MV', 'score': .3, 'reason': '系列惯例，但本片用户要天灯节画面', 'rejected_because': '用户指定豆包画面'}]},
        {'decision_id': 's15-spelling', 'stage': 'script', 'category': 'text', 'subject': 'ปรายฟ้า / ปลายฟ้า', 'selected': 'standard', 'reason': '「天边」规范拼写是 ปลายฟ้า，官方简介 ปราย 疑为笔误', 'user_visible': True,
         'options_considered': [{'option_id': 'standard', 'label': 'ปลายฟ้า', 'score': 1, 'reason': '规范写法'}, {'option_id': 'as-is', 'label': 'ปรายฟ้า', 'score': .3, 'reason': '照官方简介'}]},
        {'decision_id': 's15-runtime', 'stage': 'proposal', 'category': 'render_runtime_selection', 'subject': 'Video composition runtime', 'selected': 'remotion', 'reason': '与歌曲课系列同一套', 'user_visible': False,
         'options_considered': [{'option_id': 'remotion', 'label': 'Remotion', 'score': 1, 'reason': '逐帧歌词同步，系列沿用'}, {'option_id': 'hyperframes', 'label': 'HyperFrames', 'score': .5, 'reason': '可做，但要重写歌词同步', 'rejected_because': '系列一致性'}]}]})
    pj = P / 'artifacts/publish.json'
    meta = json.loads(pj.read_text()) if pj.exists() else {}
    meta.update({'series_id': 1, 'sub_series': '泰语神曲', 'slug': 'thai_song_15_sky_lantern', 'title': '清迈万人天灯节学唱天灯愿',
        'publish_copy': '清迈万人天灯节学唱天灯愿\n清迈天灯节的夜里，听懂这首中泰合唱《天灯愿》。先听原唱四句，再学九个词，每个词一盏灯，学完就放飞，最后跟着整段唱一遍。每个词都有中文谐音。\n声明：本视频画面由AI生成。\n\n#泰语 #泰语学习 #泰语千词 #泰语歌曲 #清迈天灯节 #天灯愿',
        'wechat_copy': '清迈万人天灯节学唱天灯愿 #泰语 #泰语学习 #泰语千词',
        'idea_notes': '豆包生成天灯节画面，发布须勾 AI 声明',
        'credits': f'歌曲：BNK48 & TSH48《Sky Lantern Wish 天灯愿》官方 MV {URL}；画面：豆包 AI 生成；中文教学与剪辑：泰语千词。'})
    save(pj, meta)
    print(PID, round(cur / FPS, 2), 's', flush=True)
    return props


def render() -> Path:
    out_dir = P / 'renders'
    out_dir.mkdir(exist_ok=True)
    n = len(list(out_dir.glob('final_v*.mp4'))) + 1
    out = out_dir / f'final_v{n}.mp4'
    subprocess.run(['npx', 'remotion', 'render', str(P / 'composition/index.tsx'), 'SkyLanternLesson', str(out), f'--props={P / "composition/props.json"}', f'--public-dir={PUB}',
                    '--codec=h264', '--crf=19', '--audio-codec=aac', '--concurrency=4', '--timeout=120000', '--log=error'], cwd=ROOT / 'remotion-composer', check=True)
    ff('-i', str(out), '-frames:v', '1', '-q:v', '2', str(out_dir / f'cover_v{n}.jpg'))
    meta = json.loads((P / 'artifacts/publish.json').read_text())
    meta['video_path'], meta['cover_path'] = f'renders/final_v{n}.mp4', f'renders/cover_v{n}.jpg'
    save(P / 'artifacts/publish.json', meta)
    print('rendered', out, round(dur(out), 2), flush=True)
    return out


async def main() -> None:
    if '--audio' in sys.argv:
        (PUB / 'audio').mkdir(parents=True, exist_ok=True)
        await audio()
        return
    setup()
    bed()
    await audio()
    build()
    if '--render' in sys.argv:
        render()


if __name__ == '__main__':
    asyncio.run(main())
