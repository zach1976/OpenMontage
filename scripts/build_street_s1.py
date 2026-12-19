#!/usr/bin/env python3
"""Build, delogo (Kling 4.0), htdemucs-denoise, Remotion-render, QA-extract, and clean S1 Street Interview."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from street_common import intro_montage, speech_spans, thai_tokens, core_span

REPO = Path(__file__).resolve().parent.parent
PID = "thai-street-01-money-lost"
PROJ = REPO / "projects" / PID
ICON = REPO / "projects/thai-1000-hfx-01-ao/composition/public/app/app_icon.png"
BGM = REPO / "remotion-composer/public/series/thai-1000-catchphrase-series-01-11/ep01/background.mp3"
FPS = 30
# Remove Kling 4.0 top-left "AI生成" and bottom-right "可灵AI 4.0" watermarks on 720x1280 source
DELOGO = "delogo=x=14:y=14:w=115:h=46,delogo=x=565:y=1218:w=140:h=48"
# part2 由 Google Vids 补出（2026-12-09）：只有右下角 Gemini 星标，位置固定
DELOGO_P2 = "delogo=x=570:y=1129:w=62:h=62"
OUTRO_DUR = 2.6
COVER_T = 2.0
INTRO_TEXT = '在曼谷，问为了赚钱，你失去了什么？'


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
    for d in ("artifacts", "assets/segs", "assets/qa_frames", "renders",
              "composition/public/app", "composition/public/music", "composition/public/video"):
        (PROJ / d).mkdir(parents=True, exist_ok=True)

    p1 = PROJ / "assets/raw/part1.mp4"
    p2 = PROJ / "assets/raw/part2.mp4"
    if not p1.exists():
        raise SystemExit("缺 S1 part1.mp4")
    # part2 在两个可灵号历史里都找不回（2026-12-08）；用户选「只用 part1 出 3 人短版」
    short = not p2.exists()

    # 1. Delogo + upscale to 1080x1920 @ 30fps
    s1 = PROJ / "assets/segs/part1.mp4"
    s2 = PROJ / "assets/segs/part2.mp4"
    pad_v = f",tpad=stop_mode=clone:stop_duration={OUTRO_DUR}" if short else ""
    pad_a = ["-af", f"apad=pad_dur={OUTRO_DUR}"] if short else []
    run("ffmpeg", "-y", "-loglevel", "error", "-i", str(p1),
        "-vf", f"{DELOGO},scale=1080:1920:flags=lanczos,fps={FPS}{pad_v}", *pad_a,
        "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k", str(s1))
    # Freeze-pad the end of part2 by OUTRO_DUR for the locked outro screen
    if not short:
      run("ffmpeg", "-y", "-loglevel", "error", "-i", str(p2),
        "-vf", f"{DELOGO_P2},scale=1080:1920:flags=lanczos,fps={FPS},tpad=stop_mode=clone:stop_duration={OUTRO_DUR}",
        "-af", f"apad=pad_dur={OUTRO_DUR}",
        "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k", str(s2))

    d1 = dur(p1) if short else dur(s1)
    d2_orig = 0.0 if short else dur(p2)
    plan = json.loads((PROJ / "script_plan.json").read_text(encoding="utf-8"))
    if short:
        plan["cards"] = plan["cards"][:3]
    outro_start = round(d1 + d2_orig, 3)
    windows = [
        (0.0, 3.333),
        (3.333, 6.667),
        (6.667, round(d1, 3)),
        (round(d1, 3), round(d1 + 3.333, 3)),
        (round(d1 + 3.333, 3), round(d1 + 6.625, 3)),
        (round(d1 + 6.625, 3), outro_start),
    ]
    segs = [s1] if short else [s1, s2]
    raws = [p1] if short else [p1, p2]
    seg_offsets = [0.0] if short else [0.0, d1]
    if short:
        windows = windows[:3]
    def segment_for(start: float) -> int:
        return max(i for i, offset in enumerate(seg_offsets) if start >= offset - 0.001)
    raw_windows = [(segment_for(st), round(st - seg_offsets[segment_for(st)], 3),
                    round(en - seg_offsets[segment_for(st)], 3)) for st, en in windows]
    card_indices = [round(i * (len(raw_windows) - 1) / 5) for i in range(6)] if len(raw_windows) > 6 else range(len(raw_windows))
    picks = [(0, COVER_T)] + [(raw_windows[i][0], raw_windows[i][1] + 0.8) for i in card_indices]
    intro_mp4, intro = intro_montage(PROJ, pub, segs, picks, INTRO_TEXT)
    spans = speech_spans(PROJ, raws, raw_windows)
    outro_start = round(outro_start + intro, 3)
    lst = PROJ / "assets/segs/list.txt"
    lst.write_text("".join(f"file '{seg}'\n" for seg in [intro_mp4, *segs]), encoding="utf-8")
    raw_concat = PROJ / "assets/segs/concat_raw.mp4"
    run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(raw_concat))
    total = dur(raw_concat)

    # 2. Local htdemucs vocal enhancement (keep 15% street ambience for documentary realism!)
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
    shutil.copy2(REPO / "projects/_shared/CjkFonts.tsx", PROJ / "composition/CjkFonts.tsx")
    shutil.copy2(REPO / "projects/_shared/StreetKaraoke.tsx", PROJ / "composition/StreetKaraoke.tsx")
    run(
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(BGM), "-t", f"{total + 0.5:.2f}",
        "-af", f"loudnorm=I=-14:TP=-2,afade=t=in:d=0.4,afade=t=out:st={total - 1.5:.2f}:d=1.5",
        "-ar", "44100", "-b:a", "192k", str(pub / "music/bgm.mp3"),
    )

    # 3. Exact scene-cut-aligned timestamps (verified via ffmpeg scdet: 3.333 / 6.667 and 3.333 / 6.625)
    cards = []
    for c, (st, en), (si, _, _), (say_st, say_en) in zip(plan["cards"], windows, raw_windows, spans):
        tokens = thai_tokens(c["thai"], [c.get("core_th") or ""])
        cards.append({**c, "start": round(st + intro, 3), "end": round(en + intro, 3),
                      "dur": round(en - st, 3),
                      "sayStart": round(intro + seg_offsets[si] + say_st, 3),
                      "sayEnd": round(intro + seg_offsets[si] + say_en, 3),
                      "tokens": tokens, "core": core_span(tokens, c.get("core_th") or c.get("keyword") or ""), "coreTh": c.get("core_th") or ""})

    props = {
        "totalFrames": round(total * FPS),
        "broll": "video/broll.mp4",
        "bgm": {"src": "music/bgm.mp3", "gain": 0.05},
        "question_zh": plan["question_zh"],
        "question_th": plan["question_th"],
        "hook": {"start": 0.0, "dur": intro, "poster": plan["hook"]["poster"], "end": intro,
                 "voice": "music/intro_zh.mp3"},
        "cards": cards,
        "outro": {
            "start": outro_start,
            "dur": round(total - outro_start, 3),
            "line1": plan["outro"]["line1"],
            "line2": plan["outro"]["line2"],
        },
    }
    (PROJ / "composition/props.json").write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    (PROJ / "composition/index.tsx").write_text(
        'import { Composition, registerRoot } from "remotion";\n'
        'import { StreetInterview } from "./StreetInterview";\n'
        'registerRoot(() => (\n'
        '  <Composition id="StreetInterview" component={StreetInterview as any} fps={30} width={1080} height={1920}\n'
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
            "sections": [{"id": "intro", "text": INTRO_TEXT}] + [{"id": f"i{it['id']:02d}", "text": f"{it['role']}：{it['thai']}（{it['chinese']}）"} for it in cards]
                        + [{"id": "outro", "text": plan["outro"]["narration_zh"]}],
            "metadata": {"series": plan["series"], "title": plan["title"]},
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    chk = subprocess.run([sys.executable, str(REPO / "scripts/check_screen_text.py"), PID], capture_output=True, text=True)
    print(chk.stdout.strip())
    if chk.returncode != 0:
        raise SystemExit(f"屏显文字检查未通过:\n{chk.stdout}\n{chk.stderr}")

    sys.path.insert(0, str(REPO))
    from tools.video.video_compose import VideoCompose
    vers = [int(m.group(1)) for p in PROJ.glob("renders/*_v*.mp4") if (m := re.search(r"_v(\d+)\.mp4$", p.name))]
    out = PROJ / "renders" / f"{PID.replace('-', '_')}_v{max(vers, default=0) + 1}.mp4"
    entry = VideoCompose()._stage_atelier_project((PROJ / "composition/index.tsx").resolve(), REPO / "remotion-composer")
    r = subprocess.run(
        ["npx", "remotion", "render", str(entry), "StreetInterview", str(out),
         f"--props={(PROJ / 'composition/props.json').resolve()}", f"--public-dir={pub.resolve()}",
         "--codec", "h264", "--crf", "19", "--pixel-format", "yuv420p", "--audio-codec", "aac",
         "--concurrency", "4", "--timeout=120000"],
        cwd=REPO / "remotion-composer", capture_output=True, text=True,
    )
    if r.returncode != 0:
        raise SystemExit(f"渲染失败\n{r.stderr[-2500:]}")
    print("  → 成片:", out)

    for it in cards:
        mid = round(it["start"] + it["dur"] / 2, 2)
        run("ffmpeg", "-y", "-loglevel", "error", "-ss", f"{mid}", "-i", str(out), "-frames:v", "1", str(PROJ / f"assets/qa_frames/card{it['id']}.png"))
    run("ffmpeg", "-y", "-loglevel", "error", "-ss", f"{outro_start + 1.2:.2f}", "-i", str(out), "-frames:v", "1", str(PROJ / "assets/qa_frames/outro.png"))

    shutil.rmtree(PROJ / "assets/segs", ignore_errors=True)
    broll_out.unlink(missing_ok=True)
    subprocess.run([sys.executable, str(REPO / "scripts/build_review_page.py"), PID], check=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
