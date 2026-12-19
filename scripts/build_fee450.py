#!/usr/bin/env python3
"""Build the local Kannika lesson. Only --voices-only calls Edge TTS."""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from build_rsu_speech import (
    BRAND, BRAND_LINE, BRAND_NAME, COMPOSER, FPS, ROOT, VOICES,
    assemble_frames, duration, ff, frame, save, synth_serial, voice_cached, voice_key,
)

PROJECT_ID = 'thai-gov-fee450-kannika'
PROJECT = ROOT / 'projects' / PROJECT_ID
TEMPLATE = ROOT / 'scripts/fee450'
MATERIAL = ROOT / 'projects/_shared/fee450'
SOURCE = MATERIAL / 'kannika_full_1128-1432.mp4'
COMPOSITION = PROJECT / 'composition'
PUBLIC = COMPOSITION / 'public'
ARTIFACTS = PROJECT / 'artifacts'
RENDERS = PROJECT / 'renders'
CHECKER_LIMIT = '画面文字脚本覆盖封面标题，未扫描本片 blocks 中的双语短语、词卡和出处。'
COVER_EXCEPTION = '保留指定封面文案：标题共 12.5 字宽，另有一行事实注。'
NAME_WARNING = '人名未经核实（第 59、61、63 条短语），字幕沿用供稿。'
Job = tuple[Path, str, str]


def read(path: Path):
    return json.loads(path.read_text())


def compact(text: str) -> str:
    return ''.join(text.split())


def align(phrases: list[dict], anchors: dict, start: float, end: float) -> list[dict]:
    words = [word for segment in read(MATERIAL / 'fw_kfull.json') for word in segment['words']]
    aligned = []
    for index, phrase in enumerate(phrases, 1):
        old = phrase['start']
        new = old
        evidence = None
        if anchor := anchors.get(str(index)):
            second, prefix = anchor
            # A reviewed prefix must begin on a Whisper token, never mid-token.
            for i, word in enumerate(words):
                if word['s'] != second:
                    continue
                observed = compact(''.join(w['w'] for w in words[i:i + len(prefix)]))
                if compact(phrase['th']).startswith(prefix) and observed.startswith(prefix):
                    new, evidence = second, prefix
                    break
            if evidence is None:
                print(f'第 {index} 条首音节无法复核，保留 {old:.2f}s', flush=True)
        aligned.append({
            'index': index, 'old': old, 'new': new, 'delta': round(new - old, 3),
            'anchor': evidence, 'th': phrase['th'], 'zh': phrase['zh'],
            'unverified_name': phrase.get('unverified_name', False),
        })
    starts = [item['new'] for item in aligned]
    if not start <= starts[0] or starts[-1] >= end or any(a >= b for a, b in zip(starts, starts[1:])):
        raise ValueError('短语起点必须递增且位于原声区间内')
    return aligned


def job(speech: str, language: str) -> Job:
    return PUBLIC / 'audio' / (voice_key(speech, language) + '.wav'), speech, language


def voice_jobs(config: dict, keywords: list[dict]) -> list[Job]:
    jobs = [job(config['intro'], 'zh'), job(config['transition'], 'zh')]
    for word in keywords:
        jobs.extend([job(word['th'], 'th'), job(word['zh'] + '。', 'zh')])
    return list(dict.fromkeys(jobs))


def clip(voice: Job, at: int, estimate: float) -> dict:
    path = voice[0]
    if voice_cached(*voice):
        return {'file': path.name, 'at': at, 'seconds': duration(path)}
    return {'file': None, 'at': at, 'seconds': estimate}


