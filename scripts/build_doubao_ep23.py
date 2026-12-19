#!/usr/bin/env python3
"""Ep23 叠词（豆包单人口播 5×10s）：去水印 → htdemucs 降噪 → 末帧定格接品牌片尾 → Remotion 渲染 → QA 帧 → 审片页。
卡片时间窗写在 artifacts/windows.json（按 whisper large-v3-turbo 分段手定）。"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PID = "thai-1000-23-double"
OUTRO_MP3 = REPO / "projects/_shared/brand_outro/thai1000_brand_outro.mp3"
VER = (sys.argv[1] if len(sys.argv) > 1 else "v1")
PROJ = REPO / "projects" / PID
ICON = REPO / "projects/thai-1000-hfx-01-ao/composition/public/app/app_icon.png"
BGM = REPO / "remotion-composer/public/series/thai-1000-catchphrase-series-01-11/ep01/background.mp3"
FPS = 30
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
    pub = PROJ / "composition/public"
    for d in ("artifacts", "assets/segs", "qa_frames", "renders",
              "composition/public/app", "composition/public/music", "composition/public/video"):
        (PROJ / d).mkdir(parents=True, exist_ok=True)

    raw_clips = [PROJ / f"assets/raw/clip{i}.mp4" for i in (1, 2, 3, 4, 5)]
    for p in raw_clips:
        if not p.exists():
            raise SystemExit(f"缺素材：{p}")

    segs, durs = [], []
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

    raw_wav = PROJ / "assets/segs/raw_audio.wav"
    run("ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_concat), "-vn", "-ar", "44100", "-ac", "2", str(raw_wav))
    demucs_dir = PROJ / "assets/demucs"
    shutil.rmtree(demucs_dir, ignore_errors=True)
    print("→ htdemucs 人声分离降噪中...", flush=True)
    run(sys.executable, "-m", "demucs", "-n", "htdemucs", "--two-stems=vocals", "-o", str(demucs_dir), str(raw_wav))
    vocals = demucs_dir / "htdemucs/raw_audio/vocals.wav"
    no_vocals = demucs_dir / "htdemucs/raw_audio/no_vocals.wav"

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
    # 字体：M1/M2/Ep13 漏拷导致系统字体兜底
    shutil.rmtree(pub / "fonts", ignore_errors=True)
    shutil.copytree(REPO / "projects/_shared/fonts", pub / "fonts")
    shutil.copy2(REPO / "projects/_shared/CjkFonts.tsx", PROJ / "composition/CjkFonts.tsx")
    run(
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(BGM), "-t", f"{total + 0.5:.2f}",
        "-af", f"loudnorm=I=-14:TP=-2,afade=t=in:d=0.4,afade=t=out:st={total - 1.8:.2f}:d=1.8",
        "-ar", "44100", "-b:a", "192k", str(pub / "music/bgm.mp3"),
    )

    seed = json.loads((PROJ / "script_seed.json").read_text(encoding="utf-8"))
    win = json.loads((PROJ / "artifacts/windows.json").read_text(encoding="utf-8"))
    starts = [0.0]
    for d in durs: starts.append(starts[-1] + d)
    outro_start = total
    outro_len = dur(OUTRO_MP3) + 0.6
    shutil.copy2(OUTRO_MP3, pub / "music/outro.mp3")
    # 末帧定格盖品牌片尾
    ext = PROJ / "assets/segs/broll_ext.mp4"
    run("ffmpeg", "-y", "-loglevel", "error", "-i", str(broll_out), "-vf", f"tpad=stop_mode=clone:stop_duration={outro_len:.2f}",
        "-af", f"apad=pad_dur={outro_len:.2f}", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", str(ext))
    shutil.move(ext, broll_out)
    total = outro_start + outro_len
    cards = []
    for c, w in zip(seed["cards"], win["cards"]):
        off = starts[w["clip"] - 1]
        cards.append({**c, "base": w["base"], "head": w.get("head"), "dur": round(w["end"] - w["start"], 3),
                      "start": round(off + w["start"], 3), "end": round(off + w["end"], 3),
                      "th": [round(off + w["th"][0], 3), round(off + w["th"][1], 3)],
                      "zh": [round(off + w["zh"][0], 3), round(off + w["zh"][1], 3)]})
    props = {
        "totalFrames": round(total * FPS),
        "broll": "video/broll.mp4",
        "bgm": {"src": "music/bgm.mp3", "gain": 0.035},
        "outroAudio": "music/outro.mp3",
        "hook": {"start": 0.0, "dur": win["hook_end"], "t1": "泰国人说话", "t2": "爱叠着说", "end": win["hook_end"]},
        "cards": cards,
        "outro": {"start": round(outro_start, 3), "dur": round(outro_len, 3), "line1": "泰语千词", "line2": "在泰国生活够用了"},
    }
    plan = {"title": seed["title"], "series": seed["series"]}
    (PROJ / "composition/props.json").write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    (PROJ / "composition/index.tsx").write_text(
        'import { Composition, registerRoot } from "remotion";\n'
        'import { DoubaoDouble } from "./DoubaoDouble";\n'
        'registerRoot(() => (\n'
        '  <Composition id="DoubaoDouble" component={DoubaoDouble as any} fps={30} width={1080} height={1920}\n'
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
    (PROJ / "artifacts/script.json").write_text(json.dumps({
        "version": "1.0", "project_id": PID,
        "sections": [{"id": "hook", "text": "泰国人说话特别爱叠词，听着超可爱！"}]
                    + [{"id": f"c{c['id']:02d}", "text": f"{c['thai']}：{c['chinese']}"} for c in cards]
                    + [{"id": "outro", "text": "单词叠着说，语气一下就软了。泰语千词，在泰国生活够用了。"}],
        "metadata": {"series": plan["series"], "title": plan["title"]},
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    chk = subprocess.run([sys.executable, str(REPO / "scripts/check_screen_text.py"), PID], capture_output=True, text=True)
    print(chk.stdout.strip())
    if chk.returncode != 0:
        raise SystemExit(chk.stderr or "check_screen_text failed")

    out_mp4 = PROJ / f"renders/thai_1000_23_double_{VER}.mp4"
    run(
        "npx", "--prefix", str(REPO / "remotion-composer"), "remotion", "render",
        str(PROJ / "composition/index.tsx"), "DoubaoDouble", str(out_mp4),
        "--props", str(PROJ / "composition/props.json"),
        "--public-dir", str(pub),
        "--codec", "h264", "--crf", "18", "--pixel-format", "yuv420p", "--concurrency", "4",
    )
    print(f"  → 成片: {out_mp4}", flush=True)

    for name, ts in [("cover", 0.0)] + [(f"card{c['id']}", c["zh"][0] + 0.4) for c in cards] + [("outro", outro_start + 1.5)]:
        run("ffmpeg", "-y", "-loglevel", "error", "-ss", str(ts), "-i", str(out_mp4), "-vframes", "1", str(PROJ / f"qa_frames/{name}.jpg"))
    shutil.copy2(PROJ / "qa_frames/cover.jpg", PROJ / "artifacts/_poster.jpg")

    run(sys.executable, str(REPO / "scripts/build_review_page.py"), PID)

    # Clean intermediate files immediately to save disk
    shutil.rmtree(PROJ / "assets/segs", ignore_errors=True)
    shutil.rmtree(PROJ / "assets/demucs", ignore_errors=True)
    broll_out.unlink(missing_ok=True)
    shutil.rmtree(pub / "fonts", ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
