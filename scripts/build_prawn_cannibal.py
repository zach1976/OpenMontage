#!/usr/bin/env python3
"""罗氏虾吃同类 · 30 秒竖屏剪辑（用户 2026-12-10 实拍 IMG_6521–6530）。纯 ffmpeg，零成本。"""
import json, subprocess, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PROJ = REPO / "projects/prawn-cannibal-202612"
SRC = Path.home() / "Downloads"
BGM = REPO / "remotion-composer/public/series/thai-1000-catchphrase-series-01-11/ep01/background.mp3"
FONT = "/System/Library/Fonts/STHeiti Medium.ttc"
VER = sys.argv[1] if len(sys.argv) > 1 else "v1"

# (文件, 入点, 时长, 字幕)
CUTS = [
    ("IMG_6525.MOV", 1.0, 3.5, ""),               # 正脸对镜头 —— 封面
    ("IMG_6526.MOV", 0.0, 3.5, "旁边躺着一只同类"),
    ("IMG_6527.MOV", 0.3, 3.5, "它慢慢凑了过去"),
    ("IMG_6524.MOV", 2.0, 5.0, "钳子一把按住"),
    ("IMG_6529.MOV", 1.0, 5.5, "直接撕开开吃"),
    ("IMG_6528.MOV", 2.0, 3.5, "一点不客气"),
    ("IMG_6530.MOV", 4.5, 5.5, "这是真的饿了吗"),
]
TOTAL = sum(c[2] for c in CUTS)

from PIL import Image, ImageDraw, ImageFont
TXT = PROJ / "assets/text"; TXT.mkdir(parents=True, exist_ok=True)

def text_png(name, lines, band=None):
    """lines: [(文字, y, 字号, 颜色)] → 1080×1920 透明 PNG"""
    im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if band: d.rectangle(band, fill=(0, 0, 0, 97))
    for txt, y, size, color in lines:
        f = ImageFont.truetype(FONT, size)
        w = d.textlength(txt, font=f)
        d.text(((1080 - w) / 2, y), txt, font=f, fill=color, stroke_width=max(6, size // 14), stroke_fill=(0, 0, 0, 220))
    out = TXT / f"{name}.png"; im.save(out); return out

inputs, parts, overlays = [], [], []
for i, (f, ss, d, cap) in enumerate(CUTS):
    inputs += ["-ss", str(ss), "-t", str(d), "-i", str(SRC / f)]
    v = (f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
         f"setsar=1,fps=30,eq=contrast=1.06:saturation=1.12,format=yuv420p")
    if i == 0:
        png = text_png("cover", [("第一次见罗氏虾", 690, 112, "white"), ("竟然吃同类", 830, 140, "#FFD23F")], band=(0, 664, 1080, 1010))
    elif cap:
        png = text_png(f"cap{i}", [(cap, 1330, 82, "white")])
    else:
        png = None
    if png:
        overlays.append((i, png))
    parts.append(v + (f"[b{i}]" if png else f"[v{i}]"))
    parts.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo[a{i}]")
n = len(CUTS)
for k, (i, png) in enumerate(overlays):
    idx = n + 1 + k
    fade = "" if i == 0 else ",fade=t=in:d=0.25:alpha=1"
    parts.append(f"[{idx}:v]format=rgba{fade}[t{i}]")
    parts.append(f"[b{i}][t{i}]overlay=0:0:shortest=1,format=yuv420p[v{i}]")
parts.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[vc][ac]")
parts.append(f"[vc]fade=t=out:st={TOTAL-0.5}:d=0.5[vout]")
inputs += ["-i", str(BGM)]
for i, png in overlays:
    inputs += ["-loop", "1", "-t", str(CUTS[i][2]), "-i", str(png)]
parts.append(f"[{n}:a]atrim=0:{TOTAL},asetpts=N/SR/TB,loudnorm=I=-16:TP=-2,volume=0.55,"
             f"afade=t=in:d=0.3,afade=t=out:st={TOTAL-1.5}:d=1.5[bgm]")
parts.append("[ac]volume=1.6[amb]")
parts.append("[bgm][amb]amix=inputs=2:normalize=0,alimiter=limit=0.9[aout]")

out = PROJ / f"renders/prawn_cannibal_{VER}.mp4"
cmd = ["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(parts),
       "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
       "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)]
subprocess.run(cmd, check=True)
(PROJ / "artifacts/edit_decisions.json").write_text(json.dumps(
    {"version": VER, "total_sec": TOTAL, "cuts": [dict(zip(["src", "in", "dur", "caption"], c)) for c in CUTS],
     "bgm": str(BGM.relative_to(REPO))}, ensure_ascii=False, indent=2))
print(out, TOTAL)
