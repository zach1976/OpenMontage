#!/usr/bin/env python3
"""《基础越南语》带货第三批 26–30「情景小剧场」（2026-12-24，series_id=2）。零费用。

    python3 scripts/build_viet_book_skit_1224.py all                     # 配音 + props
    python3 scripts/build_viet_book_skit_1224.py 26 --stills 1 6 12      # 抽帧拼图
    python3 scripts/build_viet_book_skit_1224.py all --render            # 逐条成片

越南语只用 viet1000 app 里现成的词条 / 例句和录音（AI 合成，文案不写真人发音）；中文 edge-tts。
画面 scripts/vbook1224/Skit.tsx；人物 vslang1223/People.tsx；垫乐每集一首 Flow Music 越南民族乐器曲（_shared/music/flow_viet_NN.mp3）；只换垫乐用 --remix。
"""
import asyncio, glob, hashlib, json, shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_viet_slang_1223 as vs
from build_viet_textbook_1218 import BOOK_COPY, IDEA, TAGS
from build_viet_slang_1223 import FPS, ROOT, dur, ff, save
from lib.checkpoint import init_project
APP = Path('/Users/zhenyusong/projects/lang1000/apps/viet1000/assets'); CTA = '想系统学越南语，点左下角小黄车。'
W = lambda who, vi, zh, say, **k: dict(who=who, vi=vi, zh=zh, say=say, **k)  # noqa: E731
EPS = {
    '26': dict(slug='barber', title='在越南理发先学这五句', t1='在越南理发', t2='必会越南语', size=176, hook='在越南理发，不会说怎么办？这五句，进店就能用。', book='lessons',
        say='基础越南语一共四册，每课都有会话、生词、语法和练习。', claim=['一共四册', '会话 生词 语法 练习'], items=[
        W('you', 'Xin gội đầu cho tôi.', '请帮我洗头', '坐下来，先洗头。'), W('you', 'Cắt tóc', '剪头发', '剪头发，就两个音。'), W('you', 'Nhuộm tóc', '染头发', '想换个颜色，染头发。'),
        W('you', 'Xin sấy tóc khô giúp tôi.', '请帮我吹干头发', '头发还湿着，请他吹干。'), W('you', 'Uốn tóc bao nhiêu tiền?', '烫头发多少钱', '还想烫一下？先问价钱。', mood='o', eyes='wide')]),
    '27': dict(slug='repair', title='越南住处东西坏了怎么说', t1='越南住处', t2='东西坏了', size=198, hook='在越南，住的地方东西坏了，怎么跟人说？', book='pla',
        say='基础越南语，解放军外国语学院越南语专业编写，一共四册。', claim=['一共四册', '解放军外国语学院编写'], items=[
        W('you', 'Điều hòa không hoạt động.', '空调坏了', '大热天，空调不转了。', mood='flat', eyes='tight'), W('you', 'Máy giặt bị hỏng rồi.', '洗衣机坏了', '洗衣机，也冒烟了。', mood='o', eyes='wide'),
        W('you', 'Cái khóa cửa bị hỏng rồi, mở không được.', '门锁坏了，打不开', '更急的是，门锁打不开。', mood='flat', eyes='tight'), W('loc', 'sửa', '修理', '师傅来了，修理，就这一个字。'),
        W('you', 'Cái này có bảo hành không?', '这个有保修吗', '付钱之前，问一句保修。')]),
    '28': dict(slug='train', title='在越南坐火车会这五句', t1='越南坐火车', t2='必会越南语', size=176, hook='在越南坐火车，从找车站到上车，会这五句就行。', book='parts',
        say='基础越南语每课有主课文、生词、会话、语法、练习和拓展阅读。', claim=['课文 生词 会话', '语法 练习 阅读'], items=[
        W('you', 'Ga tàu hỏa Hà Nội ở đâu?', '河内火车站在哪里', '先找到火车站。'), W('you', 'Tôi mua vé tàu ở đâu?', '我在哪里买火车票', '到了车站，买票。'),
        W('loc', 'Tàu khởi hành từ sân ga số 3.', '火车从3号站台出发', '听清楚，是几号站台。'), W('loc', 'Tàu hỏa đến đúng giờ.', '火车准时到达', '车来了，一分不差。'),
        W('you', 'Hành lý của tôi rất nặng.', '我的行李很重', '行李搬不动，就这么说。', mood='flat', eyes='tight')]),
    '29': dict(slug='rent', title='在越南租房子会这五句', t1='越南租房子', t2='必会越南语', size=176, hook='在越南租房子，从看房到拿钥匙，会这五句。', book='award',
        say='基础越南语，国家级教学成果二等奖系列教材，一共四册。', claim=['一共四册', '国家级教学成果二等奖'], items=[
        W('you', 'Chúng tôi muốn thuê một căn hộ gần trường.', '想在学校附近租公寓', '见到房东，先说想租哪儿。'), W('you', 'Phải đặt tiền đặt cọc bao nhiêu?', '需要交多少押金', '押金多少，一定问清楚。', mood='o', eyes='wide'),
        W('you', 'Hợp đồng', '合同', '合同，跟中文念起来有点像。'), W('loc', 'Vui lòng ký hợp đồng ở đây.', '请在这里签合同', '房东会请你，在这儿签字。'), W('you', 'Tôi quên chìa khóa trong phòng.', '我把钥匙忘在房间里了', '拿到钥匙，要是忘在房间里，就这么说。', mood='o', eyes='wide')]),
    '30': dict(slug='xanh', title='越南语里蓝和绿是同一个字', t1='越南语里', t2='蓝绿同字', size=198, hook='越南语里，蓝色和绿色，居然是同一个字。', book='words',
        say='基础越南语一共四册，按教材设计，学完能掌握四千个左右的单词。', claim=['一共四册', '约4000个词'], items=[
        W('loc', 'xanh', '蓝色，也是绿色', '就是这个字。'), W('loc', 'màu xanh lá', '绿色', '后面加上叶子，就是绿色。'), W('loc', 'màu xanh dương', '蓝色', '后面加上海洋，就是蓝色。'),
        W('you', 'Bầu trời hôm nay xanh quá!', '今天的天空好蓝啊', '平时说天空，一个字就够。'), W('you', 'Tôi muốn mua cái áo màu xanh kia.', '我想买那件蓝色上衣', '买衣服，指着那件说。')]),
}
vs.EP.update({n: dict(comp='Skit') for n in EPS})
pid = lambda n: f"viet-book-coso-{n}-{EPS[n]['slug']}"  # noqa: E731
def lex():
    d = {}
    for f in sorted(glob.glob(str(APP/'data/words_*.json'))):
        for w in json.load(open(f))['words']:
            for k, z, s in (('targetText', 'chineseTranslation', 'word'), ('exampleSentenceTarget', 'exampleSentenceChinese', 'sentence')):
                if w.get(k): d.setdefault(w[k], (w.get(z), APP/'audio'/f"{hashlib.md5(w[k].encode()).hexdigest()[:12]}_{s}.mp3"))
    return d
