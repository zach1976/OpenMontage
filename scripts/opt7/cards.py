"""第七轮配图类：719 多和少 / 736 头顶小圈 / 1138 小名熊 / 825 吵架和好 / 750 想。"""
import json
from data import prep, raw, grid, save, dur, LIB, PJ, OUTRO
W = lambda s, img, th, zh, thAt, zhAt, **k: dict(k='word', start=s, img=img, th=th, zh=zh, thAt=[round(a - s, 2) for a in thAt], zhAt=round(zhAt - s, 2), **k)
H = lambda t, hi=True, **k: dict(t=t, hi=hi, **k)
def card(i):
    K, P = prep(i); lib = LIB[i]; D = dur(lib); C = dict(k='cover', start=0)
    if i != 750: raw(f'{i}_cover').resize((1280, 1920)).save(P / 'cover.jpg', quality=93)
    grid(P, f'{i}_g1', 1)
    if i in (825, 750): grid(P, f'{i}_g2', 5)
    if i == 719:
        many, few = dict(k='sugar', n=9), dict(k='sugar', n=2); m, n = '#1F6FD0', '#D8432F'
        sc = [C, W(3.95, 'c1.jpg', [H('มาก')], '多', [6.78, 8.66], 4.29, dev=many, hot=m, bg='#E9F3FF'),
              W(10.4, 'c1.jpg', [H('วันนี้', False), H('คน', False), H('มาก')], '今天人多', [10.73], 11.7, dev=many, hot=m, bg='#E9F3FF'),
              W(12.95, 'c2.jpg', [H('วันนี้')], '今天', [13.17], 15.01, hot=m, bg='#E9F3FF'), W(16.25, 'c1.jpg', [H('คน')], '人', [16.53], 18.09, hot=m, bg='#E9F3FF'), W(19.1, 'c1.jpg', [H('มาก')], '多', [19.36], 21.03, dev=many, hot=m, bg='#E9F3FF'),
              W(22.0, 'c4.jpg', [H('น้อย')], '少', [24.88, 26.79], 22.35, o='70% 88%', dev=few, hot=n, bg='#FFF0EA'),
              W(28.6, 'c3.jpg', [H('ใส่', False), H('น้ำตาล', False), H('น้อย')], '少放糖', [28.89], 29.95, dev=few, hot=n, bg='#FFF0EA', o='50% 50%'),
              W(31.2, 'c3.jpg', [H('ใส่')], '放', [31.48], 33.17, hot=n, bg='#FFF0EA', o='50% 50%'), W(34.15, 'c4.jpg', [H('น้ำตาล')], '糖', [34.42], 36.28, o='70% 88%', hot=n, bg='#FFF0EA'), W(37.3, 'c4.jpg', [H('น้อย')], '少', [37.55], 39.25, o='70% 88%', dev=few, hot=n, bg='#FFF0EA'), OUTRO(40.35)]
        p = dict(hot=n, bg='#FFF0EA', cover=['泰国点奶茶', '少糖就靠它'], scenes=sc)
    elif i == 736:
        d = PJ('thai-1000-engname-05-garan'); th = [[H('การัน', False, join=True), H('ต์', mute=1)], [H('ไอ', False, join=True), H('ซ์', mute=1)], [H('แบง', False, join=True), H('ค์', mute=1)], [H('กอ', False, join=True), H('ล์', mute=1), H('ฟ', False, join=True)], [H('เบน', False, join=True), H('ซ์', mute=1)]]
        zh = ['不发音的记号', '冰', '银行', '高尔夫', '奔驰']; nt = ['头顶小圈 就不读', '最后一个不读', '最后一个不读', '中间那个不读', '最后一个不读']; bg = ['#FFF6D8', '#E3F5FF', '#EAF7E6', '#E9F8DC', '#F2EEFF']; sc = [C]
        for k, c in enumerate(d['cards']): s = c['start']; sc.append(W(s, 'c0.jpg' if k == 0 else f'c{k}.jpg', th[k], zh[k], [s + c['thAt'], s + c['th2At']], s + c['zhAt'], xie=f"谐音 {c['xie']}", note=nt[k], bg=bg[k], max=190, o='50% 0%' if k == 3 else '50% 40%'))
        a = d['reveal']['start']; T = lambda s, img, tag, *l: dict(k='text', start=a + s, img=img, tag=tag, lines=[dict(t=t, at=x - s, **({'box': 1} if bx else {})) for t, x, bx in l])
        sc += [T(0, 'c1.jpg', '为什么写了不读', ('结尾音只有八个', .7, 0), ('多出来的念不出', 4.4, 1)), T(8.2, 'c2.jpg', '泰国人怎么办', ('不删字母', 8.4, 0), ('戴一顶小帽子', 10.3, 1)), T(12.9, 'c3.jpg', '写和读不一样', ('纸上写全', 13.0, 0), ('嘴里少念一个', 14.4, 1)), T(16.4, 'c0.jpg', '看招牌就这一招', ('头上有小圈', 18.6, 0), ('这个字母不出声', 21.0, 1)), T(24.1, 'c4.jpg', '下次再看招牌', ('认得小圈', 24.3, 0), ('一下就会读', 26.4, 1)), OUTRO(d['outro']['start'])]
        im = raw('736_cover'); w, hh = im.size; im.crop((0, int(hh * .02), w, int(hh * .02) + int(w * .7))).save(P / 'c0.jpg', quality=93)
        p = dict(hot='#D9480F', bg='#FFF6D8', cover=['泰国招牌上', '小圈是不发音'], scenes=sc)
    elif i == 1138:
        d = PJ('thai-nickname-11-mii'); sc = [C]; imgs = ['c1.jpg', 'c2.jpg', 'c3.jpg']; lv = [(0, .34), (.34, .67), (.67, 1)]; zh = ['熊', '爱吃', '蜂蜜']; nt = ['壮实的男孩', '小名叫熊的都爱吃', '熊最爱吃的']; nt[1] = None
        for k, c in enumerate(d['cards']): s = c['start']; sc.append(W(s, imgs[k], [H(x['t'], k != 1 or True) for x in c['parts']], zh[k], [s + c['thAt'], s + c['th2At']], s + c['zhAt'], xie=f"谐音 {c['xie']}", note=nt[k], dev=dict(k='honey', a=lv[k][0], b=lv[k][1]), follow=[c['followAt'], c['followAt'] + c['followDur']], devY=1505))
        r = d['recap']; a = r['start']; sc += [dict(k='text', start=a, img='c1.jpg', tag='叫熊是取笑吗', lines=[dict(t='壮就叫熊', at=.5), dict(t='胖就叫胖', at=2.6, box=1)]), dict(k='text', start=a + 5.6, img='c4.jpg', tag='叫熊是取笑吗', lines=[dict(t='当了老板也叫熊', at=.15), dict(t='不是取笑 是亲昵', at=3.4, box=1)]), W(a + 11.2, 'c1.jpg', [H('หมี')], '熊', [a + 11.47], a + 11.9, xie='谐音 米'), OUTRO(d['outro']['start'])]
        p = dict(hot='#B8690A', bg='#FFF4D6', cover=['泰国男生', '小名叫熊'], scenes=sc)
    elif i == 825:
        z = [3.77, 8.18, 12.57, 16.98, 21.37, 25.76, 30.16, 34.56]; t = [5.95, 10.37, 14.76, 19.16, 23.46, 27.87, 32.35, 36.75]; d = PJ('thai-couple-03-make-up'); tag = ['先道歉', '认错', '求原谅', '看看气消没', '坐下来谈', '和好', '说到做到', '最后抱一下']
        PT = [['ขอโทษ', 'นะ'], ['เรา', 'ผิดเอง'], ['ยกโทษ', 'ให้', 'ได้ไหม'], ['หายโกรธ', 'หรือยัง'], ['มา', 'คุยกัน', 'นะ'], ['ดีกัน', 'นะ'], ['จะไม่', 'ทำอีก', 'แล้ว'], ['กอด', 'หน่อย', 'ได้ไหม']]; HI = [0, 1, 0, 0, 1, 0, 1, 0]; sc = [C]
        for k, c in enumerate(d['cards']): assert ''.join(PT[k]) == c['th']; sc.append(W(z[k] - .27, f'c{k + 1}.jpg', [H(x, q == HI[k]) for q, x in enumerate(PT[k])], c['zh'], [t[k]], z[k], tag=tag[k], thDur=1.0, dev=dict(k='hearts', n=k + 1, of=8), max=190, o='50% 30%', bg=['#FFEDEE', '#FFF1E3'][k % 2]))
        p = dict(hot='#D6336C', bg='#FFEDEE', cover=['泰国情侣吵架', '这样哄好'], scenes=sc + [OUTRO(38.5)])
    else:
        d = PJ('thai-1000-song-05-yak'); B = d['blocks']; raw('750_g2'); im = __import__('PIL.Image', fromlist=['x']).open(P / 'c8.jpg'); im.resize((1920, 1920)).crop((420, 0, 1500, 1920)).save(P / 'cover.jpg', quality=93); sc = [C]; n = 0
        for b in B:
            s = b['start']
            if b['kind'] == 'rule': sc.append(dict(k='text', start=s, img='c7.jpg', tag='后面直接跟动作', lines=[dict(th='อยาก', at=.2), dict(t='想做什么都用它', at=1.8), dict(t='不想就加 ไม่', at=3.4, box=1)]))
            if b['kind'] == 'line': n += 1; no = b['neg']; sc.append(W(s, f'c{n}.jpg', [H(b['subj'], False)] * bool(b['subj']) + [H(b['key']), H(b['act'], False)], b['zh'], [s + b['thAt']], s + b['zhAt'], tag='不想' if no else '想', thDur=b['thDur'], follow=[b['followAt'], b['followAt'] + b['followDur']], max=170, devY=1400, o='50% 92%' if n == 1 else '50% 40%', **(dict(hot='#D8432F', bg='#FFEDE8') if no else {})))
            if b['kind'] == 'close': sc += [dict(k='text', start=s, img='c3.jpg', tag='一个词想到底', lines=[dict(t='想就说', at=.3), dict(th='อยาก', at=1.0)]), dict(k='text', start=s + 3.4, img='c5.jpg', tag='一个词想到底', bg='#FFEDE8', lines=[dict(t='不想就说', at=.1), dict(th='ไม่อยาก', at=.8)])]
            if b['kind'] == 'outro': sc.append(OUTRO(s))
        p = dict(hot='#1E7FC2', bg='#E8F6FF', cover=['泰国人想要', '就说这个词'], scenes=sc)
    p.update(y=905, girlY=1600, girlH=250); save(K, p, lib, D)
