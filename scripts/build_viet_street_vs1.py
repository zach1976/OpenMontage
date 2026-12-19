#!/usr/bin/env python3
"""Build, delogo (Doubao Seedance 2.0), htdemucs-denoise, Remotion-render (with 5.6s voiced Vietnamese Brand Outro),
QA-extract, and clean intermediate files for VS1 (viet-street-01-heal-low)."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PID = "viet-street-01-heal-low"
PROJ = REPO / "projects" / PID
ICON = REPO / "projects/_shared/viet_live/app_icon.png"
BGM = REPO / "remotion-composer/public/series/thai-1000-catchphrase-series-01-11/ep01/background.mp3"
BRAND_VOICE = REPO / "projects/_shared/brand_outro/viet1000_brand_outro.mp3"
FPS = 30
# Doubao Seedance 2.0 Fast 720x1280 top-left & bottom-right watermark delogo
DELOGO_DOUBAO = "delogo=x=20:y=25:w=235:h=72,delogo=x=495:y=1195:w=205:h=55"
OUTRO_DUR = 5.6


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
    pub = PROJ / "composition/public"
    for d in ("artifacts", "assets/segs", "qa_frames", "renders",
              "composition/public/app", "composition/public/music", "composition/public/video", "composition/public/fonts"):
        (PROJ / d).mkdir(parents=True, exist_ok=True)

    p1 = PROJ / "assets/raw/part1.mp4"
    p2 = PROJ / "assets/raw/part2.mp4"
    p3 = PROJ / "assets/raw/part3.mp4"
    if not (p1.exists() and p2.exists() and p3.exists()):
        raise SystemExit("缺 VS1 part1/part2/part3.mp4")

    s1 = PROJ / "assets/segs/part1.mp4"
    s2 = PROJ / "assets/segs/part2.mp4"
    s3 = PROJ / "assets/segs/part3.mp4"
    for src, dst in ((p1, s1), (p2, s2)):
        run("ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
            "-vf", f"{DELOGO_DOUBAO},scale=1080:1920:flags=lanczos,fps={FPS}",
            "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k", str(dst))
    run("ffmpeg", "-y", "-loglevel", "error", "-i", str(p3),
        "-vf", f"{DELOGO_DOUBAO},scale=1080:1920:flags=lanczos,fps={FPS},tpad=stop_mode=clone:stop_duration={OUTRO_DUR}",
        "-af", f"apad=pad_dur={OUTRO_DUR}",
        "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k", str(s3))

    d1 = dur(s1)
    d2 = dur(s2)
    d3_orig = dur(p3)
    lst = PROJ / "assets/segs/list.txt"
    lst.write_text(f"file '{s1}'\nfile '{s2}'\nfile '{s3}'\n", encoding="utf-8")
    raw_concat = PROJ / "assets/segs/concat_raw.mp4"
    run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(raw_concat))
    total = dur(raw_concat)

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
        "[1:a]highpass=f=90,afftdn=nf=-28:nr=6[v];[2:a]volume=0.14[bg];[v][bg]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=9[a]",
        "-map", "0:v", "-map", "[a]",
        "-c:v", "copy", "-c:a", "aac", "-ar", "44100", "-b:a", "192k", "-shortest",
        str(broll_out),
    )

    shutil.copy2(ICON, pub / "app/app_icon.png")
    shutil.copy2(BRAND_VOICE, pub / "music/brand_outro.mp3")
    shutil.copy2(REPO / "projects/_shared/CjkFonts.tsx", PROJ / "composition/CjkFonts.tsx")
    shutil.copy2(REPO / "projects/_shared/VietLiveFonts.tsx", PROJ / "composition/VietLiveFonts.tsx")
    for f in (REPO / "projects/_shared/fonts").glob("*.woff2"):
        shutil.copy2(f, pub / "fonts" / f.name)
    for f in (REPO / "projects/_shared/viet_live/fonts").glob("*.ttf"):
        shutil.copy2(f, pub / "fonts" / f.name)

    run(
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(BGM), "-t", f"{total + 0.5:.2f}",
        "-af", f"loudnorm=I=-14:TP=-2,afade=t=in:d=0.4,afade=t=out:st={total - 1.5:.2f}:d=1.5",
        "-ar", "44100", "-b:a", "192k", str(pub / "music/bgm.mp3"),
    )

    plan = json.loads((PROJ / "script_plan.json").read_text(encoding="utf-8"))
    t12 = round(d1 + d2, 3)
    outro_start = round(d1 + d2 + d3_orig, 3)
    windows = [
        (0.0, round(d1 / 2, 3)),
        (round(d1 / 2, 3), round(d1, 3)),
        (round(d1, 3), round(d1 + d2 / 2, 3)),
        (round(d1 + d2 / 2, 3), t12),
        (t12, round(t12 + d3_orig / 2, 3)),
        (round(t12 + d3_orig / 2, 3), outro_start),
    ]
    cards = []
    for c, (st, en) in zip(plan["cards"], windows):
        cards.append({**c, "start": st, "end": en, "dur": round(en - st, 3)})

    props = {
        "totalFrames": round(total * FPS),
        "broll": "video/broll.mp4",
        "bgm": {"src": "music/bgm.mp3", "gain": 0.05},
        "question_zh": plan["question_zh"],
        "question_vi": plan["question_vi"],
        "hook": {"start": 0.0, "dur": round(d1 / 2, 3), "poster": plan["hook"]["poster"], "end": round(d1 / 2, 3)},
        "cards": cards,
        "outro": {
            "start": outro_start,
            "dur": round(total - outro_start, 3),
            "line1": plan["outro"]["line1"],
            "line2": plan["outro"]["line2"],
            "tagline": plan["outro"]["tagline"],
            "voice": "music/brand_outro.mp3",
        },
    }
    (PROJ / "composition/props.json").write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    (PROJ / "composition/index.tsx").write_text(
        'import { Composition, registerRoot } from "remotion";\n'
        'import { VietStreetVS1 } from "./VietStreetVS1";\n'
        'registerRoot(() => (\n'
        '  <Composition id="VietStreetVS1" component={VietStreetVS1 as any} fps={30} width={1080} height={1920}\n'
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
            "sections": [{"id": f"vs{it['id']:02d}", "text": f"{it['role']}：{it['viet']}（{it['chinese']}）"} for it in cards]
                        + [{"id": "outro", "text": plan["outro"]["narration_zh"]}],
            "metadata": {"series": plan["series"], "title": plan["title"]},
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    chk = subprocess.run([sys.executable, str(REPO / "scripts/check_screen_text.py"), PID], capture_output=True, text=True)
    print(chk.stdout.strip())
    if chk.returncode != 0:
        raise SystemExit(chk.stderr or "check_screen_text failed")

    vers = [int(m.group(1)) for p in PROJ.glob("renders/*_v*.mp4") if (m := re.search(r"_v(\d+)\.mp4$", p.name))]
    out_mp4 = PROJ / "renders" / f"viet_street_01_heal_low_v{max(vers, default=0) + 1}.mp4"
    run(
        "npx", "--prefix", str(REPO / "remotion-composer"), "remotion", "render",
        str(PROJ / "composition/index.tsx"), "VietStreetVS1", str(out_mp4),
        "--props", str(PROJ / "composition/props.json"),
        "--public-dir", str(pub),
        "--codec", "h264", "--crf", "18", "--pixel-format", "yuv420p", "--concurrency", "4",
    )
    print(f"  → 成片: {out_mp4}", flush=True)

    for name, ts in [("cover", 0.0), ("p1", 2.5), ("p2", 7.5), ("p3", 12.5), ("p4", 17.5), ("p5", 22.5), ("p6", 27.5), ("outro", outro_start + 1.8)]:
        run("ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ts:.2f}", "-i", str(out_mp4), "-vframes", "1", str(PROJ / f"qa_frames/{name}.jpg"))
    shutil.copy2(PROJ / "qa_frames/cover.jpg", PROJ / "artifacts/_poster.jpg")

    run(sys.executable, str(REPO / "scripts/build_review_page.py"), PID)

    shutil.rmtree(PROJ / "assets/segs", ignore_errors=True)
    shutil.rmtree(PROJ / "assets/demucs", ignore_errors=True)
    broll_out.unlink(missing_ok=True)
    shutil.rmtree(pub / "fonts", ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
