"""2026-12-23 和泰国人聊天的常见符号（用户选题：555、64545435555 这种）。版式＝一块泰文键盘，符号都是敲出来的。

出处：555 / 55 / 5555555+ khaosodenglish.com 2026/08/26、ling-app.com/blog/laugh-online-in-thai、pantip 36959683；
อิอิ คริคริ lemon8 @099sara、pojnanukrian.com；5 与 ถ、4=ภ、6=สระอุ 同键＝泰文 Kedmanee 标准键盘排列；
64545435555 ＝用户给的真实聊天写法（笑到按到 5 旁边的键）；ฮือๆ / จุ๊บๆ 为通行拟声写法，ๆ＝重复前一个词。
已有片 flow-07-laugh 只讲过 555 本身，这条重点放在「怎么敲出来」和其他符号。

    python3 scripts/build_key_symbols.py [--render]
"""
from __future__ import annotations
import asyncio, shutil, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_slang_1222 as B  # noqa: E402
ROOT, FPS = B.ROOT, B.FPS
LIB = Path('/Users/zhenyusong/projects/shared_image/characters')
ROWS = [list(zip('1234567890-=', ['ๅ', '/', '-', 'ภ', 'ถ', ' ุ', ' ึ', 'ค', 'ต', 'จ', 'ข', 'ช'])),
        list(zip('QWERTYUIOP[]', ['ๆ', 'ไ', 'ำ', 'พ', 'ะ', ' ั', ' ี', 'ร', 'น', 'ย', 'บ', 'ล'])),
        list(zip("ASDFGHJKL;'", ['ฟ', 'ห', 'ก', 'ด', 'เ', ' ้', ' ่', 'า', 'ส', 'ว', 'ง'])),
        list(zip('ZXCVBNM,./', ['ผ', 'ป', 'แ', 'อ', ' ิ', ' ื', 'ท', 'ม', 'ใ', 'ฝ']))]
K = {'ฮ': 'อ', '๊': 'ี'}  # Shift 档：ฮ 在 V 键、๊ 在 U 键


def key(ch: str) -> int:
    for r, row in enumerate(ROWS):
        for c, (a, b) in enumerate(row):
            if ch == a or K.get(ch, ch) == b.strip():
                return r * 100 + c
    raise KeyError(ch)


W = [
    dict(show='555', read='ฮ่าฮ่าฮ่า', xie='哈哈哈', zh='哈哈哈', use='不是呜呜呜', img='thai/stickers/laugh_point', zoom=True, say='泰语的五，读作哈。三个五，就是哈哈哈，可不是在哭。'),
    dict(show='5555555', read='ฮ่าฮ่าฮ่าฮ่าฮ่า', xie='哈哈哈哈哈', zh='笑不停', use='5越多 笑越狠', img='thai/stickers/laugh_roll', zoom=True,
         parts=[('55', '轻轻一笑', '两个五，轻轻一笑。'), ('555', '哈哈哈', '三个五，哈哈大笑。'), ('5555555', '笑不停', '一大串，笑到停不下来。')]),
    dict(show='64545435555', read='ฮ่าฮ่าฮ่าฮ่าฮ่า', xie='哈哈哈哈哈', zh='笑到手抖', use='按到5旁边的键', img='thai/stickers/laugh_shake', zoom=True, say='不是密码，也不是电话号码。是笑到手抖，按到了五旁边的键。'),
    dict(show='ถถถ', read='ฮ่าฮ่าฮ่า', xie='哈哈哈', zh='忘了切键盘', use='5 和 ถ 同一个键', img='thai/stickers/confused', zoom=True, say='这个也是哈哈哈。五和这个字母，在同一个键上，忘了切换键盘，就打成了这样。'),
    dict(show='อิอิ', read='อิอิ', xie='伊伊', zh='嘻嘻', use='俏皮 有点害羞', img='thai/stickers/giggle_shy', zoom=False, say='嘻嘻。有点俏皮，又有点害羞。'),
    dict(show='คริคริ', read='คริคริ', xie='克里克里', zh='偷笑', use='装可爱专用', img='thai/stickers/hold_laugh', zoom=False, say='捂着嘴偷笑，想装可爱，就发这个。'),
    dict(show='ฮือๆ', read='ฮือ ฮือ', xie='喝喝', zh='呜呜呜', use='ๆ = 再念一遍', img='thai/stickers/cry_fountain', zoom=False, say='这个才是真的哭。后面的小尾巴，意思是，把前面再念一遍。'),
    dict(show='จุ๊บๆ', read='จุ๊บ จุ๊บ', xie='祝祝', zh='亲一个', use='只发给亲近的人', img='thai/stickers/blow_kiss', zoom=False, say='亲一个。只发给对象和闺蜜，千万别发给老板。'),
]
EP = dict(pid='thai-1000-chat-symbols', comp='KeySymbols', title='泰国人聊天发的符号什么意思', t1='泰国人发', t2='这啥意思', slug='thai_chat_symbols',
          intro='泰国人给你发这一串，到底什么意思？', copy='泰国人聊天发来一串数字，别慌，不是密码。八个最常见的聊天符号，看键盘就懂。', tags='#泰语 #学泰语 #泰国 #泰语口语 #泰国聊天')