def prepare_assets(config: dict) -> None:
    sys.path.insert(0, str(ROOT))
    from lib.checkpoint import init_project

    init_project(PROJECT_ID, title=config['title'], pipeline_type='talking-head')
    for folder in ('audio', 'video', 'fonts', 'app'):
        (PUBLIC / folder).mkdir(parents=True, exist_ok=True)
    for name in ('Composition.tsx', 'Root.tsx', 'index.tsx'):
        shutil.copy2(TEMPLATE / name, COMPOSITION / name)
    for name in ('Sarabun-Bold.ttf', 'NotoSerifSC-Bold.otf'):
        shutil.copy2(COMPOSER / 'public/zen/fonts' / name, PUBLIC / 'fonts' / name)
    shutil.copy2(COMPOSER / 'public/app/app_icon.png', PUBLIC / 'app/app_icon.png')
    shutil.copy2(BRAND, PUBLIC / 'audio/outro.mp3')

    speech_start = config['source_start']
    speech_seconds = config['source_end'] - speech_start
    cover_source = config['cover_source']
    # The 718-pixel center crop makes the settled speaker roughly half the foreground width.
    def plate(y: int, crop_y: int) -> str:
        return (
            '[0:v]fps=30,split[bg][fg];'
            '[bg]scale=960:540,crop=304:540,boxblur=19:2,'
            'eq=brightness=-0.24:saturation=0.45,scale=1080:1920,setsar=1,'
            'drawbox=c=0x0b1730@0.38:t=fill[fill];'
            f'[fg]crop=718:540:(iw-ow)/2:{crop_y},scale=1080:812,setsar=1[sharp];'
            f'[fill][sharp]overlay=0:{y}[out]'
        )

    speech_plate = plate(362, 84)
    cover_plate = plate(535, 92)
    stat = SOURCE.stat()
    key = [stat.st_size, stat.st_mtime_ns, speech_start, speech_seconds, cover_source, speech_plate, cover_plate]
    stamp = COMPOSITION / 'source-assets.json'
    speech = PUBLIC / 'video/speech.mp4'
    still = PUBLIC / 'video/cover-plate.jpg'
    audio = PUBLIC / 'audio/speech.wav'
    if stamp.exists() and read(stamp) == key and all(p.is_file() for p in (speech, still, audio)):
        return

    with TemporaryDirectory(prefix='.source-', dir=COMPOSITION) as scratch:
        temp = Path(scratch)
        ff('-ss', str(speech_start), '-i', SOURCE, '-t', str(speech_seconds),
           '-filter_complex_threads', '2', '-filter_complex', speech_plate, '-map', '[out]', '-an',
           '-frames:v', str(round(speech_seconds * FPS)), '-c:v', 'libx264', '-preset', 'veryfast',
           '-crf', '18', '-pix_fmt', 'yuv420p', temp / speech.name)
        ff('-ss', str(speech_start), '-i', SOURCE, '-t', str(speech_seconds),
           '-vn', '-ar', '48000', '-c:a', 'pcm_s24le', temp / audio.name)
        ff('-ss', str(cover_source), '-i', SOURCE, '-filter_complex_threads', '2',
           '-filter_complex', cover_plate, '-map', '[out]', '-frames:v', '1', '-q:v', '2', temp / still.name)
        for output in (speech, audio, still):
            (temp / output.name).replace(output)
    save(stamp, key)


