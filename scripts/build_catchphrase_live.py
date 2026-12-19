#!/usr/bin/env python3
"""经典口头禅 · 真人版 —— 「泰国人天天挂嘴边的12句话」（原片 video 759，全平台 13.2 万播放）。

用户 2026-11-27：「看看能不能做成真人版，使用豆包来产生真人视频」。
  · 底片：projects/_shared/catchphrase_live/clips/{A_nightmarket,B_cafe,C_home,D_silly}.mp4
    （doubao_cdp.py 下的，720×1280，同一对泰国朋友，每段 3 个镜头 = 3 句；提示词在 prompts/）
  · 声音：原片 thai-1000-catchphrase-series-01-11 ep01 的逐句泰语 / 中文、钩子、背景乐；片尾沿用情景对话 03 的 outro_zh
  · 文字：原片 ep01 props 的 thai / homophone / chinese / note，一个字不改
  · 每句：泰语 → 中文 → 再念一遍泰语；镜头比音频短的放慢（最多 1.8×），再不够就停在最后一帧
  · 豆包水印照情景对话真人版的做法抹掉（delogo），AI 声明写在发布文案里、各平台勾 AI 生成

    python3 scripts/build_catchphrase_live.py [--render]
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PID = "thai-1000-catchphrase-01-live"
PROJ = REPO / "projects" / PID
SRC = REPO / "projects/_shared/catchphrase_live"
ORIG = REPO / "projects/thai-1000-catchphrase-series-01-11"
CLIPS = {k: SRC / f"clips/{n}.mp4" for k, n in [("A", "A_nightmarket"), ("B", "B_cafe"), ("C", "C_home"), ("D", "D_silly")]}
ICON = REPO / "projects/thai-1000-hfx-01-ao/composition/public/app/app_icon.png"
OUTRO = REPO / "projects/thai-1000-dialogue-03-water/assets/audio/outro_zh.mp3"
BGM = REPO / "remotion-composer/public/series/thai-1000-catchphrase-series-01-11/ep01/background.mp3"
FPS = 30
DELOGO = "delogo=x=430:y=1185:w=275:h=70,delogo=x=20:y=25:w=235:h=72"

# 场景检测切点：A 2.08/4.88 · B 2.21/6.75 · C 3.92/6.67 · D 3.04（D 的第 2、3 句是同一个长镜头，按动作在 7.0 分）
HOOK_SHOT = ("A", 4.95, 7.40)          # 夜市两人笑成一团 → 封面底
SHOTS = [                               # 第 n 句用哪一段镜头
    ("A", 0.05, 2.05), ("A", 2.15, 4.85), ("A", 7.40, 10.0),
    ("B", 0.05, 2.18), ("B", 2.25, 6.70), ("B", 6.80, 10.0),
    ("C", 0.05, 3.88), ("C", 3.95, 6.62), ("C", 6.70, 10.0),
    ("D", 0.05, 3.00), ("D", 3.10, 7.00), ("D", 7.00, 10.0),
]
OUTRO_SHOT = ("D", 7.60, 10.0)
HOOK_END = 2.9
LEAD, GAP_ZH, GAP_TH2, TAIL = 0.25, 0.22, 0.35, 0.45   # 泰语前留白 / 泰→中 / 中→再念泰 / 句尾


def run(*a):
    subprocess.run(list(a), check=True)


def dur(p: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True).stdout)


def seg(clip, a, b, length, out: Path):
    k = min(length / (b - a), 1.8)
    run("ffmpeg", "-y", "-loglevel", "error", "-ss", f"{a}", "-to", f"{b}", "-i", str(CLIPS[clip]), "-an",
        "-vf", f"{DELOGO},setpts={k:.4f}*(PTS-STARTPTS),scale=1080:1920:flags=lanczos,fps={FPS},"
               f"tpad=stop_mode=clone:stop_duration=8,trim=duration={length:.3f},setpts=PTS-STARTPTS",
        "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(out))


def main() -> int:
    for d in ("artifacts", "assets/segs", "renders", "composition/public/audio", "composition/public/app",
              "composition/public/music", "composition/public/fonts", "composition/public/video"):
        (PROJ / d).mkdir(parents=True, exist_ok=True)
    pub = PROJ / "composition/public"
    src_items = json.loads((ORIG / "composition/ep01/props.json").read_text())["items"]
    assert len(src_items) == 12

    # 声音：每句单独归一到同一响度
    def norm(src: Path, dst: str):
        run("ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af", "loudnorm=I=-17:TP=-1.5:LRA=7", "-ar", "44100",
            "-b:a", "192k", str(pub / dst))
        return dur(pub / dst)

    hook_d = norm(ORIG / "assets/audio/ep01_hook_zh_x.mp3", "audio/hook_zh.mp3")
    outro_d = norm(OUTRO, "audio/outro_zh.mp3")
    shutil.copy2(BGM, pub / "music/bgm.mp3")
    shutil.copy2(ICON, pub / "app/app_icon.png")

    t = HOOK_END
    items = []
    for i, s in enumerate(src_items, 1):
        thd = norm(ORIG / f"assets/audio/ep01_{i:02d}_th_x.mp3", f"audio/{i:02d}_th.mp3")
        zhd = norm(ORIG / f"assets/audio/ep01_{i:02d}_zh_x.mp3", f"audio/{i:02d}_zh.mp3")
        th1 = t + LEAD
        zh1 = th1 + thd + GAP_ZH
        th2 = zh1 + zhd + GAP_TH2
        end = th2 + thd + TAIL
        items.append(dict(n=i, th=s["thai"], xie=s["homophone"], zh=s["chinese"], note=s["note"],
                          start=round(t, 3), end=round(end, 3),
                          th1=[round(th1, 3), round(th1 + thd, 3)], zh1=[round(zh1, 3), round(zh1 + zhd, 3)],
                          th2=[round(th2, 3), round(th2 + thd, 3)],
                          thSrc=f"audio/{i:02d}_th.mp3", zhSrc=f"audio/{i:02d}_zh.mp3"))
        t = end
    outro_start = t
    total = round(outro_start + outro_d + 0.9, 3)

    # 底片：封面一段 + 12 句各一段 + 片尾一段，按成片时长切好再拼
    parts = []
    plan = [(HOOK_SHOT, HOOK_END)] + [(SHOTS[i], it["end"] - it["start"]) for i, it in enumerate(items)] \
        + [(OUTRO_SHOT, total - outro_start)]
    for n, ((c, a, b), length) in enumerate(plan):
        out = PROJ / f"assets/segs/s{n:02d}.mp4"
        seg(c, a, b, length, out)
        parts.append(out)
    (PROJ / "assets/segs/list.txt").write_text("".join(f"file '{p}'\n" for p in parts))
    run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(PROJ / "assets/segs/list.txt"),
        "-c", "copy", str(pub / "video/broll.mp4"))

    hook = dict(at=0.2, src="audio/hook_zh.mp3", t1="泰国人天天", t2="挂嘴边的12句", end=HOOK_END)
    outro = dict(start=outro_start, at=round(outro_start + 0.35, 3), src="audio/outro_zh.mp3",
                 line1="泰语千词", line2="在泰国生活够用了")
    review = ([dict(id="hook", label="钩子", thai="", start=0, end=HOOK_END, title="泰国人天天挂嘴边的12句话", sub="",
                    text="泰国人天天挂嘴边的12句话", credit="豆包AI生成")]
              + [dict(id=f"i{it['n']:02d}", label=f"{it['n']}/12", thai=it["th"], start=it["start"], end=it["end"],
                      title=it["zh"], sub=it["xie"], text=f"{it['th']} → {it['zh']}", credit="豆包AI生成") for it in items]
              + [dict(id="outro", label="片尾", thai="", start=outro_start, end=total, title="泰语千词", sub="",
                      text="泰语千词，在泰国生活够用了。", credit="")])
    props = dict(width=1080, height=1920, fps=FPS, totalSeconds=total, totalFrames=int(round(total * FPS)),
                 broll="video/broll.mp4", bgm=dict(src="music/bgm.mp3", gain=0.10), hook=hook, items=items, outro=outro,
                 speak=[[hook["at"], round(hook["at"] + hook_d, 3)]]
                       + [r for it in items for r in (it["th1"], it["zh1"], it["th2"])]
                       + [[outro["at"], round(outro["at"] + outro_d, 3)]],
                 review_timeline=review)
    (PROJ / "composition/props.json").write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    (PROJ / "artifacts/script.json").write_text(json.dumps({
        "version": "1.0", "project_id": PID,
        "sections": [dict(id="hook", text="泰国人天天挂嘴边的12句话")]
                    + [dict(id=f"i{it['n']:02d}", text=f"{it['th']} → {it['zh']} → {it['th']}") for it in items]
                    + [dict(id="outro", text="泰语千词，在泰国生活够用了。")],
        "metadata": {"series": "经典口头禅 · 真人版", "source_project": ORIG.name, "source_video_id": 759}},
        ensure_ascii=False, indent=2), encoding="utf-8")
    (PROJ / "artifacts/edit_decisions.json").write_text(json.dumps({
        "version": "1.0", "project_id": PID, "render_runtime": "remotion", "composition_mode": "atelier",
        "renderer_family": "bespoke",
        "segments": [dict(clip=c, src=[a, b], dur=round(L, 3)) for (c, a, b), L in plan],
        "bespoke": {"entry": str(PROJ / "composition/index.tsx"), "composition_id": "CatchphraseLive",
                    "props_path": str(PROJ / "composition/props.json"), "public_dir": str(pub), "crf": 19}},
        ensure_ascii=False, indent=2), encoding="utf-8")
    (PROJ / "project.json").write_text(json.dumps({"version": "1.0", "project_id": PID,
                                                   "title": "泰国人天天挂嘴边的12句话（真人版）", "pipeline_type": "video-edit"},
                                                  ensure_ascii=False, indent=2), encoding="utf-8")
    comp = PROJ / "composition"
    shutil.copy2(SRC / "CatchphraseLive.tsx", comp / "CatchphraseLive.tsx")
    shutil.copy2(REPO / "projects/_shared/CjkFonts.tsx", comp / "CjkFonts.tsx")
    (comp / "index.tsx").write_text('''import React from "react";
import { Composition, registerRoot } from "remotion";
import { CatchphraseLive } from "./CatchphraseLive";
registerRoot(() => (
  <Composition id="CatchphraseLive" component={CatchphraseLive as any} fps={30} width={1080} height={1920}
    durationInFrames={30} defaultProps={{} as any}
    calculateMetadata={({ props }: any) => ({ durationInFrames: props.totalFrames || 30, fps: 30 })} />
));
''')
    for f in json.loads((REPO / "projects/_shared/fonts/cjk_faces.json").read_text()):
        shutil.copy2(REPO / "projects/_shared/fonts" / f["file"], pub / "fonts" / f["file"])
    print(f"✓ {PID}  {total:.2f}s")

    if "--render" in sys.argv:
        sys.path.insert(0, str(REPO))
        from tools.video.video_compose import VideoCompose
        vers = [int(m.group(1)) for p in PROJ.glob("renders/*_v*.mp4") if (m := re.search(r"_v(\d+)\.mp4$", p.name))]
        out = PROJ / "renders" / f"{PID.replace('-', '_')}_v{max(vers, default=0) + 1}.mp4"
        entry = VideoCompose()._stage_atelier_project((comp / "index.tsx").resolve(), REPO / "remotion-composer")
        r = subprocess.run(["npx", "remotion", "render", str(entry), "CatchphraseLive", str(out),
                            f"--props={(comp / 'props.json').resolve()}", f"--public-dir={pub.resolve()}",
                            "--codec", "h264", "--crf", "19", "--pixel-format", "yuv420p", "--audio-codec", "aac",
                            "--concurrency", "4", "--timeout=120000"], cwd=REPO / "remotion-composer", capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit(f"渲染失败\n{r.stderr[-2500:]}")
        print("  →", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
