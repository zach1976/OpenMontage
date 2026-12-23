#!/usr/bin/env python3
"""把动画人物图汇总到跨项目素材库 projects/shared_image/characters（用户 2026-12-23：所有动画人物图放到一个共享库）。

新出了人物图：在 ITEMS 里加一行，重跑本脚本 → 复制原图、纯色底的另做透明底、更新 index.json / index.html。
只增改，不删库里已有文件。只收动画人物；写实照片（_shared/kids、_shared/cast）不放进来。
"""
import html
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

PRJ = Path(__file__).resolve().parents[1] / 'projects'
LIB = PRJ.parents[1] / 'shared_image/characters'
POSE = {'chin': '托腮靠书', 'listen': '侧耳听', 'point': '指向一边', 'speak': '拢嘴喊话', 'thumbs': '点赞', 'wave': '挥手', 'wai': '合十行礼', 'chao': '抱臂微笑'}
H, C = 'thai-1000-hot10-2026/assets/images', 'thai-1000-slang-chat-06/assets/images'
# (目标, 源, 中文说明)；scenes = 纯色底整幅梗图，另做透明底
ITEMS = [(f'thai/poses/{k}.png', f'_shared/mascot/thai/{k}.png', v) for k, v in POSE.items() if k != 'chao']
ITEMS += [(f'viet/poses/{k}.png', f'_shared/mascot/viet/{k}.png', v) for k, v in POSE.items() if k != 'wai']
ITEMS += [(f'thai/scenes/{n}.png', f'{H}/r{i:02d}.png', d) for i, n, d in [
    (1, 'splash_water', '提水桶猛泼水，橘猫助威'), (2, 'light_makeup', '对镜化淡妆'), (3, 'explode_angry', '气炸，耳朵喷蒸汽'), (4, 'empty_bowl', '吃光一碗装嫌弃'), (5, 'impulse_buy', '忍不住下单，小恶魔劝'),
    (6, 'what', '听不懂，手放耳边'), (7, 'sushi_hit', '被寿司盘打到脸'), (8, 'diva_pose', '走秀摆姿势'), (9, 'check_fake', '戴放大镜鉴定假包'), (10, 'dare_wrench', '扛扳手挑衅')]]
ITEMS += [(f'thai/stickers/{n}.png', f'{C}/st{i}.png', d) for i, n, d in [
    (1, 'suspicious', '拿放大镜怀疑'), (2, 'splash_cheer', '端盆泼水欢呼'), (3, 'confused', '摊手懵了'), (4, 'disgusted', '嫌弃吐舌'), (5, 'hold_laugh', '捂嘴憋笑'), (6, 'exhausted', '累瘫灵魂出窍')]]
ITEMS += [(f'thai/stickers/{n}.png', f'thai-1000-chat-symbols/assets/images/st{i}.png', d) for i, n, d in [
    (1, 'laugh_point', '指着手机大笑'), (2, 'laugh_roll', '躺地打滚笑'), (3, 'laugh_shake', '笑到手抖手机飞了'), (4, 'giggle_shy', '害羞嘻嘻'), (5, 'cry_fountain', '眼泪喷泉大哭'), (6, 'blow_kiss', '飞吻')]]


def cutout(im: Image.Image) -> Image.Image:
    """纯色底 → 透明：只去掉与画面边缘连通、且颜色接近底色的部分。"""
    a = np.asarray(im.convert('RGB')).astype(float)
    n = a.shape[0] - 6
    bg = np.median([a[5, 5], a[5, n], a[n, 5], a[n, n]], axis=0)
    dist = np.abs(a - bg).max(2)
    lab, _ = ndimage.label(dist < 26)
    edge = np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])
    sizes = ndimage.sum(np.ones_like(lab), lab, range(lab.max() + 1))
    out = np.isin(lab, [e for e in edge if e and sizes[e] > 400] + [i for i in range(1, len(sizes)) if sizes[i] > 120 and dist[lab == i].mean() < 15])
    alpha = ndimage.gaussian_filter((~out).astype(float), .9)
    alpha = np.clip((alpha - .35) / .6, 0, 1)
    rgb = a.copy()                     # 半透明边缘减去底色，换底不留色边
    m = (alpha > .02) & (alpha < 1)
    rgb[m] = np.clip((a[m] - bg * (1 - alpha[m])[:, None]) / np.maximum(alpha[m], .25)[:, None], 0, 255)
    return Image.fromarray(np.dstack([rgb, alpha * 255]).astype('uint8'), 'RGBA')


def main() -> None:
    idx = []
    for dst, src, zh in ITEMS:
        s, d = PRJ / src, LIB / dst
        d.parent.mkdir(parents=True, exist_ok=True)
        if s.exists() and (not d.exists() or s.stat().st_mtime > d.stat().st_mtime):
            shutil.copy2(s, d)
        if not d.exists():
            print('缺', src)
            continue
        idx.append({'file': dst, 'zh': zh, 'size': Image.open(d).size, 'transparent': '/scenes/' not in dst})
        if '/scenes/' in dst:
            t = d.with_name(d.stem + '_cut.png')
            if not t.exists() or d.stat().st_mtime > t.stat().st_mtime:
                cutout(Image.open(d)).save(t)
            idx.append({'file': str(t.relative_to(LIB)), 'zh': zh + '（透明底）', 'size': Image.open(t).size, 'transparent': True})
    (LIB / 'index.json').write_text(json.dumps(idx, ensure_ascii=False, indent=1) + '\n')
    names = {'thai/poses': '泰国女孩 · 动作', 'thai/stickers': '泰国女孩 · 表情贴纸', 'thai/scenes': '泰国女孩 · 梗图', 'viet/poses': '越南女孩 · 动作'}
    body = ''.join(f'<h2>{t}</h2><div class=g>' + ''.join(f'<figure><img loading=lazy src="{x["file"]}"><figcaption>{html.escape(x["zh"])}<br><code>{x["file"]}</code></figcaption></figure>' for x in idx if x['file'].startswith(k)) + '</div>' for k, t in names.items())
    (LIB / 'index.html').write_text(f'<!DOCTYPE html><html lang=zh><meta charset=utf-8><title>动画人物库</title><style>body{{font:16px PingFang SC,sans-serif;margin:32px;background:#f4f6f8;color:#16202b}}.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:18px}}figure{{margin:0;background:#cfe0ee;border-radius:14px;overflow:hidden}}img{{width:100%;height:220px;object-fit:contain;display:block}}figcaption{{background:#fff;padding:10px 12px;line-height:1.5}}code{{font-size:12px;color:#5b6b7a;word-break:break-all}}</style><h1>动画人物库（{len(idx)} 张）</h1>{body}</html>')
    print(len(idx), '张 →', LIB)


if __name__ == '__main__':
    main()
