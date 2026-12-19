#!/usr/bin/env python3
"""Ep02 一键降噪合成、渲染、抽帧质检并清理中间文件 —— 「泰国人说这4句其实在婉拒你」。

内置全套 Ep01 踩坑沉淀：
  1. 100% Google Flow 原生中泰双语口型人声（零外挂 TTS）
  2. 自动跑本地 htdemucs 神经降噪（100% 干净人声 + 8% 柔化环境音 + 4% 轻垫乐，-16 LUFS）
  3. 封面与词卡均避开全脸（top 1210 / 1185），清迈翡翠香槟金全新视觉语言
  4. 自动跑 check_screen_text.py、抽封面与词卡 QA 帧、清理中间切片、生成并打开 review.html

用法：
    python3 scripts/build_flow_ep02.py --render
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PID = "thai-1000-flow-02-refuse"
PROJ = REPO / "projects" / PID
PLAN = PROJ / "script_plan.json"
CLIPS_DIR = PROJ / "assets/flow_clips"
ICON = REPO / "projects/thai-1000-hfx-01-ao/composition/public/app/app_icon.png"
BGM = REPO / "remotion-composer/public/series/thai-1000-catchphrase-series-01-11/ep01/background.mp3"
FPS = 30

CLIP_ORDER = [
    ("hook", CLIPS_DIR / "ep02_00_hook.mp4"),
    ("c1", CLIPS_DIR / "ep02_01_diao.mp4"),
    ("c2", CLIPS_DIR / "ep02_02_ogat.mp4"),
    ("c3", CLIPS_DIR / "ep02_03_grengjai.mp4"),
    ("c4", CLIPS_DIR / "ep02_04_maipenrai.mp4"),
    ("outro", CLIPS_DIR / "ep02_05_outro.mp4"),
]


def run(*args: str):
    subprocess.run(list(args), check=True)


def dur(p: Path) -> float:
    return float(
        subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    )


def prep_clip(src: Path, out: Path, extra_vf: str = "") -> float:
    out.parent.mkdir(parents=True, exist_ok=True)
    vf = f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps={FPS}"
    if extra_vf:
        vf = f"{vf},{extra_vf}"
    run(
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
        "-vf", vf,
        "-af", "aresample=44100",
        "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", str(out),
    )
    return dur(out)


def main() -> int:
    do_render = "--render" in sys.argv
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    pub = PROJ / "composition/public"
    for d in ("artifacts", "assets/segs", "assets/denoise", "assets/qa_frames", "renders",
              "composition/public/video", "composition/public/app",
              "composition/public/music", "composition/public/fonts"):
        (PROJ / d).mkdir(parents=True, exist_ok=True)

    missing = [str(p.name) for _, p in CLIP_ORDER if not p.exists()]
    if missing:
        raise SystemExit(f"缺少 Ep02 原声镜头：{', '.join(missing)}")

    # 1. 拼接 6 段 1080×1920 底片（hook 和 c1 顺手抹掉 Flow 误烧的乱码残影）
    parts, durs = [], {}
    for idx, (key, src) in enumerate(CLIP_ORDER):
        seg_out = PROJ / f"assets/segs/ep02_{idx:02d}_{key}.mp4"
        extra = (
            "delogo=x=180:y=1340:w=720:h=300" if key == "hook"
            else "delogo=x=200:y=1490:w=680:h=135" if key == "c1"
            else ""
        )
        durs[key] = prep_clip(src, seg_out, extra_vf=extra)
        parts.append(seg_out)

    list_txt = PROJ / "assets/segs/list.txt"
    list_txt.write_text("".join(f"file '{p}'\n" for p in parts), encoding="utf-8")
    raw_concat = PROJ / "assets/denoise/concat_raw.mp4"
    run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(list_txt), "-c", "copy", str(raw_concat))

    # 2. 本地 htdemucs 神经降噪（100% 干净人声 + 8% 柔和环境音 + 4% 轻垫乐，-16 LUFS）
    raw_wav = PROJ / "assets/denoise/raw.wav"
    run("ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_concat), "-vn", "-ar", "44100", "-ac", "2", str(raw_wav))
    vocals = PROJ / "assets/denoise/htdemucs/raw/vocals.wav"
    no_vocals = PROJ / "assets/denoise/htdemucs/raw/no_vocals.wav"
    if not vocals.exists():
        print("▶ 运行 htdemucs 神经降噪分离人声...", flush=True)
        run(sys.executable, "-m", "demucs", "-n", "htdemucs", "--two-stems=vocals",
            "-o", str(PROJ / "assets/denoise"), str(raw_wav))

    broll_out = pub / "video/broll_ep02.mp4"
    bgm_in = ["-stream_loop", "-1", "-i", str(BGM)] if BGM.exists() else []
    if BGM.exists():
        fc = (
            "[1:a]highpass=f=95,afftdn=nf=-28:nr=8:tn=1,volume=1.0[v];"
            "[2:a]highpass=f=120,lowpass=f=5000,volume=0.08[amb];"
            "[3:a]volume=0.04[bgm];"
            "[v][amb][bgm]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=7[aout]"
        )
    else:
        fc = (
            "[1:a]highpass=f=95,afftdn=nf=-28:nr=8:tn=1,volume=1.0[v];"
            "[2:a]highpass=f=120,lowpass=f=5000,volume=0.08[amb];"
            "[v][amb]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=7[aout]"
        )
    run(
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(raw_concat), "-i", str(vocals), "-i", str(no_vocals), *bgm_in,
        "-filter_complex", fc, "-map", "0:v:0", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(broll_out),
    )

    # 3. 排时间轴与元数据
    t = 0.0
    hook_dur = durs["hook"]
    # 钩子标题贯穿整段钩子（平滑衔接词 1），彻底盖住下方区域且不挡脸
    hook_poster_end = round(hook_dur - 0.15, 3)
    t += hook_dur

    cards = []
    for idx, c in enumerate(plan["cards"], 1):
        cd = durs[f"c{idx}"]
        start = round(t, 3)
        end = round(t + cd, 3)
        cards.append({
            "id": c["id"],
            "thai": c["thai"],
            "phonetic": c["phonetic"],
            "homophone": c["homophone"],
            "chinese": c["chinese"],
            "note": c["note"],
            "start": start,
            "end": end,
            "th1": [round(start, 3), round(start + 2.2, 3)],
            "zh1": [round(start + 2.2, 3), round(start + 6.0, 3)],
            "th2": [round(start + 6.0, 3), end],
        })
        t += cd

    outro_start = round(t, 3)
    total = round(t + durs["outro"], 3)

    if ICON.exists():
        shutil.copy2(ICON, pub / "app/app_icon.png")
    shutil.copy2(REPO / "projects/_shared/CjkFonts.tsx", PROJ / "composition/CjkFonts.tsx")
    for f in json.loads((REPO / "projects/_shared/fonts/cjk_faces.json").read_text()):
        shutil.copy2(REPO / "projects/_shared/fonts" / f["file"], pub / "fonts" / f["file"])

    review = (
        [{"id": "hook", "label": "钩子", "thai": "", "start": 0, "end": round(hook_dur, 3),
          "title": plan["title"], "sub": "", "text": plan["hook"]["narration_zh"], "credit": "Google Flow 原生人声+降噪"}]
        + [{"id": f"c{it['id']:02d}", "label": f"{it['id']}/{len(cards)}", "thai": it["thai"],
            "start": it["start"], "end": it["end"], "title": it["chinese"], "sub": it["homophone"],
            "text": f"{it['thai']} → {it['chinese']}", "credit": "Google Flow 双语原声+降噪"} for it in cards]
        + [{"id": "outro", "label": "片尾", "thai": "", "start": outro_start, "end": total,
            "title": "泰语千词", "sub": "", "text": plan["outro"]["narration_zh"], "credit": "Google Flow 原生人声+降噪"}]
    )

    props = {
        "width": 1080,
        "height": 1920,
        "fps": FPS,
        "totalSeconds": total,
        "totalFrames": int(round(total * FPS)),
        "broll": "video/broll_ep02.mp4",
        "hook": {"poster": plan["hook"]["poster"], "end": hook_poster_end},
        "cards": cards,
        "outro": {"start": outro_start, "line1": "泰语千词", "line2": "在泰国生活够用了"},
        "review_timeline": review,
    }
    (PROJ / "composition/props.json").write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    (PROJ / "composition/index.tsx").write_text(
        'import React from "react";\n'
        'import { Composition, registerRoot } from "remotion";\n'
        'import { FlowRefuse } from "./FlowRefuse";\n'
        'registerRoot(() => (\n'
        '  <Composition id="FlowRefuse" component={FlowRefuse as any} fps={30} width={1080} height={1920}\n'
        '    durationInFrames={30} defaultProps={{} as any}\n'
        '    calculateMetadata={({ props }: any) => ({ durationInFrames: props.totalFrames || 30, fps: 30 })} />\n'
        '));\n',
        encoding="utf-8",
    )
    (PROJ / "project.json").write_text(
        json.dumps({"version": "1.0", "project_id": PID, "title": plan["title"], "pipeline_type": "video-edit"},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (PROJ / "artifacts/script.json").write_text(
        json.dumps({
            "version": "1.0", "project_id": PID,
            "sections": [{"id": "hook", "text": plan["hook"]["narration_zh"]}]
                        + [{"id": f"c{it['id']:02d}", "text": f"{it['thai']} → {it['chinese']}"} for it in cards]
                        + [{"id": "outro", "text": plan["outro"]["narration_zh"]}],
            "metadata": {"series": plan["series"], "title": plan["title"]},
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    chk = subprocess.run([sys.executable, str(REPO / "scripts/check_screen_text.py"), PID],
                         capture_output=True, text=True)
    print(chk.stdout.strip())
    if chk.returncode != 0:
        raise SystemExit(f"屏显文字检查未通过:\n{chk.stdout}\n{chk.stderr}")
    print(f"✓ {PID} 准备完成  总时长 {total:.2f}s（已内置 htdemucs 降噪）")

    if do_render:
        sys.path.insert(0, str(REPO))
        from tools.video.video_compose import VideoCompose
        vers = [int(m.group(1)) for p in PROJ.glob("renders/*_v*.mp4") if (m := re.search(r"_v(\d+)\.mp4$", p.name))]
        out = PROJ / "renders" / f"{PID.replace('-', '_')}_v{max(vers, default=0) + 1}.mp4"
        entry = VideoCompose()._stage_atelier_project((PROJ / "composition/index.tsx").resolve(), REPO / "remotion-composer")
        r = subprocess.run(
            ["npx", "remotion", "render", str(entry), "FlowRefuse", str(out),
             f"--props={(PROJ / 'composition/props.json').resolve()}", f"--public-dir={pub.resolve()}",
             "--codec", "h264", "--crf", "19", "--pixel-format", "yuv420p", "--audio-codec", "aac",
             "--concurrency", "4", "--timeout=120000"],
            cwd=REPO / "remotion-composer", capture_output=True, text=True,
        )
        if r.returncode != 0:
            raise SystemExit(f"渲染失败\n{r.stderr[-2500:]}")
        print("  → 成片:", out)
        # 抽封面与词卡 QA 帧
        run("ffmpeg", "-y", "-loglevel", "error", "-ss", "0.1", "-i", str(out), "-frames:v", "1", str(PROJ / "assets/qa_frames/cover.png"))
        run("ffmpeg", "-y", "-loglevel", "error", "-ss", f"{cards[0]['start'] + 3.5:.2f}", "-i", str(out), "-frames:v", "1", str(PROJ / "assets/qa_frames/card1.png"))
        # 清理中间大文件节省空间
        shutil.rmtree(PROJ / "assets/segs", ignore_errors=True)
        for tmp in (raw_concat, raw_wav, broll_out):
            tmp.unlink(missing_ok=True)
        subprocess.run([sys.executable, str(REPO / "scripts/build_review_page.py"), PID, "--open"], check=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
