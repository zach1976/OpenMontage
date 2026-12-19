#!/usr/bin/env python3
"""v3 合成与渲染：全片零外挂 TTS，100% Google Flow 原生中泰双语口型人声直出。

素材映射（共 6 段独立 9:16 原声镜头，总时长约 48s）：
  0. v3_00_hook.mp4                 — 钩子（封面大字前 2.8s 展示后渐隐，女生亲口说中文钩子）
  1. test_01_bilingual_mankhiao.mp4 — 词 1：น่าหมั่นเขี้ยว
  2. v3_02_taailaew.mp4             — 词 2：ตายแล้ว น่ารักจัง
  3. v3_03_baa.mp4                  — 词 3：บ้าเอ๊ย
  4. v3_04_aitaao.mp4               — 词 4：ไอ้ต้าว
  5. v3_05_outro.mp4                — 片尾（女生亲口说「泰语千词，在泰国生活够用了！」）

用法：
    python3 scripts/build_flow_mankhiao_v3.py --render
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PID = "thai-1000-flow-01-mankhiao"
PROJ = REPO / "projects" / PID
PLAN = PROJ / "script_plan.json"
CLIPS_DIR = PROJ / "assets/flow_clips"
ICON = REPO / "projects/thai-1000-hfx-01-ao/composition/public/app/app_icon.png"
BGM = REPO / "remotion-composer/public/series/thai-1000-catchphrase-series-01-11/ep01/background.mp3"
FPS = 30

CLIP_ORDER = [
    ("hook", CLIPS_DIR / "v3_00_hook.mp4"),
    ("c1", CLIPS_DIR / "test_01_bilingual_mankhiao.mp4"),
    ("c2", CLIPS_DIR / "v3_02_taailaew.mp4"),
    ("c3", CLIPS_DIR / "v3_03_baa.mp4"),
    ("c4", CLIPS_DIR / "v3_04_aitaao.mp4"),
    ("outro", CLIPS_DIR / "v3_05_outro.mp4"),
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


def prep_clip(src: Path, out: Path) -> float:
    """统一 1080×1920 30fps，原生人声归一到 -16 LUFS，保留完整自然表演。"""
    out.parent.mkdir(parents=True, exist_ok=True)
    run(
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
        "-vf", f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps={FPS}",
        "-af", "aresample=44100,loudnorm=I=-16:TP=-1.5:LRA=8",
        "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", str(out),
    )
    return dur(out)


def main() -> int:
    do_render = "--render" in sys.argv
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    pub = PROJ / "composition/public"
    for d in ("assets/segs_v3", "renders", "composition/public/video", "composition/public/app",
              "composition/public/music", "composition/public/fonts"):
        (PROJ / d).mkdir(parents=True, exist_ok=True)

    missing = [str(p.name) for _, p in CLIP_ORDER if not p.exists()]
    if missing:
        raise SystemExit(f"缺少 v3 原声镜头：{', '.join(missing)}")

    # 1. 逐段统一分辨率与人声响度并无缝拼接
    parts, durs = [], {}
    for idx, (key, src) in enumerate(CLIP_ORDER):
        seg_out = PROJ / f"assets/segs_v3/v3_{idx:02d}_{key}.mp4"
        durs[key] = prep_clip(src, seg_out)
        parts.append(seg_out)

    list_txt = PROJ / "assets/segs_v3/list.txt"
    list_txt.write_text("".join(f"file '{p}'\n" for p in parts), encoding="utf-8")
    broll_out = pub / "video/broll_v3.mp4"
    run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(list_txt), "-c", "copy", str(broll_out))

    # 2. 按各段真实时长排时间轴（0 外挂 TTS）
    t = 0.0
    hook_dur = durs["hook"]
    # 封面大字保持前 2.8s，随后淡出让观众看清女生演绎钩子
    hook_poster_end = round(min(3.0, hook_dur * 0.42), 3)
    t += hook_dur

    cards = []
    for idx, c in enumerate(plan["cards"], 1):
        key = f"c{idx}"
        cd = durs[key]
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
            "thSrc": "",
            "zhSrc": "",
        })
        t += cd

    outro_start = round(t, 3)
    total = round(t + durs["outro"], 3)

    if ICON.exists():
        shutil.copy2(ICON, pub / "app/app_icon.png")
    if BGM.exists():
        shutil.copy2(BGM, pub / "music/bgm.mp3")
    shutil.copy2(REPO / "projects/_shared/CjkFonts.tsx", PROJ / "composition/CjkFonts.tsx")
    for f in json.loads((REPO / "projects/_shared/fonts/cjk_faces.json").read_text()):
        shutil.copy2(REPO / "projects/_shared/fonts" / f["file"], pub / "fonts" / f["file"])

    review = (
        [{"id": "hook", "label": "钩子", "thai": "", "start": 0, "end": round(hook_dur, 3),
          "title": plan["title"], "sub": "", "text": plan["hook"]["narration_zh"], "credit": "Google Flow 原生人声"}]
        + [{"id": f"c{it['id']:02d}", "label": f"{it['id']}/{len(cards)}", "thai": it["thai"],
            "start": it["start"], "end": it["end"], "title": it["chinese"], "sub": it["homophone"],
            "text": f"{it['thai']} → {it['chinese']}", "credit": "Google Flow 双语原声口型"} for it in cards]
        + [{"id": "outro", "label": "片尾", "thai": "", "start": outro_start, "end": total,
            "title": "泰语千词", "sub": "", "text": plan["outro"]["narration_zh"], "credit": "Google Flow 原生人声"}]
    )

    props = {
        "width": 1080,
        "height": 1920,
        "fps": FPS,
        "totalSeconds": total,
        "totalFrames": int(round(total * FPS)),
        "broll": "video/broll_v3.mp4",
        "hasNativeAudio": True,
        "nativeOnly": True,
        "bgm": {"src": "music/bgm.mp3", "gain": 0.045} if BGM.exists() else None,
        "hook": {
            "at": 0.0,
            "poster": plan["hook"]["poster"],
            "end": hook_poster_end,
        },
        "cards": cards,
        "outro": {
            "start": outro_start,
            "at": outro_start,
            "line1": "泰语千词",
            "line2": "在泰国生活够用了",
        },
        "speak": [[0.0, total]],
        "review_timeline": review,
    }
    (PROJ / "composition/props.json").write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")

    chk = subprocess.run([sys.executable, str(REPO / "scripts/check_screen_text.py"), PID],
                         capture_output=True, text=True)
    print(chk.stdout.strip())
    if chk.returncode != 0:
        raise SystemExit(f"屏显文字检查未通过:\n{chk.stdout}\n{chk.stderr}")
    print(f"✓ {PID} v3（全原生双语人声）准备完成  总时长 {total:.2f}s")

    if do_render:
        sys.path.insert(0, str(REPO))
        from tools.video.video_compose import VideoCompose
        vers = [int(m.group(1)) for p in PROJ.glob("renders/*_v*.mp4") if (m := re.search(r"_v(\d+)\.mp4$", p.name))]
        out = PROJ / "renders" / f"{PID.replace('-', '_')}_v{max(vers, default=0) + 1}.mp4"
        entry = VideoCompose()._stage_atelier_project((PROJ / "composition/index.tsx").resolve(), REPO / "remotion-composer")
        r = subprocess.run(
            ["npx", "remotion", "render", str(entry), "FlowMankhiao", str(out),
             f"--props={(PROJ / 'composition/props.json').resolve()}", f"--public-dir={pub.resolve()}",
             "--codec", "h264", "--crf", "19", "--pixel-format", "yuv420p", "--audio-codec", "aac",
             "--concurrency", "4", "--timeout=120000"],
            cwd=REPO / "remotion-composer", capture_output=True, text=True,
        )
        if r.returncode != 0:
            raise SystemExit(f"渲染失败\n{r.stderr[-2500:]}")
        print("  → 成片:", out)
        subprocess.run([sys.executable, str(REPO / "scripts/build_review_page.py"), PID, "--open"], check=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
