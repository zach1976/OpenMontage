"""街采片共用的三件事（用户 2026-12-08 审片定的标准，见 memory feedback-street-interview-intro）。

1. intro_montage：片头 = 受访者快切预告（静音）+ 中文旁白「在曼谷，问……」，不用静止画面；
   第一刀从 COVER_T（挑过神态的那一帧）开始，第 0 帧即封面。
2. speech_spans：用 faster-whisper 测每张卡对应受访者的开口/收口时间（段内秒），用于逐词跟读高亮。
3. thai_tokens：泰语分词（pythainlp），供组件逐词高亮；配音不受影响。
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

INTRO_VOICE_TH = ("zh-CN-XiaoxiaoNeural", "+12%")  # 与泰语品牌片尾同一个声音
INTRO_PAD = 0.35


def _run(*a: str) -> None:
    subprocess.run(list(a), check=True)


def _dur(p: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True, check=True).stdout.strip())


def intro_montage(proj: Path, pub: Path, segs: list[Path], picks: list[tuple[int, float]], text: str,
                  fps: int = 30, voice: tuple[str, str] = INTRO_VOICE_TH) -> tuple[Path, float]:
    """segs：已去水印、1080x1920 的各段；picks：[(段序号, 段内秒), ...]，第一个是封面帧。
    返回 (片头 mp4, 片头时长)。旁白 mp3 拷到 pub/music/intro_zh.mp3，由组件在 0s 播放。"""
    mp3 = proj / "assets/voice/intro_zh.mp3"
    mp3.parent.mkdir(parents=True, exist_ok=True)
    meta = proj / "assets/voice/intro_zh.json"
    want = {"text": text, "voice": voice[0], "rate": voice[1]}
    if not (mp3.exists() and meta.exists() and json.loads(meta.read_text()) == want):
        _run("edge-tts", "--voice", voice[0], f"--rate={voice[1]}", "--text", text, "--write-media", str(mp3))
        meta.write_text(json.dumps(want, ensure_ascii=False))
    sd = subprocess.run(["ffmpeg", "-i", str(mp3), "-af", "silencedetect=n=-40dB:d=0.3", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", sd)]
    speech_end = starts[-1] if starts and starts[-1] > 1.0 else _dur(mp3)
    intro = round(speech_end + INTRO_PAD, 2)
    (pub / "music").mkdir(parents=True, exist_ok=True)
    shutil.copy2(mp3, pub / "music/intro_zh.mp3")

    snip = round(intro / len(picks), 3)
    parts = []
    for k, (si, at) in enumerate(picks):
        o = proj / f"assets/segs/teaser_{k}.mp4"
        _run("ffmpeg", "-y", "-loglevel", "error", "-ss", f"{at}", "-i", str(segs[si]),
             "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
             "-map", "0:v", "-map", "1:a", "-t", f"{snip}", "-vf", f"fps={fps}",
             "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k", str(o))
        parts.append(o)
    lst = proj / "assets/segs/teaser.txt"
    lst.write_text("".join(f"file '{o}'\n" for o in parts), encoding="utf-8")
    s0 = proj / "assets/segs/part0.mp4"
    _run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(s0))
    return s0, round(_dur(s0), 3)


def speech_spans(proj: Path, raws: list[Path], windows: list[tuple[int, float, float]], lang: str = "th") -> list[tuple[float, float]]:
    """windows：每张卡 (段序号, 段内起, 段内止)。返回每张卡受访者开口/收口（段内秒），缓存 artifacts/speech_spans.json。"""
    cache = proj / "artifacts/speech_spans.json"
    key = [list(w) for w in windows]
    if cache.exists():
        d = json.loads(cache.read_text())
        if isinstance(d, dict) and d.get("windows") == key:
            return [tuple(x) for x in d["spans"]]
    from types import SimpleNamespace as NS
    words_by_part = {}
    try:
        from faster_whisper import WhisperModel
        m = WhisperModel("small", device="cpu", compute_type="int8")
        for si in sorted({w[0] for w in windows}):
            segs, _ = m.transcribe(str(raws[si]), language=lang, word_timestamps=True, vad_filter=True,
                                   condition_on_previous_text=False)
            words_by_part[si] = [w for sg in segs for w in (sg.words or [])]
    except Exception as e:
        # huggingface.co 不通、faster-whisper 模型没缓存时，退回本地 ~/.cache/whisper/small.pt（openai-whisper）
        print(f"faster-whisper 不可用（{type(e).__name__}），改用 openai-whisper small", flush=True)
        import whisper
        m = whisper.load_model("small")
        for si in sorted({w[0] for w in windows}):
            r = m.transcribe(str(raws[si]), language=lang, word_timestamps=True,
                             condition_on_previous_text=False, fp16=False)
            words_by_part[si] = [NS(start=w["start"], end=w["end"]) for sg in r["segments"] for w in sg.get("words", [])]
    out = []
    for si, lo, hi in windows:
        ws = [w for w in words_by_part[si] if lo <= (w.start + w.end) / 2 < hi]
        if ws:
            out.append((round(max(ws[0].start, lo), 2), round(min(ws[-1].end, hi), 2)))
        else:
            out.append((round(lo + 0.25, 2), round(hi - 0.4, 2)))
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"windows": key, "spans": out}, ensure_ascii=False))
    return out


def thai_tokens(text: str, keep: list[str] | None = None) -> list[str]:
    """泰语分词；空格并到前一个词上，保证 "".join(tokens) == text。
    keep：必须切成整块的词（如这张卡的核心词）。pythainlp 默认会把 ขอบคุณพ่อ 切成 ขอบ|คุณพ่อ，
    核心词就被劈开了，所以先在原文里按 keep 切段，段内再分词。"""
    from pythainlp.tokenize import word_tokenize
    keep = [k for k in (keep or []) if k and k in text]
    pieces = [text]
    for k in keep:
        nxt = []
        for pc in pieces:
            if isinstance(pc, tuple) or k not in pc:
                nxt.append(pc); continue
            a = pc.index(k)
            nxt += [x for x in (pc[:a], (k,), pc[a + len(k):]) if x]
        pieces = nxt
    raw: list[str] = []
    for pc in pieces:
        raw += [pc[0]] if isinstance(pc, tuple) else word_tokenize(pc, keep_whitespace=True)
    toks: list[str] = []
    for t in raw:
        if t.isspace() and toks:
            toks[-1] += t
        else:
            toks.append(t)
    assert "".join(toks) == text, (toks, text)
    return toks


def core_span(tokens: list[str], keyword: str) -> list[int]:
    """keyword 覆盖到的 token 下标 [起, 止)；找不到返回 [-1, -1]。"""
    text = "".join(tokens)
    i = text.find(keyword) if keyword else -1
    if i < 0 and keyword:
        # 关键词不是原句的连续子串（如 เงินไม่เหลือเลย vs เงินก็ไม่เหลือเลย）：退到最长公共片段（≥3 字）
        best = ""
        for a in range(len(keyword)):
            for b in range(len(keyword), a + max(2, len(best)), -1):
                if keyword[a:b] in text and b - a > len(best):
                    best = keyword[a:b]
                    break
        if len(best) >= 3:
            keyword, i = best, text.find(best)
    if i < 0:
        return [-1, -1]
    pos, a, b = 0, -1, -1
    for k, t in enumerate(tokens):
        if a < 0 and pos + len(t) > i:
            a = k
        if pos < i + len(keyword):
            b = k + 1
        pos += len(t)
    return [a, b]
