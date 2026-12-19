#!/usr/bin/env python3
"""Build, delogo, htdemucs-denoise, Remotion-render, QA-extract, and clean Ep08 (Doubao Seedance 2.0 Fast)."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PID = "thai-1000-doubao-08-soon"
PROJ = REPO / "projects" / PID
ICON = REPO / "projects/thai-1000-hfx-01-ao/composition/public/app/app_icon.png"
BGM = REPO / "remotion-composer/public/series/thai-1000-catchphrase-series-01-11/ep01/background.mp3"
FPS = 30
# Remove alternating 豆包 AI 生成 watermark (top-left & bottom-right on 720x1280 source)
DELOGO = "delogo=x=20:y=25:w=235:h=72,delogo=x=495:y=1195:w=205:h=55"


def run(*args: str):
    subprocess.run(list(args), check=True)


def dur(p: Path) -> float:
    return float(
        subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    )


def main() -> int:
    do_render = "--render" in sys.argv
    pub = PROJ / "composition/public"
    for d in ("artifacts", "assets/segs", "assets/qa_frames", "renders",
              "composition/public/app", "composition/public/music", "composition/public/video"):
        (PROJ / d).mkdir(parents=True, exist_ok=True)

    raw_clips = [PROJ / f"assets/raw/clip{i}.mp4" for i in (1, 2, 3, 4)]
    for p in raw_clips:
        if not p.exists():
            raise SystemExit(f"缺素材：{p}")

    # 1. Delogo + upscale to 1080x1920 @ 30fps + normalize audio
    segs = []
    durs = []
    for i, src in enumerate(raw_clips, 1):
        out = PROJ / f"assets/segs/clip{i}.mp4"
        run(
            "ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
            "-vf", f"{DELOGO},scale=1080:1920:flags=lanczos,fps={FPS}",
            "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
            str(out),
        )
        segs.append(out)
        durs.append(dur(out))

    lst = PROJ / "assets/segs/list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in segs), encoding="utf-8")
    raw_concat = PROJ / "assets/segs/concat_raw.mp4"
    run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(raw_concat))
    total = dur(raw_concat)

    # 2. Separate vocals via local htdemucs & mix 100% vocals + 8% ambience normalized to -16 LUFS
    raw_wav = PROJ / "assets/segs/raw_audio.wav"
    run("ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_concat), "-vn", "-ar", "44100", "-ac", "2", str(raw_wav))
    demucs_dir = PROJ / "assets/demucs"
    vocals = demucs_dir / "htdemucs/raw_audio/vocals.wav"
    no_vocals = demucs_dir / "htdemucs/raw_audio/no_vocals.wav"
    if not (vocals.exists() and no_vocals.exists()):
        print("→ htdemucs 人声分离降噪中...", flush=True)
        run(sys.executable, "-m", "demucs", "-n", "htdemucs", "--two-stems=vocals", "-o", str(demucs_dir), str(raw_wav))

    broll_out = pub / "video/broll.mp4"
    run(
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(raw_concat), "-i", str(vocals), "-i", str(no_vocals),
        "-filter_complex",
        "[1:a]highpass=f=95,afftdn=nf=-28:nr=8[v];[2:a]volume=0.08[bg];[v][bg]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=9[a]",
        "-map", "0:v", "-map", "[a]",
        "-c:v", "copy", "-c:a", "aac", "-ar", "44100", "-b:a", "192k", "-shortest",
        str(broll_out),
    )

    shutil.copy2(ICON, pub / "app/app_icon.png")
    shutil.copy2(REPO / "projects/_shared/CjkFonts.tsx", PROJ / "composition/CjkFonts.tsx")
    run(
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(BGM), "-t", f"{total + 0.5:.2f}",
        "-af", f"loudnorm=I=-14:TP=-2,afade=t=in:d=0.4,afade=t=out:st={total - 1.8:.2f}:d=1.8",
        "-ar", "44100", "-b:a", "192k", str(pub / "music/bgm.mp3"),
    )

    # 3. Exact Whisper-aligned timestamps across the 4 × 10.08s clips
    plan = json.loads((PROJ / "script_plan.json").read_text(encoding="utf-8"))
    t1_end = durs[0]
    t2_end = t1_end + durs[1]
    t3_end = t2_end + durs[2]

    hook_end = 3.55
    outro_start = t3_end + 6.00
    card_windows = [
        (hook_end, t1_end, (4.20, 5.70), (5.80, t1_end - 0.15)),
        (t1_end, t2_end, (t1_end + 0.80, t1_end + 2.85), (t1_end + 2.90, t2_end - 0.15)),
        (t2_end, t3_end, (t2_end + 0.80, t2_end + 3.10), (t2_end + 4.80, t3_end - 0.15)),
        (t3_end, outro_start, (t3_end + 0.70, t3_end + 2.20), (t3_end + 2.60, outro_start - 0.10)),
    ]

    cards = []
    for c, (st, en, th1, zh1) in zip(plan["cards"], card_windows):
        cards.append({
            **c,
            "start": round(st, 3),
            "end": round(en, 3),
            "th1": [round(th1[0], 3), round(th1[1], 3)],
            "zh1": [round(zh1[0], 3), round(zh1[1], 3)],
            "th2": [round(th1[0], 3), round(th1[1], 3)],
        })

    props = {
        "totalFrames": round(total * FPS),
        "broll": "video/broll.mp4",
        "bgm": {"src": "music/bgm.mp3", "gain": 0.04},
        "hook": {"poster": plan["hook"]["poster"], "end": round(hook_end, 3)},
        "cards": cards,
        "outro": {"start": round(outro_start, 3), "line1": plan["outro"]["line1"], "line2": plan["outro"]["line2"]},
    }
    (PROJ / "composition/props.json").write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    (PROJ / "composition/index.tsx").write_text(
        'import { Composition, registerRoot } from "remotion";\n'
        'import { DoubaoSoon } from "./DoubaoSoon";\n'
        'registerRoot(() => (\n'
        '  <Composition id="DoubaoSoon" component={DoubaoSoon as any} fps={30} width={1080} height={1920}\n'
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
    print(f"✓ {PID} 准备完成  总时长 {total:.2f}s")

    if do_render:
        sys.path.insert(0, str(REPO))
        from tools.video.video_compose import VideoCompose
        vers = [int(m.group(1)) for p in PROJ.glob("renders/*_v*.mp4") if (m := re.search(r"_v(\d+)\.mp4$", p.name))]
        out = PROJ / "renders" / f"{PID.replace('-', '_')}_v{max(vers, default=0) + 1}.mp4"
        entry = VideoCompose()._stage_atelier_project((PROJ / "composition/index.tsx").resolve(), REPO / "remotion-composer")
        r = subprocess.run(
            ["npx", "remotion", "render", str(entry), "DoubaoSoon", str(out),
             f"--props={(PROJ / 'composition/props.json').resolve()}", f"--public-dir={pub.resolve()}",
             "--codec", "h264", "--crf", "19", "--pixel-format", "yuv420p", "--audio-codec", "aac",
             "--concurrency", "4", "--timeout=120000"],
            cwd=REPO / "remotion-composer", capture_output=True, text=True,
        )
        if r.returncode != 0:
            raise SystemExit(f"渲染失败\n{r.stderr[-2500:]}")
        print("  → 成片:", out)
        run("ffmpeg", "-y", "-loglevel", "error", "-ss", "0.1", "-i", str(out), "-frames:v", "1", str(PROJ / "assets/qa_frames/cover.png"))
        for it in cards:
            mid = min(it["end"] - 0.5, it["zh1"][0] + 1.0)
            run("ffmpeg", "-y", "-loglevel", "error", "-ss", f"{mid:.2f}", "-i", str(out), "-frames:v", "1", str(PROJ / f"assets/qa_frames/card{it['id']}.png"))
        shutil.rmtree(PROJ / "assets/segs", ignore_errors=True)
        broll_out.unlink(missing_ok=True)
        subprocess.run([sys.executable, str(REPO / "scripts/build_review_page.py"), PID], check=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
