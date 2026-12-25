"""第七轮数据：python3 scripts/opt7/data.py <id>…  生成 work/<id>/{props.json,pub/}；816 拆成 816a / 816b（连音轨一起剪）。"""
import json, shutil, subprocess, sys
from pathlib import Path
from PIL import Image
R = Path(__file__).resolve().parents[2]; W = R / 'projects/_review/opt1224'; S = Path('/private/tmp/claude-501/s/511229673480/scratchpad')
LIB = {v['id']: v['file_path'] for v in json.load(open(S / 'live.json'))}; PJ = lambda p: json.load(open(R / 'projects' / p / 'composition/props.json'))
sh = lambda *a: subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', *map(str, a)], check=True)
dur = lambda f: float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)]))
OUTRO = lambda a: dict(k='outro', start=round(a, 3))
def prep(i):
    K = W / f'work/{i}'; P = K / 'pub'; P.mkdir(parents=True, exist_ok=True)
    for x in ('app_icon.png', 'Sarabun-Bold.ttf', 'girl'):
        if not (P / x).exists(): (shutil.copytree if x == 'girl' else shutil.copy2)(W / 'work/688/pub' / x, P / x)
    return K, P
def raw(n): return Image.open(sorted((W / 'raw').glob(f'{n}_*.png'))[-1]).convert('RGB')
def grid(P, n, k):
    im = raw(n); w, hh = im.size; m = int(w * .012)
    for j, (x, y) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))): im.crop((x * w // 2 + m, y * hh // 2 + m, (x + 1) * w // 2 - m, (y + 1) * hh // 2 - m)).resize((1000, 1000)).save(P / f'c{k + j}.jpg', quality=93)
def strip(P, src, segs, vf):   # segs=[(源起点, 时长)]，拼成与成片等长的画面条
    fc = ''.join(f'[{n}:v]{vf},fps=30,setsar=1,setpts=PTS-STARTPTS[v{n}];' for n in range(len(segs))) + ''.join(f'[v{n}]' for n in range(len(segs))) + f'concat=n={len(segs)}:v=1[v]'
    sh(*[x for a, d in segs for x in ('-ss', f'{a:.3f}', '-t', f'{d:.4f}', '-i', src)], '-filter_complex', fc, '-map', '[v]', '-an', '-c:v', 'libx264', '-crf', '16', '-preset', 'fast', '-g', '15', '-pix_fmt', 'yuv420p', P / 'v.mp4')
def save(K, p, lib, D):
    p.update(frames=round(D * 30), lib=str(lib)); json.dump(p, open(K / 'props.json', 'w'), ensure_ascii=False, indent=1); print(K.name, round(D, 2), len(p['scenes']))
def talk(i):
    K, P = prep(i); lib = LIB[i]; D = dur(lib)
    y, hh, vf, pid, hot, bg, cover, word, rows, zh = TALK[i]; d = PJ(pid)
    strip(P, lib, [(0, D)], f'crop=1080:{hh}:0:{y},{vf}')
    sc = [dict(k='cover', start=0)]
    for n, c in enumerate(d['cards']):
        if i == 1099: sc.append(dict(k='word', start=c['start'], th=[dict(t=t, hi=k == (1 if n == 2 else 0)) for k, t in enumerate(rows[n])], xie=f"谐音 {c['homophone']}", zh=zh[n], thAt=[0, c['th2'][0] - c['start']], thDur=2, zhAt=c['zh1'][0] - c['start'], note=c['note'], max=180, devY=9999))
        else: sc.append(dict(k='talk', start=max(c['start'], 1.9 if n == 0 else 0), rows=[[dict(t=t, hi=t == word[0], join=True) for t in r] for r in rows[n]], zh=zh[n]))
    sc.append(OUTRO(d['outro']['start'])); save(K, dict(v=dict(top=0, h=hh, round=True), y=hh + 10, hot=hot, bg=bg, cover=cover, word=dict(th=word[0], zh=word[1], xie=word[2]), nogirl=i != 1099, girlY=1560, scenes=sc), lib, D)
Y, N = 'อย่าไป', 'ไม่จริง'
TALK = {1093: (325, 870, 'eq=gamma=1.28:saturation=1.12:contrast=1.03', 'thai-cinema-02-ya-pai', '#D8432F', '#FFF1E4', ['泰国电影里', '最催泪的一句'], (Y, '别走', '谐音 亚拜'),
        [[[Y, 'นะ...'], ['อยู่กับฉันก่อนได้ไหม']], [[Y, '!'], ['ฟังผมอธิบายก่อนได้ไหม!']], [[Y, 'เลยนะ...'], ['ถ้าไม่มีเธอฉันจะอยู่ยังไง']], [[Y, 'จากผมเลยนะ'], ['ผมยังไม่ได้บอกรักคุณเลย']], [[Y, '...'], ['กลับมาหาฉันเถอะนะ']], [[Y, 'ไหนอีกเลยนะ'], ['สัญญากับผมได้ไหม']]],
        ['别走呀\n先陪陪我好不好', '别走！\n先听我解释', '千万别走\n没有你我怎么活', '别离开我\n还没说我爱你', '别走\n回到我身边吧', '再也别走了\n答应我好吗']),
    1094: (275, 890, "curves=all='0/0 0.12/0.30 0.4/0.66 0.75/0.92 1/1',eq=saturation=1.15", 'thai-cinema-03-mai-jing', '#1F6FD0', '#EAF4FF', ['泰国人太震惊', '就喊这一句'], (N, '不可能', '谐音 麦今'),
        [[[N, '...'], ['เมื่อกี้เรายังคุยกันอยู่เลย']], [[N, '!'], ['คุณกำลังโกหกผมใช่ไหม!']], [[N, 'ใช่ไหม...'], ['เธอทำแบบนี้กับฉันได้ยังไง']], [[N, '!'], ['หมอครับ ช่วยเขาด้วยเถอะครับ!']], [[N, 'เลย...'], ['ทำไมเรื่องแบบนี้', ], ['ต้องเกิดขึ้นกับเรา']], [[N, '...'], ['ที่ผ่านมาทั้งหมด'], ['เป็นแผนของคุณเหรอ']]],
        ['不可能\n刚才还在聊天啊', '不可能！\n你在骗我对不对', '不是真的吧\n你怎能这样对我', '不可能！\n医生，救救他', '不可能\n为什么偏偏是我们', '不可能\n全是你设计的？']),
    1099: (225, 890, 'eq=gamma=1.35:saturation=1.1', 'thai-1000-16-bar-refuse', '#1E8A4C', '#F0FBEA', ['泰国酒局劝酒', '这四句推掉'], ('ไม่', '', ''), [['ไม่ไหว', 'แล้ว'], ['เมา', 'แล้ว'], ['ขอ', 'กลับก่อน', 'นะ'], ['พรุ่งนี้', 'มีงาน']], ['不行了，喝不动啦', '我醉了', '我先回去啦', '明天要上班'])}
CV = {877: 1.02, 878: 9.0}   # 封面那 2 秒用哪段 MV
def song13(i):
    K, P = prep(i); lib = LIB[i]; D = dur(lib); a = i == 877; d = PJ('thai-1000-song-13-first-two-lines' if a else 'thai-1000-song-13-last-two-lines'); F = lambda b: b['startFrame'] / 30
    XI = {'รักฉัน': '拉餐', 'เป็นดั่ง': '', 'นาฬิกาทราย': ''}; ch = {c['text']: c['at'] for l in d['lines'] for c in l['chunks']}; B = d['blocks']; seg = []; sc = []
    song = lambda s0: dict(k='lyric', start=s0, tag='先听一遍' if s0 < 5 else '再听一遍', lines=[dict(at=l['at'], rows=[[dict(t=c['text'], at=c['at']) for c in l['chunks'][:-1]], [dict(t=c['text'], at=c['at']) for c in l['chunks'][-1:]]], zh=l['zh'].replace('，', '\n')) for l in d['lines']])
    for b in B:
        n = b['frames'] / 30; s0 = F(b)
        if b['kind'] == 'song': seg += [(0, n)] if b['replay'] else [(CV[i], 2.0), (2.0, n - 2.0)]; sc.append(song(s0) if b['replay'] else dict(k='cover', start=0)); 
        if b['kind'] == 'song' and not b['replay']: q = song(0); q['start'] = 2.0; q['lines'] = [dict(l, at=l['at'] - 2, rows=[[dict(c, at=c['at'] - 2) for c in r] for r in l['rows']]) for l in q['lines']]; sc.append(q)
        if b['kind'] == 'intro': seg.append((max(0, d['blocks'][0]['frames'] / 30 - n - .1), n)); sc.append(dict(k='text', start=s0, tag='这首歌叫沙漏', lines=[dict(th='นาฬิกาทราย', at=0), dict(t='沙慢慢落下', at=1.6), dict(t='像走到头的爱', at=3.4, box=1)]))
        if b['kind'] == 'word': top = d['blocks'][0]['frames'] / 30; s1 = min(ch[b['label']], top - n - .1); seg.append((max(0, s1), n)); sc.append(dict(k='word', start=s0, tag=f"第 {b['ordinal']} 个词", th=[dict(t=b['th'], hi=True)], xie='', zh=b['zh'], thAt=[.05, b['thaiAt']], zhAt=b['zhAt'], note='\n'.join(x.rstrip('。') for x in b['detail']), dev=dict(k='steps', of=['原唱', '跟读', '意思']), steps=[b['thaiAt'], b['zhAt']], devY=1490, max=190))
        if b['kind'] == 'bridge': seg.append((1, n)); sc.append(dict(k='text', start=s0, tag='刚学的词', lines=[dict(t='连起来', at=0), dict(t='再听两句', at=.5, box=1)]))
        if b['kind'] == 'outro': seg.append((0, D - s0)); sc.append(OUTRO(s0))
    strip(P, lib, seg, 'crop=1080:598:0:249,scale=1080:608:flags=lanczos,eq=gamma=1.25:saturation=1.12')
    save(K, dict(v=dict(top=230, h=608), y=860, girlY=1600, hot='#C2571A', bg='#FFF4DE', bgOut='linear-gradient(#FFF4DE,#FFD9A0)', cover=['泰国情歌说爱', '像沙漏流走'] if a else ['泰国情歌说', '爱会慢慢消失'], scenes=sc), lib, D)
def song14():
    i = 1039; K, P = prep(i); lib = LIB[i]; D = dur(lib); d = PJ('thai-1000-song-14-kheedkan'); seg = []; sc = []; H = d['hookStart']; G = ['天空', '高山', '时间', '命运']; BG = ['#E6F4FF', '#EAF8E4', '#FFF5DA', '#FFEAE6']
    ZHL = ['被天空挡住\n再远我也闯过去', '被高山挡住\n我也不动摇', '被时间挡住\n我愿意等', '可被命运挡住\n我只能认输了吗', '是吗']
    def lines(off, lo, hi, s0): return [dict(at=l['at'] - off - s0, rows=[[dict(t=c['text'].strip(), x=c['xie'], at=c['at'] - off - s0) for c in r] for r in ([l['chunks'][:2], l['chunks'][2:]] if len(l['chunks']) > 2 else [l['chunks']])], zh=ZHL[k]) for k, l in enumerate(d['lines']) if lo <= l['at'] < hi]
    for b in d['blocks']:
        n = b['frames'] / 30; s0 = b['startFrame'] / 30
        if b['id'] == 'song_open': seg += [(3.0, 2.2), (2.2, n - 2.2)]; sc += [dict(k='cover', start=0), dict(k='lyric', start=2.2, tag='先听副歌', lines=lines(H, 0, 999, 2.2))]
        elif b['kind'] == 'intro': seg.append((2.1, n)); sc.append(dict(k='text', start=s0, tag='Billkin 的《阻挡》', lines=[dict(th='กีดกั้นด้วย', at=0), dict(t='被什么挡住', at=2.5), dict(t='天空 高山 时间 命运', at=5.6, box=1)]))
        elif b['kind'] == 'word': a = next(c['at'] for l in d['lines'] for c in l['chunks'] if l['group'] == b['group'] and b['th'][-4:] in c['text']) - H; seg.append((max(2.1, min(a, 21.9 - n)), n)); sc.append(dict(k='word', start=s0, bg=BG[b['group']], tag=f"被{G[b['group']]}挡住", th=[dict(t=b['th'], hi=True)], xie=f"谐音 {b['xie']}", zh=b['zh'], thAt=[.05, b['thaiAt']], zhAt=b['zhAt'], dev=dict(k='steps', of=G), steps=None, devY=1490, max=190, g=b['group']))
        elif b['kind'] == 'replay_bridge': seg.append((8, n)); sc.append(dict(k='text', start=s0, tag='四样东西', lines=[dict(t='天空 高山 时间', at=.2), dict(t='都挡不住', at=1.6), dict(t='只有命运挡住了', at=3.4, box=1)]))
        elif b['kind'] == 'song_replay': pad = max(0, 2.1 - (65.9 - H)); seg += [(6.5, pad), (65.9 - H + pad, 4.45 - pad), (77.6 - H, n - 4.45)]; sc.append(dict(k='lyric', start=s0, tag='现在听懂了吗', lines=lines(65.9, 0, 70, 0) + lines(77.6 - 4.45, 77, 999, 0)))
        else: seg.append((0, D - s0)); sc.append(OUTRO(s0))
    strip(P, lib, seg, 'crop=1080:592:0:243,scale=1080:608:flags=lanczos,eq=gamma=1.15:saturation=1.08')
    for s in sc:
        if s['k'] == 'word': s['dev']['fix'] = s.pop('g'); s.pop('steps')
    save(K, dict(v=dict(top=230, h=608), y=860, girlY=1600, hot='#C8362B', bg='#FFF1E6', bgOut='linear-gradient(#FFF1E6,#FFC9B0)', cover=['泰国情歌里', '天和山挡不住爱'], scenes=sc), lib, D)
def song8():
    lib = LIB[816]; d = json.load(open(R / 'projects/thai-1000-song-08-jai-som-jai/composition/props-v4.json')); B = d['blocks']; MV = S / 'r7/mv/816.mp4'; ls = [0.0, 5.4, 11.08, 16.12, 22.68]; full = 192.51; m0 = 54.38
    SHORT = {'进入，和后面的词合起来表示合得来': '进入（合得来）', '上升点，要结合出生时间推算': '上升点', '命理上的伴侣配对相合': '命理相合', '连接后面的修饰内容': '连接后面的话', '和，在这里组成比较关系': '和（作比较）', '它，指前面的心意': '它（那份心）', '心，这里指真心': '真心', '表示所属，相当于的': '……的', '你，这里再次强调': '你（再强调）', '人，也作人的量词': '人（也作量词）', '引出后面的内容': '引出后面的话', '吗，用来提问': '……吗', '也，承接语气': '也', '这里是关于': '关于'}
    PH = {'p1': ('不用问命运', '合不合得来'), 'p2': ('星座算什么', '比不上真心'), 'p3': ('命理再合', '不如心意相合'), 'p4': ('命中注定', '只有你一个')}
    HK = {'p1': [['ไม่ต้องถามถึง', 'ดวงชะตา'], ['ว่าเราเข้ากันได้ไหม']], 'p2': [['จักรราศีหรือลัคนา'], ['ก็คงไม่เท่า', 'หัวใจ']], 'p3': [['ดวงสมพงษ์ก็คงไม่เท่ากับ'], ['ใจที่มัน', 'สมใจ']], 'p4': [['เธอ', 'เนื้อคู่ของฉัน'], ['คือเธอคนเดียว']]}
    for part, ps in (('816a', ('p1', 'p2')), ('816b', ('p3', 'p4'))):
        K, P = prep(part); q0 = 0 if ps[0] == 'p1' else 2; cuts = []; vs = []; sc = [dict(k='cover', start=0)]
        def add(a, e, mv): cuts.append((a, e)); vs.append((mv, e - a)); r = nonlocal_t[0]; nonlocal_t[0] += e - a; return r
        nonlocal_t = [0.0]
        lyr = lambda k, off: dict(at=off, rows=[[dict(t=x, at=off + (ls[k + 1] - ls[k]) * f) for x, f in zip(r, fr)] for r, fr in zip(HK[f'p{k + 1}'], ((0, .3), (.5, .72)))], zh='\n'.join(PH[f'p{k + 1}']))
        if q0 == 0: add(0, 7.33, m0 - 2.0); sc.append(dict(k='lyric', start=1.95, tag='真心相合', lines=[lyr(0, 0)]))
        else: add(0, 1.88, m0 + ls[2] - 1.9); add(full + ls[2] - .04, full + ls[3] - .02, m0 + ls[2]); sc.append(dict(k='lyric', start=1.9, tag='真心相合', lines=[lyr(2, 0)]))
        for pid in ps:
            k = int(pid[1]) - 1; bl = [b for b in B if b.get('pid') == pid]; a = bl[0]['start']; e = bl[-1]['start'] + bl[-1]['dur']; cut0 = 83.10 if pid == 'p3' else a
            # 画面：这一句的 MV 循环放
            base = nonlocal_t[0]; cuts.append((cut0, e)); L = e - cut0; u = 0; w0 = m0 + ls[k] - 1.5
            while L - u > .05: x = min(24, L - u); vs.append((w0 - 14 + (u // 24) * 9 if u else w0, x)); u += x
            nonlocal_t[0] += L
            for b in bl:
                s0 = base + b['start'] - cut0
                if b['kind'] == 'say': sc.append(dict(k='text', start=max(base, s0), tag='这一句说', lines=[dict(t=PH[pid][0], at=.2), dict(t=PH[pid][1], at=1.4, box=1)]))
                else: sc.append(dict(k='word', start=s0, tag='逐词学', th=[dict(t=b['w'], hi=True)], xie=f"谐音 {b['xie']}", zh=SHORT.get(b['zh'], b['zh'].replace('、', ' · ').replace('，', ' ')), thAt=[b['songAt'], b['thAt']], thDur=.8, zhAt=b['zhAt'], devY=1490, max=200, dev=dict(k='steps', of=['原唱', '跟读', '意思']), steps=[b['thAt'] - .05, b['zhAt'] - .05]))
        s0 = add(189.45, 192.44, m0 - 3.2 + ls[q0]); sc.append(dict(k='text', start=s0, tag='最后一遍', lines=[dict(t='原速来一遍', at=.2), dict(t='这次跟上', at=1.2, box=1)]))
        s0 = add(full + ls[q0] - .05, full + ls[q0 + 2] + (.35 if q0 else -.04), m0 + ls[q0] - .05); sc.append(dict(k='lyric', start=s0, tag='跟着唱', lines=[lyr(q0, 0), lyr(q0 + 1, ls[q0 + 1] - ls[q0])]))
        s0 = add(215.74, 220.1, 100); sc.append(OUTRO(s0)); D = round(nonlocal_t[0] * 30) / 30
        fc = f'[0:a]asplit={len(cuts)}' + ''.join(f'[s{n}]' for n in range(len(cuts))) + ';' + ''.join(f'[s{n}]atrim={a:.3f}:{e:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.03,afade=t=out:st={e - a - .04:.3f}:d=0.04[a{n}];' for n, (a, e) in enumerate(cuts)) + ''.join(f'[a{n}]' for n in range(len(cuts))) + f'concat=n={len(cuts)}:v=0:a=1[a]'
        sh('-i', lib, '-filter_complex', fc, '-map', '[a]', '-c:a', 'aac', '-b:a', '256k', K / 'audio.m4a')
        strip(P, MV, vs, 'crop=1428:804:246:138,scale=1080:608:flags=lanczos')
        save(K, dict(v=dict(top=230, h=608), y=860, girlY=1600, hot='#1E8A5A', bg='#F2FBEC', bgOut='linear-gradient(#F2FBEC,#C9EDCB)', cover=['泰国情歌说', '不用去算命' if q0 == 0 else '命中注定是你'], scenes=sc), K / 'audio.m4a', D)
if __name__ == '__main__':
    for x in sys.argv[1:]:
        i = int(x); talk(i) if i in TALK else song13(i) if i in (877, 878) else song14() if i == 1039 else song8() if i == 816 else __import__('cards').card(i)