B.EP['sym'] = EP


def build() -> Path:
    P = ROOT / 'projects' / EP['pid']
    if not (P / 'project.json').exists():
        B.init_project(EP['pid'], title=EP['title'], pipeline_type='animated-explainer')
    PUB, A = P / 'composition/public', P / 'assets/audio'
    for s in ('audio', 'images', 'fonts', 'app', 'mascot'):
        (PUB / s).mkdir(parents=True, exist_ok=True)

    async def tts():
        await B.synth(A / 'intro.mp3', EP['intro'], 'zh')
        for i, w in enumerate(W, 1):
            await B.synth(A / f'w{i:02d}_th.mp3', w['read'], 'th')
            if 'say' in w:
                await B.synth(A / f'w{i:02d}_zh.mp3', w['say'], 'zh')
            for k, x in enumerate(w.get('parts', []), 1):
                await B.synth(A / f'w{i:02d}p{k}_zh.mp3', x[2], 'zh')
    asyncio.run(tts())
    for f in A.glob('*.mp3'):
        shutil.copy2(f, PUB / 'audio' / f.name)
    shutil.copy2(B.BRAND, PUB / 'audio/outro.mp3')
    (P / 'assets/music').mkdir(exist_ok=True)
    shutil.copy2(ROOT / 'projects/_shared/music/learning_cards_bgm.mp3', P / 'assets/music/bgm.mp3')
    B.ff('-i', str(P / 'assets/music/bgm.mp3'), '-af', 'loudnorm=I=-14:TP=-2,aresample=44100', '-b:a', '160k', str(PUB / 'audio/bgm.mp3'))
    n = int(.09 * 44100)      # 键盘敲击声，纯合成
    t = np.arange(n) / 44100
    x = np.random.default_rng(1).standard_normal(n) * np.exp(-90 * t) + .8 * np.sin(2 * np.pi * 420 * t) * np.exp(-60 * t)
    with wave.open(str(PUB / 'audio/key.wav'), 'wb') as o:
        o.setnchannels(1), o.setsampwidth(2), o.setframerate(44100)
        o.writeframes((x / np.abs(x).max() * .45 * 32767).astype('<i2').tobytes())
    shutil.copy2(ROOT / 'remotion-composer/public/app/app_icon.png', PUB / 'app/app_icon.png')
    shutil.copy2(ROOT / 'projects/_shared/fonts/Sarabun-Bold.ttf', PUB / 'fonts/Sarabun-Bold.ttf')
    ar = {}
    for k in ('point', 'thumbs'):
        shutil.copy2(ROOT / f'projects/_shared/mascot/thai/{k}.png', PUB / f'mascot/{k}.png')
        w, h = Image.open(PUB / f'mascot/{k}.png').size
        ar[k] = round(w / h, 4)
    shutil.copy2(ROOT / 'scripts/slang1222/KeySymbols.tsx', P / 'composition/KeySymbols.tsx')
    (P / 'composition/index.tsx').write_text("""import React from 'react';
import {Composition, registerRoot} from 'remotion';
import {KeySymbols} from './KeySymbols';

registerRoot(() => <Composition id="KeySymbols" component={KeySymbols as React.FC<any>} durationInFrames={300} fps={30} width={1080} height={1920} defaultProps={{} as any}
  calculateMetadata={({props}: any) => ({durationInFrames: props.totalFrames})}/>);
""")
    d = lambda q: B.dur(PUB / 'audio' / q)  # noqa: E731
    blocks, cur = [], 0

    def add(b, sec):
        nonlocal cur
        b.update(startFrame=cur, frames=round(sec * FPS))
        cur += b['frames']
        blocks.append(b)
    add({'id': 'cover', 'kind': 'cover'}, d('intro.mp3') + .35)
    for i, w in enumerate(W, 1):
        q = f'w{i:02d}'
        img = Path(w['img']).name
        shutil.copy2(LIB / f"{w['img']}.png", PUB / f'images/{img}.png')
        ks = [key(c) for c in w['show']]
        step = min(.2, 1.5 / len(ks))
        ats = [round(.25 + k * step, 3) for k in range(len(ks))]
        th = d(f'{q}_th.mp3')
        at = ats[-1] + .35
        b = dict(id=q, kind='word', index=i - 1, show=w['show'], xie=w['xie'], zh=w['zh'], use=w['use'], img=img, zoom=w['zoom'], keys=ks, ats=ats, shift={key(c): (' ' + c if c == '๊' else c) for c in w['show'] if c in K}, thAt=round(at, 3), parts=[])
        c = at + th + .3
        b['sayAt'] = round(c, 3)
        for k, x in enumerate(w.get('parts', []), 1):
            b['parts'].append(dict(txt=x[0], zh=x[1], at=round(c, 3)))
            c += d(f'{q}p{k}_zh.mp3') + .3
        if 'say' in w:
            c += d(f'{q}_zh.mp3') + .3
        b.update(againAt=round(c, 3), gapAt=round(c + th, 3))
        add(b, c + th + max(.9, th + .3))
    add({'id': 'outro', 'kind': 'outro'}, d('outro.mp3') + .4)
    say = {'cover': EP['intro'], 'outro': '泰语千词，在泰国生活够用了'}
    rev = [dict(id=b['id'], label=b.get('show') or b['id'], title=b.get('zh') or {'cover': '封面', 'outro': '片尾'}[b['kind']], start=b['startFrame'] / FPS, end=(b['startFrame'] + b['frames']) / FPS,
                text=say.get(b['kind']) or W[b['index']].get('say') or ''.join(x[2] for x in W[b['index']]['parts']), credit='') for b in blocks]
    props = dict(fps=FPS, totalFrames=cur, totalSeconds=cur / FPS, poster=dict(t1=EP['t1'], t2=EP['t2']), outro=dict(line1='泰语千词', line2='在泰国生活够用了'), mascotAr=ar, bgmVol=.1,
                 bgmFrames=int(d('bgm.mp3') * FPS), rows=ROWS, blocks=blocks, review_timeline=rev)
    B.save(P / 'composition/props.json', props)
    B.save(P / 'artifacts/props.json', props)
    B.save(P / 'artifacts/script.json', {'version': '1.0', 'title': EP['title'], 'total_duration_seconds': cur / FPS,
           'sections': [dict(id=r['id'], label=r['label'], text=r['text'], start_seconds=r['start'], end_seconds=r['end']) for r in rev],
           'metadata': {'tts_units': [dict(id=f'w{i:02d}_th', lang='th', text=w['read']) for i, w in enumerate(W, 1)]}})
    pj = P / 'artifacts/publish.json'
    import json
    meta = json.loads(pj.read_text()) if pj.exists() else {}
    meta.update(series_id=1, sub_series='泰语热词', slug=EP['slug'], title=EP['title'], publish_copy=f"{EP['title']}\n{EP['copy']}\n{EP['tags']}", wechat_copy=f"{EP['title']} {EP['tags']}")
    B.save(pj, meta)
    print(EP['pid'], round(cur / FPS, 1), 's')
    return P


if __name__ == '__main__':
    p = build()
    if '--render' in sys.argv:
        B.render('sym', p)
