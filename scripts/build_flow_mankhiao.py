#!/usr/bin/env python3
"""泰语文化反差微短剧 · Google Flow 真人版 No.01 —— 「泰国人说想捏死你其实超甜」。

零费用本地合成管线：
  1. 免费 edge-tts 生成泰语（th-TH-PremwadeeNeural -12%）与中文（zh-CN-XiaoxiaoNeural）配音并做 -17 LUFS 响度归一
  2. 读取 Google Flow 生成的 3 段 9:16 原片（projects/thai-1000-flow-01-mankhiao/assets/flow_clips/）：
       shot_01_hook.mp4 / shot_02_cafe_react.mp4 / shot_03_sweet_outro.mp4
     保留原生环境音与笑声（不做 delogo，不强行静音）
  3. 生成 composition/props.json + artifacts/ + project.json，跑 check_screen_text.py 自检
  4. 传 --render 触发 Remotion 渲染 1080×1920 30fps 成片并生成 review.html 审片页

用法：
    python3 scripts/build_flow_mankhiao.py --audio-only   # 先出配音与 props 自检（不依赖 Flow 视频）
    python3 scripts/build_flow_mankhiao.py --render       # 拿到 Flow 视频后合成、渲染并出审片页
"""
from __future__ import annotations

import asyncio
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import edge_tts

REPO = Path(__file__).resolve().parent.parent
PID = "thai-1000-flow-01-mankhiao"
PROJ = REPO / "projects" / PID
PLAN = PROJ / "script_plan.json"
CLIPS_DIR = PROJ / "assets/flow_clips"
ICON = REPO / "projects/thai-1000-hfx-01-ao/composition/public/app/app_icon.png"
BGM = REPO / "remotion-composer/public/series/thai-1000-catchphrase-series-01-11/ep01/background.mp3"
FPS = 30
LEAD, GAP_ZH, GAP_TH2, TAIL = 0.25, 0.25, 0.35, 0.55


def run(*args: str, check: bool = True):
    return subprocess.run(list(args), check=check)


def dur(p: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return float(out)


def has_audio(p: Path) -> bool:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(p)],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return bool(out)


async def _tts_async(text: str, voice: str, rate: str, out: Path):
    await asyncio.wait_for(edge_tts.Communicate(text, voice, rate=rate).save(str(out)), 60)


def gen_tts(text: str, voice: str, rate: str, raw_out: Path, norm_out: Path) -> float:
    raw_out.parent.mkdir(parents=True, exist_ok=True)
    norm_out.parent.mkdir(parents=True, exist_ok=True)
    if not raw_out.exists() or raw_out.stat().st_size < 2000:
        tempo = 1.0 + int(rate.rstrip("%")) / 100.0
        tmp = raw_out.with_suffix(".tmp.mp3")
        last_err = None
        for attempt in range(6):
            use_rate = rate if attempt % 2 == 0 else "+0%"
            try:
                asyncio.run(_tts_async(text, voice, use_rate, tmp))
                if tmp.exists() and tmp.stat().st_size >= 2000:
                    if use_rate == "+0%" and abs(tempo - 1.0) > 1e-6:
                        run("ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp),
                            "-af", f"atempo={tempo:.3f}", "-ar", "44100", "-b:a", "192k", str(raw_out))
                        tmp.unlink(missing_ok=True)
                    else:
                        tmp.replace(raw_out)
                    break
            except Exception as e:
                last_err = e
                import time
                time.sleep(1.5 * (attempt + 1))
        else:
            raise last_err or RuntimeError(f"TTS failed for {text}")
    run(
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_out),
        "-af", "loudnorm=I=-17:TP=-1.5:LRA=7", "-ar", "44100", "-b:a", "192k", str(norm_out),
    )
    return dur(norm_out)