def build(n, L):
    from PIL import Image
    ep = EPS[n]; P = ROOT/'projects'/pid(n); COMP = P/'composition'; PUB = COMP/'public'; A = PUB/'audio'
    if not (P/'project.json').exists(): init_project(pid(n), title=f"{ep['title']}（基础越南语带货 {n}）", pipeline_type='animated-explainer')
    for s in ('audio', 'app', 'mascot', 'img'): (PUB/s).mkdir(parents=True, exist_ok=True)
    (P/'assets/audio').mkdir(parents=True, exist_ok=True)
    for f in ('kit.tsx', 'fontdata.ts', 'mapdata.ts', 'People.tsx', 'base.tsx'): shutil.copy2(vs.SRC/f, COMP/f)
    shutil.copy2(ROOT/'scripts/vbook1224/Skit.tsx', COMP/'Skit.tsx')
    (COMP/'index.tsx').write_text('''import React from "react";
import { Composition, registerRoot } from "remotion";
import { Skit } from "./Skit";
registerRoot(() => <Composition id="Skit" component={Skit as any} fps={30} width={1080} height={1920} durationInFrames={30} defaultProps={{} as any} calculateMetadata={({ props }: any) => ({ durationInFrames: props.totalFrames || 30 })} />);
''')
    old = ROOT/'projects/viet-book-coso-25-taste/composition/public'
    shutil.copy2(old/'img/books.png', PUB/'img/books.png'); shutil.copy2(ROOT/'projects/viet-north-south/composition/public/app/app_icon.png', PUB/'app/app_icon.png')
    shutil.copy2(ROOT/'projects/_shared/brand_outro/viet1000_brand_outro_short.mp3', A/'outro.mp3'); ar = {}
    for k in ('point', 'thumbs', 'wave', 'listen', 'speak'):
        shutil.copy2(ROOT/f'projects/_shared/mascot/viet/{k}.png', PUB/f'mascot/{k}.png'); w, h = Image.open(PUB/f'mascot/{k}.png').size; ar[k] = round(w/h, 4)
    ff('-i', ROOT/f'projects/_shared/music/flow_viet_{n}.mp3', '-af', 'loudnorm=I=-14:TP=-2,aresample=44100', '-b:a', '160k', A/'bgm.mp3')
    units, src = [], {}
    for i, w in enumerate(ep['items']):
        assert w['vi'] in L and L[w['vi']][1].exists(), ('不在 app 词库或没有录音', w['vi'])
        src[w['vi']] = dict(app_zh=L[w['vi']][0], file=L[w['vi']][1].name)
        ff('-i', L[w['vi']][1], '-af', vs.TRIM+'loudnorm=I=-16:TP=-1.5,aresample=44100', '-b:a', '192k', A/f'w{i}_vi.mp3')
        shutil.copy2(A/f'w{i}_vi.mp3', P/f'assets/audio/w{i}_vi.mp3'); units.append(dict(id=f'w{i}_vi', lang='vi', text=w['vi']))
    async def go():
        for f, x in [('hook', ep['hook']), ('book', ep['say']), ('cta', CTA)]+[(f'w{i}_zh', w['say']) for i, w in enumerate(ep['items'])]: await vs.synth(A/f'{f}.mp3', x, 'zh')
    asyncio.run(go()); assert not vs.MISS, vs.MISS
    import sfx; sfx.make(A, {'roll': 1.2})
    d = lambda f: dur(A/f)  # noqa: E731
    cur, bl = 0, []
    def add(b, sec):
        nonlocal cur; b.update(startFrame=cur, frames=round(sec*FPS), dur=round(sec, 3)); cur += b['frames']; bl.append(b)
    add(dict(id='cover', kind='cover', snd=[dict(f='hook.mp3', at=.05)]), d('hook.mp3')+.35)
    for i, w in enumerate(ep['items']):
        v = d(f'w{i}_vi.mp3'); a = .15+d(f'w{i}_zh.mp3')+.2; a2 = a+v+.4; g = a2+v+.12
        b = {k: x for k, x in w.items() if k != 'say'}
        b.update(id=f'w{i}', kind='word', index=i, viAt=round(a, 3), gapAt=round(g, 3), speak=[[round(a, 3), round(a+v, 3)], [round(a2, 3), round(a2+v, 3)]],
            snd=[dict(f='hit.wav', at=.02, v=.35), dict(f=f'w{i}_zh.mp3', at=.15), dict(f=f'w{i}_vi.mp3', at=round(a, 3)), dict(f=f'w{i}_vi.mp3', at=round(a2, 3))])
        add(b, g+max(.95, v+.3))
    c = .15+d('book.mp3')+.25
    add(dict(id='book', kind='book', claim=ep['claim'], ctaAt=round(c, 3), snd=[dict(f='book.mp3', at=.15), dict(f='cta.mp3', at=round(c, 3))]), c+d('cta.mp3')+.4)
    add(dict(id='outro', kind='outro', snd=[dict(f='outro.mp3', at=.1)]), d('outro.mp3')+.6)
    txt = {'cover': ep['hook'], 'book': ep['say']+CTA, 'outro': '越南语千词，在越南生活够用了'}; nm = {'cover': '封面', 'book': '教材 + 小黄车', 'outro': '片尾'}
    rev = [dict(id=b['id'], label=b.get('vi') or nm[b['kind']], title=b.get('zh') or nm[b['kind']], start=b['startFrame']/FPS, end=(b['startFrame']+b['frames'])/FPS, credit='商品主图：出版方店铺' if b['kind'] == 'book' else '',
        text=txt.get(b['id']) or f"{ep['items'][b['index']]['say']}　{b['vi']}（两遍 + 跟读）") for b in bl]
    props = dict(fps=FPS, totalFrames=cur, totalSeconds=cur/FPS, num=n, poster=dict(t1=ep['t1'], t2=ep['t2'], size=ep['size']), items=[dict(vi=w['vi'], zh=w['zh']) for w in ep['items']],
        cards=[dict(id=f'w{i}', note=w['zh']) for i, w in enumerate(ep['items'])], outro=dict(line1='越南语千词', line2='在越南生活够用了'), mascotAr=ar, bgmVol=.11, bgmGap=.3, speak=[[round(b['startFrame']/FPS+x['at'], 3), round(b['startFrame']/FPS+x['at']+d(x['f']), 3)] for b in bl for x in b['snd'] if x['f'] != 'hit.wav'], bgmFrames=int(d('bgm.mp3')*FPS), blocks=bl, review_timeline=rev)
    save(COMP/'props.json', props); save(P/'artifacts/props.json', props)
    save(P/'artifacts/script.json', dict(version='1.0', title=ep['title'], total_duration_seconds=cur/FPS, sections=[dict(id=r['id'], label=r['label'], text=r['text'], start_seconds=r['start'], end_seconds=r['end']) for r in rev],
        metadata=dict(kind='带货·图书', vi_source=src, tts_units=units, claims_policy='只用封面与出版社介绍可核实的说法。', music=f'flow_viet_{n}.mp3（Google Flow Music 专用曲，越南民族乐器）')))
    pj = P/'artifacts/publish.json'; m = json.loads(pj.read_text()) if pj.exists() else {}
    copy = ep['title']+'：'+' / '.join(f"{w['vi']} {w['zh']}" for w in ep['items'])+'。\n'+BOOK_COPY[ep['book']]
    m.update(series_id=2, sub_series='教材带货', slug=f'viet_book_coso_{n}', title=ep['title'], ai_generated=True, wechat_copy=f"{ep['title']} {TAGS}", idea_notes=IDEA, publish_copy=f"{ep['title']}\n{copy}\n\n{TAGS}", credits='教材图片：出版方商品主图；配音与剪辑：越南语千词。'); save(pj, m)
    print(pid(n), round(cur/FPS, 1), '秒', [(b['id'], round(b['startFrame']/FPS, 1)) for b in bl], flush=True); assert cur/FPS <= 60, '超过 60 秒'; return P
