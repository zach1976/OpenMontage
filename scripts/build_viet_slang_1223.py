#!/usr/bin/env python3
"""越南语热词两条（2026-12-23 用户点名）。零费用：edge-tts + Remotion 自绘。

    python3 scripts/build_viet_slang_1223.py hot|chat            # 配音 + props
    python3 scripts/build_viet_slang_1223.py hot|chat --stills 1 5 20   # 抽帧拼图
    python3 scripts/build_viet_slang_1223.py hot|chat --render   # 成片（分 3 段并行）

hot  谷歌 2026 年度搜索（越南）年轻人用语榜，10→1；名次出处见 artifacts/sources.json
chat 聊天缩写 / 故意写歪的词，8 个，猜 → 展开成原词
"""
import asyncio, hashlib, json, re, shutil, subprocess, sys
from pathlib import Path
import edge_tts
ROOT = Path(__file__).resolve().parents[1]; SRC = ROOT/'scripts/vslang1223'; CACHE = ROOT/'projects/_shared/tts_cache_vslang'
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/slang1222')]
FPS = 30; CN = '零一二三四五六七八九十'
H = lambda rank, vi, xie, lit, now, ls, ns, ex, ez, **k: dict(rank=rank, vi=vi, xie=xie, lit=lit, now=now, litSay=ls, say=ns, ex=ex, exZh=ez, **k)  # noqa: E731
HOT = [
    H(10, 'Chan đê', '沾 跌', '浇上去', '放马过来', '字面是，浇上去吧。像把汤，浇到饭上。', '现在网上喊这句，意思是，来啊，放马过来。', 'Chan đê, sợ gì!', '来啊，怕什么'),
    H(9, 'Khê', '黑', '饭烧糊了', '尴尬了', '本来是说，饭烧糊了。', '现在说场面糊了，尴尬得要命。比如，消息发错了人。', 'Khê quá!', '太尴尬了'),
    H(8, 'Suộc', '苏克', '英语 source', '求出处', '其实是英语的 source，来源。越南人照着音，写成了这样。', '看到好图好视频，想问哪儿来的，就用它。', 'Cho xin suộc.', '求个出处'),
    H(7, 'Move on', '木 翁', '往前走', '翻篇了', '英语，往前走。', '分手了，还放不下？朋友就会劝你，翻篇吧。', 'Move on đi!', '翻篇吧', tts='Mu vờ on'),
    H(6, 'FOMO', '佛 摩', '怕错过', '怕掉队', '四个英语单词的开头字母，意思是，怕错过。', '朋友都去看演唱会，你也赶紧买票，生怕掉队。说的就是你。', 'Đừng FOMO nữa!', '别再跟风了', exTts='Đừng phô mô nữa!', tts='Phô mô'),
    H(5, 'Ủ tê', '乌 跌', '敷麻药', '疼惯了', '打针、做美容之前，先敷一层麻药。', '现在说，伤受得太多，早就疼惯了，麻药都省了。', 'Không cần ủ tê.', '不用敷麻药'),
    H(4, 'Manifest', '曼尼费斯', '让愿望实现', '天天许愿', '英语，让愿望实现。', '想要什么，就天天想，天天写下来，相信它会来。', 'Manifest đi!', '快许愿吧'),
    H(3, 'Peak', '匹克', '山顶', '绝了', '英语，山顶。', '一部剧，一首歌，好到顶了，就这么夸。', 'Phim này peak quá!', '这片子绝了', exTts='Phim này pích quá!'),
    H(2, 'Lò vi sóng', '罗 威 松', '微波炉', '分分合合', '字面就是，微波炉。', '凉了又热，热了又凉。说的是，分手又复合的情侣。', 'Tình yêu lò vi sóng', '微波炉式爱情'),
    H(1, 'Lốp', '洛', '轮胎', '备胎', '字面是，轮胎。对，就是陪你滚了一路的，这一个。', '车上备用的那个轮胎，越南人也拿来说，备胎。跟中文，想到一块儿去了。', 'Lốp dự phòng', '备用轮胎'),
]
C = lambda code, parts, xie, zh, say, ex, ez, code_tts=None, ext=None: dict(code=code, parts=parts, vi=''.join(p[0] for p in parts), xie=xie, zh=zh, say=say, ex=ex, exZh=ez, codeTts=code_tts, exTts=ext)  # noqa: E731
CHAT = [
    C('NYC', [['N', 1], ['gười ', 0], ['y', 1], ['êu ', 0], ['c', 1], ['ũ', 0]], '能 优 古', '前任', '是前任。这三个词的开头字母。', 'NYC nhắn tin cho mình!', '前任给我发消息了', None, 'Người yêu cũ nhắn tin cho mình!'),
    C('G9', [['Ngủ ngon', 0]], '努 恩', '晚安', '晚安。九的英语，听着像 night，前面加个 G，就成了 good night。', 'G9 nha!', '晚安啦', None, 'Ngủ ngon nha!'),
    C('iu', [['Y', 1], ['ê', 0], ['u', 1]], '优', '爱', '爱。写成这样，更像在撒娇。', 'Iu bạn nhiều!', '超爱你', 'iu', 'Iu bạn nhiều!'),
    C('khum', [['Kh', 1], ['ông', 0]], '空', '不要', '不要。故意写歪，拒绝人，也显得可爱。', 'Khum nha!', '不要嘛', 'khum'),
    C('J dz tr', [['Gì ', 0], ['v', 0], ['ậy ', 0], ['tr', 1], ['ời', 0]], '资 位 债', '什么情况', '什么情况？打字太快，好多字母，都省了。', 'J dz tr?', '搞什么呀', None, 'Gì vậy trời?'),
    C('Sin lũi', [['Xin l', 0], ['ỗ', 0], ['i', 0]], '辛 罗伊', '对不起', '对不起。写成卖萌的样子，犯了小错才能用。', 'Sin lũi nha, trễ hẹn!', '对不起，迟到啦', 'sin lũi'),
    C('U là tr', [['Ôi ', 0], ['là tr', 1], ['ời', 0]], '喔伊 拉 债', '我的天', '我的天。吓一跳，或者无语了，都能用。', 'U là trời!', '我的天呀', 'u là trời'),
    C('Gét gô', [["Let's go", 0]], '该 沟', '出发', "出发。其实是英语的 let's go，照着越南口音，写出来的。", 'Gét gô thôi bạn ơi!', '走啦朋友们', 'gét gô'),
]
EP = {
    'hot': dict(pid='viet-1000-hot10-2026', comp='Hot', items=HOT, title='越南2026最火的10个网络用语', t1='越南2026', t2='最火网络用语', slug='viet_hot10_2026', bgm='thai-1000-hot10-2026/assets/music/bgm.mp3',
        intro='今年越南最火的十个网络用语，第一名，就藏在画面里。', copy='从第十名数到第一名，每个词讲清楚：本来什么意思，现在怎么用。第一名跟中文想到一块儿去了。\n榜单：谷歌2026年度搜索榜（越南）年轻人用语，按搜索涨幅，统计到11月23日。', tags='#越南语 #学越南语 #越南 #越南热词 #越南语单词'),
    'chat': dict(pid='viet-1000-chat-slang-2026', comp='Chat', items=CHAT, title='越南年轻人最爱的聊天用语', t1='越南年轻人', t2='都这么聊天', slug='viet_chat_slang_2026', bgm='thai-1000-slang-chat-06/assets/music/bgm.mp3',
        intro='越南朋友给你发 NYC，说的可不是纽约。', copy='NYC不是纽约，G9是晚安。越南年轻人聊天最爱用的八个写法，先猜再看答案。', tags='#越南语 #学越南语 #越南 #越南语口语 #越南年轻人'),
}
MISS = []
SAY = {'什么意思': '什么义思', '意思': '义思'}
TRIM = 'silenceremove=start_periods=1:start_threshold=-50dB:detection=peak,areverse,silenceremove=start_periods=1:start_silence=0.05:start_threshold=-50dB:detection=peak,areverse,'
def save(p, d): p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(d, ensure_ascii=False, indent=1)+'\n')
def dur(p): return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)], text=True))
def ff(*a): subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', *map(str, a)], check=True)
async def synth(out, text, lang):
    for a, b in (SAY.items() if lang == 'zh' else ()): text = text.replace(a, b)
    v, rate, af = ('zh-CN-XiaoxiaoNeural', '+12%', '') if lang == 'zh' else ('vi-VN-HoaiMyNeural', '+0%', 'atempo=0.85,')
    CACHE.mkdir(parents=True, exist_ok=True); hit = CACHE/f"{hashlib.md5(f'{v}{rate}{af}{text}'.encode()).hexdigest()}.mp3"
    if not hit.exists():
        raw = hit.with_suffix('.raw.mp3')
        for k in range(14):
            try:
                await asyncio.wait_for(edge_tts.Communicate(text, voice=v if lang == 'zh' else [v, v, v, 'vi-VN-NamMinhNeural', v, 'en-US-AvaMultilingualNeural'][k % 6], rate=rate).save(str(raw)), 25); assert raw.stat().st_size > 1000; break
            except Exception: await asyncio.sleep(1.5)
        else: print('✗', text, flush=True); MISS.append(text); return
        print('✓', text[:14], k, '' if lang == 'zh' else ['女', '女', '女', '男', '女', '多语种'][k % 6], flush=True)
        ff('-i', raw, '-af', TRIM+af+'loudnorm=I=-16:TP=-1.5,aresample=44100', '-b:a', '192k', hit)
    shutil.copy2(hit, out)
