"""旧模板词卡片重做画面（2026-12-24 用户：检查出的问题全修，不好看的用 ChatGPT 美化）。
声音与时间轴原样保留（直接用库文件的音轨）；换：实景封面大标题、每张卡大图、动画人物。
    python3 scripts/restyle_old_cards.py <video_id> [--still]     输出 projects/_review/opt1224/<id>.mp4"""
import json, shutil, struct, subprocess, sys
from pathlib import Path
from PIL import Image, ImageEnhance, ImageFilter
R = Path(__file__).resolve().parent.parent; W = R / 'projects/_review/opt1224'; PUB = R / 'remotion-composer/public'
T = 'thai-inventory-topup-202611/composition'
T9, EM, CP = 'thai-inventory-topup-202609/composition', 'thai-1000-emergency-series-01-13/composition', 'thai-1000-catchphrase-series-01-11/composition'
JOBS = {901: (f'{T}/ep03', ['泰国按摩', '轻重这样说'], '#0F7A62'), 904: (f'{T}/ep06', ['泰国人说', '五种没关系'], '#D2632A'), 924: (f'{T}/ep26', ['泰国海鲜', '这五样先会念'], '#C23B2E'),
        902: (f'{T}/ep04', ['泰国打车', '五句说清去哪'], '#C2387A'), 903: (f'{T}/ep05', ['泰国租房', '这五句先问清'], '#2F7D5B'), 905: (f'{T}/ep07', ['泰国人犯懒', '都这么说'], '#5566C4'),
        906: (f'{T}/ep08', ['泰国人喊无聊', '有五种说法'], '#B4642B'), 907: (f'{T}/ep09', ['泰国人说随便', '有五种'], '#0E8174'), 911: (f'{T}/ep13', ['泰国人约明天', '你听得懂吗'], '#C8641E'),
        915: (f'{T}/ep17', ['泰国停车', '别认错这块牌'], '#1D4F8F'), 916: (f'{T}/ep18', ['泰国学校门口', '先看这五块牌'], '#B3541E'), 917: (f'{T}/ep19', ['泰国转弯', '先认这块牌'], '#17706A'),
        918: (f'{T}/ep20', ['泰国人说星期', '这五天先会念'], '#7A4FB5'), 919: (f'{T}/ep21', ['泰国问路', '到底有多远'], '#2B6CA8'), 921: (f'{T}/ep23', ['在泰国喊热', '也要会喊冷'], '#D2502A'),
        922: (f'{T}/ep24', ['约泰国人', '先问这个词'], '#1F7F6B'), 923: (f'{T}/ep25', ['泰国甜品', '这五样先会念'], '#C7602B'), 929: (f'{T}/ep31', ['泰国人小名', '叫啤酒叫蛋糕'], '#8A4B9E'),
        798: (f'{T9}/ep07', ['英文名到泰国', '念法全变了'], '#7B4A86'), 760: (f'{CP}/ep02', ['泰国人的情绪', '十二个词说清'], '#0E8174'),
        776: (f'{EM}/ep07', ['在泰国坐车', '先会这十个词'], '#B8432F'), 778: (f'{EM}/ep09', ['泰国药店', '十个词说清'], '#1E8A5F'), 779: (f'{EM}/ep10', ['在泰国丢护照', '这样求助'], '#B8432F'),
        781: (f'{EM}/ep12', ['泰国太热', '不舒服这样说'], '#D2632A'), 782: (f'{EM}/ep13', ['在泰国过敏', '别说不清'], '#1E7FA0')}