def build(config: dict, material: dict, alignment: list[dict], *, draft: bool) -> dict:
    phrases, keywords = material['phrases'], material['keywords']
    first, last = config['source_start'], config['source_end']
    source_frames = round((last - first) * FPS)
    words = {word['th']: word for word in keywords}
    origins = {}
    for phrase in phrases:
        for word in phrase.get('kw', []):
            if word not in words or word not in phrase['th']:
                raise ValueError(f'短语中找不到供稿词条 {word}')
            origins.setdefault(word, phrase)
    if len(phrases) != 64 or len(keywords) != len(words) or len(words) != 24 or origins.keys() != words.keys():
        raise ValueError('供稿须有 64 条短语和 24 个可定位的关键词')

    credit = f'泰国政府官方发布会｜{material["channel"]}｜{material["source"]}'
    blocks, review, speak, timing = [], [], [], []
    cursor = 0

    def review_section(section_id: str, label: str, text: str, start: int, end: int, source: str) -> None:
        review.append({
            'id': section_id, 'label': label, 'title': label, 'text': text,
            'start': start / FPS, 'end': end / FPS, 'credit': source,
        })

    def add(kind: str, section_id: str, frames: int, audio: list[dict], label: str, text: str,
            source: str = '教学配音｜Edge TTS', **fields) -> None:
        nonlocal cursor
        ending = cursor + frames
        for voice in audio:
            assert 0 <= voice['at'] and voice['at'] + frame(voice['seconds']) <= frames
            if voice['file']:
                speak.append([(cursor + voice['at']) / FPS,
                              (cursor + voice['at']) / FPS + voice['seconds']])
        # Production audio sequences only point at real, verified local assets.
        blocks.append({'kind': kind, 'id': section_id, 'startFrame': cursor, 'frames': frames,
                       'audio': [voice for voice in audio if voice['file']], **fields})
        if kind != 'speech':
            review_section(section_id, label, text, cursor, ending, source)
        timing.append({'id': section_id, 'start': cursor / FPS, 'end': ending / FPS})
        cursor = ending

    intro = clip(job(config['intro'], 'zh'), 0, 4.8)
    add('intro', 'intro', frame(intro['seconds'] + .1), [intro], '开场', config['intro'])
    speech_at = cursor
    starts = [round((item['new'] - first) * FPS) for item in alignment] + [source_frames]
    captions, popovers = [], []
    for index, phrase in enumerate(phrases):
        begin, end = starts[index:index + 2]
        captions.append({'from': begin, 'until': end, 'th': phrase['th'], 'zh': phrase['zh'],
                         'kw': phrase.get('kw', [])})
        review_section(f'phrase-{index + 1:02d}', f'原声 · 短语 {index + 1:02d}',
                       f'{phrase["th"]}\n{phrase["zh"]}', speech_at + begin, speech_at + end, credit)
        if keys := phrase.get('kw'):
            if popovers:
                popovers[-1]['until'] = min(popovers[-1]['until'], begin)
            popovers.append({'from': begin, 'until': min(begin + 3 * FPS, source_frames),
                             'words': [words[key] for key in keys]})
    add('speech', 'speech', source_frames, [{'file': 'speech.wav', 'at': 0, 'seconds': last - first}],
        '连续原声', '', credit, captions=captions, popovers=popovers)
    transition = clip(job(config['transition'], 'zh'), 0, 3.0)
    add('transition', 'transition', frame(transition['seconds'] + .12), [transition],
        '过渡', config['transition'])
    for index, word in enumerate(keywords, 1):
        # Duration estimates are only for offline layout/timing. Rebuild from WAVs before render.
        thai_guess = max(.75, len(word['xie'].replace(' ', '')) * .30)
        thai = clip(job(word['th'], 'th'), 0, thai_guess)
        follow = frame(thai['seconds'])
        meaning = follow + frame(max(.95, thai['seconds'] + .35))
        chinese = clip(job(word['zh'] + '。', 'zh'), meaning, .25 + len(word['zh']) * .24)
        quote = origins[word['th']]
        add('drill', f'word-{index:02d}', meaning + frame(chinese['seconds'] + .12), [thai, chinese],
            f'复习 · {word["zh"]}',
            f'{word["th"]}｜{word["xie"]}｜{word["zh"]}\n{quote["th"]}\n{quote["zh"]}',
            word=word, quote={'th': quote['th'], 'zh': quote['zh']}, follow=follow, meaning=meaning,
            number=index, count=len(keywords))
    outro = {'file': 'outro.mp3', 'at': 0, 'seconds': duration(PUBLIC / 'audio/outro.mp3')}
    add('outro', 'outro', frame(outro['seconds'] + .12), [outro], BRAND_NAME, BRAND_LINE, '既有品牌口播')

    props = {
        'fps': FPS, 'totalFrames': cursor, 'totalSeconds': cursor / FPS, 'draft': draft,
        'series': config['series'], 'hook': {'poster': config['poster']},
        'brand': {'name': BRAND_NAME, 'line': BRAND_LINE}, 'blocks': blocks, 'speak': speak,
        'review_timeline': review,
    }
    title = config['title']
    if not re.fullmatch(r'[\u4e00-\u9fff]{6,16}', title):
        raise ValueError('发布标题须为 6–16 个汉字，数字需写成中文')
    publish_path = ARTIFACTS / 'publish.json'
    publish = read(publish_path) if publish_path.exists() else {}
    body = '跟着官方发言听泰语，再复习二十四个关键词。内容来自泰国政府官方发布会。'
    publish.update(
        series_id=1, sub_series=config['series'], slug=PROJECT_ID.replace('-', '_'), title=title,
        publish_copy=f'{title}\n{body}\n\n#泰语 #泰语学习 #新闻泰语',
        wechat_copy=f'{title}\n{body}\n#泰语 #泰语学习 #新闻泰语', credits=credit,
    )
    save(publish_path, publish)
    save(ARTIFACTS / 'alignment.json', {'source': 'fw_kfull.json', 'timebase': '源片秒',
                                       'entries': alignment, 'known_issues': [NAME_WARNING]})
    for warning in [NAME_WARNING, COVER_EXCEPTION, CHECKER_LIMIT]:
        print(warning, flush=True)
    save(ARTIFACTS / 'timing.json', {'draft': draft, 'segments': timing})
    save(COMPOSITION / 'props.json', props)
    save(ARTIFACTS / 'script.json', {
        'version': '1.0', 'title': title, 'total_duration_seconds': cursor / FPS,
        'sections': [{'id': item['id'], 'label': item['label'], 'text': item['text'],
                      'start_seconds': item['start'], 'end_seconds': item['end']} for item in review],
        'metadata': {'source_url': material['source'], 'language': 'th+zh', 'tts': VOICES, 'draft': draft,
                     'poster': config['poster']},
    })
    return props


