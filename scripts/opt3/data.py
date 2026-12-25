"""第三、四轮（高频词 / 禅意 / 谚语 / 元音片头）的数据：python3 scripts/opt3/data.py <id>"""
import json, os, shutil, subprocess, sys
from pathlib import Path
from PIL import Image
R = Path(__file__).resolve().parents[2]; W = R / 'projects/_review/opt1224'; sys.path.insert(0, str(R / 'scripts'))
V = {v['id']: v for v in json.load(open('/private/tmp/claude-501/s/511229673480/scratchpad/videos.json'))}
i = int(sys.argv[1]); K = W / 'work' / str(i); P = K / 'pub'; (P / 'girl').mkdir(parents=True, exist_ok=True)
raw = lambda n: Image.open(sorted((W / 'raw').glob(f'{i}_{n}_*.png'))[-1]).convert('RGB')
if list((W / 'raw').glob(f'{i}_cover_*.png')): raw('cover').save(P / 'cover.jpg', quality=93)
for m in (R / 'projects/_shared/mascot/thai').glob('*.png'): shutil.copy2(m, P / 'girl')
shutil.copy2(R / 'remotion-composer/public/zen/fonts/Sarabun-Bold.ttf', P); shutil.copy2(R / 'remotion-composer/public/app/app_icon.png', P / 'app_icon.png')
def grid(n, start):
    im = raw(n); w, h = im.size; m = round(w * .008)
    for k, (x, y) in enumerate([(0, 0), (w // 2, 0), (0, h // 2), (w // 2, h // 2)]): im.crop((x + m, y + m, x + w // 2 - m, y + h // 2 - m)).resize((1000, 1000), Image.LANCZOS).save(P / f'c{start + k}.jpg', quality=92)
lib = V[i]['file_path'] if not (W / f'library_old_{i}.mp4').exists() else str(W / f'library_old_{i}.mp4')
dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', lib]))
Y, G_, B_, R_ = '#FFF1D0', '#E3F3E4', '#E0EFFA', '#FCE3DC'; L_ = '#ECE6FA'
HF = {681: ('thai-1000-hfx-05-duu', ['一个看字', '泰国人用十二种'], '#D8361E', '#FFF4DC', [Y, G_, R_]),
 684: ('thai-1000-hfx-08-khong', ['泰语说谁的', '就靠这个字'], '#1F7A4D', '#EFF7E6', [G_, Y, B_]), 685: ('thai-1000-hfx-09-kin', ['泰国人问候', '从吃饭开始'], '#D9480F', '#FFF1DC', [Y, R_, G_]),
 686: ('thai-1000-hfx-10-maa', ['泰语的来', '不只是来'], '#1B66B5', '#EAF4FC', [B_, Y, G_]), 688: ('thai-1000-hfx-12-pai', ['在泰国打车', '先会这个字'], '#C2255C', '#FDEBF1', ['#FBE4EC', B_, Y]),
 689: ('thai-1000-hfx-13-ruu', ['泰语说知道', '有三种说法'], '#6741B8', '#F2EDFC', [L_, Y, B_]), 690: ('thai-1000-hfx-14-tham', ['泰语一个做字', '干什么都能说'], '#A8430B', '#FBF0E0', ['#F7E6CF', G_, B_]),
 691: ('thai-1000-hfx-15-yaak', ['泰语说我想', '就这一个字'], '#C92A4B', '#FFF0E6', [R_, Y, L_]), 692: ('thai-1000-hfx-16-yuu', ['问在哪儿', '泰国人这么说'], '#0B7285', '#E6F6F6', ['#D9F1F1', Y, R_]),
 989: ('thai-1000-hfx-02-chai', ['泰语是和对', '都靠这个字'], '#2B8A3E', '#F1F8E4', [G_, B_, Y]), 990: ('thai-1000-hfx-11-mii', ['泰语有没有', '就看这个字'], '#B35C00', '#FFF5DB', [Y, L_, G_])}
bgs3 = lambda ws: [dict(src='cover.jpg', at=0), dict(src='s1.jpg', at=ws[0]['start']), dict(src='s2.jpg', at=ws[len(ws) // 2]['start'])]
def zen(cover, lines, zh, sent, words, again, outro):   # words: (泰文, 谐音, 中文, 泰语起, 泰语止)；只读一遍的旧片
    for n in ('s1', 's2'): raw(n).save(P / f'{n}.jpg', quality=93)
    st = [round(w[3] - .35, 2) for w in words] + [again - .3]; ws = [dict(thai=w[0], xie=w[1], zh=w[2], start=st[k], dur=round(st[k + 1] - st[k], 2), thAt=w[3], thAt2=999) for k, w in enumerate(words)]
    S = lambda a, e: dict(start=a, dur=round(e - a, 2), lines=lines)
    return dict(kind='zen', cover=cover, zh=zh, sentence=S(sent - .3, st[0]), words=ws, again=S(again - .3, outro - .3), outro=dict(start=outro - .3), bgs=bgs3(ws))
ZEN = {622: dict(cover=['泰国人说幸福', '就在这里'], lines=['ความสุขอยู่ตรงนี้', 'ไม่ใช่ข้างหน้า'], zh='幸福就在这里\n不在前方', sent=3.12, again=26.99, outro=30.29,
        words=[('ความสุข', '宽 素', '幸福', 8.84, 9), ('อยู่', '优', '在', 12.49, 0), ('ตรงนี้', '东 尼', '这里', 16.1, 0), ('ไม่ใช่', '迈 猜', '不是', 19.74, 0), ('ข้างหน้า', '康 那', '前方', 23.36, 0)]),
    588: dict(cover=['跟什么人混', '泰国人这样说'], lines=['คบคนพาล', 'พาลพาไปหาผิด', 'คบบัณฑิต', 'บัณฑิตพาไปหาผล'], zh='结交坏人 被带向过错\n结交贤者 被带向善果', sent=5.6, again=54.0, outro=60.7,
        words=[('คบ', '阔', '结交', 20.0, 0), ('พาล', '潘', '坏人', 24.7, 0), ('พา', '啪', '带着走', 29.6, 0), ('หา', '哈', '走向', 34.9, 0), ('ผิด', '皮', '过错', 39.6, 0), ('บัณฑิต', '班 迪', '贤者', 44.4, 0), ('ผล', '朋', '成果', 49.2, 0)]),
    637: dict(cover=['跟别人比太累', '泰国人这样说'], lines=['เปรียบเทียบ', 'กับเมื่อวาน', 'ไม่ใช่กับคนอื่น'], zh='跟昨天的自己比\n不是跟别人比', sent=3.12, again=27.36, outro=30.62,
        words=[('เปรียบเทียบ', '边 田', '比较', 9.13, 0), ('กับ', '嘎', '跟', 12.78, 0), ('เมื่อวาน', '么 弯', '昨天', 16.41, 0), ('ไม่ใช่', '迈 猜', '不是', 20.07, 0), ('คนอื่น', '空 恩', '别人', 23.7, 0)])}
if i in HF:
    pid, cover, hot, bg, bgs = HF[i]; d = json.load(open(R / 'projects' / pid / 'composition/props.json'))
    if i == 688: d['pages'][1]['title'], d['pages'][2]['title'] = '去做什么', '走 · 出发'   # 旧片两组小标题贴反，旁白也对调过
    for g in range(3): grid(f'g{g + 1}', g * 4 + 1)
    for g, pg in enumerate(d['pages']):
        for k, r in enumerate(pg['rows']): r['img'] = f'c{g * 4 + k + 1}.jpg'
    p = dict(kind='hf', word=d['word'], pages=d['pages'], hook=d['hook'], outro=d['outro'], cover=cover, hot=hot, bg=bg, bgs=bgs)
elif i == 592:
    d = json.load(open(R / 'projects/thai-zen-05-beginagain-v2/composition/props.json'))
    for n in ('s1', 's2'): raw(n).save(P / f'{n}.jpg', quality=93)
    for w, x in zip(d['words'], ['嗨 宅', '乐 迈', '戴', '央']): w['xie'] = x
    p = dict(kind='zen', cover=['撑不下去时', '泰国人这样说'], zh='只要还在呼吸\n就能重新开始', sentence=d['sentence'], words=d['words'], again=d['again'], outro=d['outro'], bgs=[dict(src='cover.jpg', at=0), dict(src='s1.jpg', at=d['words'][0]['start']), dict(src='s2.jpg', at=d['words'][2]['start'])])
elif i == 591:
    d = json.load(open(R / 'projects/thai-zen-04-enough-v2/composition/props.json'))
    for n in ('s1', 's2'): raw(n).save(P / f'{n}.jpg', quality=93)
    for w, x in zip(d['words'], ['宽 素', '迈 猜', '米', '骂']): w['xie'] = x
    p = dict(kind='zen', cover=['泰国人说幸福', '不是有得多'], zh='幸福\n不是拥有得多', sentence=d['sentence'], words=d['words'], again=d['again'], outro=d['outro'], bgs=bgs3(d['words']))
elif i in ZEN: p = zen(**ZEN[i])
elif i in (503, 505):
    grid('g1', 1); w = lambda th, xie, zh, s, z, n: dict(thai=th, xie=xie, zh=zh, start=round(s - .35, 2), th=s, zhAt=z, img=f'c{n}.jpg'); at = lambda *a: [dict(t=t, at=x) for t, x in a]; st = lambda *a: [dict(img=g, t=t, at=x) for g, t, x in a]; se = lambda *a: [dict(th=t, at=x) for t, x in a]
    p = dict(kind='prov', **({503: dict(cover=['善有善报', '泰国人这样说'], cut=dict(pron=4.6, words=9.95, story=23.8, mean=28.8, zh=33.5, outro=37.9), cols=['#2B7A3D', '#1F7F8C', '#C77700', '#A61E1E'], sent=se(('ทำดี', 7.12), ('ได้ดี', 7.45), ('ทำชั่ว', 7.9), ('ได้ชั่ว', 8.3)), sxie='探迪 代迪 探错 代错', same=['善有善报', '恶有恶报'],
          words=[w('ทำ', '探', '做', 10.31, 12.19, 1), w('ดี', '迪', '好 · 善', 13.57, 15.21, 2), w('ได้', '代', '得到', 17.12, 18.86, 3), w('ชั่ว', '错', '坏 · 恶', 20.37, 22.29, 4)], story=st(('c2.jpg', '做好事\n得好报', 24.1), ('c4.jpg', '做坏事', 25.95), ('cover.jpg', '得坏报', 27.0)), mean=at(('自己做的', 29.3), ('自己承担', 30.4), ('好坏都算', 31.5))),
        505: dict(cover=['泰国人说因果', '看牛车轮子'], cut=dict(pron=3.6, words=8.4, story=18.8, mean=23.7, zh=29.2, outro=32.55), cols=['#A8620B', '#4B7F1F', '#1F6FA8'], sent=se(('กง', 6.19), ('เกวียน', 6.45), ('กำ', 6.75), ('เกวียน', 7.0)), sxie='工 关 甘 关', same=['因果循环', '种瓜得瓜'],
          words=[w('กง', '工', '轮圈', 8.73, 10.59, 1), w('เกวียน', '关', '牛车', 12.23, 14.04, 2), w('กำ', '甘', '车辐', 15.68, 17.55, 3)], story=st(('c1.jpg', '轮圈\n转一圈', 19.1), ('c3.jpg', '车辐\n跟一圈', 20.4), ('c4.jpg', '又转\n回来', 21.6)), mean=at(('你做过的', 24.1), ('绕一大圈', 25.6), ('回到你身上', 27.0)))}[i]))
elif i in (117, 582, 583, 584):
    p = dict(kind='vow', cover={117: ['泰语的好和年', '都靠这个音'], 582: ['泰语猪蛇螃蟹', '押一个韵'], 583: ['泰语说几点钟', '先发这个音'], 584: ['泰语的鸡和火', '都带爱的音']}[i], ch={117: 'อี', 582: 'อู', 583: 'โอ', 584: 'ไอ'}[i], pics={117: ['icons/thumbs-up-light.svg', 'icons/tear-off-calendar.svg'], 583: ['art/kho_rakhang.png', 'icons/hourglass-not-done.svg'], 584: ['art/ko_kai.png', 'icons/fire.svg']}.get(i), bg={117: '#1F8A70', 583: '#2F6FD0', 584: '#E8590C'}.get(i))
    for k, f in enumerate(p['pics'] or []): shutil.copy2(R / 'projects/_shared/thai_letters' / f, P / f'p{k}{Path(f).suffix}'); p['pics'][k] = f'p{k}{Path(f).suffix}'
elif i == 502:
    grid('g1', 1); w = lambda th, xie, zh, s, a, z, n: dict(thai=th, xie=xie, zh=zh, start=s, th=a, zhAt=z, img=f'c{n}.jpg')
    p = dict(kind='prov', cover=['泰国人说白忙', '把辣酱倒进河'], cut=dict(pron=3.95, words=9.2, story=24.4, mean=29.8, zh=34.3, outro=38.3), cols=['#C8281C', '#D9571A', '#1F7F8C', '#1F6FA8'],
        sent=[dict(th='ตำ', at=6.55), dict(th='น้ำพริก', at=6.82), dict(th='ละลาย', at=7.25), dict(th='แม่น้ำ', at=7.6)], sxie='当 南皮 拉莱 妹南', same=['竹篮打水', '一场空'],
        words=[w('ตำ', '当', '捣 · 舂', 9.2, 9.59, 11.46, 1), w('น้ำพริก', '南 皮', '辣椒酱', 12.9, 13.34, 15.0, 2), w('ละลาย', '拉 莱', '化开 · 散掉', 16.3, 16.75, 18.6, 3), w('แม่น้ำ', '妹 南', '大河', 20.45, 20.88, 22.8, 4)],
        story=[dict(img='c1.jpg', t='辣酱\n捣好', at=24.5), dict(img='cover.jpg', t='倒进\n大河', at=26.6), dict(img='c4.jpg', t='全没了', at=27.9)], mean=[dict(t='花了钱', at=30.9), dict(t='费了力', at=31.9), dict(t='没有用', at=32.85)])
p.update(frames=138 if p['kind'] == 'vow' else round(dur * 30), lib=lib); json.dump(p, open(K / 'props.json', 'w'), ensure_ascii=False, indent=1); print(i, dur)
