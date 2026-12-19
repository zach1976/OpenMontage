#!/usr/bin/env python3
"""枕边（bedside）推广片 · 开发者第一人称自述「我为什么要做枕边」。

用户 2026-11-20 给的口述：离不开手机 → 短视频停不下来 → 睡前刷到凌晨一两点 →
做了枕边：单个 App 连续用满 15 分钟自动锁住、让我想想要不要继续；设了睡眠时间就不再刷到耽误睡觉。

**画面里每个界面元素都对得上 App 真有的东西**（bedside 仓库核过）：
  · 15 分钟锁：Shared/PeriodicBreak.swift intervalMinutes 默认 15；
    屏蔽页文案 Shared/ShieldCopy.swift「您已经连续使用 {n} 分钟了 / 先休息一下,{n} 分钟后可以继续使用」，
    按钮 Extensions/ShieldConfigurationExt「紧急申请」（橙 #FF8A3D）/「好的」。
  · 睡眠时段：ShieldCopy「夜深了 / 手机明早再看。」，按钮「我要解锁」（蓝 #5B7CFF）/「放下手机」。
  · 配色取自 Shared/Palette.swift 的 UI.bg #0B0F1A。

合规（CLAUDE.md「导流合规红线」）：用户原话「希望能下载这个 app 试试」里的「下载」是红线词，
抖音 ASR 扫音频 —— 旁白改成「可以试试枕边」，画面不出现任何 CTA。

    python3 scripts/build_bedside_promo.py            # 建项目 + 合成旁白 + 排时间轴
    python3 scripts/build_bedside_promo.py --render   # 并渲染
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PID = "bedside-promo-02-why-i-built"
PROJ = REPO / "projects" / PID
SRC = REPO / "projects/_shared/bedside"
SHARED = REPO / "projects/_shared"
ICON = Path.home() / "projects/bedside/Bedside/Resources/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png"
# App 模拟器原图（未美化，1320×2868，状态栏 9:41）与 shared_image 的真机边框
SHOTS = Path.home() / "projects/bedside/marketing/app-store/zh-Hans"
SHOT_MAP = {"shot_home.png": "01-hero-two-modes.png", "shot_sleep.png": "02-sleep-aid-window.png",
            "shot_anti.png": "03-anti-addiction.png"}
PHONE = Path.home() / "projects/shared_image/device_frames/frames/phone_center.png"
MUSIC = REPO / "projects/thai-1000-zen-01-impermanence/assets/music/m_ambient.mp3"
FPS = 30

# (section id, 旁白) —— 旁白避开多音字单用（行/种/长/重/得/觉 …），「睡觉」在词里读得对
LINES = [
    ("s0_hook",  "我为什么要做枕边这个app？因为我自己，就是那个放不下手机的人。"),
    ("s1_feed",  "现在每天都离不开手机。短视频一刷，就完全停不下来。"),
    ("s2_night", "最怕的是睡前。躺下想着只看五分钟，一看时间，已经凌晨一两点。"),
    ("s3_turn",  "所以，我做了枕边这个app。"),
    ("s4_limit", "刷短视频，只要连续刷满十五分钟，它就自动锁住，让我先停下来，想想还要不要继续。"),
    ("s5_sleep", "晚上设好睡觉的时间，到点就锁。现在，基本不会因为刷手机，影响到睡觉了。"),
    ("s6_outro", "如果你也有这两个问题，可以试试枕边这个app。"),
]
PRE = {"s0_hook": 0.25}          # 起手留白；其余 0.3
POST = {"s0_hook": 0.6, "s3_turn": 1.5, "s4_limit": 1.9, "s5_sleep": 2.6, "s6_outro": 1.8}   # 屏蔽页要停一会儿给人看


# 用户自己录的配音（2026-11-21）：整段一个文件，按句切成 7 段。
# 停顿全是 ~0.23s，句号逗号分不开 —— 切点是 whisper 逐字时间戳定的句界，再取那段静音的中点。
USER_VOICE = PROJ / "assets/audio/voice_user.mp3"
USER_CUTS = [3.61, 7.27, 11.84, 13.59, 18.90, 23.80]


def split_user_voice() -> None:
    audio_dir = PROJ / "composition/public/audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    norm = PROJ / "assets/audio/voice_user_norm.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(USER_VOICE),
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "44100", str(norm)], check=True)
    edges = [0.0] + USER_CUTS + [probe(norm)]
    durs = {}
    for (sid, _), a, b in zip(LINES, edges, edges[1:]):
        out = audio_dir / f"{sid}_zh_x.mp3"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(norm), "-ss", f"{a:.3f}", "-to", f"{b:.3f}",
                        "-af", "afade=t=in:d=0.02,areverse,afade=t=in:d=0.04,areverse",
                        "-b:a", "192k", str(out)], check=True)
        durs[f"{sid}_zh"] = round(probe(out), 3)
    (PROJ / "artifacts/_audio_durations.json").write_text(json.dumps(durs, indent=2), encoding="utf-8")


def probe(p: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                 "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout)


def scaffold() -> None:
    for d in ("artifacts", "assets/audio", "renders", "composition/public/audio",
              "composition/public/fonts", "composition/public/app", "composition/public/music"):
        (PROJ / d).mkdir(parents=True, exist_ok=True)
    shutil.copy2(ICON, PROJ / "composition/public/app/app_icon.png")
    shutil.copy2(PHONE, PROJ / "composition/public/app/phone_center.png")
    for dst, src in SHOT_MAP.items():
        shutil.copy2(SHOTS / src, PROJ / "composition/public/app" / dst)
    units = [dict(id=f"{sid}_zh", section=sid, lang="zh", text=t) for sid, t in LINES]
    script = {"version": "1.0", "project_id": PID,
              "sections": [dict(id=sid, text=t) for sid, t in LINES],
              "metadata": {"series": "枕边 · 推广", "angle": "开发者第一人称自述",
                           "tts": ({"engine": "user_recording", "file": "assets/audio/voice_user.mp3"} if USER_VOICE.exists() else
                                   {"engine": "edge", "voices": {"zh": "zh-CN-YunxiNeural"}, "rates": {"zh": "-6%"}}),
                           "tts_units": units}}
    (PROJ / "artifacts/script.json").write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")
    (PROJ / "project.json").write_text(json.dumps({
        "version": "1.0", "project_id": PID, "title": "枕边 · 我为什么要做枕边",
        "pipeline_type": "animated-explainer"}, ensure_ascii=False, indent=2), encoding="utf-8")
    (PROJ / "artifacts/edit_decisions.json").write_text(json.dumps({
        "version": "1.0", "project_id": PID, "render_runtime": "remotion",
        "composition_mode": "atelier", "renderer_family": "bespoke",
        "bespoke": {"entry": str(PROJ / "composition/index.tsx"), "composition_id": "Promo",
                    "props_path": str(PROJ / "composition/props.json"),
                    "public_dir": str(PROJ / "composition/public"), "crf": 19,
                    "art_direction": "projects/_shared/bedside/Promo.tsx —— 观众就是手机屏幕；"
                                     "App 自己的夜色 #0B0F1A，越刷越冷越亮，枕边出现后转暖转暗"}},
        ensure_ascii=False, indent=2), encoding="utf-8")


def timeline() -> dict:
    D = json.loads((PROJ / "artifacts/_audio_durations.json").read_text())
    t, scenes, speak = 0.0, {}, []
    for sid, _ in LINES:
        uid = f"{sid}_zh"
        pre = PRE.get(sid, 0.3)
        at = t + pre
        dur = pre + D[uid] + POST.get(sid, 0.45)
        scenes[sid] = dict(start=round(t, 3), dur=round(dur, 3),
                           audio=dict(src=f"audio/{uid}_x.mp3", at=round(at, 3), dur=round(D[uid], 3)))
        speak.append([round(at, 3), round(at + D[uid], 3)])
        t += dur
    total = round(t, 3)
    # 垫乐：夜里的氛围铺底，裁到片长、尾部淡出、归一到 −13.8dB 基准
    bgm = PROJ / "composition/public/music/bgm.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(MUSIC), "-t", str(total + 0.5),
                    "-af", f"loudnorm=I=-14:TP=-2,afade=t=in:d=0.6,afade=t=out:st={total - 2.2:.2f}:d=2.2",
                    "-ar", "44100", "-b:a", "192k", str(bgm)], check=True)
    label = {"s0_hook": ("封面 · 阿哲挥手开口", "我为什么要做枕边"), "s1_feed": ("低头狂刷", "一刷就停不下来"),
             "s2_night": ("床上刷到凌晨", "说好只看五分钟 → 一看时间，凌晨了"), "s3_turn": ("坐在电脑前写枕边", "所以我做了枕边"),
             "s4_limit": ("功能一 · 15 分钟锁（截图：防沉迷设置）", "短视频刷满 15 分钟 → 自动锁住 → 还要继续吗？"),
             "s5_sleep": ("功能二 · 睡眠时间（截图：助眠 22:00–07:00）", "设好睡觉时间 → 到点就锁 → 睡着"), "s6_outro": ("片尾", "枕边 · 睡前，放下手机")}
    review = [dict(id=sid, label=label[sid][0], thai="", start=v["start"], end=round(v["start"] + v["dur"], 2),
                   title=label[sid][1], sub="", text=dict(LINES)[sid], credit="") for sid, v in scenes.items()]
    props = dict(width=1080, height=1920, fps=FPS, totalSeconds=total, totalFrames=int(round(total * FPS)),
                 scenes=scenes, speak=speak, bgm=dict(src="music/bgm.mp3", gain=0.16), review_timeline=review)
    (PROJ / "composition/props.json").write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    return props


# ChatGPT 出的角色图：文件名 bedside_char_<key>.png，放进 projects/_shared/bedside/char_src/
# 提示词页 projects/_shared/bedside/char_prompts.html（ref 设定图只用来保持长相一致，不进片子）
CHAR_SRC = SRC / "char_src"
CHAR_KEYS = ["s0_wave_closed", "s0_wave_open", "s1_scroll", "s2_bed_scroll", "s2_bed_yawn", "s3_coding",
             "s4_surprised", "s4_think", "s4_putdown", "s5_sleep", "s6_smile_closed", "s6_smile_open"]


def import_chars() -> list[str]:
    """导入角色图：要透明底；不是透明底就把四角连通的纯色背景抠掉。返回已就位的 key。"""
    from PIL import Image, ImageDraw
    out = PROJ / "composition/public/char"
    out.mkdir(parents=True, exist_ok=True)
    got = []
    for k in CHAR_KEYS:
        src = CHAR_SRC / f"bedside_char_{k}.png"
        if not src.exists():
            continue
        im = Image.open(src).convert("RGBA")
        if im.getextrema()[3][0] == 255:                 # 完全不透明 → 抠背景
            w, h = im.size
            for xy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
                if im.getpixel(xy)[3] == 255:
                    ImageDraw.floodfill(im, xy, (0, 0, 0, 0), thresh=40)
            print(f"  ⚠ {src.name} 不是透明底，已自动抠掉背景（边缘不干净就让 ChatGPT 改成透明底重出）")
        bbox = im.getbbox()
        if bbox:                                          # 只裁左右和顶部，底边保留（半身像下沿要贴住画面底）
            im = im.crop((0, max(0, bbox[1] - 20), im.size[0], im.size[1]))
        im.save(out / f"{k}.png")
        got.append(k)
    print(f"  角色图 {len(got)}/{len(CHAR_KEYS)} 张就位" + ("" if len(got) == len(CHAR_KEYS) else
          "，缺的段落先用 SVG 小人：" + "、".join(k for k in CHAR_KEYS if k not in got)))
    return got


def compose_files() -> None:
    comp = PROJ / "composition"
    for f in ("index.tsx", "Promo.tsx", "Character.tsx"):
        shutil.copy2(SRC / f, comp / f)
    shutil.copy2(SHARED / "CjkFonts.tsx", comp / "CjkFonts.tsx")
    for f in json.loads((SHARED / "fonts/cjk_faces.json").read_text()):
        shutil.copy2(SHARED / "fonts" / f["file"], comp / "public/fonts" / f["file"])


def publish_json() -> None:
    copy = ("我为什么要做枕边\n"
            "每天离不开手机，短视频一刷就停不下来，睡前躺下说好看五分钟，一看时间已经凌晨一两点。\n"
            "所以我做了枕边：刷短视频连续刷满十五分钟，自动锁住，让我先停下来想想还要不要继续；"
            "晚上设好睡觉时间，到点就锁。\n"
            "如果你也有这两个问题，可以试试枕边。\n\n"
            "#独立开发 #早睡 #戒手机 #熬夜 #自律")
    (PROJ / "artifacts/publish.json").write_text(json.dumps({
        "series_id": 1, "sub_series": "开发者自述",
        "slug": "bedside_promo_02_why_i_built", "title": "我为什么要做枕边",
        "publish_copy": copy, "wechat_copy": "我为什么要做枕边 #独立开发 #早睡 #戒手机",
        "idea_notes": "开发者第一人称自述；画面里的屏蔽页文案逐字取自 bedside 源码"},
        ensure_ascii=False, indent=2), encoding="utf-8")


def render() -> Path:
    sys.path.insert(0, str(REPO))
    from tools.video.video_compose import VideoCompose
    comp = PROJ / "composition"
    vers = [int(m.group(1)) for p in PROJ.glob("renders/*_v*.mp4") if (m := re.search(r"_v(\d+)\.mp4$", p.name))]
    out = PROJ / "renders" / f"{PID.replace('-', '_')}_v{max(vers, default=0) + 1}.mp4"
    entry = VideoCompose()._stage_atelier_project((comp / "index.tsx").resolve(), REPO / "remotion-composer")
    r = subprocess.run(["npx", "remotion", "render", str(entry), "Promo", str(out),
                        f"--props={(comp / 'props.json').resolve()}", f"--public-dir={(comp / 'public').resolve()}",
                        "--codec", "h264", "--crf", "19", "--pixel-format", "yuv420p", "--audio-codec", "aac",
                        "--concurrency", "4", "--timeout=120000"],
                       cwd=REPO / "remotion-composer", capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"渲染失败\n{r.stderr[-2500:]}")
    return out


def main() -> int:
    scaffold()
    if USER_VOICE.exists():
        split_user_voice()
    elif subprocess.run([sys.executable, str(REPO / "scripts/synth_narration.py"), PID]).returncode != 0:
        print("✗ 旁白没合成完（edge-tts 限流就隔一阵重跑，已完成的会跳过）")
        return 1
    props = timeline()
    props["chars"] = import_chars()
    (PROJ / "composition/props.json").write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    publish_json()
    compose_files()
    print(f"✓ {PID}  {props['totalSeconds']}s")
    if "--render" in sys.argv:
        print("  →", render())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