def verify_screen() -> None:
    screen = subprocess.run([sys.executable, str(ROOT / 'scripts/check_screen_text.py'), PROJECT_ID],
                            capture_output=True, text=True)
    print(screen.stdout, end='')
    # The required verbatim cover copy is an episode-specific exception to this template.
    findings = [line.split() for line in screen.stdout.splitlines() if line.startswith('   ')]
    expected = [
        '封面 标题合计 12.5 字宽 > 12 泰国宣布征收 / 450泰铢旅游费'.split(),
        '封面 多余字段 脚注不该上封面 内阁已批准 · 公报后180天起收'.split(),
    ]
    if screen.returncode and (screen.returncode != 1 or findings != expected or screen.stderr):
        raise ValueError(screen.stdout + screen.stderr)


def render_pipe(props: dict, pending: Path, chrome: Path) -> None:
    with TemporaryDirectory(prefix='fee450-render-') as root:
        temp = Path(root)
        bundle, overlays = temp / 'bundle', temp / 'overlays'
        overlays.mkdir()
        subprocess.run([
            str(COMPOSER / 'node_modules/.bin/remotion'), 'bundle', str(COMPOSITION / 'index.tsx'),
            f'--out-dir={bundle}', f'--public-dir={PUBLIC}', '--log=warn',
        ], cwd=COMPOSER, check=True)
        subprocess.run([
            'node', str(TEMPLATE / 'render_overlays.mjs'), str(chrome), str(bundle),
            str(COMPOSITION / 'props.json'), str(overlays),
        ], check=True)
        # The RSU assembler accepts a video plate for a moving scene and a solid plate
        # for an outro. Here all classroom scenes use the latter with opaque overlays.
        plates = temp / 'plates'
        (plates / 'video').mkdir(parents=True)
        (plates / 'audio').symlink_to(PUBLIC / 'audio', target_is_directory=True)
        (plates / 'video/speech.mp4').symlink_to(PUBLIC / 'video/speech.mp4')
        ff('-loop', '1', '-framerate', str(FPS), '-i', PUBLIC / 'video/cover-plate.jpg',
           '-frames:v', str(props['blocks'][0]['frames']), '-c:v', 'libx264', '-crf', '18',
           '-pix_fmt', 'yuv420p', plates / 'video/cover.mp4')
        files = {'intro': 'cover.mp4', 'speech': 'speech.mp4'}
        blocks = [{**block, 'video': files[block['kind']]} if block['kind'] in files
                  else {**block, 'kind': 'outro'} for block in props['blocks']]
        assemble_frames(plates, pending, {**props, 'blocks': blocks}, overlays)


