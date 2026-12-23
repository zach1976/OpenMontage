#!/usr/bin/env python3
"""字母插画抠成透明底（本地 u2net，零费用）。用法 cutout.py ko_kai → projects/_shared/thai_letters/art/ko_kai.png"""
import sys, numpy as np, onnxruntime as ort
from pathlib import Path
from PIL import Image
H = Path.home()/'projects'; O = H/'OpenMontage/projects/_shared/thai_letters/art'; O.mkdir(parents=True, exist_ok=True)
S = ort.InferenceSession(str(Path.home()/'.u2net/u2net.onnx'), providers=['CPUExecutionProvider'])
for i in sys.argv[1:]:
    im = Image.open(H/f'AlphabetLearningFramework/review/thai_letter_art/full/png/{i}.png').convert('RGB')
    x = np.asarray(im.resize((320, 320), Image.LANCZOS), np.float32); x /= max(x.max(), 1)
    x = ((x-[.485, .456, .406])/[.229, .224, .225]).transpose(2, 0, 1)[None].astype(np.float32)
    m = S.run(None, {S.get_inputs()[0].name: x})[0][0, 0]; m = (m-m.min())/(m.max()-m.min())
    m = np.asarray(Image.fromarray((m*255).astype(np.uint8)).resize(im.size, Image.LANCZOS), np.float32)/255
    a = np.clip((m-.35)/.4, 0, 1); im.putalpha(Image.fromarray((a*255).astype(np.uint8))); im = im.crop(im.getbbox()); im.save(O/f'{i}.png'); print(i, im.size)