VS = {v['id']: v for v in json.load(open('/private/tmp/claude-501/s/511229673480/scratchpad/videos.json'))}
XIE = {k: v for l in """
มีความสุข 咪 宽 素|เศร้า 绍|โกรธ 果|กลัว 瓜|ตกใจ 多 宅|ตื่นเต้น 登 典|เบื่อ 不啊|เหนื่อย 呢 爱|เหงา 熬|อาย 爱|เครียด 克列|คิดถึง 奇 腾
แท็กซี่ 特 西|รถเมล์ 洛 咩|หยุด 尤|มิเตอร์ 米 特|รถติด 洛 地|คนขับ 空 卡|ตั๋ว 度啊|เรือ 勒啊|เลี้ยว 料
ยา 亚|ร้านขายยา 兰 凯 亚|เป็นหวัด 奔 哇|หมอฟัน 摩 番|ไม่สบาย 麦 萨 拜|พยาบาล 帕 亚 班|นัดหมาย 那 迈
หนังสือเดินทางหาย 囊思 登汤 嗨|กระเป๋าสตางค์หาย 嘎宝 萨当 嗨|ต้องการหมอ 东 甘 摩|สถานทูต 萨 探 突|ประกัน 巴 甘|ธนาคาร 塔 那 看|เงิน 恩|บาท 罢|ตู้เอทีเอ็ม 度 诶 替 姆|บัญชี 班 七
อากาศ 阿 嘎|ฝน 丰|แดด 跌|เมฆ 灭|ลม 隆|ป่วย 布艾|ปวดหัว 布阿 华|ปวดท้อง 布阿 通|ไข้ 开|ฉุกเฉิน 出 琛|สัตว์ 萨|หมา 马|หอย 火伊
""".strip().splitlines() for x in l.split('|') for k, v in [x.split(' ', 1)]}   # 2026-12-24：急救/情绪那批的谐音是按罗马字母硬拆的（เลี้ยว=拉伊），按音节重写
def cells(i):
    """按顺序取词图：老三条是 grid+five，其余是 g1 g2 g3（四格一张；只有一格的整张用）。"""
    out = []
    for n in ('grid', 'five', 'g1', 'g2', 'g3'):
        f = sorted((W / 'raw').glob(f'{i}_{n}_*.png'))
        if not f: continue
        im = Image.open(f[-1]).convert('RGB'); w, h = im.size
        txt = W / 'prompts' / f'{i}_{n}.txt'
        out += [trim(im.crop((x, y, x + w // 2, y + h // 2))) for y in (0, h // 2) for x in (0, w // 2)] if '2 x 2' in txt.read_text() else [im]
    return out
def crop(im, box, dst, size=1024):
    im.crop(box).resize((size, size), Image.LANCZOS).convert('RGB').save(dst, quality=92)
def trim(im):
    """去掉四宫格切出来残留的白边。"""
    w, h = im.size; m = round(w * .015); return im.crop((m, m, w - m, h - m))
def build(i):
    comp, lines, accent = JOBS[i]; p = json.loads((R / 'projects' / comp / 'props.json').read_text()); rel = f'series/opt1224/{i}'; d = PUB / rel; d.mkdir(parents=True, exist_ok=True)
    raw = lambda n: Image.open(sorted((W / 'raw').glob(f'{i}_{n}*.png'))[-1])
    raw('cover').convert('RGB').save(d / 'cover.jpg', quality=93)
    c = raw('cover').convert('RGB').resize((1080, 1620)).crop((84, 0, 996, 1620)).resize((1080, 1920)).filter(ImageFilter.GaussianBlur(46))
    Image.blend(ImageEnhance.Color(c).enhance(1.5), Image.new('RGB', c.size, '#FFF4DF'), .52).save(d / 'bg.jpg', quality=90)   # 卡片页底：同一张封面虚化提亮，整片亮起来
    C, n = cells(i), {}
    for k, im in enumerate(C, 1): q = min(im.size); x, y = (im.width - q) // 2, (im.height - q) // 2; crop(im, (x, y, x + q, y + q), d / f'{k}.jpg')
    if i in (915, 916, 917):   # 路牌：旧底图已丢，标志用代码重画，衬在封面实景上
        import restyle_signs
        for k, it in enumerate(p['items'], 1): restyle_signs.make(it['imageSrc'].split('sign_')[1][:-4], raw('cover'), d / f'{k}.jpg'); it.update(photoSrc=f'{rel}/{k}.jpg', photoSquare=True, photoZoom=True, imageSrc=None)
    if C:
        assert len(C) >= len({x['thai'] for x in p['items'] if x.get('phase') != 'analysis'}), (i, len(C))
        for it in p['items']:
            if it.get('phase') == 'analysis': k = n[it['thai'].split(' / ')[0]]; im = Image.open(d / f'{k}.jpg'); im.crop((0, 110, 1024, 480)).save(d / f'{k}w.jpg', quality=92); it.update(photoSrc=f'{rel}/{k}w.jpg'); continue   # 分析页图是横条：截脸那一段
            n[it['thai']] = len(n) + 1; it.update(photoSrc=f"{rel}/{n[it['thai']]}.jpg", photoSquare=True, photoZoom=True, imageSrc=None)
    for it in p['items']:
        if '高频说法' in (it.get('note') or ''): it.pop('note')
        if i in (760, 776, 778, 779, 781, 782, 924): it['homophone'] = XIE.get(it['thai'], it['homophone'])
    if p.get('mode') == 'grid': p['mode'] = 'cards'
    ar = {}; (PUB / 'mascot/thai').mkdir(parents=True, exist_ok=True)
    for m in (R / 'projects/_shared/mascot/thai').glob('*.png'):
        if m.stem != 'sheet': shutil.copy2(m, PUB / 'mascot/thai'); a, b = struct.unpack('>II', m.read_bytes()[16:24]); ar[m.stem] = round(a / b, 4)
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-t', '2', str(PUB / 'series/opt1224/silence.wav')], check=True)
    p.update(coverImageSrc=f'{rel}/cover.jpg', coverLines=lines, cardBackgroundSrc=f'{rel}/bg.jpg', accent=accent, mascot=ar, mascotDir='mascot/thai', narrationSrc='series/opt1224/silence.wav', musicSrc='series/opt1224/silence.wav', outro={'brand': '泰语千词', 'slogan': '在泰国生活够用了'})
    pj = W / f'{i}_props.json'; pj.write_text(json.dumps(p, ensure_ascii=False, indent=1)); return Path(VS[i]['file_path']) if not (W / f'library_old_{i}.mp4').exists() else W / f'library_old_{i}.mp4', pj, p
def remotion(*a): subprocess.run(['npx', 'remotion', *a], cwd=R / 'remotion-composer', check=True, stdout=subprocess.DEVNULL)
if __name__ == '__main__':
    i = int(sys.argv[1]); lib, pj, p = build(i)
    if i == 776: lib = W / '776_audio.m4a'   # 只换了开场白那一句
    if '--still' in sys.argv:
        for n, t in (('cover', 0), ('card', p['items'][1]['start'] + 1.6), ('outro', p['outroStart'] + 1.5)): remotion('still', 'src/index.tsx', 'ThaiLearningCards', str(W / f'{i}_{n}.png'), f'--props={pj}', f'--frame={round(t * 30)}', '--log=error')
    else:
        mute = W / f'{i}_mute.mp4'
        remotion('render', 'src/index.tsx', 'ThaiLearningCards', str(mute), f'--props={pj}', '--muted', '--codec=h264', '--crf=19', '--pixel-format=yuv420p', '--concurrency=3', '--timeout=120000', '--log=error')
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-i', str(mute), '-i', str(lib), '-map', '0:v', '-map', '1:a', '-c', 'copy', '-movflags', '+faststart', str(W / f'{i}.mp4')], check=True); mute.unlink()
    print('done', i)
