"""把 ChatGPT 原图导入两个项目：python3 scripts/slang1222/import_images.py <raw 目录>"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
R = Path(__file__).resolve().parents[2] / 'projects'
raw = Path(sys.argv[1])
a, b = R / 'thai-1000-hot10-2026/assets/images', R / 'thai-1000-slang-chat-06/assets/images'
a.mkdir(parents=True, exist_ok=True)
b.mkdir(parents=True, exist_ok=True)
for k in range(1, 11):
    f = raw / f'w{k:02d}_01.png'
    if f.exists():
        im = Image.open(f).convert('RGB')
        im.resize((1000, 1000), Image.LANCZOS).save(a / f'r{k:02d}.png')
        print(k, im.size)
f = raw / 'wsheet_01.png'
if f.exists():      # 3×2 贴纸：去掉与边缘连通的白底，按连通块归到格子
    im = np.array(Image.open(f).convert('RGB')).astype(int)
    white = (im.min(2) > 244)
    lab, _ = ndimage.label(white)
    edge = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
    al = Image.fromarray((~np.isin(lab, list(edge)) * 255).astype('uint8'))
    al = Image.fromarray(ndimage.gaussian_filter(np.array(al).astype(float), .8).astype('uint8'))
    out = Image.fromarray(im.astype('uint8')).convert('RGBA')
    out.putalpha(al)
    W, H = out.size
    for k in range(6):
        c, r = k % 3, k // 3
        cell = out.crop((c * W // 3, r * H // 2, (c + 1) * W // 3, (r + 1) * H // 2))
        cell = cell.crop(cell.getchannel('A').point(lambda v: 255 * (v > 40)).getbbox())
        cell.save(b / f'st{k + 1}.png')
        print('st', k + 1, cell.size)
