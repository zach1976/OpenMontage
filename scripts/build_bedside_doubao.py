#!/usr/bin/env python3
"""枕边推广片 05 · 豆包视频版：用户把 doubao_prompts.html 的三段提示词交给豆包，生成 3×10 秒视频，
这里按 04（台词开场）的旁白时间轴逐镜头裁剪/变速拼成底片，再叠标题、时钟、金字台词、真机屏蔽页、片尾。

  · 底片：~/Downloads/短剧上头视频生成{1,2,3}.mp4（720×1280 24fps，自带的声音丢掉）
  · 旁白：沿用 04 已拼好、已归一的 voice.mp3（用户本人录音）
  · 「豆包AI生成」水印是 AI 生成内容的显式标识 —— 不裁不盖，标题避开它。

    python3 scripts/build_bedside_doubao.py [--render]
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PID = "bedside-promo-05-doubao"
PROJ = REPO / "projects" / PID
SRC = REPO / "projects/_shared/bedside"
SHARED = REPO / "projects/_shared"
CLIPS = {i: Path.home() / f"Downloads/短剧上头视频生成{i}.mp4" for i in (1, 2, 3)}
VOICE = REPO / "projects/bedside-promo-04-drama-hook/composition/public/audio/voice.mp3"
ICON = Path.home() / "projects/bedside/Bedside/Resources/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png"
PHONE = Path.home() / "projects/shared_image/device_frames/frames/phone_center.png"
MUSIC = REPO / "projects/thai-1000-zen-01-impermanence/assets/music/m_ambient.mp3"
FPS = 30
# 用户 2026-11-22 要求去掉「豆包AI生成」水印（左上/右下交替出现，连同小图标）——
# AI 声明写在发布文案里（用户：片内不加），各平台照样勾 AI 生成。
DELOGO = "delogo=x=430:y=1185:w=275:h=70,delogo=x=20:y=25:w=235:h=72"

# (段, 源入点, 源出点, 成片起, 成片止, 说明) —— 镜头切点用 ffmpeg scene 检测量的；
# 成片时间轴＝04 的旁白句界。源比目标短的放慢（≤1.4 倍），长的裁掉。
SEGS = [
    (1, 0.30, 2.19, 0.00, 1.89, "短剧女主"),
    (1, 2.65, 4.35, 1.89, 3.59, "凌晨三点床上"),
    (1, 5.42, 8.22, 3.59, 7.40, "同事都在追"),
    (1, 8.28, 10.06, 7.40, 9.93, "抱胸嫌弃"),
    (2, 0.02, 1.31, 9.93, 11.67, "沙发看入迷"),
    (2, 1.36, 2.88, 11.67, 13.19, "短剧闪回"),
    (2, 2.99, 4.56, 13.19, 15.03, "捂脸笑"),
    (2, 4.61, 7.18, 15.03, 18.57, "工位憔悴"),
    (2, 8.08, 10.06, 18.57, 20.55, "朋友推荐"),
    (3, 0.10, 2.32, 20.55, 22.77, "沙发看手机愣住"),
    (3, 3.90, 6.32, 22.77, 25.19, "放下手机睡着"),
    (3, 6.40, 8.06, 25.19, 27.53, "早上伸懒腰"),
    (3, 8.10, 10.06, 27.53, 30.13, "晨光空镜"),
]

OVERLAYS = [
    dict(id="cover", start=0.00, end=1.89, cap="短剧上头", capTop=660, capSize=150, cap2="看到凌晨3点", cap2Top=860,
         cap2Size=120, lines=[[0.12, "我要复仇"], [0.56, "我要主宰一切"]]),
    dict(id="night0", start=1.89, end=3.59, cap="谁懂啊！", clock=True, cap2="某果短剧", cap2Top=870, cap2At=0.66),
    dict(id="friends", start=3.59, end=7.40, cap="身边人都在追", hi="都在追"),
    dict(id="before", start=7.40, end=9.93, cap="没装之前：嫌弃", hi="嫌弃"),
    dict(id="after", start=9.93, end=11.67, cap="别打扰我看剧！", hi="别打扰"),
    dict(id="drama", start=11.67, end=13.19, lines=[[0.0, "我要重生"], [0.68, "我要成仙"]]),
    dict(id="hooked", start=13.19, end=15.03, cap="中毒不浅", hi="中毒"),
    dict(id="night", start=15.03, end=18.57, cap="天天熬到凌晨三点", hi="凌晨三点", cap2="身体不舒服了", cap2At=2.46),
    dict(id="friend", start=18.57, end=20.55, cap="朋友推荐了枕边", hi="枕边", icon=True),
    dict(id="shield_limit", start=21.15, end=22.77, shield="limit", lock=0.45),   # 「它就强制暂停」21.81
    dict(id="limit", start=20.55, end=22.77, cap="看满15分钟就暂停", hi="暂停"),
    dict(id="shield_sleep", start=22.77, end=24.05, shield="sleep", lock=0.1, shieldOut=1.28),
    dict(id="sleep", start=22.77, end=25.19, cap="到点自动暂停", hi="自动暂停"),
    dict(id="outro", start=25.19, end=27.53, cap="终于睡好觉了", hi="睡好觉"),
    dict(id="end", start=27.53, end=30.13, end_card=True),
]
TEXT = {"cover": "我要复仇！我要主宰一切！", "night0": "谁懂啊！就是那个某果短剧。",
        "friends": "我身边的朋友都在看，男的女的都有。短剧是真的太上头了。",
        "before": "没装前，我特嫌弃别人看这么没智商的AI短剧。", "after": "安装之后：别打扰我看剧！",
        "drama": "我要重生！我要成仙！", "hooked": "妈呀，服了自己，中毒不浅。",
        "night": "自从装上它，我每天都看到凌晨三点，身体开始不舒服了。", "friend": "后来朋友给我推荐了一个叫枕边的app，",
        "limit": "连着看满十五分钟，它就强制暂停。", "sleep": "而且一到睡觉的时间，也会自动暂停。",
        "outro": "现在，总算不用担心睡不好觉了。"}


def run(*a):
    subprocess.run(list(a), check=True)


def main() -> int:
    for d in ("artifacts", "assets/segs", "renders", "composition/public/audio", "composition/public/app",
              "composition/public/music", "composition/public/fonts", "composition/public/video"):
        (PROJ / d).mkdir(parents=True, exist_ok=True)
    pub = PROJ / "composition/public"
    missing = [str(p) for p in CLIPS.values() if not p.exists()]
    if missing:
        print("✗ 缺豆包视频：", missing)
        return 1
    # 底片：逐镜头裁剪 + 变速 + 放大到 1080×1920 30fps，再无缝拼接
    parts = []
    for n, (c, a, b, ta, tb, _) in enumerate(SEGS):
        out = PROJ / f"assets/segs/s{n:02d}.mp4"
        k = (tb - ta) / (b - a)
        run("ffmpeg", "-y", "-loglevel", "error", "-ss", f"{a}", "-to", f"{b}", "-i", str(CLIPS[c]), "-an",
            "-vf", f"{DELOGO},setpts={k:.4f}*(PTS-STARTPTS),scale=1080:1920:flags=lanczos,fps={FPS},"
                   f"trim=duration={tb - ta:.3f},setpts=PTS-STARTPTS",
            "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(out))
        parts.append(out)
    lst = PROJ / "assets/segs/list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
        str(pub / "video/broll.mp4"))

    shutil.copy2(VOICE, pub / "audio/voice.mp3")
    shutil.copy2(ICON, pub / "app/app_icon.png")
    shutil.copy2(PHONE, pub / "app/phone_center.png")
    # 手机屏里那一帧短剧：直接取豆包第 1 段里的女主（跟底片同一个人）
    run("ffmpeg", "-y", "-loglevel", "error", "-ss", "1.6", "-i", str(CLIPS[1]), "-frames:v", "1",
        "-vf", f"{DELOGO},crop=ih*393/854:ih,scale=393:854", str(pub / "app/drama_still.jpg"))
    total = SEGS[-1][4]
    run("ffmpeg", "-y", "-loglevel", "error", "-i", str(MUSIC), "-t", str(total + 0.5),
        "-af", f"loudnorm=I=-14:TP=-2,afade=t=in:d=0.3,afade=t=out:st={total - 1.8:.2f}:d=1.8",
        "-ar", "44100", "-b:a", "192k", str(pub / "music/bgm.mp3"))

    ovs = [{**{k: v for k, v in o.items() if k != "end_card"}, **({"endCard": True} if o.get("end_card") else {})}
           for o in OVERLAYS]
    speak = [[o["start"], o["end"]] for o in OVERLAYS if o["id"] in TEXT]
    review = [dict(id=o["id"], label="豆包镜头", thai="", start=o["start"], end=o["end"],
                   title=o.get("cap") or " / ".join(l for _, l in o.get("lines", [])) or o["id"],
                   sub="", text=TEXT.get(o["id"], ""), credit="豆包AI生成") for o in OVERLAYS if "shield" not in o]
    props = dict(width=1080, height=1920, fps=FPS, totalSeconds=total, totalFrames=int(round(total * FPS)),
                 broll="video/broll.mp4", voice=dict(src="audio/voice.mp3", at=0),
                 bgm=dict(src="music/bgm.mp3", gain=0.10), speak=speak, overlays=ovs, review_timeline=review)
    (PROJ / "composition/props.json").write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    (PROJ / "artifacts/script.json").write_text(json.dumps({
        "version": "1.0", "project_id": PID, "sections": [dict(id=k, text=v) for k, v in TEXT.items()],
        "metadata": {"series": "枕边 · 推广", "angle": "用户视角 · 豆包视频底片",
                     "tts": {"engine": "user_recording", "file": "projects/bedside-promo-04-drama-hook 拼好的 voice.mp3"}}},
        ensure_ascii=False, indent=2), encoding="utf-8")
    (PROJ / "artifacts/edit_decisions.json").write_text(json.dumps({
        "version": "1.0", "project_id": PID, "render_runtime": "remotion", "composition_mode": "atelier",
        "renderer_family": "bespoke", "segments": [dict(clip=c, src=[a, b], dst=[ta, tb], note=n) for c, a, b, ta, tb, n in SEGS],
        "bespoke": {"entry": str(PROJ / "composition/index.tsx"), "composition_id": "DramaVideo",
                    "props_path": str(PROJ / "composition/props.json"), "public_dir": str(pub), "crf": 19}},
        ensure_ascii=False, indent=2), encoding="utf-8")
    (PROJ / "project.json").write_text(json.dumps({"version": "1.0", "project_id": PID,
                                                   "title": "枕边 · 短剧上头（豆包视频版）", "pipeline_type": "video-edit"},
                                                  ensure_ascii=False, indent=2), encoding="utf-8")
    comp = PROJ / "composition"
    shutil.copy2(SRC / "DramaVideo.tsx", comp / "DramaVideo.tsx")
    shutil.copy2(SHARED / "CjkFonts.tsx", comp / "CjkFonts.tsx")
    (comp / "index.tsx").write_text('''import React from "react";
import { Composition, registerRoot } from "remotion";
import { DramaVideo } from "./DramaVideo";
const placeholder: any = { totalFrames: 30, broll: "", voice: { src: "", at: 0 }, bgm: { src: "", gain: 0 }, speak: [], overlays: [] };
registerRoot(() => (
  <Composition id="DramaVideo" component={DramaVideo as any} fps={30} width={1080} height={1920}
    durationInFrames={30} defaultProps={placeholder}
    calculateMetadata={({ props }: any) => ({ durationInFrames: props.totalFrames || 30, fps: 30 })} />
));
''')
    for f in json.loads((SHARED / "fonts/cjk_faces.json").read_text()):
        shutil.copy2(SHARED / "fonts" / f["file"], pub / "fonts" / f["file"])
    print(f"✓ {PID}  {total:.2f}s")

    if "--render" in sys.argv:
        sys.path.insert(0, str(REPO))
        from tools.video.video_compose import VideoCompose
        vers = [int(m.group(1)) for p in PROJ.glob("renders/*_v*.mp4") if (m := re.search(r"_v(\d+)\.mp4$", p.name))]
        out = PROJ / "renders" / f"{PID.replace('-', '_')}_v{max(vers, default=0) + 1}.mp4"
        entry = VideoCompose()._stage_atelier_project((comp / "index.tsx").resolve(), REPO / "remotion-composer")
        r = subprocess.run(["npx", "remotion", "render", str(entry), "DramaVideo", str(out),
                            f"--props={(comp / 'props.json').resolve()}", f"--public-dir={pub.resolve()}",
                            "--codec", "h264", "--crf", "19", "--pixel-format", "yuv420p", "--audio-codec", "aac",
                            "--concurrency", "4", "--timeout=120000"], cwd=REPO / "remotion-composer", capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit(f"渲染失败\n{r.stderr[-2500:]}")
        print("  →", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
