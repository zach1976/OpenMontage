"""2026-12-22 泰语热词两条（用户给榜单图 + 六词清单）。

  hot10  泰叻电视台 / Wisesight 2026 年度十大热词，倒数 10→1，每词一张搞笑插画（吉祥物演这个梗）
  chat   泰国年轻人常用的六个网络流行语，聊天界面：朋友发一句 → 用这个词回

词义出处：rainmaker.in.th（Wisesight 原文）、thestandard.co、LINE TODAY 7NGrMBk、thairath 2949841 / 2973510、
naewna 976000、hilight.kapook 254921。中文配音避开多音字单字。

  top5   hot10 的前五名短版（2026-12-24 用户：下个月再发），不到一分钟，版式另做；2027 年发，文案不说「今年」

    python3 scripts/build_slang_1222.py hot10|chat|top5 [--render]
"""
from __future__ import annotations
import asyncio, hashlib, json, shutil, subprocess, sys
from pathlib import Path
import edge_tts

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lib.checkpoint import init_project  # noqa: E402

FPS = 30
APP_AUDIO = Path('/Users/zhenyusong/projects/lang1000-account-card/apps/thai1000/assets/audio')
CACHE = ROOT / 'projects/_shared/tts_cache_slang'
BRAND = ROOT / 'projects/_shared/brand_outro/thai1000_brand_outro.mp3'
TRIM = 'silenceremove=start_periods=1:start_silence=0.02:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_silence=0.08:start_threshold=-45dB,areverse,'

