#!/usr/bin/env python3
"""兰实大学校长致辞 · 纯原声版（无教学段）：开场 → 完整原声＋双语字幕 → 片尾。

    python3 scripts/build_rsu_full.py [--voices-only]

2026-12-19 用户：「后续的教学部分去掉，做一个新的视频，排在一周之后再发布一次」。
复用第 1 集的底片、字幕时间轴和 build_rsu_speech 的渲染；标题、封面、开场另做，避免与 #1180 重复。
"""
import asyncio
import json
import shutil
import subprocess
import sys

import build_rsu_speech as rsu

BASE = rsu.ROOT / 'projects/thai-rsu-speech-01-start-late'
PROJECT = rsu.ROOT / 'projects/thai-rsu-speech-full'
TITLE = '泰国校长说人生不是比赛'
INTRO = '泰国兰实大学校长，送给毕业生的一段话。'
POSTER = {'t1': '泰国校长说', 't2': '人生不是比赛'}
SUB = '兰实大学 2026 毕业典礼'
OPENING = 382.13  # 封面取「人生不是比赛」那一句的画面
COPY = '起步晚不等于失败，累了就休息，错了就重新开始。兰实大学校长在毕业典礼上的这段话，配了泰语和中文字幕。'


def normalize(path):
    """两遍 loudnorm 到 −15 LUFS，与已发布的教学版 v7 一致。"""
    target = 'loudnorm=I=-15:TP=-1.5:LRA=11'
    log = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(path), '-af', target + ':print_format=json',
                          '-f', 'null', '-'], capture_output=True, text=True, check=True).stderr
    m = json.loads(log[log.rindex('{'):log.rindex('}') + 1])
    done = path.with_name('.norm.mp4')
    rsu.ff('-i', path, '-c:v', 'copy', '-af',
           f"{target}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
           f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true",
           '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', done)
    done.replace(path)


def main():
    pub = PROJECT / 'composition/public'
    for sub in ('audio', 'video'):
        (pub / sub).mkdir(parents=True, exist_ok=True)
    voice = pub / 'audio/intro.wav'
    asyncio.run(rsu.synth_serial([(voice, INTRO, 'zh')]))
    if '--voices-only' in sys.argv:
        return
    if not (PROJECT / 'project.json').exists():
        sys.path.insert(0, str(rsu.ROOT))
        from lib.checkpoint import init_project
        init_project(PROJECT.name, title=TITLE, pipeline_type='talking-head')
    rsu.setup(PROJECT)

    old = json.loads((BASE / 'composition/props.json').read_text())
    speech = next(b for b in old['blocks'] if b['id'] == 'complete')
    shutil.copy2(BASE / 'composition/public/video' / speech['video'], pub / 'video/original.mp4')
    shutil.copy2(BASE / 'composition/public/audio' / speech['audio'][0]['file'], pub / 'audio/original.wav')

    def clip(name):
        return {'file': name, 'at': 0, 'seconds': rsu.duration(pub / 'audio' / name)}

    intro, outro = clip('intro.wav'), clip('outro.mp3')
    length = rsu.frame(intro['seconds'] + .1)
    blocks = [
        {'id': 'intro', 'kind': 'intro', 'frames': length, 'audio': [intro],
         'video': rsu.add_opening(pub, OPENING, length, 3)},
        {**speech, 'video': 'original.mp4', 'audio': [clip('original.wav')]},
        {'id': 'outro', 'kind': 'outro', 'frames': rsu.frame(outro['seconds'] + .12), 'audio': [outro]},
    ]
    material = json.loads((rsu.SOURCE_DIR / 'lines_0545.json').read_text())
    credit = f'{material["channel"]}｜{material["source"]}'
    texts = [('开场', INTRO, credit),
             ('校长原声', '\n\n'.join(f"{l['th']}\n{l['zh']}" for l in material['lines']), credit),
             (rsu.BRAND_NAME, rsu.BRAND_LINE, '泰语千词品牌口播')]
    cursor, windows, review = 0, [], []
    for block, (label, text, source) in zip(blocks, texts, strict=True):
        block['startFrame'] = cursor
        begin, cursor = cursor / rsu.FPS, cursor + block['frames']
        windows.append([begin, min(begin + block['audio'][0]['seconds'], cursor / rsu.FPS)])
        review.append({'id': block['id'], 'label': label, 'title': label, 'text': text,
                       'start': begin, 'end': cursor / rsu.FPS, 'credit': source})
    total = cursor / rsu.FPS
    artifacts = PROJECT / 'artifacts'
    rsu.save(artifacts / 'script.json', {
        'version': '1.0', 'title': TITLE, 'total_duration_seconds': total,
        'sections': [{'id': r['id'], 'label': r['label'], 'text': r['text'],
                      'start_seconds': r['start'], 'end_seconds': r['end']} for r in review],
        'metadata': {'source_url': material['source'], 'language': 'th+zh', 'tts': rsu.VOICES},
    })
    rsu.save(artifacts / 'publish.json', {
        'series_id': 1, 'sub_series': '校长致辞', 'slug': PROJECT.name.replace('-', '_'), 'title': TITLE,
        'publish_copy': f'{TITLE}\n{COPY}\n\n#泰语 #泰语学习 #泰语千词 #毕业寄语',
        'wechat_copy': f'{TITLE} #泰语 #泰语学习 #泰语千词',
        'credits': f'{material["speaker"]}｜{credit}｜中文开场为合成语音',
    })
    rsu.save(PROJECT / 'composition/props.json', {
        'fps': rsu.FPS, 'totalFrames': cursor, 'totalSeconds': total, 'closeup': True, 'phraseLesson': True,
        'hook': {'poster': POSTER, 'sub': SUB}, 'captions': [], 'blocks': blocks, 'cards': [],
        'brand': old['brand'], 'speak': windows, 'review_timeline': review,
    })
    rsu.render(PROJECT, 1, None)
    normalize(PROJECT / 'renders/final_v1.mp4')


if __name__ == '__main__':
    main()
