#!/usr/bin/env python3
"""罗氏虾吃同类 × 歌曲《蓝钳》· 30 秒竖屏卡点剪辑（2026-12-10）。纯 ffmpeg + PIL，零成本。
音频 = 前奏 3.0–7.35s（截短）＋ 副歌 55.4–81.25s，0.15s 交叉淡化。
副歌句首由本地 whisper medium 标定：56.35 / 59.7 / 62.5 / 68.4 / 72.8 / 76.2，句尾 81.2。"""
import json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

REPO = Path(__file__).resolve().parents[1]
PROJ = REPO / "projects/prawn-cannibal-202612"
SRC = Path.home() / "Downloads"
SONG = SRC / "蓝钳.mp3"
FONT = "/System/Library/Fonts/STHeiti Medium.ttc"
SERIF = str(REPO / "remotion-composer/public/zen/fonts/NotoSerifSC-Bold.otf")
LYRIC_Y = 400          # 歌词放在画面上方空水区（躲开抖音顶部 220 遮挡、3:4 裁切 240），远离下半幅的虾
ICE = (170, 230, 255)  # 冰蓝：只给「同类」「蓝钳」
KEYWORDS = ["同类", "蓝钳"]
VER = sys.argv[1] if len(sys.argv) > 1 else "v3"
TOTAL = 30.0
OFF = 51.2                    # 成片时间 = 歌曲时间 − OFF（副歌段）

# (文件, 入点, 时长) —— 切点落在歌词换句处
CUTS = [
    ("IMG_6525.MOV", 1.0, 5.1),   # 前奏：正脸对镜头 + 封面标题
    ("IMG_6526.MOV", 0.0, 3.4),   # 幽暗的冷水里没有同类 —— 旁边躺着一只
    ("IMG_6527.MOV", 0.3, 2.8),   # 只有两把越长越长的蓝钳
    ("IMG_6525.MOV", 6.0, 5.9),   # 抵住石缝 盯着对面浑浊的眼 —— 正脸
    ("IMG_6524.MOV", 2.5, 2.4),   # 等他脱力 —— 按住
    ("IMG_6529.MOV", 1.5, 2.0),   # 等那一声轻脆的裂 —— 撕开见肉
    ("IMG_6528.MOV", 1.0, 3.4),   # 活到天亮的人 先踩过碎壳
    ("IMG_6530.MOV", 5.5, 5.0),   # 再等下一场 不知谁被捞走的夜
]
assert abs(sum(c[2] for c in CUTS) - TOTAL) < 1e-6, sum(c[2] for c in CUTS)

LYRICS = [  # (歌曲时间, 歌词)
    (56.35, "幽暗的冷水里没有同类"),
    (59.7, "只有两把越长越长的蓝钳"),
    (62.5, "抵住石缝 盯着对面浑浊的眼"),
    (68.4, "等他脱力 等那一声轻脆的裂"),
    (72.8, "活到天亮的人 先踩过碎壳"),
    (76.2, "再等下一场 不知谁被捞走的夜"),
]
SONG_END = 81.2

TXT = PROJ / "assets/text"; TXT.mkdir(parents=True, exist_ok=True)