# parts: (泰文, 谐音, 屏上中文, 中文配音)；say = 整词中文讲解
HOT10 = [
    dict(rank=10, eng=866, th='เช็คเกลียว', xie='切格溜', zh='试试你的胆', use='试探对方敢不敢', color='#F2D13A', ink='#2A2208',
         parts=[('เช็ค', '切', '检查', '检查。'), ('เกลียว', '格溜', '螺纹', '螺丝纹。')], say='像拧螺丝先看螺纹。现在是说，试一试对方，到底敢不敢。'),
    dict(rank=9, eng=1141, th='ตีเก๊', xie='低给', zh='一看就假', use='不信的事 就这么回', color='#2F6B4F', ink='#FFF8E6',
         parts=[('ตี', '低', '判定', '判定。'), ('เก๊', '给', '假货', '假货。')], say='本来是鉴定佛牌的话。现在看到不相信的事，就说这个：一看就是假的。'),
    dict(rank=8, eng=1258, th='ชีเสิร์ฟ', xie='齐瑟', zh='她太绝了', use='夸人漂亮 夸人厉害', color='#E84C9B', ink='#FFF6FB',
         parts=[('ชี', '齐', '她', '她。'), ('เสิร์ฟ', '瑟', '端上来', '端上来。')], say='来自英语 she serves。夸人打扮漂亮，表现出色。'),
    dict(rank=7, eng=1630, th='คนไทยคนแรก', xie='坤泰坤列', zh='泰国第一人', use='出了糗 拿来自嘲', color='#FF7A3D', ink='#2B1206',
         parts=[('คน', '坤', '人', '人。'), ('ไทย', '泰', '泰国', '泰国。'), ('คน', '坤', '人', '人。'), ('แรก', '列', '第一', '第一。')], say='本来是夸人创造历史。现在拿来开玩笑：泰国第一个，被寿司盘子打到的人。'),
    dict(rank=6, eng=1872, th='วอดส์', xie='沃', zh='什么鬼？', use='听不懂 吓一跳', color='#12B5A6', ink='#042622',
         parts=[], say='有人在视频里，把英语 what，说成了这个音，一下就火了。听不懂，吓一跳，就这么回。'),
    dict(rank=5, eng=2462, th='แพ้เสียงในหัว', xie='佩香奈华', zh='没忍住', use='说好不买 又下单', color='#7A5BD6', ink='#FFF8FF',
         parts=[('แพ้', '佩', '输给', '输给。'), ('เสียง', '香', '声音', '声音。'), ('ใน', '奈', '里面', '里面。'), ('หัว', '华', '头', '头。')], say='输给了脑子里的声音。明明说好不买，结果又下单了。'),
    dict(rank=4, eng=2670, th='สองเต็มสิบ', show='2/10', xie='颂登席', zh='十分给两分', use='反话 其实超好吃', color='#FFB51F', ink='#2E1C02',
         parts=[('สอง', '颂', '二', '二。'), ('เต็ม', '登', '满分', '满分。'), ('สิบ', '席', '十', '十。')], say='其实是说反话：太好吃了，故意打低分，怕别人来抢。'),
    dict(rank=3, eng=2863, th='สลิ้งแตก', xie='瑟铃呆', zh='气炸了', use='气到控制不住', color='#E5342B', ink='#FFF4EC',
         parts=[('สลิ้ง', '瑟铃', '圈内黑话', '圈子里的黑话。'), ('แตก', '呆', '崩了', '崩了。')], say='合起来就是，气到控制不住自己。'),
    dict(rank=2, eng=3964, th='ปรุงจืด', xie='布隆具', zh='清淡妆容', use='也说样子温柔的人', color='#F6C9C4', ink='#4A1B22',
         parts=[('ปรุง', '布隆', '放料', '做菜放料。'), ('จืด', '具', '清淡', '清淡。')], say='本来说做菜口味清淡。现在说的是淡妆，也用来说，样子很温柔的人。'),
    dict(rank=1, eng=4431, th='สาดไปสมาชิก', xie='萨拜萨妈七', zh='冲吧朋友！', use='朋友约你 就回这句', color='#1FA7E0', ink='#03202E',
         parts=[('สาด', '萨', '泼', '泼。'), ('ไป', '拜', '去', '去。'), ('สมาชิก', '萨妈七', '成员', '成员。')], say='意思是，冲吧，朋友们！别人约你去玩，就回这一句。'),
]
CHAT = [
    dict(q='เดือนธันวาไปเชียงใหม่กันไหม', qzh='十二月去清迈吗？', th='สาดไปสมาชิก', xie='萨拜萨妈七', zh='冲啊！', st=2,
         parts=[('สาด', '萨', '泼', '泼。'), ('ไป', '拜', '去', '去。'), ('สมาชิก', '萨妈七', '成员', '成员。')], say='冲啊，加油！朋友约你，就这么回。'),
    dict(q='พรุ่งนี้สอบนะ', qzh='明天考试哦', th='วอดส์', xie='沃', zh='啥？？', st=3, parts=[], tip="What → What's",
         say="别人说 what，泰国年轻人偏说成 what's。遇到奇怪的事，就回它。"),
    dict(q='แฟนเราเป็นดารา', qzh='我对象是大明星', th='ตีเก๊', xie='低给', zh='太假了', st=1,
         parts=[('ตี', '低', '判定', '判定。'), ('เก๊', '给', '假货', '假货。')], say='太假了，一点也不惊艳。听到吹牛，就回它。'),
    dict(q='ชุดนี้สวยไหม', qzh='这身好看吗？', th='อุ', xie='乌', zh='好丑', st=4, parts=[], tip='อุบาทว์ 的缩写',
         say='这是缩写，意思是又丑，又掉价。只跟熟朋友开玩笑，别对陌生人说。'),
    dict(q='ดูคลิปนี้สิ', qzh='快看这个视频', th='จะหลุด', xie='甲录', zh='笑疯了', st=5,
         parts=[('จะ', '甲', '快要', '快要。'), ('หลุด', '录', '绷不住', '绷不住。')], say='笑死我了，快要绷不住了。'),
    dict(q='งานเยอะไหม', qzh='工作多吗？', th='เดรส', xie='德雷', zh='累死了', st=6, parts=[('เดรส', '德雷', '连衣裙', '字面是，连衣裙。')],
         say='因为听起来像英语的 dead，就拿来说，我快死了。累到崩溃，笑到崩溃，都能用。'),
]
SHORT = {5: '就是没忍住，又下单了。', 4: '其实是反话：太好吃了！', 3: '气到控制不住自己。', 2: '现在说的是淡妆，也说人温柔。', 1: '冲吧，朋友们！'}
TOP5 = [{**w, 'say': SHORT[w['rank']]} for w in HOT10 if w['rank'] <= 5]
EP = {
    'top5': dict(pid='thai-1000-hot5-2026', comp='Top5', items=TOP5, title='泰国2026热词前五名', t1='泰国2026', t2='热词前五名', pre={1: '泰国最火的词！'}, tight=True,
                 intro='二零二六年，泰国最火的五个词。', bgm=('_shared/music/flow_sunny_day.mp3', .1), slug='thai_hot5_2026',
                 copy='泰国人去年一整年都在说的五个词，从第五名数到第一名。\n榜单数据：Wisesight，2026年1月1日至12月15日。', tags='#泰语 #学泰语 #泰国 #泰国热词 #泰语单词'),
    'hot10': dict(pid='thai-1000-hot10-2026', comp='Hot10', items=HOT10, title='今年泰国最火的十个词', t1='今年泰国', t2='最火的10个词',
                  intro='今年泰国最火的十个词，你听过几个？', bgm=('_shared/music/flow_sunny_day.mp3', .1), slug='thai_hot10_2026',
                  copy='泰国年度网络热词榜出炉，从第十名数到第一名，每个词拆开讲：字面是什么、现在怎么用。\n榜单数据：Wisesight，2026年1月1日至12月15日。', tags='#泰语 #学泰语 #泰国 #泰国热词 #泰语单词'),
    'chat': dict(pid='thai-1000-slang-chat-06', comp='SlangChat', items=CHAT, title='泰国年轻人常用的网络流行语', t1='泰国年轻人', t2='都这么聊天',
                 intro='泰国年轻人聊天，天天用这六个词。', bgm=('_shared/music/flow_sunny_day.mp3', .1), slug='thai_slang_chat_06',
                 copy='朋友发来一句话，泰国年轻人会怎么回？六个网络流行语，放进真实聊天场景里学。', tags='#泰语 #学泰语 #泰国 #泰语口语 #泰国年轻人'),
}
# 名次播报（2026-12-23 用户：每个都要报第几名，最后三名重点强调）；pre = 鼓点上的引子
CN = '零一二三四五六七八九十'
PRE = {3: '最火的前三名，来了！', 1: '今年泰国最火的词！'}
for _it in HOT10 + CHAT:
    if len(_it['parts']) > 1:
        assert ''.join(x[0] for x in _it['parts']) == _it['th'] and ''.join(x[1] for x in _it['parts']) == _it['xie'], _it['th']


