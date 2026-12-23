"""第 16 首：Cykko《ถ้าบอกว่าฉันไม่ใช่คนไทย》（如果我说我不是泰国人）副歌逐词学（2026-12-22 用户给抖音链接）。

先听官方 MV 副歌 → 一句介绍 → 8 张词卡（原唱 → 示范 → 中文 → 再示范 + 跟读空档）→ 回听 → 片尾。
歌词取自官方 MV 简介；逐词时间 = Demucs 人声 + whisper find_alignment，存 artifacts/align.json。

    python3 scripts/build_song16.py [--render]
"""
from __future__ import annotations
import asyncio, hashlib, json, shutil, subprocess, sys
from pathlib import Path
import edge_tts

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lib.checkpoint import init_project  # noqa: E402

GIRL = '--girl' in sys.argv                    # 女生版：眠昼翻唱，教学内容与男声版相同
PID = 'thai-1000-song-16-not-thai' + ('-girl' if GIRL else '')
P = ROOT / 'projects' / PID
PUB = P / 'composition/public'
MV = ROOT / 'projects/thai-1000-song-16-not-thai/assets/video/official_mv.mp4'
CACHE = ROOT / 'projects/thai-1000-song-16-not-thai/assets/tts_cache'
URL = 'https://www.youtube.com/watch?v=izdYe0gO1FU'
NAME = '如果我不是泰国人甜妹版｜眠昼翻唱 副歌逐词学' if GIRL else '如果我说我不是泰国人｜Cykko 副歌逐词学'
SRC = 'https://www.youtube.com/watch?v=qGOaR-is0UA'      # 女生版音源（眠昼翻唱）
REF = 'https://v.douyin.com/g_t6lK1bwrQ/'
FPS = 30
VF = 'scale=1280:720,crop=1080:720:{x}:0,fps=30'
# 每句：中文 + [(泰文块, 谐音)]。时间从 align.json 取
LINES = [
    ('如果我说我不是泰国人', [('ถ้าบอกว่า', '踏伯瓦'), ('ฉันไม่ใช่', '产麦猜'), ('คนไทย', '坤泰')]),
    ('那我还有机会吗', [('แล้วฉันยัง', '撩产央'), ('มีโอกาสไหม', '咪欧嘎麦')]),
    ('如果你说的我听不懂', [('ถ้าพูดมา', '踏普妈'), ('ไม่เข้าใจ', '麦考栽')]),
    ('那我就去学泰语', [('ฉันจะไป', '产甲拜'), ('เรียนภาษาไทย', '连帕萨泰')]),
    ('可它真的难到要命', [('แต่มันก็', '呆曼果'), ('ยากชิบหาย', '雅戚海')]),
    ('能给我一点时间吗', [('ฉันขอ', '产考'), ('เวลาหน่อย', '威拉诺'), ('ได้ไหม', '代麦')]),
    ('泰语字母 ด ต บ', [('ด เด็ก', '多德'), ('ต เต่า', '多刀'), ('บ ใบไม้', '波拜麦')]),
    ('你好，最近好吗', [('สวัสดี', '萨瓦迪'), ('สบายดีไหม', '萨拜迪麦')]),
]
# 每句整句教、唱到的每个词都拆（2026-12-22 用户：「他唱的好多词 还是没有教」）
# (泰文, 谐音, 屏上中文, 中文配音, TTS 文本或 None=app 录音)
# 中文配音不用多音字：单字「还」被念成 huán（2026-12-22 用户打回），改「仍然」；「难得」改「难到」
_ = None
CHAN, THA, THAI, MAI_Q = ('ฉัน', '产', '我', '我。', _), ('ถ้า', '踏', '如果', '如果。', _), ('ไทย', '泰', '泰国', '泰国。', _), ('ไหม', '麦', '吗', '吗，表示提问。', _)
PARTS = [
    [THA, ('บอกว่า', '伯瓦', '说', '说。', 'บอกว่า'), CHAN, ('ไม่ใช่', '麦猜', '不是', '不是。', _), ('คน', '坤', '人', '人。', _), THAI],
    [('แล้ว', '撩', '那么', '那么。', _), CHAN, ('ยัง', '央', '仍然', '仍然。', _), ('มี', '咪', '有', '有。', _), ('โอกาส', '欧嘎', '机会', '机会。', _), MAI_Q],
    [THA, ('พูด', '普', '说话', '说话。', _), ('มา', '妈', '过来', '过来。', _), ('ไม่', '麦', '不', '不。', _), ('เข้าใจ', '考栽', '懂', '懂，明白。', _)],
    [CHAN, ('จะ', '甲', '会', '会，将要。', _), ('ไป', '拜', '去', '去。', _), ('เรียน', '连', '学', '学习。', _), ('ภาษา', '帕萨', '语言', '语言。', _), THAI],
    [('แต่', '呆', '但是', '但是。', _), ('มัน', '曼', '它', '它。', _), ('ก็', '果', '就是', '就是，加强语气。', _), ('ยาก', '雅', '难', '难。', _), ('ชิบหาย', '戚海', '要命', '要命。这是粗话，只跟熟朋友说。', 'ชิบหาย')],
    [CHAN, ('ขอ', '考', '请给', '请给我。', _), ('เวลา', '威拉', '时间', '时间。', _), ('หน่อย', '诺', '一点', '一点。', _), ('ได้ไหม', '代麦', '可以吗', '可以吗？', _)],
    [('ด เด็ก', '多德', '孩子的 ด', '孩子。', 'ดอ เด็ก'), ('ต เต่า', '多刀', '乌龟的 ต', '乌龟。', 'ตอ เต่า'), ('บ ใบไม้', '波拜麦', '树叶的 บ', '树叶。', 'บอ ใบไม้')],
    [('สวัสดี', '萨瓦迪', '你好', '你好。', _), ('สบายดี', '萨拜迪', '很好', '很好，身体好。', _), MAI_Q],
]
SAY = {6: '泰语字母，后面都带一个词。好比 A，苹果的 A。'}
TIP = {4: '这是粗话，只跟熟人说', 6: '好比 A，苹果的 A'}
# (整句泰文, 谐音, 中文, 中文配音, 提示, TTS 文本)
WORDS = [((' ' if i == 6 else '').join(t for t, _x in ch), (' ' if i == 6 else '').join(x for _t, x in ch), zh, SAY.get(i, zh + ('？' if zh[-1] in '吗' else '。')), TIP.get(i),
          'ดอ เด็ก ตอ เต่า บอ ใบไม้' if i == 6 else None) for i, (zh, ch) in enumerate(LINES)]