def render(props: dict, pipe_chrome: Path | None) -> None:
    started = time.monotonic()
    if props['draft']:
        raise ValueError('请先合成配音，再渲染成片')
    video, cover = RENDERS / 'final_v1.mp4', RENDERS / 'cover_v1.jpg'
    pending, pending_cover = RENDERS / '.final_v1.mp4', RENDERS / '.cover_v1.jpg'
    verify_screen()
    if pipe_chrome:
        render_pipe(props, pending, pipe_chrome)
    else:
        subprocess.run([
            str(COMPOSER / 'node_modules/.bin/remotion'), 'render', str(COMPOSITION / 'index.tsx'),
            'Fee450Lesson', str(pending), f'--props={COMPOSITION / "props.json"}',
            f'--public-dir={PUBLIC}', '--codec=h264', '--crf=19', '--audio-codec=aac',
            '--concurrency=4', '--timeout=120000', '--log=warn',
        ], cwd=COMPOSER, check=True)
    info = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_entries',
        'stream=codec_name,codec_type,width,height,r_frame_rate,nb_frames', '-of', 'json', str(pending),
    ]))['streams']
    actual = next(stream for stream in info if stream['codec_type'] == 'video')
    if (actual['width'], actual['height'], actual['r_frame_rate'], int(actual['nb_frames'])) != (
        1080, 1920, '30/1', props['totalFrames'],
    ) or not any(s['codec_type'] == 'audio' for s in info):
        raise ValueError(f'成片规格与计划不一致：{info}')

    subprocess.run([sys.executable, str(ROOT / 'scripts/verify_audio_coverage.py'),
                    PROJECT_ID, pending.name], check=True)
    ff('-i', pending, '-frames:v', '1', '-q:v', '2', pending_cover)
    pending.replace(video)
    pending_cover.replace(cover)
    publish_path = ARTIFACTS / 'publish.json'
    publish = read(publish_path)
    publish.update(video_path=str(video.relative_to(PROJECT)), cover_path=str(cover.relative_to(PROJECT)))
    save(publish_path, publish)
    save(ARTIFACTS / 'render_report.json', {
        'version': '1.0',
        'outputs': [{'path': str(video.relative_to(PROJECT)), 'format': 'mp4', 'codec': 'h264',
                     'audio_codec': 'aac', 'resolution': '1080×1920', 'fps': FPS,
                     'duration_seconds': props['totalSeconds'], 'file_size_bytes': video.stat().st_size}],
        'render_time_seconds': time.monotonic() - started,
        'verification_notes': ['分辨率、帧率、总帧数和音轨检查通过；封面取成片第零帧。',
                               f'已运行画面文字检查；音频覆盖共 {len(props["speak"])} 段通过。'],
        'warnings': [NAME_WARNING, COVER_EXCEPTION, CHECKER_LIMIT],
        'metadata': {'total_cost_usd': 0, 'render_runtime': 'remotion', 'composition_mode': 'atelier'},
    })
    subprocess.run([sys.executable, str(ROOT / 'scripts/build_review_page.py'), PROJECT_ID], check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--voices-only', action='store_true', help='串行合成并缓存 Edge TTS')
    group.add_argument('--render', action='store_true', help='从已缓存的配音重排时间轴并渲染')
    parser.add_argument('--pipe-chrome', type=Path, help='以本地 Chromium 管道渲染，无需监听端口')
    args = parser.parse_args()
    config = read(TEMPLATE / 'lesson.json')
    material = read(MATERIAL / 'phrases_kannika.json')
    jobs = voice_jobs(config, material['keywords'])
    missing = [voice for voice in jobs if not voice_cached(*voice)]
    print(f'配音共 {len(jobs)} 条，待合成 {len(missing)} 条。', flush=True)
    if args.voices_only:
        (PUBLIC / 'audio').mkdir(parents=True, exist_ok=True)
        asyncio.run(synth_serial(jobs))
        return
    if args.render and missing:
        parser.error('先运行 --voices-only 并确认配音全部缓存')
    alignment = align(material['phrases'], config['align_anchors'],
                      config['source_start'], config['source_end'])
    prepare_assets(config)
    props = build(config, material, alignment, draft=bool(missing))
    print(f'已构建 {props["totalSeconds"]:.3f}s（{"配音时长暂估" if missing else "实测配音时长"}）', flush=True)
    if args.render:
        render(props, args.pipe_chrome)


if __name__ == '__main__':
    main()
