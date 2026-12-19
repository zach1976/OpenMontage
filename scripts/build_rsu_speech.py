#!/usr/bin/env python3
"""Build an RSU Thai lesson from scripts/rsu_speech/NN.json.

    python3 scripts/build_rsu_speech.py 1 --render

Uses only the local large-v3 cache, FFmpeg, Remotion and free Edge TTS.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import shutil
import subprocess
import sys
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / 'scripts/rsu_speech'
SHARED = ROOT / 'projects/_shared'
SOURCE_DIR = SHARED / 'source_rsu'
SOURCE = SOURCE_DIR / 'ArUVU5rt7sA.mp4'
COMPOSER = ROOT / 'remotion-composer'
BRAND = SHARED / 'brand_outro/thai1000_brand_outro.mp3'
BRAND_NAME, BRAND_LINE = '泰语千词', '在泰国生活够用了'
FPS = 30
VOICES = {
    'th': ('th-TH-NiwatNeural', '-22%', '+0Hz'),
    'zh': ('zh-TW-YunJheNeural', '-8%', '+0Hz'),  # 2026-12-18 用户试听后选云哲
}


def save(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def ff(*args: str | Path) -> None:
    subprocess.run(['ffmpeg', '-y', '-v', 'error', *map(str, args)], check=True)


def duration(path: Path) -> float:
    return float(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_entries', 'format=duration',
        '-of', 'csv=p=0', str(path),
    ], text=True))


def frame(seconds: float) -> int:
    return math.ceil(seconds * FPS - 1e-7)


def voice_key(speech: str, lang: str) -> str:
    return hashlib.sha256(json.dumps([speech, *VOICES[lang]]).encode()).hexdigest()


def prepare_voice(raw: Path, path: Path, speech: str, lang: str) -> None:
    done = path.with_suffix('.tmp.wav')
    try:
        ff('-i', raw, '-af',
           'silenceremove=start_periods=1:start_silence=0.025:start_threshold=-49dB,'
           'areverse,silenceremove=start_periods=1:start_silence=0.06:start_threshold=-49dB,'
           'areverse,loudnorm=I=-17:TP=-1.5:LRA=7',
           '-ar', '48000', '-ac', '1', done)
        if duration(done) < .2:
            raise ValueError(f'TTS 过短：{speech}')
        done.replace(path)
        path.with_suffix('.sha256').write_text(voice_key(speech, lang))
    finally:
        done.unlink(missing_ok=True)


def normalized(text: str) -> str:
    return ''.join(c for c in unicodedata.normalize('NFC', text)
                   if unicodedata.category(c)[0] in 'LM')


def transcript(artifact: Path, window: list[float]) -> list[dict]:
    if artifact.exists():
        cached = json.loads(artifact.read_text())
        if cached['window'] == window:
            return cached['words']
    from faster_whisper import WhisperModel

    start, end = window
    with NamedTemporaryFile(suffix='.wav', dir=artifact.parent) as wav:
        ff('-ss', str(start), '-i', SOURCE, '-t', str(end - start),
           '-vn', '-ac', '1', '-ar', '16000', wav.name)
        model = WhisperModel('large-v3', device='cpu', compute_type='int8',
                             local_files_only=True, cpu_threads=8)
        segments, _ = model.transcribe(
            wav.name, language='th', word_timestamps=True,
            condition_on_previous_text=False, vad_filter=False,
        )
        words = [{'text': w.word, 'start': round(start + w.start, 3),
                  'end': round(start + w.end, 3), 'probability': w.probability}
                 for segment in segments for w in segment.words]
    save(artifact, {'model': 'faster-whisper large-v3 CPU int8', 'window': window,
                    'timebase': 'absolute source seconds', 'words': words})
    return words


def align(lines: list[dict], terms: list[dict], words: list[dict]) -> None:
    for index, line in enumerate(lines):
        observed, times = [], []
        for word in words:
            if word['end'] <= line['start'] - .08 or word['start'] >= line['end'] + .08:
                continue
            text = normalized(word['text'])
            observed.append(text)
            times.extend([(word['start'], word['end'])] * len(text))
        expected = normalized(line['th'])
        matcher = SequenceMatcher(None, expected, ''.join(observed), autojunk=False)
        positions = {a + i: b + i for a, b, n in matcher.get_matching_blocks() for i in range(n)}
        for term in (t for t in terms if t['line'] == index):
            chunk = ''.join(term['tokens'])
            assert chunk in line['th'], (chunk, line['th'])
            at = expected.index(normalized(chunk))
            stop = at + len(normalized(chunk))
            if not all(i in positions for i in range(at, stop)):
                raise ValueError(f'无法完整对齐 {chunk}：{"".join(observed)}')
            term['sourceStart'] = max(line['start'], times[positions[at]][0])
            term['sourceEnd'] = min(line['end'], times[positions[stop - 1]][1])
            if term['sourceEnd'] <= term['sourceStart']:
                raise ValueError(f'无有效发音区间：{chunk}')


def voice_cached(path: Path, speech: str, lang: str) -> bool:
    stamp = path.with_suffix('.sha256')
    return path.is_file() and stamp.is_file() and stamp.read_text() == voice_key(speech, lang)


async def synth(path: Path, speech: str, lang: str, attempts: int = 4) -> None:
    voice, rate, pitch = VOICES[lang]
    if voice_cached(path, speech, lang):
        return
    import edge_tts

    raw = path.with_suffix('.raw.mp3')
    try:
        for attempt in range(attempts):
            try:
                await edge_tts.Communicate(speech, voice, rate=rate, pitch=pitch,
                                           connect_timeout=10, receive_timeout=15).save(str(raw))
                break
            except Exception:
                if attempt == attempts - 1:
                    raise
                await asyncio.sleep(2 ** attempt)
        prepare_voice(raw, path, speech, lang)
    finally:
        raw.unlink(missing_ok=True)


def source_audio(path: Path, start: float, end: float, fade: float) -> None:
    length = end - start
    ff('-ss', str(start), '-i', SOURCE, '-t', f'{length:.4f}', '-vn',
       '-af', f'volume=2dB,afade=d={fade},afade=t=out:st={length-fade:.4f}:d={fade}',
       '-ar', '48000', '-ac', '1', path)


def footage(path: Path, start: float, end: float, length: int, teaching: bool,
            foreground_y: int | None = None) -> None:
    foreground = ('crop=1200:1080,scale=1080:972' if foreground_y is not None
                  else 'scale=1080:608') + ',setsar=1'
    blur_fill = ('crop=1200:1080,scale=600:540,crop=304:540,boxblur=21:2,eq=brightness=-0.12'
                 if foreground_y is not None else
                 'scale=960:540,crop=304:540,boxblur=16:2,eq=brightness=-0.085')
    y = '(H-h)/2' if foreground_y is None else str(foreground_y)
    if teaching:
        foreground += ',boxblur=4:1,eq=brightness=-0.045'
    filters = (
        f'[0:v]fps={FPS},split[fill][fg];'
        f'[fill]{blur_fill},scale=1080:1920,setsar=1[bg];'
        f'[fg]{foreground}[sharp];'
        f'[bg][sharp]overlay=0:{y},'
        f'tpad=stop_mode=clone:stop_duration={length/FPS:.5f}[out]'
    )
    ff('-ss', str(start), '-t', f'{end-start:.4f}', '-i', SOURCE,
       '-filter_complex', filters, '-map', '[out]', '-an', '-frames:v', str(length),
       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', path)


def setup(project: Path) -> Path:
    pub = project / 'composition/public'
    for folder in ('audio', 'video', 'fonts', 'app'):
        (pub / folder).mkdir(parents=True, exist_ok=True)
    for name in ('Composition.tsx', 'Root.tsx', 'index.tsx'):
        shutil.copy2(TEMPLATE / name, pub.parent / name)
    for name in ('Sarabun-Bold.ttf', 'NotoSerifSC-Bold.otf'):
        shutil.copy2(COMPOSER / 'public/zen/fonts' / name, pub / 'fonts' / name)
    shutil.copy2(COMPOSER / 'public/app/app_icon.png', pub / 'app/app_icon.png')
    shutil.copy2(BRAND, pub / 'audio/outro.mp3')
    return pub


async def build(project: Path, config: dict) -> dict:
    pub = setup(project)
    artifacts = project / 'artifacts'
    artifacts.mkdir(exist_ok=True)
    material = json.loads((SOURCE_DIR / 'lines_0545.json').read_text())
    lines = [material['lines'][i] for i in config['line_indices']]
    terms = config['words']
    assert 5 <= len(terms) <= 6
    poster = config['poster']
    assert '泰国' in poster['t1'] + poster['t2']
    assert len(poster['t1'] + poster['t2']) <= 12 and max(map(len, poster.values())) <= 10
    assert 6 <= len(config['title']) <= 16 and all('\u4e00' <= c <= '\u9fff' or c.isascii() and c.isdigit()
                                                   for c in config['title'])
    for line, th, zh in zip(lines, config['thai_breaks'], config['chinese_breaks'], strict=True):
        assert normalized(''.join(th)) == normalized(line['th'])
        assert ''.join(zh) == line['zh']
        assert len(zh) <= 2 and max(map(len, zh)) <= 14
    for term in terms:
        assert 2 <= len(term['tokens']) == len(term['xie']) <= 3
        assert all(1 <= len(x) <= 3 for x in term['xie']) and len(term['zh']) <= 10

    jobs = [(pub / 'audio' / f'w{i:02d}_{lang}.wav',
             ''.join(term['tokens']) if lang == 'th' else term['say'], lang)
            for i, term in enumerate(terms, 1) for lang in VOICES]
    slots = asyncio.Semaphore(3)

    async def speak(job: tuple[Path, str, str]) -> None:
        async with slots:
            await synth(*job)

    words, _ = await asyncio.gather(
        asyncio.to_thread(transcript, artifacts / 'word_alignment.json', config['alignment_window']),
        asyncio.gather(*(speak(job) for job in jobs)),
    )
    align(lines, terms, words)
    print('Source cuts:', [(t['tokens'], t['sourceStart'], t['sourceEnd']) for t in terms], flush=True)

    start, end = lines[0]['start'], lines[-1]['end']
    original_frames = round((end - start) * FPS)
    source_audio(pub / 'audio/original.wav', start, end, .01)
    footage(pub / 'video/original.mp4', start, end, original_frames, teaching=False)
    captions = [{'from': round((line['start'] - start) * FPS),
                 'until': round((lines[i + 1]['start'] - start) * FPS) if i + 1 < len(lines)
                 else original_frames, 'th': th, 'zh': zh}
                for i, (line, th, zh) in enumerate(zip(lines, config['thai_breaks'], config['chinese_breaks']))]
    cursor, blocks, windows, review = 0, [], [], []

    def clip(file: str, at: int = 0) -> dict:
        return {'file': file, 'at': at, 'seconds': duration(pub / 'audio' / file)}

    def add(block: dict, title: str, text: str, credit: str) -> None:
        nonlocal cursor
        block['startFrame'] = cursor
        blocks.append(block)
        for audio in block['audio']:
            first = (cursor + audio['at']) / FPS
            windows.append([first, min(first + audio['seconds'], (cursor + block['frames']) / FPS)])
        review.append({'id': block['id'], 'label': title, 'title': title, 'text': text,
                       'start': cursor / FPS, 'end': (cursor + block['frames']) / FPS, 'credit': credit})
        cursor += block['frames']

    quote = '\n'.join(f"{line['th']}\n{line['zh']}" for line in lines)
    credit = f'{material["channel"]}｜{material["source"]}'
    opening = {'kind': 'speech', 'frames': original_frames, 'video': 'original.mp4',
               'audio': [clip('original.wav')]}
    add({**opening, 'id': 'open'}, '先听两句', quote, credit)
    for i, term in enumerate(terms, 1):
        name = f'w{i:02d}'
        a, b = term['sourceStart'], term['sourceEnd']
        source_audio(pub / 'audio' / f'{name}_source.wav', a, b, .012)
        source = clip(f'{name}_source.wav')
        thai = clip(f'{name}_th.wav', frame(source['seconds'] + .08))
        follow = thai['at'] + frame(thai['seconds'] + .04)
        chinese_at = follow + frame(max(.95, thai['seconds'] + .35))
        chinese = clip(f'{name}_zh.wav', chinese_at)
        length = chinese_at + frame(chinese['seconds'] + .12)
        video = f'{name}.mp4'
        footage(pub / 'video' / video, a, b, length, teaching=True)
        add({**term, 'id': name, 'kind': 'word', 'video': video, 'frames': length,
             'audio': [source, thai, chinese], 'followFrame': follow},
            ' '.join(term['tokens']), f"{' '.join(term['xie'])}｜{term['zh']}", credit)
    add({**opening, 'id': 'replay'}, '再听两句', quote, credit)
    outro = clip('outro.mp3')
    add({'id': 'outro', 'kind': 'outro', 'frames': frame(outro['seconds'] + .12),
         'audio': [outro]}, BRAND_NAME, BRAND_LINE, '泰语千词品牌口播')
    if cursor > 60 * FPS:
        raise ValueError(f'成片超出 60 秒：{cursor / FPS:.2f}')
    props = {
        'fps': FPS, 'totalFrames': cursor, 'totalSeconds': cursor / FPS,
        'hook': {'poster': poster}, 'captions': captions, 'blocks': blocks,
        'cards': [{'id': b['id'], 'note': b['zh']} for b in blocks if b['kind'] == 'word'],
        'brand': {'name': BRAND_NAME, 'line': BRAND_LINE},
        'speak': windows, 'review_timeline': review,
    }
    save(artifacts / 'script.json', {
        'version': '1.0', 'title': config['title'], 'total_duration_seconds': cursor / FPS,
        'sections': [{'id': r['id'], 'label': r['label'], 'text': r['text'],
                      'start_seconds': r['start'], 'end_seconds': r['end']} for r in review],
        'metadata': {'source_url': material['source'], 'language': 'th+zh', 'tts': VOICES},
    })
    save(artifacts / 'publish.json', {
        'series_id': 1, 'sub_series': '校长致辞', 'slug': project.name.replace('-', '_'),
        'title': config['title'],
        'publish_copy': f'{config["title"]}\n{config["publish_copy"]}\n\n#泰语 #泰语学习 #泰语千词 #兰实大学',
        'wechat_copy': f'{config["title"]} #泰语 #泰语学习 #泰语千词',
        'credits': f'{material["speaker"]}｜{credit}｜教学示范与中文释义为合成语音',
    })
    save(pub.parent / 'props.json', props)
    print(f'{project.name} {cursor / FPS:.3f}s', flush=True)
    return props


def detail_voice_jobs(pub: Path, config: dict) -> list[tuple[Path, str, str]]:
    audio = pub / 'audio'
    jobs = [(audio / 'v2_intro.wav', config['intro'], 'zh')]
    for index, (thai, (_, meaning)) in enumerate(config['glossary'].items(), 1):
        jobs.extend([(audio / f'v2_w{index:02d}_th.wav', thai, 'th'),
                     (audio / f'v2_w{index:02d}_zh.wav', meaning + '。', 'zh')])
    return jobs


def transition_voice_jobs(pub: Path, config: dict) -> list[tuple[Path, str, str]]:
    return [(pub / 'audio' / item['file'], item['text'], 'zh') for item in config.get('transitions', [])]


def closing_voice_jobs(pub: Path, config: dict) -> list[tuple[Path, str, str]]:
    closing = config.get('closing')
    if not closing:
        return []
    return [(pub / 'audio' / closing[key]['file'], closing[key]['text'], 'zh')
            for key in ('lead', 'summary')]


async def synth_serial(jobs: list[tuple[Path, str, str]]) -> None:
    failed = [job for job in jobs if not voice_cached(*job)]
    for attempt in range(3):
        if not failed:
            return
        remaining = []
        for job in failed:
            try:
                await synth(*job, attempts=1)
                print(f'Edge TTS: {job[0].name} {job[1]}', flush=True)
            except Exception as error:
                print(f'Edge TTS attempt {attempt + 1}: {job[0].name}: {error}', flush=True)
                remaining.append(job)
            await asyncio.sleep(1.5)
        failed = remaining
    if failed:
        raise RuntimeError('Edge TTS 未完成：' + ', '.join(job[0].name for job in failed))


def add_opening(pub: Path, start: float, length: int, version: int) -> str:
    video = f'v{version}_intro.mp4'
    footage(pub / 'video' / video, start, start + length / FPS, length, teaching=False,
            foreground_y=644 if version >= 3 else None)
    return video


def validate_detail(config: dict, lines: list[dict], *, allow_long_poster: bool = False) -> list[list[str]]:
    poster = config['poster']
    assert '泰国' in poster['t1'] + poster['t2']
    if allow_long_poster:
        assert max(map(len, poster.values())) <= 10
    else:
        assert len(poster['t1'] + poster['t2']) <= 12
        assert len(poster['t1']) <= 8 and len(poster['t2']) <= 6
    assert len(config['background']) <= 14
    assert 6 <= len(config['title']) <= 16 and all(
        '\u4e00' <= c <= '\u9fff' or c.isascii() and c.isdigit() for c in config['title']
    )
    for line, th, zh in zip(lines, config['thai_breaks'], config['chinese_breaks'], strict=True):
        assert ''.join(''.join(th).split()) == ''.join(line['th'].split()), line
        assert ''.join(zh) == line['zh'] and max(map(len, zh)) <= 14, line
    lessons = [entry.split('|') for entry in config['lessons']]
    assert len(lessons) == 2
    for parts, line, (first, second) in zip(lessons, lines[:2], config['word_rows'], strict=True):
        assert ''.join(parts) == line['th'].replace(' ', ''), (parts, line)
        assert 0 < first < second < len(parts)
    assert {term for parts in lessons for term in parts} == config['glossary'].keys()
    for xie, zh in config['glossary'].values():
        assert 1 <= len(xie) <= 3 and 1 <= len(zh) <= 10
    if closing := config.get('closing'):
        for row, line in zip(closing['summary']['rows'], lines[:2], strict=True):
            assert 0 < len(row['zh']) <= 10 and '\n' not in row['zh'], row
            assert row['th'].strip() and row['th'] in line['th'], (row, line)
    return lessons


def phrase_plan(config: dict, lines: list[dict], lessons: list[list[str]]) -> tuple[list[dict], list[dict]]:
    sentences = json.loads((SOURCE_DIR / config['phrases']).read_text())['sentences']
    all_phrases, units = [], []
    for index, (line, sentence) in enumerate(zip(lines, sentences, strict=True), 1):
        phrases = sentence['phrases']
        assert sentence['id'] == index and sentence['end'] == line['end']
        assert phrases[0]['start'] == line['start']
        assert ''.join(''.join(p['th'] for p in phrases).split()) == ''.join(line['th'].split())
        ends = [p['start'] for p in phrases[1:]] + [sentence['end']]
        words = iter(lessons[index - 1]) if index <= len(lessons) else iter(())
        for number, (phrase, end) in enumerate(zip(phrases, ends, strict=True), 1):
            assert phrase['start'] < end and 0 < len(phrase['zh']) <= 10
            all_phrases.append(phrase)
            if index <= len(lessons):
                remaining = phrase['th']
                parts = []
                while remaining:
                    word = next(words, '')
                    assert word and remaining.startswith(word), (phrase['th'], remaining, word)
                    parts.append(word)
                    remaining = remaining[len(word):]
                units.append({**phrase, 'end': end, 'parts': parts, 'sentence': index,
                              'number': number, 'id': f'phrase{index}_{number}'})
        assert next(words, None) is None
    assert all(a['start'] < b['start'] for a, b in zip(all_phrases, all_phrases[1:]))
    return all_phrases, units


def build_detail(project: Path, config: dict, version: int) -> dict:
    pub = project / 'composition/public'
    phrase_lesson = version >= 4
    closeup = version >= 3
    foreground_y = 250 if closeup else None
    material = json.loads((SOURCE_DIR / 'lines_0545.json').read_text())
    lines = material['lines']
    lessons = validate_detail(config, lines, allow_long_poster=closeup)
    if phrase_lesson:
        all_phrases, units = phrase_plan(config, lines, lessons)
    else:
        units = [{**line, 'parts': parts, 'sentence': i, 'id': f'line{i}'}
                 for i, (line, parts) in enumerate(zip(lines[:2], lessons, strict=True), 1)]
    jobs = detail_voice_jobs(pub, config)
    if closeup:
        jobs.extend(transition_voice_jobs(pub, config) + closing_voice_jobs(pub, config))
        missing = [path.name for path, speech, lang in jobs if not voice_cached(path, speech, lang)]
        if missing:
            raise ValueError(f'v{version} 需要已验证的本地语音缓存：' + ', '.join(missing))
    else:
        (pub / 'audio').mkdir(parents=True, exist_ok=True)
        asyncio.run(synth_serial(jobs))
    setup(project)

    blocks, windows, review, cards = [], [], [], []
    cursor = 0
    credit = f'{material["channel"]}｜{material["source"]}'

    def clip(file: str, at: int = 0) -> dict:
        return {'file': file, 'at': at, 'seconds': duration(pub / 'audio' / file)}

    def add(block: dict, label: str, text: str, source: str = credit) -> None:
        nonlocal cursor
        block['startFrame'] = cursor
        blocks.append(block)
        end = cursor + block['frames']
        for audio in block['audio']:
            first = (cursor + audio['at']) / FPS
            windows.append([first, min(first + audio['seconds'], end / FPS)])
        review.append({'id': block['id'], 'label': label, 'title': label, 'text': text,
                       'start': cursor / FPS, 'end': end / FPS, 'credit': source})
        cursor = end

    start, end = lines[0]['start'], lines[-1]['end']
    intro = clip('v2_intro.wav')
    intro_frames = frame(intro['seconds'] + .1)
    add({'id': 'intro', 'kind': 'intro', 'frames': intro_frames, 'audio': [intro],
         'video': add_opening(pub, start, intro_frames, version)}, '毕业典礼背景', config['intro'])

    def original_audio(file: str, start: float, end: float) -> None:
        ff('-ss', str(start), '-i', SOURCE, '-t', f'{end-start:.4f}', '-vn',
           '-ar', '48000', pub / 'audio' / file)

    def caption(index: int, first: int, last: int) -> dict:
        return {'from': first, 'until': last, 'th': config['thai_breaks'][index],
                'zh': config['chinese_breaks'][index]}

    def phrase_caption(phrase: dict, first: int, last: int) -> dict:
        return {'from': first, 'until': last, 'th': [phrase['th']], 'zh': [phrase['zh']]}

    def quote(line: dict) -> str:
        return f"{line['th']}\n{line['zh']}"

    original_frames = round((end - start) * FPS)
    original_file = 'v4_original.wav' if phrase_lesson else 'v2_original.wav'
    original_audio(original_file, start, end)
    original_video = f'v{version}_original.mp4'
    footage(pub / 'video' / original_video, start, end, original_frames, teaching=False,
            foreground_y=foreground_y)
    if phrase_lesson:
        starts = [frame(phrase['start'] - start) for phrase in all_phrases] + [original_frames]
        captions = [phrase_caption(phrase, starts[i], starts[i + 1])
                    for i, phrase in enumerate(all_phrases)]
    else:
        starts = [round((line['start'] - start) * FPS) for line in lines] + [original_frames]
        captions = [caption(i, starts[i], starts[i + 1]) for i in range(len(lines))]
    add({'id': 'complete', 'kind': 'speech', 'label': '校长致辞',
         'frames': original_frames, 'video': original_video, 'audio': [clip(original_file)],
         'captions': captions},
        '完整播放', '\n\n'.join(map(quote, lines)))

    voice_ids = {word: f'v2_w{i:02d}' for i, word in enumerate(config['glossary'], 1)}
    transitions = {item['sentence']: item for item in config.get('transitions', [])}
    seen = set()
    for unit in units:
        index = unit['sentence']
        parts = unit['parts']
        start, end = unit['start'], unit['end']
        if index in transitions:
            transition = transitions.pop(index)
            voice = clip(transition['file'])
            length = frame(voice['seconds'] + .12)
            video = f'v{version}_transition_{index:02d}.mp4'
            footage(pub / 'video' / video, start, start + 1/FPS, length, teaching=True,
                    foreground_y=foreground_y)
            add({'id': f'transition-{index}', 'kind': 'speech', 'label': transition['label'],
                 'video': video, 'frames': length, 'audio': [voice], 'captions': []},
                transition['label'], transition['text'])

        name = unit['id']
        audio_file = f'v{4 if phrase_lesson else 2}_{name}.wav'
        source_frames = frame(end - start) if phrase_lesson else round((end - start) * FPS)
        original_audio(audio_file, start, end)
        video_name = f'v{version}_{name}'
        footage(pub / f'video/{video_name}.mp4', start, end, source_frames, teaching=False,
                foreground_y=foreground_y)
        captions = ([phrase_caption(unit, 0, source_frames)] if phrase_lesson
                    else [caption(index - 1, 0, source_frames)])
        speech = {'kind': 'speech', 'frames': source_frames, 'video': f'{video_name}.mp4',
                  'audio': [clip(audio_file)], 'captions': captions}
        label = f'第{index}句'
        unit_id = str(index)
        if phrase_lesson:
            label += f' · 第{unit["number"]}段'
            unit_id = f'{index}-{unit["number"]}'
        add({**speech, 'id': f'listen-{unit_id}', 'label': '听短语' if phrase_lesson else '听原句'},
            f'{label} · 原声', quote(unit))
        at, terms, audio, entries = 0, [], [], []
        for word in parts:
            xie, meaning = config['glossary'][word]
            term = {'from': at, 'th': word, 'xie': xie, 'zh': meaning, 'repeat': word in seen}
            if term['repeat']:
                at += frame(.55)
            else:
                seen.add(word)
                voice = voice_ids[word]
                thai = clip(f'{voice}_th.wav', at)
                follow = at + frame(thai['seconds'])
                meaning_at = follow + frame(max(.95, thai['seconds'] + .35))
                chinese = clip(f'{voice}_zh.wav', meaning_at)
                audio.extend([thai, chinese])
                term.update(follow=follow, meaning=meaning_at)
                at = meaning_at + frame(chinese['seconds'] + .12)
                cards.append({'id': voice, 'note': meaning})
            terms.append({**term, 'until': at})
            entries.append(f'{word}｜{xie}｜{meaning}' + ('（带过）' if term['repeat'] else ''))
        video = f'{video_name}_drill.mp4'
        # Keep a clean hold of the speaker under the deck during the TTS and pauses.
        footage(pub / 'video' / video, start, start + 1/FPS, at, teaching=True,
                foreground_y=foreground_y)
        row_ends = [len(parts)] if phrase_lesson else [*config['word_rows'][index - 1], len(parts)]
        add({'id': f'drill-{unit_id}', 'kind': 'drill', 'video': video, 'frames': at,
             'audio': audio, 'terms': terms, 'rowEnds': row_ends},
            f'{label} · 逐词', '\n'.join(entries))
        add({**speech, 'id': f'replay-{unit_id}', 'label': '再听短语' if phrase_lesson else '再听原句'},
            f'{label} · 重听', quote(unit))

    if closing := config.get('closing'):
        first, last = lines[0]['start'], lines[1]['end']
        lead = clip(closing['lead']['file'])
        lead_frames = frame(lead['seconds'] + .12)
        lead_video = f'v{version}_closing_lead.mp4'
        footage(pub / 'video' / lead_video, first, first + 1/FPS, lead_frames,
                teaching=True, foreground_y=foreground_y)
        add({'id': 'closing-lead', 'kind': 'speech', 'label': '再听两句',
             'frames': lead_frames, 'video': lead_video, 'audio': [lead], 'captions': []},
            '收尾 · 再听两句', closing['lead']['text'], '中文配音')

        replay_frames = frame(last - first)
        replay_audio = f'v{version}_closing_original.wav'
        replay_video = f'v{version}_closing_original.mp4'
        original_audio(replay_audio, first, last)
        footage(pub / 'video' / replay_video, first, last, replay_frames, teaching=False,
                foreground_y=foreground_y)
        replay_starts = [frame(unit['start'] - first) for unit in units] + [replay_frames]
        replay_captions = [phrase_caption(unit, begin, end) for unit, begin, end in
                           zip(units, replay_starts[:-1], replay_starts[1:], strict=True)]
        add({'id': 'closing-replay', 'kind': 'speech', 'label': '校长原声',
             'frames': replay_frames, 'video': replay_video, 'audio': [clip(replay_audio)],
             'captions': replay_captions},
            '收尾 · 两句连听', '\n\n'.join(map(quote, lines[:2])))

        summary = clip(closing['summary']['file'])
        rows = closing['summary']['rows']
        add({'id': 'closing-summary', 'kind': 'summary', 'frames': frame(summary['seconds'] + .5),
             'audio': [summary], 'rows': rows}, '收尾 · 总结',
            '\n'.join([closing['summary']['text'], *(row['th'] for row in rows)]), credit)

    outro = clip('outro.mp3')
    add({'id': 'outro', 'kind': 'outro', 'frames': frame(outro['seconds'] + .12),
         'audio': [outro]}, BRAND_NAME, BRAND_LINE, '泰语千词品牌口播')
    props = {
        'fps': FPS, 'totalFrames': cursor, 'totalSeconds': cursor / FPS, 'closeup': closeup,
        'phraseLesson': phrase_lesson,
        'hook': {'poster': config['poster'], 'sub': config['background']},
        'captions': [], 'blocks': blocks, 'cards': cards,
        'brand': {'name': BRAND_NAME, 'line': BRAND_LINE}, 'speak': windows, 'review_timeline': review,
    }
    if config.get('closing'):
        props['version'] = version
    artifacts = project / 'artifacts'
    save(artifacts / 'script.json', {
        'version': f'{version}.0', 'title': config['title'], 'total_duration_seconds': cursor / FPS,
        'sections': [{'id': r['id'], 'label': r['label'], 'text': r['text'],
                      'start_seconds': r['start'], 'end_seconds': r['end']} for r in review],
        'metadata': {'source_url': material['source'], 'language': 'th+zh', 'tts': VOICES},
    })
    publish = artifacts / 'publish.json'
    metadata = json.loads(publish.read_text()) if publish.exists() else {}
    metadata.update(
        series_id=1, sub_series='校长致辞', slug=project.name.replace('-', '_'), title=config['title'],
        publish_copy=f'{config["title"]}\n{config["publish_copy"]}\n\n#泰语 #泰语学习 #泰语千词 #兰实大学',
        wechat_copy=f'{config["title"]} #泰语 #泰语学习 #泰语千词',
        credits=f'{material["speaker"]}｜{credit}｜教学示范与中文释义为合成语音',
    )
    save(publish, metadata)
    save(pub.parent / 'props.json', props)
    print(f'{project.name} {cursor / FPS:.3f}s', flush=True)
    return props


def render_via_pipe(composition: Path, pending: Path, chrome: Path, props: dict | None = None) -> None:
    pub = composition / 'public'
    props_path = composition / 'props.json'
    with TemporaryDirectory(prefix='rsu-render-') as root:
        temp = Path(root)
        if props is None:
            props = json.loads(props_path.read_text())
        else:
            props_path = temp / 'props.json'
            save(props_path, props)
        bundle, overlays = temp / 'bundle', temp / 'overlays'
        overlays.mkdir()
        subprocess.run([
            str(COMPOSER / 'node_modules/.bin/remotion'), 'bundle', str(composition / 'index.tsx'),
            f'--out-dir={bundle}', f'--public-dir={pub}', '--log=warn',
        ], cwd=COMPOSER, check=True)
        subprocess.run([
            'node', str(TEMPLATE / 'render_overlays.mjs'), str(chrome), str(bundle),
            str(props_path), str(overlays),
        ], check=True)
        assemble_frames(pub, pending, props, overlays)


def assemble_frames(pub: Path, pending: Path, props: dict, overlays: Path) -> None:
    # Chromium encodes fully opaque screenshots as RGB and other frames as RGBA.
    # Normalize the image sequence so FFmpeg does not reinitialize mid-composition.
    for image in overlays.glob('*.png'):
        if image.is_symlink():
            continue
        with image.open('rb') as png:
            header = png.read(26)
        if header[-1] == 2:  # PNG IHDR color type: truecolor without alpha.
            rgba = image.with_suffix('.rgba.png')
            ff('-i', image, '-frames:v', '1', '-pix_fmt', 'rgba', rgba)
            rgba.replace(image)
    args = ['-framerate', str(FPS), '-i', str(overlays / '%05d.png')]
    base = []
    filters = []
    video_inputs = 1
    for i, block in enumerate(props['blocks'], 1):
        if block['kind'] in ('outro', 'summary'):
            filters.append(f'color=c=0x09172d:s=1080x1920:r={FPS}:d={block["frames"]/FPS:.9f}[v{i}]')
        else:
            if props.get('phraseLesson'):
                args += ['-threads', '2']
            args += ['-i', str(pub / 'video' / block['video'])]
            filters.append(f'[{video_inputs}:v]setpts=PTS-STARTPTS[v{i}]')
            video_inputs += 1
        base.append(f'[v{i}]')
    audio_segments = []
    next_input = video_inputs
    samples_per_frame = 48000 // FPS
    for block in props['blocks']:
        mix = []
        for audio in block['audio']:
            index = next_input
            next_input += 1
            args += ['-i', str(pub / 'audio' / audio['file'])]
            sample_offset = audio['at'] * samples_per_frame
            samples_left = (block['frames'] - audio['at']) * samples_per_frame
            filters.append(
                f'[{index}:a]aresample=48000,aformat=channel_layouts=stereo,'
                f'atrim=end_sample={samples_left},adelay={sample_offset}S:all=1[a{index}]'
            )
            mix.append(f'[a{index}]')
        segment = f'[segment{len(audio_segments)}]'
        samples = block['frames'] * samples_per_frame
        signal = (f'{"".join(mix)}amix=inputs={len(mix)}:normalize=0'
                  if mix else 'anullsrc=r=48000:cl=stereo')
        filters.append(f'{signal},apad=whole_len={samples},atrim=end_sample={samples}{segment}')
        audio_segments.append(segment)
    segments = ''.join(video + audio for video, audio in zip(base, audio_segments, strict=True))
    filters += [
        f'{segments}concat=n={len(base)}:v=1:a=1[base][audio]',
        f'[base]fps={FPS}[timed];[timed][0:v]overlay=format=auto:shortest=1,format=yuv420p[video]',
    ]
    ff(*args, '-filter_complex_threads', '3', '-filter_complex', ';'.join(filters),
       '-map', '[video]', '-map', '[audio]', '-t', str(props['totalSeconds']),
       '-frames:v', str(props['totalFrames']),
       '-c:v', 'libx264', '-preset', 'fast', '-crf', '19',
       '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', pending)


def render(project: Path, version: int, pipe_chrome: Path | None) -> None:
    composition = project / 'composition'
    if version >= 4:
        props = json.loads((composition / 'props.json').read_text())
        if not props.get('phraseLesson') or (version == 6 and props.get('version') != version):
            raise ValueError(f'先用 --version {version} 构建短语时间轴，再渲染')
    renders = project / 'renders'
    renders.mkdir(exist_ok=True)
    pending = renders / f'.final_v{version}.mp4'
    if pipe_chrome:
        render_via_pipe(composition, pending, pipe_chrome)
    else:
        subprocess.run([
            str(COMPOSER / 'node_modules/.bin/remotion'), 'render', str(composition / 'index.tsx'),
            'RsuSpeechLesson', str(pending), f'--props={composition / "props.json"}',
            f'--public-dir={composition / "public"}', '--codec=h264', '--crf=19',
            '--audio-codec=aac', '--concurrency=4', '--timeout=120000', '--log=warn',
        ], cwd=COMPOSER, check=True)
    finish_render(project, version, pending)


def render_cover(project: Path, version: int, chrome: Path, config: dict) -> None:
    pub = setup(project)
    lines = json.loads((SOURCE_DIR / 'lines_0545.json').read_text())['lines']
    validate_detail(config, lines, allow_long_poster=version >= 3)
    with TemporaryDirectory(prefix='rsu-cover-') as temp:
        # The cover samples the same opening footage and layout as the final render.
        video = add_opening(pub, lines[0]['start'], 1, version)
        props = {
            'fps': FPS, 'totalFrames': 1, 'totalSeconds': 1 / FPS, 'closeup': version >= 3,
            'hook': {'poster': config['poster'], 'sub': config['background']},
            'brand': {'name': BRAND_NAME, 'line': BRAND_LINE}, 'captions': [],
            'blocks': [{'id': 'intro', 'kind': 'intro', 'startFrame': 0, 'frames': 1,
                        'video': video, 'audio': []}],
        }
        pending = Path(temp) / 'cover.mp4'
        render_via_pipe(pub.parent, pending, chrome, props)
        ff('-i', pending, '-frames:v', '1', '-q:v', '2', project / f'renders/cover_v{version}.jpg')


def finish_render(project: Path, version: int, pending: Path) -> None:
    video = project / f'renders/final_v{version}.mp4'
    cover = project / f'renders/cover_v{version}.jpg'
    props = json.loads((project / 'composition/props.json').read_text())
    video_frame_count = int(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
        'stream=nb_frames', '-of', 'csv=p=0', str(pending),
    ], text=True))
    if video_frame_count != props['totalFrames']:
        raise ValueError(f'视频帧数 {video_frame_count} 与计划 {props["totalFrames"]} 不符')
    ff('-i', pending, '-frames:v', '1', '-q:v', '2', cover)
    pending.replace(video)
    publish = project / 'artifacts/publish.json'
    meta = json.loads(publish.read_text())
    meta.update(video_path=str(video.relative_to(project)), cover_path=str(cover.relative_to(project)))
    save(publish, meta)
    print(f'Rendered {video} ({duration(video):.3f}s)', flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode', type=int)
    parser.add_argument('--render', action='store_true')
    parser.add_argument('--render-only', action='store_true')
    parser.add_argument('--voices-only', action='store_true', help='prepare the Edge TTS cache in serial')
    parser.add_argument('--cover-only', action='store_true', help='render the v2 first frame while awaiting audio')
    parser.add_argument('--pipe-chrome', type=Path, help='Chromium executable to render without an HTTP listener')
    parser.add_argument('--version', type=int, default=1)
    args = parser.parse_args()
    config_path = TEMPLATE / f'{args.episode:02d}.json'
    if not config_path.exists():
        parser.error(f'缺少集配置 {config_path.name}')
    config = json.loads(config_path.read_text())
    project = ROOT / 'projects' / f'thai-rsu-speech-{args.episode:02d}-{config["slug"]}'
    detail_path = TEMPLATE / f'{args.episode:02d}_v{args.version}.json'
    if args.version == 3 and not detail_path.exists():
        detail_path = TEMPLATE / f'{args.episode:02d}_v2.json'
    detail = json.loads(detail_path.read_text()) if detail_path.exists() else None
    if args.version >= 3 and detail is None:
        parser.error(f'v{args.version} 需要已有的课程配置')
    if detail is not None and 'base' in detail:
        base = json.loads((TEMPLATE / detail['base']).read_text())
        detail = {**base, **detail}
    if args.voices_only:
        if args.version == 3:
            parser.error('v3 仅使用已有语音缓存')
        if detail is None:
            parser.error('--voices-only requires a version with a detailed lesson config')
        pub = project / 'composition/public'
        (pub / 'audio').mkdir(parents=True, exist_ok=True)
        if detail.get('closing'):
            jobs = (detail_voice_jobs(pub, detail) + transition_voice_jobs(pub, detail)
                    + closing_voice_jobs(pub, detail))
        else:
            jobs = transition_voice_jobs(pub, detail) if args.version >= 4 else detail_voice_jobs(pub, detail)
        asyncio.run(synth_serial(jobs))
        return
    if args.cover_only:
        if detail is None or args.pipe_chrome is None:
            parser.error('--cover-only requires a detailed lesson config and --pipe-chrome')
        render_cover(project, args.version, args.pipe_chrome, detail)
        return
    if not args.render_only:
        if not (project / 'project.json').exists():
            sys.path.insert(0, str(ROOT))
            from lib.checkpoint import init_project

            init_project(project.name, title=config['title'], pipeline_type='talking-head')
        if detail is None:
            asyncio.run(build(project, config))
        else:
            build_detail(project, detail, args.version)
    if args.render or args.render_only:
        render(project, args.version, args.pipe_chrome)


if __name__ == '__main__':
    main()