for _w, _p in zip(WORDS, PARTS, strict=True):     # 拆开必须能拼回整句歌词，一个词都不能漏；谐音也一样
    assert ''.join(x[0] for x in _p).replace(' ', '') == _w[0].replace(' ', '') and ''.join(x[1] for x in _p) == _w[1].replace(' ', ''), _w[0]
APP_AUDIO = Path('/Users/zhenyusong/projects/lang1000-account-card/apps/thai1000/assets/audio')
NARR = {'intro_zh': '这是女生翻唱的甜妹版。歌里讲一个中国男生，为了追泰国女生，去学泰语。' if GIRL else '唱歌的是一位中国说唱歌手。这首歌讲一个中国男生，为了追泰国女生，去学泰语。',
        'replay_zh': '最后，再完整的听一遍，看你能够听懂多少。'}      # 2026-12-22 用户：回顾页不要，但这句要留
BRAND = ROOT / 'projects/_shared/brand_outro/thai1000_brand_outro.mp3'
POSES = ['listen', 'speak', 'point', 'thumbs']


def save(p: Path, d) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n')


def dur(p: Path) -> float:
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)], text=True))


def ff(*a: str) -> None:
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *a], check=True)


async def synth(path: Path, text: str, lang: str) -> None:
    hit = CACHE / f'{hashlib.md5(f"{lang}|{text}".encode()).hexdigest()}.mp3'
    path.parent.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    if hit.exists():
        shutil.copy2(hit, path)
        return
    voice, rates = {'zh': ('zh-CN-XiaoxiaoNeural', ['+0%', '-3%']), 'th': ('th-TH-PremwadeeNeural', ['+0%', '-4%', '-6%', '-10%']), 'thm': ('th-TH-NiwatNeural', ['+0%', '-4%'])}[lang]
    raw = path.with_name(path.stem + '_tmp.mp3')
    err = None
    alts = [text] if lang == 'zh' else [text, text.replace(' ', ''), text + ' ']
    for k in range(12):
        try:
            await edge_tts.Communicate(alts[k // 4 % len(alts)], voice=voice, rate=rates[k % len(rates)]).save(str(raw))
            assert raw.stat().st_size > 1000
            break
        except Exception as e:  # noqa: BLE001
            err = e
            await asyncio.sleep(1)
    else:
        raise RuntimeError(f'TTS 失败 {text}: {err}')
    ff('-i', str(raw), '-af', 'silenceremove=start_periods=1:start_silence=0.02:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_silence=0.08:start_threshold=-45dB,areverse,' + ('' if lang == 'zh' else 'atempo=0.88,') + 'loudnorm=I=-17:TP=-2,aresample=44100', '-b:a', '192k', str(path))
    raw.unlink()
    shutil.copy2(path, hit)


async def tts() -> None:
    A = P / 'assets/audio'
    for k, v in NARR.items():
        await synth(A / f'{k}.mp3', v, 'zh')
    for i, (th, _x, _z, say, _t, th_say) in enumerate(WORDS, 1):
        if i != 7:      # 第 7 张的整句由三段字母全名拼成（tts_parts）
            await synth(A / f'w{i:02d}_th.mp3', th_say or th, 'thm')
        await synth(A / f'w{i:02d}_zh.mp3', say, 'zh')


async def tts_parts() -> None:
    A = P / 'assets/audio'
    for i, ps in enumerate(PARTS, 1):
        for k, (th, _x, _z, say, th_say) in enumerate(ps, 1):
            out = A / f'w{i:02d}p{k}_th.mp3'
            if th_say:
                await synth(out, th_say, 'thm' if th == 'บอกว่า' else 'th')
            else:
                ff('-i', str(APP_AUDIO / f'{hashlib.md5(th.encode()).hexdigest()[:12]}_word.mp3'), '-af', 'silenceremove=start_periods=1:start_silence=0.02:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_silence=0.08:start_threshold=-45dB,areverse,loudnorm=I=-17:TP=-2,aresample=44100', '-b:a', '192k', str(out))
            await synth(A / f'w{i:02d}p{k}_zh.mp3', say, 'zh')

    ff(*[y for k in (1, 2, 3) for y in ('-i', str(A / f'w07p{k}_th.mp3'))], '-filter_complex', '[0:a]apad=pad_dur=0.15[a];[1:a]apad=pad_dur=0.15[b];[a][b][2:a]concat=n=3:v=0:a=1[o]', '-map', '[o]', '-b:a', '192k', str(A / 'w07_th.mp3'))


def media(al: dict) -> None:
    for s in ('video', 'images', 'audio', 'fonts', 'app', 'mascot'):
        (PUB / s).mkdir(parents=True, exist_ok=True)
    s0, s1 = al['song']
    shots = al.get('shots')       # 女生版没有官方 MV：用原唱 MV 里不开口的镜头拼，免得女声配男生口型
    if shots:
        fc = ';'.join(f'[{k}:v]' + VF.format(x=100) + f',setpts=PTS-STARTPTS[v{k}]' for k in range(len(shots))) + ';' + ''.join(f'[v{k}]' for k in range(len(shots))) + f'concat=n={len(shots)}:v=1:a=0[o]'
        ff(*[y for a, d in shots for y in ('-ss', str(a), '-t', str(d), '-i', str(MV))], '-filter_complex', fc, '-map', '[o]', '-an', '-c:v', 'libx264', '-crf', '17', str(PUB / 'video/mv.mp4'))
    else:
        ff('-ss', str(s0), '-t', str(s1 - s0 + .5), '-i', str(MV), '-an', '-vf', VF.format(x=100), '-c:v', 'libx264', '-crf', '17', str(PUB / 'video/mv.mp4'))
    ff('-ss', str(al['intro_at']), '-t', '12', '-i', str(MV), '-an', '-vf', VF.format(x=100), '-c:v', 'libx264', '-crf', '17', str(PUB / 'video/intro.mp4'))
    # 开场封面也是动的（2026-12-22 用户：「开始画面不要用静止画面」）：满屏 MV，与原唱同步，从第 0 帧起播
    ff('-ss', str(al['cover'].get('at', s0)), '-t', str(al['cover'].get('dur', 2.5)), '-i', str(MV), '-an', '-vf', al['cover']['vf'] + ',fps=30', '-c:v', 'libx264', '-crf', '16', str(PUB / 'video/cover.mp4'))
    for i, (ln, (_a, b)) in enumerate(zip(al['lines'], al['words'], strict=True), 1):
        a = ln[0] - .05
        ff('-ss', f'{shots[i - 1][0] + .5 if shots else (_a + b) / 2:.2f}', '-i', str(MV), '-frames:v', '1', '-vf', 'crop=608:1080,scale=540:960', str(PUB / f'images/w{i:02d}.jpg'))
        ff('-ss', str(a), '-to', str(b), '-i', str(P / 'assets/audio/original.mp3'), '-af', 'afade=t=in:d=0.03,areverse,afade=t=in:d=0.07,areverse', '-b:a', '192k', str(P / f'assets/audio/w{i:02d}_source.mp3'))
    for f in (P / 'assets/audio').glob('*.mp3'):
        shutil.copy2(f, PUB / 'audio' / f.name)
    shutil.copy2(BRAND, PUB / 'audio/outro_zh.mp3')
    shutil.copy2(ROOT / 'remotion-composer/public/app/app_icon.png', PUB / 'app/app_icon.png')
    shutil.copy2(ROOT / 'projects/thai-1000-song-13-nalika-sai/composition/public/fonts/Sarabun-Bold.ttf', PUB / 'fonts/Sarabun-Bold.ttf')
    for k in POSES:
        shutil.copy2(ROOT / f'projects/_shared/mascot/thai/{k}.png', PUB / f'mascot/{k}.png')
    for n in ('Composition.tsx', 'Root.tsx', 'index.tsx'):
        shutil.copy2(ROOT / 'scripts/song16' / n, P / 'composition' / n)


def build(al: dict) -> None:
    from PIL import Image
    cur, blocks = 0, []

    def clip(n: str) -> dict:
        return {'file': n, 'dur': round(dur(PUB / 'audio' / n), 3)}

    def add(b: dict, sec: float) -> None:
        nonlocal cur
        b.update(startFrame=cur, frames=round(sec * FPS))
        cur += b['frames']
        blocks.append(b)

    s0, s1 = al['song']
    add({'id': 'song_open', 'kind': 'song_open', 'songStart': s0, 'songEnd': s1}, s1 - s0)
    n = clip('intro_zh.mp3')
    add({'id': 'intro', 'kind': 'intro', 'nar': n}, n['dur'] + .35)
    words = [{'th': th, 'xie': x, 'zh': z, **({'tip': t} if t else {})} for th, x, z, _s, t, _q in WORDS]
    for i, w in enumerate(words, 1):
        s, t, z = (clip(f'w{i:02d}_{k}.mp3') for k in ('source', 'th', 'zh'))
        za = s['dur'] + .2                      # 原唱 → 意思 → 逐词 → 整句跟读
        c, parts = za + z['dur'] + .3, []
        for k, (th, x, zh, _s, _q) in enumerate(PARTS[i - 1], 1):
            pt, pz = clip(f'w{i:02d}p{k}_th.mp3'), clip(f'w{i:02d}p{k}_zh.mp3')
            zz = c + pt['dur'] + .15
            parts.append({'th': th, 'xie': x, 'zh': zh, 'at': round(c, 3), 'zhAt': round(zz, 3)})
            c = zz + pz['dur'] + .28
        gap = c + t['dur']
        add({**w, 'id': f'w{i:02d}', 'kind': 'word', 'index': i - 1, 'source': s, 'zhAt': round(za, 3), 'parts': parts, 'againAt': round(c, 3), 'gapAt': round(gap, 3)}, gap + max(.95, t['dur'] + .35))
    n = clip('replay_zh.mp3')
    add({'id': 'replay_cue', 'kind': 'replay_cue', 'nar': n}, n['dur'] + .3)
    add({'id': 'song_replay', 'kind': 'song_replay', 'songStart': s0, 'songEnd': s1}, s1 - s0)
    n = clip('outro_zh.mp3')
    add({'id': 'outro', 'kind': 'outro', 'nar': n}, n['dur'] + .4)
    lab = {'song_open': '先听原唱副歌', 'intro': '这首歌讲什么', 'replay_cue': '再听一遍引导', 'song_replay': '再听一遍原唱', 'outro': '片尾：泰语千词'}
    say = {'intro': NARR['intro_zh'], 'replay_cue': NARR['replay_zh'], 'outro': '泰语千词，在泰国生活够用了'}
    rev = [{'id': b['id'], 'label': b.get('th') or lab[b['kind']], 'title': b.get('zh') or lab[b['kind']], 'start': b['startFrame'] / FPS, 'end': (b['startFrame'] + b['frames']) / FPS,
            'text': WORDS[b['index']][3] + '　'.join(f'{x[0]} {x[3]}' for x in PARTS[b['index']]) if b['kind'] == 'word' else say.get(b['kind'], lab[b['kind']]), 'credit': ('歌声 眠昼翻唱 · 画面 Cykko 官方 MV' if GIRL else 'Cykko 官方 MV') if 'song' in b['kind'] or b['kind'] in ('word', 'intro', 'replay_cue') else ''} for b in blocks]
    lines = [{'at': al['lines'][i][0], 'zh': zh, 'chunks': [{'at': a, 'text': t, 'xie': x} for a, (t, x) in zip(al['lines'][i], ch, strict=True)]} for i, (zh, ch) in enumerate(LINES)]
    ar = {}
    for k in POSES:
        w, h = Image.open(PUB / f'mascot/{k}.png').size
        ar[k] = round(w / h, 4)
    props = {'fps': FPS, 'totalFrames': cur, 'totalSeconds': cur / FPS, 'poster': {'t1': '甜妹版', 't2': '我不是泰国人'} if GIRL else {'t1': '如果我说我', 't2': '不是泰国人'}, 'outro': {'line1': '泰语千词', 'line2': '在泰国生活够用了'},
             'introText': {'l1': '甜妹版', 'l2': '女生来唱', 'credit': '翻唱 眠昼 · 原唱 Cykko', 'song': '女声', 'gain': 1.78} if GIRL else {'l1': '中国男生', 'l2': '为她学泰语', 'credit': 'Cykko · 官方 MV', 'song': '原唱', 'gain': 1},
             'mascotAr': ar, 'lines': lines, 'words': words, 'blocks': blocks, 'review_timeline': rev}
    save(P / 'composition/props.json', props)
    save(P / 'artifacts/props.json', props)
    save(P / 'artifacts/script.json', {'version': '1.0', 'title': NAME, 'total_duration_seconds': cur / FPS,
        'sections': [{'id': r['id'], 'label': r['label'], 'text': r['text'], 'start_seconds': r['start'], 'end_seconds': r['end']} for r in rev],
        'metadata': {'source_url': SRC if GIRL else URL, 'reference_url': REF, 'tts': {'zh': 'zh-CN-XiaoxiaoNeural', 'th': '整句 th-TH-NiwatNeural、单词 app 录音 / PremwadeeNeural，atempo 0.88'},
                     'tts_units': [{'id': f'w{i:02d}_th', 'lang': 'th', 'text': w[5] or w[0]} for i, w in enumerate(WORDS, 1)]
                     + [{'id': f'w{i:02d}p{k}_th', 'lang': 'th', 'text': x[4] or x[0]} for i, ps in enumerate(PARTS, 1) for k, x in enumerate(ps, 1)]}})
    src_dec = {'decision_id': 's16-source', 'stage': 'research', 'category': 'source_selection', 'subject': '女生版音源', 'selected': 'mianzhou', 'user_visible': True,
               'reason': '用户要女生版；与用户抖音链接里的音频比对相似度 0.894，是同一录音。没有官方 MV，画面用原唱官方 MV 里不开口的镜头',
               'options_considered': [{'option_id': 'mianzhou', 'label': '眠昼 甜妹版', 'score': 1, 'reason': '就是用户链接里的那一版'}, {'option_id': 'dewydays', 'label': 'DewyDays 女声版', 'score': .4, 'reason': '播放高', 'rejected_because': '标明是 AI 翻唱'}]}
    save(P / 'artifacts/decision_log.json', {'version': '1.0', 'project_id': PID, 'decisions': [
        src_dec if GIRL else {'decision_id': 's16-source', 'stage': 'research', 'category': 'source_selection', 'subject': '原唱版本', 'selected': 'official-mv', 'user_visible': True,
         'reason': '用户规矩：歌曲片用官方 MV；歌词以 MV 简介官方文本为准',
         'options_considered': [{'option_id': 'official-mv', 'label': 'Cykko 官方 MV', 'score': 1, 'reason': '官方上传、画面是 BTS 与泰语课本，切题'},
                                {'option_id': 'douyin-cover', 'label': '用户链接里的甜妹版翻唱', 'score': .5, 'reason': '第三方搬运的画面，且带硬字幕', 'rejected_because': '不是官方 MV'}]},
        {'decision_id': 's16-vulgar', 'stage': 'script', 'category': 'text', 'subject': 'ยากชิบหาย 粗话', 'selected': 'teach-all', 'user_visible': True, 'reason': '用户 2026-12-22 看 v2 后指定「后半截也要教」；屏上注明是粗话、只跟熟人说',
         'options_considered': [{'option_id': 'teach-all', 'label': '整词教 ยากชิบหาย', 'score': 1, 'reason': '用户指定'}, {'option_id': 'teach-yaak-only', 'label': '只教 ยาก', 'score': .4, 'reason': '初学者照搬会失礼', 'rejected_because': '用户要求后半截也教'}]},
        {'decision_id': 's16-runtime', 'stage': 'proposal', 'category': 'render_runtime_selection', 'subject': 'Video composition runtime', 'selected': 'remotion', 'user_visible': False, 'reason': '前 15 首同一做法，逐帧歌词同步',
         'options_considered': [{'option_id': 'remotion', 'label': 'Remotion', 'score': 1, 'reason': '系列沿用'}, {'option_id': 'hyperframes', 'label': 'HyperFrames', 'score': .4, 'reason': '无歌曲课底子'}]}]})
    pj = P / 'artifacts/publish.json'
    meta = json.loads(pj.read_text()) if pj.exists() else {}
    title = '如果我不是泰国人甜妹版' if GIRL else '如果我说我不是泰国人'
    tags = '#泰语 #学泰语 #泰语歌 #泰国神曲 #如果我不是泰国人'
    meta.update({'series_id': 1, 'sub_series': '泰语神曲', 'slug': 'thai_song_16_not_thai' + ('_girl' if GIRL else ''), 'title': title,
                 'publish_copy': f'{title}\n中国男生为了追泰国女生，去学泰语。先听{"女生翻唱的甜妹版" if GIRL else " Cykko 原唱"}副歌，再一句一句拆开学，每个词都讲到，最后回听一遍，看你能听懂几句。\n{tags}',
                 'wechat_copy': f'{title} {tags}', 'credits': (f'歌声：眠昼翻唱 {SRC}；原唱与' if GIRL else '歌曲与') + f'画面：Cykko《ถ้าบอกว่าฉันไม่ใช่คนไทย》官方 MV {URL}；中文教学与剪辑：泰语千词。'})
    save(pj, meta)
    print(PID, round(cur / FPS, 2), 's')


def render() -> None:
    n = len(list((P / 'renders').glob('final_v*.mp4'))) + 1
    out = P / f'renders/final_v{n}.mp4'
    subprocess.run(['npx', 'remotion', 'render', str(P / 'composition/index.tsx'), 'NotThaiLesson', str(out), f'--props={P / "composition/props.json"}', f'--public-dir={PUB}',
                    '--codec=h264', '--crf=19', '--audio-codec=aac', '--concurrency=2', '--timeout=180000', '--log=error'], cwd=ROOT / 'remotion-composer', check=True)
    tmp = out.with_suffix('.tmp.mp4')      # 整体 +3dB、限峰：成片约 -14 LUFS
    ff('-i', str(out), '-c:v', 'copy', '-af', 'volume=3dB,alimiter=limit=0.8:level=false', '-c:a', 'aac', '-b:a', '256k', str(tmp))
    tmp.replace(out)
    ff('-i', str(out), '-frames:v', '1', '-q:v', '2', str(P / f'renders/cover_v{n}.jpg'))
    m = json.loads((P / 'artifacts/publish.json').read_text())
    m['video_path'], m['cover_path'] = f'renders/final_v{n}.mp4', f'renders/cover_v{n}.jpg'
    save(P / 'artifacts/publish.json', m)
    print('rendered', out, dur(out))


if __name__ == '__main__':
    if not (P / 'project.json').exists():
        init_project(PID, title=NAME, pipeline_type='animated-explainer')
    asyncio.run(tts())
    asyncio.run(tts_parts())
    if '--tts' not in sys.argv:
        al = json.loads((P / 'artifacts/align.json').read_text())
        media(al)
        build(al)
        if '--render' in sys.argv:
            render()