def remix(n):
    """只换垫乐：旁白、时间轴、画面都不动，重渲音轨后封到上一版画面上。"""
    P = ROOT/'projects'/pid(n); C = P/'composition'; R = P/'renders'; T = P/'assets/sample'; T.mkdir(exist_ok=True); tune = f'flow_viet_{n}.mp3'
    ff('-i', ROOT/'projects/_shared/music'/tune, '-af', 'loudnorm=I=-14:TP=-2,aresample=44100', '-b:a', '160k', C/'public/audio/bgm.mp3'); shutil.copy2(vs.SRC/'base.tsx', C/'base.tsx')
    for f in (C/'props.json', P/'artifacts/props.json'):
        d = json.loads(f.read_text()); d.update(bgmVol=.11, bgmGap=.3, bgmFrames=int(dur(C/'public/audio/bgm.mp3')*FPS)); save(f, d)
    f = P/'artifacts/script.json'; d = json.loads(f.read_text()); d['metadata']['music'] = f'{tune}（Google Flow Music 专用曲，越南民族乐器）'; save(f, d)
    subprocess.run(['npx', 'remotion', 'render', vs.bundle(P), 'Skit', T/'a.wav', f"--props={C/'props.json'}", '--codec=wav', '--concurrency=2', '--log=error'], cwd=ROOT/'remotion-composer', check=True)
    v = len(list(R.glob('final_v*.mp4'))); old, out = R/f'final_v{v}.mp4', R/f'final_v{v+1}.mp4'
    ff('-i', old, '-i', T/'a.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', 'loudnorm=I=-15.5:TP=-1.7:LRA=11,aresample=44100', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out)
    shutil.copy2(R/f'cover_v{v}.jpg', R/f'cover_v{v+1}.jpg'); f = P/'artifacts/publish.json'; d = json.loads(f.read_text()); d.update(video_path=f'renders/final_v{v+1}.mp4', cover_path=f'renders/cover_v{v+1}.jpg'); save(f, d); print('换乐', out, round(dur(old), 2), '→', round(dur(out), 2), flush=True)
if __name__ == '__main__':
    a = sys.argv[1]
    if '--remix' in sys.argv:
        for n in (EPS if a == 'all' else a.split(',')): remix(n)
        sys.exit()
    L = lex()
    for n in (EPS if a == 'all' else a.split(',')):
        p = build(n, L)
        if '--stills' in sys.argv:
            b = json.loads((p/'composition/props.json').read_text())['blocks']; s = sys.argv[sys.argv.index('--stills')+1:]
            vs.stills(n, p, s or [0]+[x['startFrame']/FPS+t for x in b if x['kind'] == 'word' for t in (x['viAt']+.9, x['gapAt']+.6)]+[(b[-1]['startFrame']-12)/FPS, b[-1]['startFrame']/FPS+1])
        if '--render' in sys.argv: vs.render(n, p)