def build(key):
    from PIL import Image
    from lib.checkpoint import init_project
    ep = EP[key]; P = ROOT/'projects'/ep['pid']; COMP = P/'composition'; PUB = COMP/'public'; A = PUB/'audio'
    if not (P/'project.json').exists(): init_project(ep['pid'], title=ep['title'], pipeline_type='animated-explainer')
    for s in ('audio', 'app', 'mascot'): (PUB/s).mkdir(parents=True, exist_ok=True)
    for f in ('kit.tsx', 'fontdata.ts', 'mapdata.ts', 'People.tsx', 'base.tsx', ep['comp']+'.tsx'): shutil.copy2(SRC/f, COMP/f)
    (COMP/'index.tsx').write_text(f'''import React from "react";
import {{ Composition, registerRoot }} from "remotion";
import {{ {ep['comp']} }} from "./{ep['comp']}";
registerRoot(() => <Composition id="{ep['comp']}" component={{{ep['comp']} as any}} fps={{30}} width={{1080}} height={{1920}} durationInFrames={{30}} defaultProps={{{{}} as any}} calculateMetadata={{({{ props }}: any) => ({{ durationInFrames: props.totalFrames || 30 }})}} />);
''')
    jobs = [('intro.mp3', ep['intro'], 'zh')]; units = []
    for i, w in enumerate(ep['items'], 1):
        q = f'w{i:02d}_'; jobs += [(q+'vi.mp3', w.get('tts') or w['vi'], 'vi'), (q+'zh.mp3', w['say'], 'zh')]
        if key == 'hot': jobs += [(q+'rk.mp3', f"第{CN[w['rank']]}名！", 'zh'), (q+'lit.mp3', w['litSay'], 'zh')]
        elif w['codeTts']: jobs.append((q+'code.mp3', w['codeTts'], 'vi'))
        if w['ex']: jobs += [(q+'ex.mp3', w.get('exTts') or w['ex'], 'vi'), (q+'exzh.mp3', w['exZh']+'。', 'zh')]
    async def go():
        for n, x, l in jobs:
            await synth(A/n, x, l)
            if l == 'vi': units.append(dict(id=n[:-4], lang='vi', text=x))
    asyncio.run(go()); assert not MISS, MISS
    (P/'assets/audio').mkdir(parents=True, exist_ok=True)
    for u in units: shutil.copy2(A/f"{u['id']}.mp3", P/f"assets/audio/{u['id']}.mp3")
    shutil.copy2(ROOT/'projects/_shared/brand_outro/viet1000_brand_outro_short.mp3', A/'outro.mp3')
    ff('-i', ROOT/'projects'/ep['bgm'], '-af', 'loudnorm=I=-14:TP=-2,aresample=44100', '-b:a', '160k', A/'bgm.mp3')
    shutil.copy2(ROOT/'projects/viet-north-south/composition/public/app/app_icon.png', PUB/'app/app_icon.png'); ar = {}
    for k in ('point', 'thumbs'):
        shutil.copy2(ROOT/f'projects/_shared/mascot/viet/{k}.png', PUB/f'mascot/{k}.png'); w, h = Image.open(PUB/f'mascot/{k}.png').size; ar[k] = round(w/h, 4)
    import sfx; sfx.make(A, {'roll': 1.2})
    d = lambda n: dur(A/n)  # noqa: E731
    cur, bl = 0, []
    def add(b, sec):
        nonlocal cur; b.update(startFrame=cur, frames=round(sec*FPS)); cur += b['frames']; bl.append(b)
    add(dict(id='cover', kind='cover', snd=[dict(f='intro.mp3', at=0.05)]), d('intro.mp3')+.4)
    for i, w in enumerate(ep['items'], 1):
        q = f'w{i:02d}_'; b = {k: v for k, v in w.items() if 'ay' not in k and 'ts' != k and 'Tts' not in k}; snd = []
        def put(n, t, v=1, g=.25): snd.append(dict(f=n, at=round(t, 3), v=v)); return t+d(n)+g
        if key == 'hot':
            if w['rank'] == 1: put('crash.wav', .1, .7)
            else: put('hit.wav', .2, .7)
            t = put(q+'rk.mp3', .3, g=.1); b['stAt'] = round(t-.05, 3); b['viAt'] = round(t+.3, 3); t = put(q+'vi.mp3', b['viAt'])
            b['litAt'] = round(t, 3); t = put(q+'lit.mp3', t); b['nowAt'] = round(t, 3); t = put(q+'zh.mp3', t)
        else:
            put('hit.wav', .1, .4); t = .5
            if w['codeTts']: t = put(q+'code.mp3', t, g=.35)
            b['viAt'] = round(max(t, 1.5), 3); t = put(q+'vi.mp3', b['viAt']); b['zhAt'] = round(t, 3); t = put(q+'zh.mp3', t)
        if w['ex']: b['exAt'] = round(t, 3); t = put(q+'ex.mp3', t, g=.12); t = put(q+'exzh.mp3', t, g=.35)
        b['gapAt'] = round(t, 3); t = put(q+'vi.mp3', t, g=0); b.update(id=q[:-1], kind='word', index=i-1, snd=snd); add(b, t+max(.9, d(q+'vi.mp3')+.25))
    add(dict(id='outro', kind='outro', snd=[dict(f='outro.mp3', at=.1)]), d('outro.mp3')+.6)
    rev = [dict(id=b['id'], label=b.get('code') or b.get('vi') or b['id'], title=b.get('now') or b.get('zh') or {'cover': '封面', 'outro': '片尾'}[b['kind']], start=b['startFrame']/FPS, end=(b['startFrame']+b['frames'])/FPS, credit='',
        text={'cover': ep['intro'], 'outro': '越南语千词，在越南生活够用了'}.get(b['kind']) or (f"第{CN[b['rank']]}名。{ep['items'][b['index']]['litSay']}" if key == 'hot' else '')+ep['items'][b['index']]['say']+f"　例：{b.get('ex')} {b.get('exZh')}") for b in bl]
    props = dict(fps=FPS, totalFrames=cur, totalSeconds=cur/FPS, poster=dict(t1=ep['t1'], t2=ep['t2']), outro=dict(line1='越南语千词', line2='在越南生活够用了'), mascotAr=ar, bgmVol=.1, bgmFrames=int(d('bgm.mp3')*FPS), blocks=bl, review_timeline=rev)
    save(COMP/'props.json', props); save(P/'artifacts/props.json', props)
    save(P/'artifacts/script.json', dict(version='1.0', title=ep['title'], total_duration_seconds=cur/FPS, sections=[dict(id=r['id'], label=r['label'], text=r['text'], start_seconds=r['start'], end_seconds=r['end']) for r in rev], metadata=dict(tts_units=units)))
    pj = P/'artifacts/publish.json'; m = json.loads(pj.read_text()) if pj.exists() else {}
    m.update(series_id=2, sub_series='越南语热词', slug=ep['slug'], title=ep['title'], ai_generated=True, publish_copy=f"{ep['title']}\n{ep['copy']}\n{ep['tags']}", wechat_copy=f"{ep['title']} {ep['tags']}"); save(pj, m)
    save(P/'artifacts/sources.json', dict(hot=['https://cafebiz.vn/google-cong-bo-top-10-tu-vung-gen-z-tim-kiem-nhieu-nhat-2026-lop-lo-vi-song-gay-bat-ngo-ba-khi-dau-mat-roi-17626121121360415.chn', 'https://nguoiquansat.vn/cong-bo-10-tu-vung-gen-z-tim-kiem-nhieu-nhat-nam-2026-nhieu-nguoi-doc-xong-van-chua-hieu-nghia-333364.html', 'https://cafef.vn/giai-ma-10-tu-khoa-duoc-gen-z-bung-no-tim-kiem-tren-google-nam-2026-188261214203502508.chn'], chat=['https://vietcetera.com/en/a-beginners-guide-to-vietnamese-gen-z-internet-slang', 'https://preply.com/en/blog/vietnamese-abbreviations', 'https://shopee.vn/blog/ngon-ngu-gen-z/', 'https://diendangioitre.com/tu-ngu-genz/'])[key])
    print(ep['pid'], round(cur/FPS, 1), '秒', [(b['id'], round(b['startFrame']/FPS, 1)) for b in bl]); return P
