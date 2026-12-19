#!/usr/bin/env python3
"""Build, delogo (Doubao Seedance 2.0), htdemucs-denoise, Remotion-render (with 5.6s voiced Vietnamese Brand Outro),
QA-extract, and clean intermediate files for VS2 (viet-street-02-money-lost)."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PID = "viet-street-02-money-lost"
PROJ = REPO / "projects" / PID
ICON = REPO / "projects/_shared/viet_live/app_icon.png"
BGM = REPO / "remotion-composer/public/series/thai-1000-catchphrase-series-01-11/ep01/background.mp3"
BRAND_VOICE = REPO / "projects/_shared/brand_outro/viet1000_brand_outro.mp3"
FPS = 30
# Doubao Seedance 2.0 Fast 720x1280 top-left & bottom-right watermark delogo
DELOGO_DOUBAO = "delogo=x=20:y=25:w=235:h=72,delogo=x=495:y=1195:w=205:h=55"
OUTRO_DUR = 5.6
# 片头：定格第一帧 + 中文旁白「在胡志明问为了赚钱失去了什么」（用户 12-08 审片要求）
INTRO_TEXT = "在胡志明，问为了赚钱，失去了什么？"
INTRO_VOICE = ("zh-CN-XiaoxiaoNeural", "+14%")  # 用户 12-08：用片尾同一个声音
INTRO_PAD = 0.35
FREEZE_T = 0.75  # 封面定格帧：第一位受访者看镜头微笑的那一帧（用户 12-08：原第 0 帧神态不对）


def run(*args: str):
    subprocess.run(list(args), check=True)


def dur(p: Path) -> float:
    return float(
        subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    )


def speech_spans(parts: list[Path]) -> list[tuple[float, float]]:
    """每段 10s 里两位受访者各自开口/收口的时间（段内秒），缓存到 artifacts/speech_spans.json。"""
    cache = PROJ / "artifacts/speech_spans.json"
    if cache.exists():
        return [tuple(x) for x in json.loads(cache.read_text())]
    from faster_whisper import WhisperModel
    m = WhisperModel("small", device="cpu", compute_type="int8")
    out = []
    for p in parts:
        segs, _ = m.transcribe(str(p), language="vi", word_timestamps=True, vad_filter=True,
                               condition_on_previous_text=False)
        words = [w for sg in segs for w in (sg.words or [])]
        for lo, hi in ((0.0, 5.0), (5.0, 99.0)):
            ws = [w for w in words if lo <= (w.start + w.end) / 2 < hi]
            out.append((round(ws[0].start, 2), round(ws[-1].end, 2)) if ws else (lo + 0.2, min(hi, 10.0) - 0.4))
    cache.write_text(json.dumps(out))
    return out


def main() -> int:
    pub = PROJ / "composition/public"
    for d in ("artifacts", "assets/segs", "qa_frames", "renders",
              "composition/public/app", "composition/public/music", "composition/public/video", "composition/public/fonts"):
        (PROJ / d).mkdir(parents=True, exist_ok=True)

    p1 = PROJ / "assets/raw/part1.mp4"
    p2 = PROJ / "assets/raw/part2.mp4"
    p3 = PROJ / "assets/raw/part3.mp4"
    if not (p1.exists() and p2.exists() and p3.exists()):
        raise SystemExit("缺 VS2 part1/part2/part3.mp4")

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

    # 片头旁白 + 定格第一帧
    intro_mp3 = PROJ / "assets/voice/intro_zh.mp3"
    if not intro_mp3.exists():
        intro_mp3.parent.mkdir(parents=True, exist_ok=True)
        run("edge-tts", "--voice", INTRO_VOICE[0], f"--rate={INTRO_VOICE[1]}", "--text", INTRO_TEXT,
            "--write-media", str(intro_mp3))
    sd = subprocess.run(["ffmpeg", "-i", str(intro_mp3), "-af", "silencedetect=n=-40dB:d=0.3", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", sd)]
    speech_end = starts[-1] if starts and starts[-1] > 1.0 else dur(intro_mp3)
    intro = round(speech_end + INTRO_PAD, 2)
    shutil.copy2(intro_mp3, pub / "music/intro_zh.mp3")
    # 片头：6 位受访者快切预告（用户 12-08：旁白时不要静置画面），静音，旁白盖在上面。
    # 第一刀从 FREEZE_T（第一位看镜头微笑那一帧）开始 → 第 0 帧仍是那张封面。
    s0 = PROJ / "assets/segs/part0.mp4"
    snip = round(intro / 6, 3)
    picks = [(s1, FREEZE_T), (s1, 5.6), (s2, 0.8), (s2, 5.6), (s3, 0.8), (s3, 5.8)]
    snips = []
    for k, (src, at) in enumerate(picks):
        o = PROJ / f"assets/segs/teaser_{k}.mp4"
        run("ffmpeg", "-y", "-loglevel", "error", "-ss", f"{at}", "-i", str(src),
            "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
            "-map", "0:v", "-map", "1:a", "-t", f"{snip}", "-vf", f"fps={FPS}",
            "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k", str(o))
        snips.append(o)
    tl = PROJ / "assets/segs/teaser.txt"
    tl.write_text("".join(f"file '{o}'\n" for o in snips), encoding="utf-8")
    run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(tl), "-c", "copy", str(s0))
    intro = round(dur(s0), 3)

    d1 = dur(s1)
    d2 = dur(s2)
    d3_orig = dur(p3)
    lst = PROJ / "assets/segs/list.txt"
    lst.write_text(f"file '{s0}'\nfile '{s1}'\nfile '{s2}'\nfile '{s3}'\n", encoding="utf-8")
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
    spans = speech_spans([p1, p2, p3])
    o = intro
    t12 = round(o + d1 + d2, 3)
    outro_start = round(o + d1 + d2 + d3_orig, 3)
    windows = [
        (o, round(o + d1 / 2, 3)),
        (round(o + d1 / 2, 3), round(o + d1, 3)),
        (round(o + d1, 3), round(o + d1 + d2 / 2, 3)),
        (round(o + d1 + d2 / 2, 3), t12),
        (t12, round(t12 + d3_orig / 2, 3)),
        (round(t12 + d3_orig / 2, 3), outro_start),
    ]
    cards = []
    for c, (st, en) in zip(plan["cards"], windows):
        k = len(cards)
        part_off = [o, o + d1, o + d1 + d2][k // 2]
        a, b = spans[k]
        cards.append({**c, "start": st, "end": en, "dur": round(en - st, 3),
                      "sayStart": round(part_off + a, 3), "sayEnd": round(part_off + b, 3)})

    props = {
        "totalFrames": round(total * FPS),
        "broll": "video/broll.mp4",
        "bgm": {"src": "music/bgm.mp3", "gain": 0.05},
        "question_zh": plan["question_zh"],
        "question_vi": plan["question_vi"],
        "hook": {"start": 0.0, "dur": intro, "poster": plan["hook"]["poster"], "end": intro,
                 "voice": "music/intro_zh.mp3"},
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
        'import { VietStreetVS2 } from "./VietStreetVS2";\n'
        'registerRoot(() => (\n'
        '  <Composition id="VietStreetVS2" component={VietStreetVS2 as any} fps={30} width={1080} height={1920}\n'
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
            "sections": [{"id": "intro", "text": INTRO_TEXT}] + [{"id": f"vs{it['id']:02d}", "text": f"{it['role']}：{it['viet']}（{it['chinese']}）"} for it in cards]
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
    out_mp4 = PROJ / "renders" / f"viet_street_02_money_lost_v{max(vers, default=0) + 1}.mp4"
    run(
        "npx", "--prefix", str(REPO / "remotion-composer"), "remotion", "render",
        str(PROJ / "composition/index.tsx"), "VietStreetVS2", str(out_mp4),
        "--props", str(PROJ / "composition/props.json"),
        "--public-dir", str(pub),
        "--codec", "h264", "--crf", "18", "--pixel-format", "yuv420p", "--concurrency", "2", "--timeout", "300000",
    )
    print(f"  → 成片: {out_mp4}", flush=True)

    for name, ts in [("cover", 0.0)] + [(f"p{i+1}", (c["start"] + c["end"]) / 2) for i, c in enumerate(cards)] + [ ("outro", outro_start + 1.8)]:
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