def fit_clip(src: Path, length: float, out: Path, keep_audio: bool):
    """将一段 Flow 9:16 原片平滑适配到目标时长（超出则裁切，不足则自然循环/微放慢 ≤1.25×，绝不僵硬定格）。"""
    d = dur(src)
    out.parent.mkdir(parents=True, exist_ok=True)
    if d >= length:
        cmd = [
            "ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
            "-t", f"{length:.3f}",
            "-vf", f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps={FPS}",
            "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
        ]
    else:
        # 优先无缝循环，保持自然动作与环境音
        cmd = [
            "ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", str(src),
            "-t", f"{length:.3f}",
            "-vf", f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps={FPS}",
            "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
        ]
    if keep_audio and has_audio(src):
        cmd += ["-af", "aresample=44100,loudnorm=I=-22:TP=-2:LRA=9", "-c:a", "aac", "-b:a", "192k"]
    else:
        cmd += ["-f", "lavfi", "-t", f"{length:.3f}", "-i", "anullsrc=r=44100:cl=stereo",
                "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "128k"]
    cmd.append(str(out))
    run(*cmd)


def main() -> int:
    audio_only = "--audio-only" in sys.argv
    do_render = "--render" in sys.argv
    plan = json.loads(PLAN.read_text(encoding="utf-8"))

    for d in (
        "artifacts", "assets/audio", "assets/flow_clips", "assets/segs", "renders",
        "composition/public/audio", "composition/public/app",
        "composition/public/music", "composition/public/fonts", "composition/public/video",
    ):
        (PROJ / d).mkdir(parents=True, exist_ok=True)

    pub = PROJ / "composition/public"
    th_voice = plan["tts"]["th_voice"]
    th_rate = plan["tts"]["th_rate"]
    zh_voice = plan["tts"]["zh_voice"]
    zh_rate = plan["tts"]["zh_rate"]

    # 1. 生成免费 edge-tts 音频
    hook_d = gen_tts(plan["hook"]["narration_zh"], zh_voice, zh_rate,
                     PROJ / "assets/audio/hook_zh_raw.mp3", pub / "audio/hook_zh.mp3")
    outro_d = gen_tts(plan["outro"]["narration_zh"], zh_voice, zh_rate,
                      PROJ / "assets/audio/outro_zh_raw.mp3", pub / "audio/outro_zh.mp3")
    hook_end = round(max(3.6, 0.25 + hook_d + 0.55), 3)

    t = hook_end
    cards = []
    for c in plan["cards"]:
        cid = c["id"]
        thd = gen_tts(c["thai"], th_voice, th_rate,
                      PROJ / f"assets/audio/{cid:02d}_th_raw.mp3", pub / f"audio/{cid:02d}_th.mp3")
        zhd = gen_tts(c["narration_zh"], zh_voice, zh_rate,
                      PROJ / f"assets/audio/{cid:02d}_zh_raw.mp3", pub / f"audio/{cid:02d}_zh.mp3")
        th1 = t + LEAD
        zh1 = th1 + thd + GAP_ZH
        th2 = zh1 + zhd + GAP_TH2
        end = th2 + thd + TAIL
        cards.append({
            "id": cid,
            "thai": c["thai"],
            "phonetic": c["phonetic"],
            "homophone": c["homophone"],
            "chinese": c["chinese"],
            "note": c["note"],
            "shot": c["shot"],
            "start": round(t, 3),
            "end": round(end, 3),
            "th1": [round(th1, 3), round(th1 + thd, 3)],
            "zh1": [round(zh1, 3), round(zh1 + zhd, 3)],
            "th2": [round(th2, 3), round(th2 + thd, 3)],
            "thSrc": f"audio/{cid:02d}_th.mp3",
            "zhSrc": f"audio/{cid:02d}_zh.mp3",
        })
        t = end

    outro_start = round(t, 3)
    outro_at = round(outro_start + 0.30, 3)
    total = round(outro_at + outro_d + 0.90, 3)

    if ICON.exists():
        shutil.copy2(ICON, pub / "app/app_icon.png")
    if BGM.exists():
        shutil.copy2(BGM, pub / "music/bgm.mp3")
    shutil.copy2(REPO / "projects/_shared/CjkFonts.tsx", PROJ / "composition/CjkFonts.tsx")
    for f in json.loads((REPO / "projects/_shared/fonts/cjk_faces.json").read_text()):
        shutil.copy2(REPO / "projects/_shared/fonts" / f["file"], pub / "fonts" / f["file"])

    # 2. 拼接 Google Flow 3 段原片（若已落盘）
    shot_files = {
        "shot_01_hook": CLIPS_DIR / "shot_01_hook.mp4",
        "shot_02_cafe_react": CLIPS_DIR / "shot_02_cafe_react.mp4",
        "shot_03_sweet_outro": CLIPS_DIR / "shot_03_sweet_outro.mp4",
    }
    missing = [k for k, p in shot_files.items() if not p.exists()]
    has_native = False
    if not audio_only and not missing:
        seg_plan = [
            ("shot_01_hook", hook_end),
            *[(it["shot"], it["end"] - it["start"]) for it in cards],
            ("shot_03_sweet_outro", total - outro_start),
        ]
        has_native = any(has_audio(p) for p in shot_files.values())
        parts = []
        for idx, (sname, length) in enumerate(seg_plan):
            seg_out = PROJ / f"assets/segs/s{idx:02d}.mp4"
            fit_clip(shot_files[sname], length, seg_out, keep_audio=has_native)
            parts.append(seg_out)
        (PROJ / "assets/segs/list.txt").write_text("".join(f"file '{p}'\n" for p in parts))
        run(
            "ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
            "-i", str(PROJ / "assets/segs/list.txt"), "-c", "copy", str(pub / "video/broll.mp4"),
        )
    elif not audio_only:
        print("缺少 Google Flow 原片：", ", ".join(missing))
        print("请将视频放入：", CLIPS_DIR)

    # 3. 写入 props.json + artifacts + index.tsx
    review = (
        [{"id": "hook", "label": "钩子", "thai": "", "start": 0, "end": hook_end,
          "title": plan["title"], "sub": "", "text": plan["hook"]["narration_zh"], "credit": "Google Flow (Veo 3)"}]
        + [{"id": f"c{it['id']:02d}", "label": f"{it['id']}/{len(cards)}", "thai": it["thai"],
            "start": it["start"], "end": it["end"], "title": it["chinese"], "sub": it["homophone"],
            "text": f"{it['thai']} → {it['chinese']}", "credit": "Google Flow (Veo 3)"} for it in cards]
        + [{"id": "outro", "label": "片尾", "thai": "", "start": outro_start, "end": total,
            "title": "泰语千词", "sub": "", "text": plan["outro"]["narration_zh"], "credit": ""}]
    )
    props = {
        "width": 1080,
        "height": 1920,
        "fps": FPS,
        "totalSeconds": total,
        "totalFrames": int(round(total * FPS)),
        "broll": "video/broll.mp4",
        "hasNativeAudio": has_native,
        "bgm": {"src": "music/bgm.mp3", "gain": 0.08} if BGM.exists() else None,
        "hook": {
            "at": 0.25,
            "src": "audio/hook_zh.mp3",
            "poster": plan["hook"]["poster"],
            "end": hook_end,
        },
        "cards": cards,
        "outro": {
            "start": outro_start,
            "at": outro_at,
            "src": "audio/outro_zh.mp3",
            "line1": "泰语千词",
            "line2": "在泰国生活够用了",
        },
        "speak": (
            [[0.25, round(0.25 + hook_d, 3)]]
            + [r for it in cards for r in (it["th1"], it["zh1"], it["th2"])]
            + [[outro_at, round(outro_at + outro_d, 3)]]
        ),
        "review_timeline": review,
    }
    (PROJ / "composition/props.json").write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    (PROJ / "composition/index.tsx").write_text(
        'import React from "react";\n'
        'import { Composition, registerRoot } from "remotion";\n'
        'import { FlowMankhiao } from "./FlowMankhiao";\n'
        'registerRoot(() => (\n'
        '  <Composition id="FlowMankhiao" component={FlowMankhiao as any} fps={30} width={1080} height={1920}\n'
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

    # 4. 强制屏显字数检查
    chk = subprocess.run([sys.executable, str(REPO / "scripts/check_screen_text.py"), PID],
                         capture_output=True, text=True)
    print(chk.stdout.strip())
    if chk.returncode != 0:
        raise SystemExit(f"屏显文字检查未通过:\n{chk.stdout}\n{chk.stderr}")

    print(f"✓ {PID} 准备完成  总时长 {total:.2f}s（钩子 {hook_end:.2f}s · 4 词 · 片尾 {total - outro_start:.2f}s）")

    if do_render:
        if missing:
            raise SystemExit(f"无法渲染，尚缺 Flow 原片: {missing}")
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
        subprocess.run([sys.executable, str(REPO / "scripts/build_review_page.py"), PID], check=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