def bundle(P):
    W = P/'assets/sample/bundle'; W.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['npx', 'remotion', 'bundle', P/'composition/index.tsx', '--public-dir', P/'composition/public', '--out-dir', W], cwd=ROOT/'remotion-composer', check=True, stdout=subprocess.DEVNULL); return W
def stills(key, P, secs):
    W = bundle(P); O = P/'assets/sample/stills'; O.mkdir(exist_ok=True); [f.unlink() for f in O.glob('s_*.jpg')]; ps = []
    for i in range(0, len(secs), 4):
        ps = [subprocess.Popen(['npx', 'remotion', 'still', W, EP[key]['comp'], O/f's_{j:03d}.jpg', f'--frame={round(float(s)*FPS)}', f"--props={P/'composition/props.json'}", '--scale=0.4', '--image-format=jpeg', '--log=error'], cwd=ROOT/'remotion-composer') for j, s in enumerate(secs[i:i+4], i)]; [p.wait() for p in ps]
    ff('-pattern_type', 'glob', '-i', O/'s_*.jpg', '-vf', f'scale=330:-1,tile=6x{(len(secs)+5)//6}:padding=6', '-frames:v', 1, P/'assets/sample/sheet.jpg'); print(P/'assets/sample/sheet.jpg')
def render(key, P):
    W = bundle(P); N = json.loads((P/'composition/props.json').read_text())['totalFrames']; K = 3; T = P/'assets/sample'; R = P/'renders'; R.mkdir(exist_ok=True); com = ['npx', 'remotion', 'render', W, EP[key]['comp']]; pr = f"--props={P/'composition/props.json'}"
    ps = [subprocess.Popen(com+[T/f'p{k}.mp4', pr, f'--frames={N*k//K}-{N*(k+1)//K-1}', '--codec=h264', '--crf=18', '--pixel-format=yuv420p', '--muted', '--concurrency=2', '--timeout=120000', '--log=error'], cwd=ROOT/'remotion-composer') for k in range(K)]
    ps.append(subprocess.Popen(com+[T/'a.wav', pr, '--codec=wav', '--concurrency=2', '--log=error'], cwd=ROOT/'remotion-composer')); assert not any(p.wait() for p in ps)
    (T/'l.txt').write_text(''.join(f"file 'p{k}.mp4'\n" for k in range(K))); v = len(list(R.glob('final_v*.mp4')))+1; out = R/f'final_v{v}.mp4'
    ff('-f', 'concat', '-safe', 0, '-i', T/'l.txt', '-i', T/'a.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', 'loudnorm=I=-15.5:TP=-1.7:LRA=11,aresample=44100', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out); ff('-i', out, '-frames:v', 1, '-q:v', 2, R/f'cover_v{v}.jpg')
    m = json.loads((P/'artifacts/publish.json').read_text()); m.update(video_path=f'renders/final_v{v}.mp4', cover_path=f'renders/cover_v{v}.jpg'); save(P/'artifacts/publish.json', m); print('成片', out, round(dur(out), 1))
if __name__ == '__main__':
    k = sys.argv[1]; p = build(k)
    if '--stills' in sys.argv: stills(k, p, sys.argv[sys.argv.index('--stills')+1:])
    if '--render' in sys.argv: render(k, p)
