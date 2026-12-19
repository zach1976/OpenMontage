#!/usr/bin/env python3
"""给已渲染好的泰语街采成片加片头旁白（用户 2026-12-08 指令）。

原始素材已清理，不能重走 Remotion，所以直接在成片前面拼一段：
受访者快切（第一刀从第 0 帧起）+ 中文旁白「在曼谷，问……」，旁白念完接原片。
声音与泰语品牌片尾一致：zh-CN-XiaoxiaoNeural +12%（edge-tts，免费）。

用法：python3 scripts/add_street_intro.py thai-street-01-money-lost [...]
输出：renders/<原名>_v<N+1>.mp4，并重建 review.html
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
VOICE, RATE = "zh-CN-XiaoxiaoNeural", "+12%"
PAD = 0.35

INTRO = {
    "thai-street-01-money-lost": "在曼谷，问为了赚钱，你失去了什么？",
    "thai-street-02-no-work-tomorrow": "在曼谷，问明天不用上班，你想干嘛？",
    "thai-street-03-guy-plus-points": "在曼谷，问女生，男生做什么最加分？",
    "thai-street-04-small-happiness": "在曼谷，问最近让你开心的小事是什么？",
    "thai-street-05-last-purchase": "在曼谷，问你最后一笔钱买了啥？",
    "thai-street-06-tourist-pet-peeves": "在曼谷，问泰国人最受不了游客做什么？",
    "thai-street-07-adult-breakdown": "在曼谷，问成年人最崩溃的瞬间是什么？",
    "thai-street-08-love-thailand": "在曼谷，问为什么不想离开泰国？",
    "thai-street-09-talk-to-younger-self": "在曼谷，问你想对十年前的自己说什么？",
    "thai-street-10-say-to-parents": "在曼谷，问你最想对爸妈说的话是什么？",
    "thai-street-11-stranger-kindness": "在曼谷，问陌生人为你做过最暖的事是什么？",
    "thai-street-12-heal-yourself": "在曼谷，问低谷期是怎么撑过来的？",
}


def run(*a: str) -> None:
    subprocess.run(list(a), check=True)


def dur(p: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True, check=True).stdout.strip())


def latest_render(proj: Path) -> tuple[Path, int]:
    best = None
    for p in proj.glob("renders/*_v*.mp4"):
        m = re.search(r"_v(\d+)\.mp4$", p.name)
        if m and (best is None or int(m.group(1)) > best[1]):
            best = (p, int(m.group(1)))
    if not best:
        raise SystemExit(f"{proj.name}: 没有成片")
    return best


def one(pid: str) -> Path:
    proj = REPO / "projects" / pid
    _, ver = latest_render(proj)
    src = next(proj.glob("renders/*_v1.mp4"))
    text = INTRO[pid]
    vdir = proj / "assets/voice"
    vdir.mkdir(parents=True, exist_ok=True)
    mp3 = vdir / "intro_zh.mp3"
    run("edge-tts", "--voice", VOICE, f"--rate={RATE}", "--text", text, "--write-media", str(mp3))
    sd = subprocess.run(["ffmpeg", "-i", str(mp3), "-af", "silencedetect=n=-40dB:d=0.3", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", sd)]
    speech_end = starts[-1] if starts and starts[-1] > 1.0 else dur(mp3)
    intro = round(speech_end + PAD, 2)

    out = src.with_name(re.sub(r"_v\d+\.mp4$", f"_v{ver + 1}.mp4", src.name))
    # 片头：受访者快切预告（用户 12-08：旁白时不要静置画面）。第一刀从第 0 帧起（封面不变），
    # 其余几刀均匀取自正片（去掉 5.6s 品牌片尾），静音，旁白盖在上面；之后接原片。
    total = dur(src)
    content = max(total - 5.6, 10.0)
    n = 6 if content > 25 else 4
    snip = intro / n
    ats = [0.0] + [content * (k + 0.5) / n for k in range(1, n)]
    parts = []
    for k, at in enumerate(ats):
        parts.append(f"[0:v]trim=start={at:.3f}:duration={snip:.3f},setpts=PTS-STARTPTS,fps=30,format=yuv420p,setsar=1[t{k}]")
    fc = ";".join(parts) + ";" + "".join(f"[t{k}]" for k in range(n)) + f"concat=n={n}:v=1:a=0[fv];" + (
        f"[1:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=duration={intro},volume=1.0[fa];"
        f"[0:v]fps=30,format=yuv420p,setsar=1[mv];"
        f"[0:a]aresample=48000,aformat=channel_layouts=stereo[ma];"
        f"[fv][fa][mv][ma]concat=n=2:v=1:a=1[v][a]"
    )
    run("ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-i", str(mp3), "-filter_complex", fc,
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out))
    # 审片页的旁白读 script.json：把片头一句补进去
    sj = proj / "artifacts/script.json"
    if sj.exists():
        import json
        d = json.loads(sj.read_text(encoding="utf-8"))
        secs = d.setdefault("sections", [])
        if not secs or secs[0].get("id") != "intro":
            secs.insert(0, {"id": "intro", "text": text})
            sj.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    subprocess.run([sys.executable, str(REPO / "scripts/build_review_page.py"), pid], capture_output=True)
    print(f"{pid}: +{intro}s → {out.name} ({dur(out):.1f}s)", flush=True)
    return out


if __name__ == "__main__":
    for pid in sys.argv[1:] or list(INTRO):
        one(pid)