def text_png(name, lines, band=None):
    im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if band: d.rectangle(band, fill=(0, 0, 0, 97))
    for txt, y, size, color in lines:
        f = ImageFont.truetype(FONT, size)
        w = d.textlength(txt, font=f)
        assert w <= 1000, (txt, w)
        d.text(((1080 - w) / 2, y), txt, font=f, fill=color, stroke_width=max(6, size // 14), stroke_fill=(0, 0, 0, 220))
    out = TXT / f"{name}.png"; im.save(out); return out

def lyric_png(name, line, size=62, track=7):
    """宋体歌词：逐字排（字距 track），柔和投影 + 细描边 + 关键词冰蓝 + 下方一道渐隐细线"""
    f = ImageFont.truetype(SERIF, size)
    colors = ["white"] * len(line)
    for kw in KEYWORDS:
        j = line.find(kw)
        if j >= 0:
            for q in range(j, j + len(kw)): colors[q] = ICE
    widths = [f.getlength(ch) + (track if ch != " " else 0) for ch in line]
    widths = [w if ch != " " else size * 0.45 for w, ch in zip(widths, line)]
    total = sum(widths) - track
    assert total <= 1000, (line, total)
    x0, y = (1080 - total) / 2, LYRIC_Y

    def draw(layer, fill_fn, stroke=0):
        d = ImageDraw.Draw(layer); x = x0
        for ch, w, c in zip(line, widths, colors):
            if ch != " ":
                d.text((x, y), ch, font=f, fill=fill_fn(c), stroke_width=stroke, stroke_fill=(10, 20, 30, 200))
            x += w

    shadow = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw(shadow, lambda c: (0, 8, 18, 235), stroke=6)
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    glow = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw(glow, lambda c: (*ICE, 150) if c != "white" else (0, 0, 0, 0), stroke=3)
    glow = glow.filter(ImageFilter.GaussianBlur(9))
    im = Image.alpha_composite(shadow, shadow)
    im = Image.alpha_composite(im, glow)
    face = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw(face, lambda c: (255, 255, 255, 255) if c == "white" else (*c, 255), stroke=2)
    im = Image.alpha_composite(im, face)
    # 细线：中间亮、两端渐隐
    line_img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)); ld = ImageDraw.Draw(line_img)
    ly, half = y + size + 30, 210
    for dx in range(-half, half):
        a = int(235 * (1 - abs(dx) / half) ** 1.2)
        ld.point((540 + dx, ly), fill=(255, 255, 255, a)); ld.point((540 + dx, ly + 1), fill=(255, 255, 255, a * 2 // 3))
    sh = line_img.filter(ImageFilter.GaussianBlur(3)).point(lambda v: v)  # 线也带一点暗投影
    dark = Image.new("RGBA", (1080, 1920), (0, 10, 20, 0)); dark.putalpha(sh.getchannel("A").point(lambda v: min(255, v * 2) * 0.6))
    im = Image.alpha_composite(im, dark)
    im = Image.alpha_composite(im, line_img)
    out = TXT / f"{name}.png"; im.save(out); return out

# 叠加层：(png, 起, 止, 淡入)
layers = [(text_png("song_cover", [("第一次见罗氏虾", 690, 112, "white"), ("竟然吃同类", 830, 140, "#FFD23F")],
                    band=(0, 664, 1080, 1010)), 0.0, CUTS[0][2], False)]
for k, (t, line) in enumerate(LYRICS):
    a = t - OFF - 0.1
    b = (LYRICS[k + 1][0] - OFF - 0.1) if k + 1 < len(LYRICS) else TOTAL
    layers.append((lyric_png(f"lyric{k}", line), a, b, True))

inputs, parts = [], []
for i, (f, ss, d) in enumerate(CUTS):
    inputs += ["-ss", str(ss), "-t", str(d), "-i", str(SRC / f)]
    parts.append(f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
                 f"setsar=1,fps=30,eq=contrast=1.06:saturation=1.12,format=yuv420p[c{i}]")
n = len(CUTS)
parts.append("".join(f"[c{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[base]")
prev = "base"
for k, (png, a, b, fade) in enumerate(layers):
    idx = n + 2 + k
    inputs += ["-loop", "1", "-t", f"{TOTAL:.2f}", "-i", str(png)]
    fx = (f",fade=t=in:st={a:.2f}:d=0.35:alpha=1,fade=t=out:st={b - 0.25:.2f}:d=0.22:alpha=1"
          if fade and b < TOTAL - 0.1 else (f",fade=t=in:st={a:.2f}:d=0.35:alpha=1" if fade else ""))
    parts.append(f"[{idx}:v]format=rgba{fx}[t{k}]")
    yexp = f"'if(lt(t,{a + 0.4:.2f}),18*({a + 0.4:.2f}-t)/0.4,0)'" if fade else "0"   # 上浮 18px 入场
    parts.append(f"[{prev}][t{k}]overlay=x=0:y={yexp}:eval=frame:enable='between(t,{a:.2f},{b - 0.01:.2f})'[o{k}]")
    prev = f"o{k}"
parts.append(f"[{prev}]fade=t=out:st={TOTAL - 0.6}:d=0.6,format=yuv420p[vout]")

# 音频：歌曲两段
inputs[0:0] = []
song_idx = n
inputs_song = ["-i", str(SONG)]
inputs = inputs[:2 * 0] + inputs  # 占位，保持顺序
a_in = f"[{n}:a]"
parts.append(f"{a_in}asplit=2[s1][s2]")
parts.append("[s1]atrim=3.0:7.35,asetpts=N/SR/TB,afade=t=in:d=0.12[ia]")
parts.append(f"[s2]atrim=55.4:{SONG_END + 0.05},asetpts=N/SR/TB[ch]")
parts.append(f"[ia][ch]acrossfade=d=0.15:c1=tri:c2=tri,atrim=0:{TOTAL},"
             f"afade=t=out:st={TOTAL - 0.8}:d=0.8,loudnorm=I=-14:TP=-1.5[aout]")

# 输入顺序：视频片段(0..n-1)、歌曲(n)、占位(n+1)、叠加层(n+2..)
vid_inputs = inputs[:6 * n]
png_inputs = inputs[6 * n:]
all_inputs = vid_inputs + inputs_song + ["-f", "lavfi", "-t", "0.1", "-i", "anullsrc"] + png_inputs

out = PROJ / f"renders/prawn_cannibal_{VER}.mp4"
cmd = ["ffmpeg", "-y", "-loglevel", "error", *all_inputs, "-filter_complex", ";".join(parts),
       "-map", "[vout]", "-map", "[aout]", "-t", f"{TOTAL}", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
       "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-movflags", "+faststart", str(out)]
subprocess.run(cmd, check=True)
(PROJ / "artifacts/edit_decisions.json").write_text(json.dumps({
    "version": VER, "total_sec": TOTAL, "song": "蓝钳.mp3（前奏 3.0–7.35 + 副歌 55.4–81.25）",
    "cuts": [dict(zip(["src", "in", "dur"], c)) for c in CUTS],
    "lyrics": [{"at": round(t - OFF, 2), "text": l} for t, l in LYRICS]}, ensure_ascii=False, indent=2))
print(out)
