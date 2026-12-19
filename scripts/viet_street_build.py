#!/usr/bin/env python3
"""越南语街采（3×10s 豆包素材）通用构建：去水印 → 片头中文旁白 + 6 人快切预告 → htdemucs 降噪
→ Remotion 渲染 → QA 抽帧 → 审片页 → 清理中间件。

流程照搬 build_viet_street_vs2.py（VS2 那份不动），差别只有两处：
- 参数化（PID / 旁白 / 定格帧 / 组件名），供 build_viet_street_vs3.py、vs4.py 调用；
- speech_spans 用 openai-whisper（本地 ~/.cache/whisper/small.pt）：huggingface.co 不通，
  faster-whisper 的模型下不来。
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ICON = REPO / "projects/_shared/viet_live/app_icon.png"
BGM = REPO / "remotion-composer/public/series/thai-1000-catchphrase-series-01-11/ep01/background.mp3"
BRAND_VOICE = REPO / "projects/_shared/brand_outro/viet1000_brand_outro.mp3"
FPS = 30
# 豆包 Seedance 720x1280：左上「AI生成」+ 右下「豆包AI生成」
DELOGO_DOUBAO = "delogo=x=20:y=25:w=235:h=72,delogo=x=495:y=1195:w=205:h=55"
OUTRO_DUR = 5.6
# 每位受访者说完，在他这一镜最后一帧定格这么久再切下一位（用户 12-10 打回：停顿太短看不清）
HOLD = 1.5
HOLD_FADE = 0.3  # 定格前把同期声淡出，定格期间静音（垫乐照常）
INTRO_VOICE = ("zh-CN-XiaoxiaoNeural", "+14%")  # 与 VS2 片头/片尾同一个声音
INTRO_PAD = 0.35


@dataclass
class Cfg:
    pid: str
    slug: str
    comp: str            # Remotion 组件 / Composition id
    intro_text: str
    freeze_t: float      # 封面定格帧（part1 段内秒）


def run(*args: str):
    subprocess.run(list(args), check=True)


def dur(p: Path) -> float:
    return float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
        capture_output=True, text=True, check=True).stdout.strip())


def shot_cut(p: Path) -> float:
    """豆包这批素材的切镜**不在 5.0s**（实测 2.9–6.8s 不等），按画面突变找真正的切点。
    VS2 那份按 5.0 均分，用在这里会让卡片在第一个人还没说完时就换掉。"""
    info = subprocess.run(["ffmpeg", "-i", str(p), "-vf", "select='gt(scene,0.3)',showinfo", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    ts = [float(x) for x in re.findall(r"pts_time:([\d.]+)", info) if 1.0 < float(x) < 9.0]
    return min(ts, key=lambda t: abs(t - 5.0)) if ts else 5.0


def _vocal_db(vocals: Path) -> "list[float]":
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(vocals), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.int16).astype(float)
    return [float(20 * np.log10(np.sqrt(np.mean(a[i:i + 800] ** 2)) + 1)) for i in range(0, len(a) - 800, 800)]


def speech_spans(proj: Path, parts: list[Path], vocals: Path, tmap,
                 cuts: list[float]) -> list[tuple[float, float]]:
    """每位受访者开口/收口（段内秒），缓存 artifacts/speech_spans.json。

    主判据是 demucs 人声轨的能量（0.1s 一格，>57dB 且连续 ≥0.4s 才算开口）：
    openai-whisper 的词时间戳在长静音后会漂 —— VS4 part1 它把开口标在 3.7s，人声轨实测 4.2s；
    还爱把首词钉在 0.0。人声轨找不到时才退回 whisper（本地 ~/.cache/whisper/small.pt；
    faster-whisper 因 huggingface.co 不通不可用）。"""
    cache = proj / "artifacts/speech_spans.json"
    key = [round(c, 3) for c in cuts]
    if cache.exists():
        d = json.loads(cache.read_text())
        if isinstance(d, dict) and d.get("cuts") == key:
            return [tuple(x) for x in d["spans"]]
    db = _vocal_db(vocals)
    out, src = [], []
    whisper_words: dict[int, list] = {}
    for k, (p, cut) in enumerate(zip(parts, cuts)):
        for lo, hi in ((0.0, cut), (cut, 10.08)):
            # tmap(k, 段内秒) → 拼接后整片里的秒（人声轨的时间轴）
            i0 = int(tmap(k, lo) * 10)
            i1 = i0 + int((hi - lo) * 10)
            hot = [db[i] > 57 if i < len(db) else False for i in range(i0, i1)]
            runs, st = [], None
            for j, h in enumerate(hot + [False]):
                if h and st is None:
                    st = j
                elif not h and st is not None:
                    if j - st >= 4:
                        runs.append((st, j))
                    st = None
            if runs:
                out.append((round(lo + runs[0][0] / 10, 2), round(min(hi, lo + runs[-1][1] / 10), 2)))
                src.append("vocals")
                continue
            if k not in whisper_words:
                import whisper
                m = whisper.load_model("small")
                r = m.transcribe(str(p), language="vi", word_timestamps=True, fp16=False,
                                 condition_on_previous_text=False)
                whisper_words[k] = [w for sg in r["segments"] for w in sg.get("words", [])]
            ws = [w for w in whisper_words[k] if lo <= (w["start"] + w["end"]) / 2 < hi]
            out.append((round(max(ws[0]["start"], lo), 2), round(min(ws[-1]["end"], hi), 2))
                       if ws else (round(lo + 0.25, 2), round(hi - 0.4, 2)))
            src.append("whisper" if ws else "guess")
    cache.write_text(json.dumps({"cuts": key, "spans": out, "source": src}, ensure_ascii=False))
    return out


def build(cfg: Cfg, render: bool = True, keep: bool = False) -> Path | None:
    """keep=True：不清中间件（反复调版式时用，免得每次重跑 demucs）；最后一版不带 keep 跑一次。"""
    proj = REPO / "projects" / cfg.pid
    pub = proj / "composition/public"
    for d in ("artifacts", "assets/segs", "qa_frames", "renders",
              "composition/public/app", "composition/public/music", "composition/public/video", "composition/public/fonts"):
        (proj / d).mkdir(parents=True, exist_ok=True)

    p1, p2, p3 = (proj / f"assets/raw/part{i}.mp4" for i in (1, 2, 3))
    if not (p1.exists() and p2.exists() and p3.exists()):
        raise SystemExit(f"缺 {cfg.pid} part1/part2/part3.mp4")

    # 先把三段整段去水印、拉到 1080x1920（片头预告从这里取），再按真实切镜点拆成 6 个单人镜头
    s1, s2, s3 = (proj / f"assets/segs/part{i}.mp4" for i in (1, 2, 3))
    for src, dst in ((p1, s1), (p2, s2), (p3, s3)):
        run("ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
            "-vf", f"{DELOGO_DOUBAO},scale=1080:1920:flags=lanczos,fps={FPS}",
            "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k", str(dst))

    # 片头旁白
    intro_mp3 = proj / "assets/voice/intro_zh.mp3"
    if not intro_mp3.exists():
        intro_mp3.parent.mkdir(parents=True, exist_ok=True)
        run("edge-tts", "--voice", INTRO_VOICE[0], f"--rate={INTRO_VOICE[1]}", "--text", cfg.intro_text,
            "--write-media", str(intro_mp3))
    sd = subprocess.run(["ffmpeg", "-i", str(intro_mp3), "-af", "silencedetect=n=-40dB:d=0.3", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", sd)]
    speech_end = starts[-1] if starts and starts[-1] > 1.0 else dur(intro_mp3)
    intro = round(speech_end + INTRO_PAD, 2)
    shutil.copy2(intro_mp3, pub / "music/intro_zh.mp3")

    # 片头：6 位受访者快切预告（静音，旁白盖在上面）；第一刀从定格帧开始 → 第 0 帧就是封面
    s0 = proj / "assets/segs/part0.mp4"
    snip = round(intro / 6, 3)
    cuts = [shot_cut(p) for p in (p1, p2, p3)]
    print(f"  切镜点（段内秒）: {cuts}", flush=True)
    picks = [(s1, cfg.freeze_t), (s1, cuts[0] + 0.7), (s2, min(0.8, cuts[1] - 0.8)), (s2, cuts[1] + 0.7),
             (s3, min(0.8, cuts[2] - 0.8)), (s3, cuts[2] + 0.7)]
    snips = []
    for k, (src, at) in enumerate(picks):
        o = proj / f"assets/segs/teaser_{k}.mp4"
        run("ffmpeg", "-y", "-loglevel", "error", "-ss", f"{at}", "-i", str(src),
            "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
            "-map", "0:v", "-map", "1:a", "-t", f"{snip}", "-vf", f"fps={FPS}",
            "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k", str(o))
        snips.append(o)
    tl = proj / "assets/segs/teaser.txt"
    tl.write_text("".join(f"file '{o}'\n" for o in snips), encoding="utf-8")
    run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(tl), "-c", "copy", str(s0))
    intro = round(dur(s0), 3)

    # 6 个单人镜头：[段内 lo, hi) + 最后一帧定格 HOLD 秒（最后一位再接片尾 OUTRO_DUR）
    shots, shot_meta = [], []
    for k, seg in enumerate((s1, s2, s3)):
        sd_ = dur(seg)
        # 第一位收在切点前 0.05s：24→30fps 重采样后，切点那一帧会被复制到前一格，
        # 不让开就会定格在下一位受访者的脸上（VS3 r2 第 3 张卡踩过）
        for j, (lo, hi) in enumerate(((0.0, cuts[k] - 0.05), (cuts[k] + 0.02, sd_))):
            last = k == 2 and j == 1
            pad = HOLD + (OUTRO_DUR if last else 0.0)
            ln = hi - lo
            o_ = proj / f"assets/segs/shot_{k}{j}.mp4"
            run("ffmpeg", "-y", "-loglevel", "error", "-i", str(seg),
                "-vf", f"trim=start={lo}:end={hi},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={pad}",
                "-af", f"atrim=start={lo}:end={hi},asetpts=PTS-STARTPTS,"
                       f"afade=t=out:st={max(0.0, ln - HOLD_FADE):.3f}:d={HOLD_FADE},apad=pad_dur={pad}",
                "-t", f"{ln + pad:.3f}",
                "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k", str(o_))
            shots.append(o_)
            shot_meta.append((k, lo, hi))
    lst = proj / "assets/segs/list.txt"
    lst.write_text(f"file '{s0}'\n" + "".join(f"file '{x}'\n" for x in shots), encoding="utf-8")
    raw_concat = proj / "assets/segs/concat_raw.mp4"
    run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(raw_concat))
    total = dur(raw_concat)
    shot_start, acc = [], intro
    for x in shots:
        shot_start.append(round(acc, 3))
        acc += dur(x)

    raw_wav = proj / "assets/segs/raw_audio.wav"
    run("ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_concat), "-vn", "-ar", "44100", "-ac", "2", str(raw_wav))
    demucs_dir = proj / "assets/demucs_hold"  # 带定格的新时间轴；别复用旧 assets/demucs
    vocals = demucs_dir / "htdemucs/raw_audio/vocals.wav"
    no_vocals = demucs_dir / "htdemucs/raw_audio/no_vocals.wav"
    if not (vocals.exists() and no_vocals.exists()):
        print("→ htdemucs 人声分离降噪中...", flush=True)
        run(sys.executable, "-m", "demucs", "-n", "htdemucs", "--two-stems=vocals", "-o", str(demucs_dir), str(raw_wav))

    broll_out = pub / "video/broll.mp4"
    run("ffmpeg", "-y", "-loglevel", "error",
        "-i", str(raw_concat), "-i", str(vocals), "-i", str(no_vocals),
        "-filter_complex",
        "[1:a]highpass=f=90,afftdn=nf=-28:nr=6[v];[2:a]volume=0.14[bg];[v][bg]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=9[a]",
        "-map", "0:v", "-map", "[a]",
        "-c:v", "copy", "-c:a", "aac", "-ar", "44100", "-b:a", "192k", "-shortest", str(broll_out))

    shutil.copy2(ICON, pub / "app/app_icon.png")
    shutil.copy2(BRAND_VOICE, pub / "music/brand_outro.mp3")
    shutil.copy2(REPO / "projects/_shared/CjkFonts.tsx", proj / "composition/CjkFonts.tsx")
    shutil.copy2(REPO / "projects/_shared/VietLiveFonts.tsx", proj / "composition/VietLiveFonts.tsx")
    for f in (REPO / "projects/_shared/fonts").glob("*.woff2"):
        shutil.copy2(f, pub / "fonts" / f.name)
    for f in (REPO / "projects/_shared/viet_live/fonts").glob("*.ttf"):
        shutil.copy2(f, pub / "fonts" / f.name)

    run("ffmpeg", "-y", "-loglevel", "error", "-i", str(BGM), "-t", f"{total + 0.5:.2f}",
        "-af", f"loudnorm=I=-14:TP=-2,afade=t=in:d=0.4,afade=t=out:st={total - 1.5:.2f}:d=1.5",
        "-ar", "44100", "-b:a", "192k", str(pub / "music/bgm.mp3"))

    plan = json.loads((proj / "script_plan.json").read_text(encoding="utf-8"))
    def tmap(k: int, t: float) -> float:
        i = 2 * k + (1 if t >= cuts[k] else 0)
        return shot_start[i] + (t - shot_meta[i][1])

    spans = speech_spans(proj, [p1, p2, p3], vocals, tmap, cuts)
    outro_start = round(shot_start[5] + (shot_meta[5][2] - shot_meta[5][1]) + HOLD, 3)
    cards = []
    for i, c in enumerate(plan["cards"]):
        k, lo, hi = shot_meta[i]
        st = shot_start[i]
        en = round(st + (hi - lo) + HOLD, 3)  # 卡片一直留到定格结束
        sa, sb = spans[i]
        cards.append({**c, "start": st, "end": en, "dur": round(en - st, 3), "holdFrom": round(st + hi - lo, 3),
                      "sayStart": round(st + sa - lo, 3), "sayEnd": round(st + sb - lo, 3)})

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
            "start": outro_start, "dur": round(total - outro_start, 3),
            "line1": plan["outro"]["line1"], "line2": plan["outro"]["line2"],
            "tagline": plan["outro"]["tagline"], "voice": "music/brand_outro.mp3",
        },
    }
    (proj / "composition/props.json").write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    (proj / "composition/index.tsx").write_text(
        'import { Composition, registerRoot } from "remotion";\n'
        f'import {{ {cfg.comp} }} from "./{cfg.comp}";\n'
        'registerRoot(() => (\n'
        f'  <Composition id="{cfg.comp}" component={{{cfg.comp} as any}} fps={{30}} width={{1080}} height={{1920}}\n'
        '    durationInFrames={30} defaultProps={{} as any}\n'
        '    calculateMetadata={({ props }: any) => ({ durationInFrames: props.totalFrames || 30, fps: 30 })} />\n'
        '));\n', encoding="utf-8")
    (proj / "project.json").write_text(json.dumps(
        {"version": "1.0", "project_id": cfg.pid, "title": plan["title"], "pipeline_type": "video-edit"},
        ensure_ascii=False, indent=2), encoding="utf-8")
    (proj / "artifacts/script.json").write_text(json.dumps({
        "version": "1.0", "project_id": cfg.pid,
        "sections": [{"id": "intro", "text": cfg.intro_text}]
                    + [{"id": f"vs{it['id']:02d}", "text": f"{it['role']}：{it['viet']}（{it['chinese']}）"} for it in cards]
                    + [{"id": "outro", "text": plan["outro"]["narration_zh"]}],
        "metadata": {"series": plan["series"], "title": plan["title"]},
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    chk = subprocess.run([sys.executable, str(REPO / "scripts/check_screen_text.py"), cfg.pid], capture_output=True, text=True)
    print(chk.stdout.strip())
    if chk.returncode != 0:
        raise SystemExit(chk.stderr or "check_screen_text failed")
    if not render:
        return None

    vers = [int(m.group(1)) for p in proj.glob("renders/*_v*.mp4") if (m := re.search(r"_v(\d+)\.mp4$", p.name))]
    out_mp4 = proj / "renders" / f"{cfg.slug}_v{max(vers, default=0) + 1}.mp4"
    run("npx", "--prefix", str(REPO / "remotion-composer"), "remotion", "render",
        str(proj / "composition/index.tsx"), cfg.comp, str(out_mp4),
        "--props", str(proj / "composition/props.json"),
        "--public-dir", str(pub),
        "--codec", "h264", "--crf", "18", "--pixel-format", "yuv420p", "--concurrency", "2", "--timeout", "300000")
    print(f"  → 成片: {out_mp4}", flush=True)

    qa = [("cover", 0.0)] + [(f"p{i+1}", (c["sayStart"] + c["sayEnd"]) / 2) for i, c in enumerate(cards)] \
        + [(f"p{i+1}_hold", c["holdFrom"] + 0.8) for i, c in enumerate(cards)] + [("outro", outro_start + 1.8)]
    for name, ts in qa:
        run("ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ts:.2f}", "-i", str(out_mp4), "-vframes", "1",
            str(proj / f"qa_frames/{name}.jpg"))
    shutil.copy2(proj / "qa_frames/cover.jpg", proj / "artifacts/_poster.jpg")

    run(sys.executable, str(REPO / "scripts/build_review_page.py"), cfg.pid)

    if keep:
        return out_mp4
    shutil.rmtree(proj / "assets/segs", ignore_errors=True)
    shutil.rmtree(proj / "assets/demucs_hold", ignore_errors=True)
    broll_out.unlink(missing_ok=True)
    shutil.rmtree(pub / "fonts", ignore_errors=True)
    return out_mp4
