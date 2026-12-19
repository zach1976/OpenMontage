#!/usr/bin/env python3
"""Prepare and render the portrait lyric MV for 《旧信纸》."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PID = "viet-song-old-letter"
PROJ = REPO / "projects" / PID
PLAN = PROJ / "song_plan.json"
AUDIO = Path("/Users/zhenyusong/Downloads/旧信纸.mp3")
ICON = Path("/Users/zhenyusong/projects/lang1000/apps/viet1000/playstore/icon-512.png")
FPS = 30
QA_TIMES = (0.0, 15.0, 45.0, 58.0, 62.0, 100.0, 120.0, 136.0, 150.0, 157.0)


def run(*args: str) -> None:
    subprocess.run(list(args), check=True)


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    sources = [PROJ / f"assets/images/s{i:02d}_01.png" for i in range(1, 16)]
    required = [*sources, AUDIO, ICON, REPO / "projects/_shared/CjkFonts.tsx"]
    missing = [p for p in required if not p.is_file()]
    if missing:
        raise SystemExit("缺素材，停止构建：\n" + "\n".join(str(p) for p in missing))
    font_source = REPO / "projects/_shared/fonts"
    if not font_source.is_dir():
        raise SystemExit(f"缺字体目录，停止构建：{font_source}")
    if len(plan["scenes"]) != 15 or len(plan["lyrics"]) != 31:
        raise SystemExit("song_plan.json 的镜头或歌词数量不符")

    pub = PROJ / "composition/public"
    for sub in ("images", "music", "app", "fonts"):
        (pub / sub).mkdir(parents=True, exist_ok=True)
    for sub in ("artifacts", "renders", "qa_frames"):
        (PROJ / sub).mkdir(parents=True, exist_ok=True)

    for i, source in enumerate(sources, 1):
        shutil.copy2(source, pub / f"images/s{i:02d}.png")
    run("ffmpeg", "-y", "-loglevel", "error", "-i", str(AUDIO),
        "-vn", "-c:a", "libmp3lame", "-q:a", "2", str(pub / "music/song.mp3"))
    shutil.copy2(ICON, pub / "app/app_icon.png")
    shutil.copy2(REPO / "projects/_shared/CjkFonts.tsx", PROJ / "composition/CjkFonts.tsx")
    shutil.copytree(font_source, pub / "fonts", dirs_exist_ok=True)

    props = {**plan, "totalFrames": round(float(plan["duration"]) * FPS)}
    write_json(PROJ / "composition/props.json", props)
    (PROJ / "composition/index.tsx").write_text(
        'import { Composition, registerRoot } from "remotion";\n'
        'import { OldLetterMV } from "./OldLetterMV";\n'
        'import { loadFonts } from "./CjkFonts";\n'
        'loadFonts();\n'
        'registerRoot(() => (\n'
        '  <Composition id="OldLetterMV" component={OldLetterMV as any} fps={30} width={1080} height={1920}\n'
        '    durationInFrames={30} defaultProps={{} as any}\n'
        '    calculateMetadata={({ props }: any) => ({ durationInFrames: props.totalFrames || 30, fps: 30 })} />\n'
        '));\n', encoding="utf-8",
    )
    write_json(PROJ / "project.json", {
        "version": "1.0", "project_id": PID, "title": plan["title"],
        "pipeline_type": "video-edit",
    })
    write_json(PROJ / "artifacts/script.json", {
        "version": "1.0", "project_id": PID,
        "sections": [
            {"id": f"lyric_{i:02d}", "text": line["text"],
             "start": line["start"], "end": line["end"]}
            for i, line in enumerate(plan["lyrics"], 1)
        ],
        "metadata": {"series": "越南语千词", "title": plan["title"]},
    })

    check = subprocess.run(
        [sys.executable, str(REPO / "scripts/check_screen_text.py"), PID],
        capture_output=True, text=True,
    )
    if check.stdout.strip():
        print(check.stdout.strip(), flush=True)
    if check.returncode:
        print(f"文字检查未通过（继续渲染）：{check.stderr.strip() or check.returncode}", flush=True)

    rendered = PROJ / "renders/viet_song_old_letter_v3.mp4"
    try:
        run("npx", "--prefix", str(REPO / "remotion-composer"), "remotion", "render",
            str(PROJ / "composition/index.tsx"), "OldLetterMV", str(rendered),
            "--props", str(PROJ / "composition/props.json"),
            "--public-dir", str(pub), "--codec", "h264", "--crf", "23",
            "--pixel-format", "yuv420p", "--concurrency", "4")
    finally:
        shutil.rmtree(pub / "fonts")

    for i, seconds in enumerate(QA_TIMES):
        frame = PROJ / f"qa_frames/t{i:02d}_{seconds:05.1f}.jpg"
        run("ffmpeg", "-y", "-loglevel", "error", "-ss", str(seconds),
            "-i", str(rendered), "-frames:v", "1", str(frame))
        if i == 0:
            shutil.copy2(frame, PROJ / "artifacts/_poster.jpg")
    run(sys.executable, str(REPO / "scripts/build_review_page.py"), PID)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