def save(p: Path, d) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n')


def dur(p: Path) -> float:
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)], text=True))


def ff(*a: str) -> None:
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', *a], check=True)


async def synth(path: Path, text: str, lang: str) -> None:
    """lang: zh / th（男声整词）/ q（女声优先，合成不出来退男声）。按内容缓存。"""
    CACHE.mkdir(parents=True, exist_ok=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    hit = CACHE / f'{hashlib.md5(f"{lang}|{text}".encode()).hexdigest()}.mp3'
    if not hit.exists():
        app = APP_AUDIO / f'{hashlib.md5(text.encode()).hexdigest()[:12]}_word.mp3'
        raw = hit.with_suffix('.raw.mp3')
        if lang == 'part' and app.exists():
            shutil.copy2(app, raw)
        else:
            vs = {'zh': ['zh-CN-XiaoxiaoNeural'], 'big': ['zh-CN-XiaoxiaoNeural'], 'q': ['th-TH-PremwadeeNeural', 'th-TH-NiwatNeural']}.get(lang, ['th-TH-NiwatNeural'])
            for k in range(8):
                try:
                    await edge_tts.Communicate(text, voice=vs[min(k // 2, len(vs) - 1)], rate='-12%' if lang == 'big' else ['+0%', '-4%'][k % 2], pitch='+8Hz' if lang == 'big' else '+0Hz').save(str(raw))
                    assert raw.stat().st_size > 1000
                    break
                except Exception:  # noqa: BLE001
                    await asyncio.sleep(1)
            else:
                raise RuntimeError(f'TTS 失败 {text}')
        slow = 'atempo=0.88,' if lang in ('th', 'part') and not (lang == 'part' and app.exists()) else ''
        ff('-i', str(raw), '-af', TRIM + slow + f'loudnorm=I={-15 if lang == "big" else -17}:TP=-2,aresample=44100', '-b:a', '192k', str(hit))
        raw.unlink()
    shutil.copy2(hit, path)


async def tts(ep: dict, A: Path) -> None:
    jobs = [(A / 'intro.mp3', ep['intro'], 'zh')]
    for i, w in enumerate(ep['items'], 1):
        jobs += [(A / f'w{i:02d}_th.mp3', w['th'], 'th'), (A / f'w{i:02d}_zh.mp3', w['say'], 'zh')]
        if 'rank' in w:
            top = w['rank'] <= 3
            jobs.append((A / f'w{i:02d}_rk.mp3', f"第{CN[w['rank']]}名{'！' if top else '。'}", 'big' if top else 'zh'))
            pre = ep.get('pre', PRE)
            if w['rank'] in pre:
                jobs.append((A / f'w{i:02d}_pre.mp3', pre[w['rank']], 'big'))
        if 'q' in w:
            jobs.append((A / f'w{i:02d}_q.mp3', w['q'], 'q'))
        for k, x in enumerate(w['parts'], 1):
            jobs += [(A / f'w{i:02d}p{k}_th.mp3', x[0], 'part'), (A / f'w{i:02d}p{k}_zh.mp3', x[3], 'zh')]
    for j in jobs:
        await synth(*j)


def build(key: str) -> Path:
    from PIL import Image
    ep = EP[key]
    P = ROOT / 'projects' / ep['pid']
    if not (P / 'project.json').exists():
        init_project(ep['pid'], title=ep['title'], pipeline_type='animated-explainer')
    PUB, A = P / 'composition/public', P / 'assets/audio'
    for s in ('audio', 'images', 'fonts', 'app', 'mascot'):
        (PUB / s).mkdir(parents=True, exist_ok=True)
    asyncio.run(tts(ep, A))
    for f in A.glob('*.mp3'):
        shutil.copy2(f, PUB / 'audio' / f.name)
    shutil.copy2(BRAND, PUB / 'audio/outro.mp3')
    ff('-i', str(ROOT / 'projects' / ep['bgm'][0]), '-af', 'loudnorm=I=-14:TP=-2,aresample=44100', '-b:a', '160k', str(PUB / 'audio/bgm.mp3'))
    shutil.copy2(ROOT / 'remotion-composer/public/app/app_icon.png', PUB / 'app/app_icon.png')
    shutil.copy2(ROOT / 'projects/_shared/fonts/Sarabun-Bold.ttf', PUB / 'fonts/Sarabun-Bold.ttf')
    ar = {}
    for k in ('point', 'thumbs', 'wave'):
        shutil.copy2(ROOT / f'projects/_shared/mascot/thai/{k}.png', PUB / f'mascot/{k}.png')
        w, h = Image.open(PUB / f'mascot/{k}.png').size
        ar[k] = round(w / h, 4)
    if key == 'top5':
        (P / 'assets/images').mkdir(parents=True, exist_ok=True)
        for k in range(1, 6):
            shutil.copy2(ROOT / f'projects/thai-1000-hot10-2026/assets/images/r{k:02d}.png', P / 'assets/images')
    for f in (P / 'assets/images').glob('*'):
        shutil.copy2(f, PUB / 'images' / f.name)
    for n in (f'{ep["comp"]}.tsx',):
        shutil.copy2(ROOT / 'scripts/slang1222' / n, P / 'composition' / n)
    (P / 'composition/index.tsx').write_text(f"""import React from 'react';
import {{Composition, registerRoot}} from 'remotion';
import {{{ep['comp']}}} from './{ep['comp']}';

registerRoot(() => <Composition id="{ep['comp']}" component={{{ep['comp']} as React.FC<any>}} durationInFrames={{300}} fps={{30}} width={{1080}} height={{1920}} defaultProps={{{{}} as any}}
  calculateMetadata={{({{props}}: any) => ({{durationInFrames: props.totalFrames}})}}/>);
""")
    d = lambda n: dur(PUB / 'audio' / n)  # noqa: E731
    cur, blocks = 0, []
    pre, tight, N = ep.get('pre', PRE), ep.get('tight'), len(ep['items'])
    if key in ('hot10', 'top5'):
        sys.path.insert(0, str(ROOT / 'scripts/slang1222'))
        import sfx
        roll = {f'roll{k}': (d(f'w{N + 1 - k:02d}_pre.mp3') + .3 if k in pre else .8 if tight else 1.1) for k in (3, 2, 1)}
        sfx.make(PUB / 'audio', roll)

    def add(b: dict, sec: float) -> None:
        nonlocal cur
        b.update(startFrame=cur, frames=round(sec * FPS))
        cur += b['frames']
        blocks.append(b)

    add({'id': 'cover', 'kind': 'cover'}, d('intro.mp3') + .35)
    for i, w in enumerate(ep['items'], 1):
        td, t = d(f'w{i:02d}_th.mp3'), .35
        b = {k: v for k, v in w.items() if k not in ('parts', 'say')}
        pic = PUB / f"images/r{w.get('rank', 0):02d}.png"
        if pic.exists():            # 整屏底色取自插画四角，图和背景无缝
            im = Image.open(pic).convert('RGB')
            n = im.width - 6
            px = sorted(im.getpixel(q) for q in ((5, 5), (n, 5), (5, n), (n, n)))
            b['color'] = '#%02X%02X%02X' % tuple((px[1][k] + px[2][k]) // 2 for k in range(3))
        if 'rank' in w:             # 报名次：大数字占满屏 → 缩到左上角；前三名先滚鼓再揭晓
            hit = roll[f"roll{w['rank']}"] if w['rank'] <= 3 else .0
            b.update(hitAt=round(hit, 3), rkAt=round(hit + .1, 3), pre=w['rank'] in pre)
            b['rkEnd'] = round(hit + .1 + d(f'w{i:02d}_rk.mp3') + ((.35 if tight else .75) if w['rank'] <= 3 else .2), 3)
            t = b['rkEnd'] + .15
        if 'q' in w:
            b['qAt'] = t
            t += d(f'w{i:02d}_q.mp3') + .45
        b['thAt'] = round(t, 3)
        c, ps = t + td + (.2 if tight else .3), []
        for k, x in enumerate(w['parts'], 1):
            zz = c + d(f'w{i:02d}p{k}_th.mp3') + (.04 if tight else .12)
            ps.append({'th': x[0], 'xie': x[1], 'zh': x[2], 'at': round(c, 3), 'zhAt': round(zz, 3)})
            c = zz + d(f'w{i:02d}p{k}_zh.mp3') + (.08 if tight else .2)
        b.update(id=f'w{i:02d}', kind='word', index=i - 1, parts=ps, sayAt=round(c, 3))
        c += d(f'w{i:02d}_zh.mp3') + (.15 if tight else .3)
        b['againAt'] = round(c, 3)
        b['gapAt'] = round(c + td, 3)
        add(b, c + td + max(.8, td + .1) if tight else c + td + max(.9, td + .3))
    add({'id': 'outro', 'kind': 'outro'}, d('outro.mp3') + .4)
    say = {'cover': ep['intro'], 'outro': '泰语千词，在泰国生活够用了'}
    rev = [{'id': b['id'], 'label': b.get('show') or b.get('th') or b['id'], 'title': b.get('zh') or {'cover': '封面', 'outro': '片尾'}[b['kind']], 'start': b['startFrame'] / FPS, 'end': (b['startFrame'] + b['frames']) / FPS,
            'text': say.get(b['kind']) or ((pre.get(b['rank'], '') + f"第{CN[b['rank']]}名。" if 'rank' in b else '') + ep['items'][b['index']]['say'] + '　' + '　'.join(f"{x['th']} {x['zh']}" for x in b['parts'])), 'credit': ''} for b in blocks]
    props = {'fps': FPS, 'totalFrames': cur, 'totalSeconds': cur / FPS, 'poster': {'t1': ep['t1'], 't2': ep['t2']}, 'outro': {'line1': '泰语千词', 'line2': '在泰国生活够用了'},
             'mascotAr': ar, 'bgmVol': ep['bgm'][1], 'bgmFrames': int(d('bgm.mp3') * FPS), 'blocks': blocks, 'review_timeline': rev}
    save(P / 'composition/props.json', props)
    save(P / 'artifacts/props.json', props)
    save(P / 'artifacts/script.json', {'version': '1.0', 'title': ep['title'], 'total_duration_seconds': cur / FPS,
        'sections': [{'id': r['id'], 'label': r['label'], 'text': r['text'], 'start_seconds': r['start'], 'end_seconds': r['end']} for r in rev],
        'metadata': {'tts_units': [{'id': f'w{i:02d}_th', 'lang': 'th', 'text': w['th']} for i, w in enumerate(ep['items'], 1)]
                     + [{'id': f'w{i:02d}_q', 'lang': 'th', 'text': w['q']} for i, w in enumerate(ep['items'], 1) if 'q' in w]
                     + [{'id': f'w{i:02d}p{k}_th', 'lang': 'th', 'text': x[0]} for i, w in enumerate(ep['items'], 1) for k, x in enumerate(w['parts'], 1)]}})
    pj = P / 'artifacts/publish.json'
    meta = json.loads(pj.read_text()) if pj.exists() else {}
    meta.update({'series_id': 1, 'sub_series': '泰语热词', 'slug': ep['slug'], 'title': ep['title'], 'publish_copy': f"{ep['title']}\n{ep['copy']}\n{ep['tags']}", 'wechat_copy': f"{ep['title']} {ep['tags']}"})
    save(pj, meta)
    print(ep['pid'], round(cur / FPS, 2), 's')
    return P


def render(key: str, P: Path) -> None:
    n = len(list((P / 'renders').glob('final_v*.mp4'))) + 1
    out = P / f'renders/final_v{n}.mp4'
    out.parent.mkdir(exist_ok=True)
    subprocess.run(['npx', 'remotion', 'render', str(P / 'composition/index.tsx'), EP[key]['comp'], str(out), f'--props={P / "composition/props.json"}', f'--public-dir={P / "composition/public"}',
                    '--codec=h264', '--crf=19', '--audio-codec=aac', '--concurrency=2', '--timeout=180000', '--log=error'], cwd=ROOT / 'remotion-composer', check=True)
    tmp = out.with_suffix('.tmp.mp4')
    ff('-i', str(out), '-c:v', 'copy', '-af', 'volume=2.5dB,alimiter=limit=0.8:level=false', '-c:a', 'aac', '-b:a', '256k', str(tmp))
    tmp.replace(out)
    ff('-i', str(out), '-frames:v', '1', '-q:v', '2', str(P / f'renders/cover_v{n}.jpg'))
    m = json.loads((P / 'artifacts/publish.json').read_text())
    m['video_path'], m['cover_path'] = f'renders/final_v{n}.mp4', f'renders/cover_v{n}.jpg'
    save(P / 'artifacts/publish.json', m)
    print('rendered', out, dur(out))


if __name__ == '__main__':
    k = sys.argv[1]
    p = build(k)
    if '--render' in sys.argv:
        render(k, p)
