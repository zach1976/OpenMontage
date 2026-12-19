#!/usr/bin/env python3
"""通用降噪合成、渲染、抽 QA 帧并清理中间文件（支持 Ep04 / Ep05）。

用法：
    python3 scripts/build_flow_ep04_ep05.py ep04 --render [--delogo=c1,c3]
    python3 scripts/build_flow_ep04_ep05.py ep05 --render [--delogo=c1,c3]
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ICON = REPO / "projects/thai-1000-hfx-01-ao/composition/public/app/app_icon.png"
BGM = REPO / "remotion-composer/public/series/thai-1000-catchphrase-series-01-11/ep01/background.mp3"
FPS = 30

CONFIGS = {
    "ep04": {
        "pid": "thai-1000-flow-04-coquettish",
        "comp_id": "FlowCoquettish",
        "comp_file": "FlowCoquettish",
        "clips": [
            ("hook", "ep04_00_hook.mp4"),
            ("c1", "ep04_01_ngon.mp4"),
            ("c2", "ep04_02_khitthueng.mp4"),
            ("c3", "ep04_03_jairaai.mp4"),
            ("c4", "ep04_04_nanana.mp4"),
            ("outro", "ep04_05_outro.mp4"),
        ],
    },
    "ep05": {
        "pid": "thai-1000-flow-05-sarcasm",
        "comp_id": "FlowSarcasm",
        "comp_file": "FlowSarcasm",
        "clips": [
            ("hook", "ep05_00_hook.mp4"),
            ("c1", "ep05_01_laewngai.mp4"),
            ("c2", "ep05_02_roekha.mp4"),
            ("c3", "ep05_03_taamjai.mp4"),
            ("c4", "ep05_04_rueang.mp4"),
            ("outro", "ep05_05_outro.mp4"),
        ],
    },
    "ep06": {
        "pid": "thai-1000-flow-06-eat",
        "comp_id": "FlowEat",
        "comp_file": "FlowEat",
        "clips": [
            ("hook", "ep06_00_hook.mp4"),
            ("c1", "ep06_01_ginkhao.mp4"),
            ("c2", "ep06_02_painai.mp4"),
            ("c3", "ep06_03_maagin.mp4"),
            ("c4", "ep06_04_liang.mp4"),
            ("outro", "ep06_05_outro.mp4"),
        ],
    },
    "ep07": {
        "pid": "thai-1000-flow-07-laugh",
        "comp_id": "FlowLaugh",
        "comp_file": "FlowLaugh",
        "clips": [
            ("hook", "ep07_00_hook.mp4"),
            ("c1", "ep07_01_555.mp4"),
            ("c2", "ep07_02_khamgling.mp4"),
            ("c3", "ep07_03_hamaiwai.mp4"),
            ("c4", "ep07_04_talok.mp4"),
            ("outro", "ep07_05_outro.mp4"),
        ],
    },
    "ep09": {
        "pid": "thai-1000-flow-09-bargain",
        "comp_id": "FlowBargain",
        "comp_file": "FlowBargain",
        "clips": [
            ("hook", "hook.mp4"),
            ("c1", "c1.mp4"),
            ("c2", "c2.mp4"),
            ("c3", "c3.mp4"),
            ("c4", "c4.mp4"),
            ("outro", "outro.mp4"),
        ],
    },
}


def run(*args: str):
    subprocess.run(list(args), check=True)


def dur(p: Path) -> float:
    return float(
        subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    )


def prep_clip(src: Path, out: Path, extra_vf: str = "") -> float:
    out.parent.mkdir(parents=True, exist_ok=True)
    vf = f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps={FPS}"
    if extra_vf:
        vf = f"{vf},{extra_vf}"
    run(
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
        "-vf", vf, "-af", "aresample=44100",
        "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", str(out),
    )
    return dur(out)


def main() -> int:
    ep = sys.argv[1]
    cfg = CONFIGS[ep]
    pid = cfg["pid"]
    proj = REPO / "projects" / pid
    plan = json.loads((proj / "script_plan.json").read_text(encoding="utf-8"))
    pub = proj / "composition/public"
    do_render = "--render" in sys.argv
    delogo_arg = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--delogo=")), "")
    delogo_keys = {x.strip() for x in delogo_arg.split(",") if x.strip()}

    for d in ("artifacts", "assets/segs", "assets/denoise", "assets/qa_frames", "renders",
              "composition/public/video", "composition/public/app",
              "composition/public/music", "composition/public/fonts"):
        (proj / d).mkdir(parents=True, exist_ok=True)

    clips_dir = proj / "assets/flow_clips"
    missing = [fn for _, fn in cfg["clips"] if not (clips_dir / fn).exists()]
    if missing:
        raise SystemExit(f"缺少 {ep} 原声镜头：{', '.join(missing)}")

    parts, durs = [], {}
    for idx, (key, fn) in enumerate(cfg["clips"]):
        seg_out = proj / f"assets/segs/{ep}_{idx:02d}_{key}.mp4"
        extra = "delogo=x=160:y=1460:w=760:h=210" if key in delogo_keys else ""
        durs[key] = prep_clip(clips_dir / fn, seg_out, extra_vf=extra)
        parts.append(seg_out)

    list_txt = proj / "assets/segs/list.txt"
    list_txt.write_text("".join(f"file '{p}'\n" for p in parts), encoding="utf-8")
    raw_concat = proj / "assets/denoise/concat_raw.mp4"
    run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(list_txt), "-c", "copy", str(raw_concat))

    raw_wav = proj / "assets/denoise/raw.wav"
    run("ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_concat), "-vn", "-ar", "44100", "-ac", "2", str(raw_wav))
    vocals = proj / "assets/denoise/htdemucs/raw/vocals.wav"
    no_vocals = proj / "assets/denoise/htdemucs/raw/no_vocals.wav"
    if not vocals.exists():
        print(f"▶ [{ep}] 运行 htdemucs 神经降噪分离人声...", flush=True)
        run(sys.executable, "-m", "demucs", "-n", "htdemucs", "--two-stems=vocals",
            "-o", str(proj / "assets/denoise"), str(raw_wav))

    broll_out = pub / f"video/broll_{ep}.mp4"
    bgm_in = ["-stream_loop", "-1", "-i", str(BGM)] if BGM.exists() else []
    fc = (
        "[1:a]highpass=f=95,afftdn=nf=-28:nr=8:tn=1,volume=1.0[v];"
        "[2:a]highpass=f=120,lowpass=f=5000,volume=0.08[amb];"
        + ("[3:a]volume=0.04[bgm];[v][amb][bgm]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=7[aout]"
           if BGM.exists() else "[v][amb]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=7[aout]")
    )
    run(
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(raw_concat), "-i", str(vocals), "-i", str(no_vocals), *bgm_in,
        "-filter_complex", fc, "-map", "0:v:0", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(broll_out),
    )

    t = 0.0
    hook_dur = durs["hook"]
    hook_poster_end = round(hook_dur - 0.15, 3)
    t += hook_dur
    cards = []
    for idx, c in enumerate(plan["cards"], 1):
        cd = durs[f"c{idx}"]
        start, end = round(t, 3), round(t + cd, 3)
        cards.append({
            "id": c["id"], "thai": c["thai"], "phonetic": c["phonetic"],
            "homophone": c["homophone"], "chinese": c["chinese"], "note": c["note"],
            "start": start, "end": end,
            "th1": [start, round(start + 2.2, 3)],
            "zh1": [round(start + 2.2, 3), round(start + 6.0, 3)],
            "th2": [round(start + 6.0, 3), end],
        })
        t += cd
    outro_start = round(t, 3)
    total = round(t + durs["outro"], 3)

    if ICON.exists():
        shutil.copy2(ICON, pub / "app/app_icon.png")
    shutil.copy2(REPO / "projects/_shared/CjkFonts.tsx", proj / "composition/CjkFonts.tsx")
    for f in json.loads((REPO / "projects/_shared/fonts/cjk_faces.json").read_text()):
        shutil.copy2(REPO / "projects/_shared/fonts" / f["file"], pub / "fonts" / f["file"])

    review = (
        [{"id": "hook", "label": "钩子", "thai": "", "start": 0, "end": round(hook_dur, 3),
          "title": plan["title"], "sub": "", "text": plan["hook"]["narration_zh"], "credit": "Google Flow 原生人声+降噪"}]
        + [{"id": f"c{it['id']:02d}", "label": f"{it['id']}/{len(cards)}", "thai": it["thai"],
            "start": it["start"], "end": it["end"], "title": it["chinese"], "sub": it["homophone"],
            "text": f"{it['thai']} → {it['chinese']}", "credit": "Google Flow 双语原声+降噪"} for it in cards]
        + [{"id": "outro", "label": "片尾", "thai": "", "start": outro_start, "end": total,
            "title": "泰语千词", "sub": "", "text": plan["outro"]["narration_zh"], "credit": "Google Flow 原生人声+降噪"}]
    )

    props = {
        "width": 1080, "height": 1920, "fps": FPS,
        "totalSeconds": total, "totalFrames": int(round(total * FPS)),
        "broll": f"video/broll_{ep}.mp4",
        "hook": {"poster": plan["hook"]["poster"], "end": hook_poster_end},
        "cards": cards,
        "outro": {"start": outro_start, "line1": "泰语千词", "line2": "在泰国生活够用了"},
        "review_timeline": review,
    }
    (proj / "composition/props.json").write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    (proj / "composition/index.tsx").write_text(
        f'import React from "react";\n'
        f'import {{ Composition, registerRoot }} from "remotion";\n'
        f'import {{ {cfg["comp_id"]} }} from "./{cfg["comp_file"]}";\n'
        f'registerRoot(() => (\n'
        f'  <Composition id="{cfg["comp_id"]}" component={{{cfg["comp_id"]} as any}} fps={{30}} width={{1080}} height={{1920}}\n'
        f'    durationInFrames={{30}} defaultProps={{{{}} as any}}\n'
        f'    calculateMetadata={{({{ props }}: any) => ({{ durationInFrames: props.totalFrames || 30, fps: 30 }})}} />\n'
        f'));\n',
        encoding="utf-8",
    )
    (proj / "project.json").write_text(
        json.dumps({"version": "1.0", "project_id": pid, "title": plan["title"], "pipeline_type": "video-edit"},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (proj / "artifacts/script.json").write_text(
        json.dumps({
            "version": "1.0", "project_id": pid,
            "sections": [{"id": "hook", "text": plan["hook"]["narration_zh"]}]
                        + [{"id": f"c{it['id']:02d}", "text": f"{it['thai']} → {it['chinese']}"} for it in cards]
                        + [{"id": "outro", "text": plan["outro"]["narration_zh"]}],
            "metadata": {"series": plan["series"], "title": plan["title"]},
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    chk = subprocess.run([sys.executable, str(REPO / "scripts/check_screen_text.py"), pid],
                         capture_output=True, text=True)
    print(chk.stdout.strip())
    if chk.returncode != 0:
        raise SystemExit(f"屏显文字检查未通过:\n{chk.stdout}\n{chk.stderr}")
    print(f"✓ {pid} 准备完成  总时长 {total:.2f}s")

    if do_render:
        sys.path.insert(0, str(REPO))
        from tools.video.video_compose import VideoCompose
        vers = [int(m.group(1)) for p in proj.glob("renders/*_v*.mp4") if (m := re.search(r"_v(\d+)\.mp4$", p.name))]
        out = proj / "renders" / f"{pid.replace('-', '_')}_v{max(vers, default=0) + 1}.mp4"
        entry = VideoCompose()._stage_atelier_project((proj / "composition/index.tsx").resolve(), REPO / "remotion-composer")
        r = subprocess.run(
            ["npx", "remotion", "render", str(entry), cfg["comp_id"], str(out),
             f"--props={(proj / 'composition/props.json').resolve()}", f"--public-dir={pub.resolve()}",
             "--codec", "h264", "--crf", "19", "--pixel-format", "yuv420p", "--audio-codec", "aac",
             "--concurrency", "4", "--timeout=120000"],
            cwd=REPO / "remotion-composer", capture_output=True, text=True,
        )
        if r.returncode != 0:
            raise SystemExit(f"渲染失败\n{r.stderr[-2500:]}")
        print("  → 成片:", out)
        run("ffmpeg", "-y", "-loglevel", "error", "-ss", "0.1", "-i", str(out), "-frames:v", "1", str(proj / "assets/qa_frames/cover.png"))
        for it in cards:
            run("ffmpeg", "-y", "-loglevel", "error", "-ss", f"{it['start'] + 3.5:.2f}", "-i", str(out), "-frames:v", "1", str(proj / f"assets/qa_frames/card{it['id']}.png"))
        shutil.rmtree(proj / "assets/segs", ignore_errors=True)
        for tmp in (raw_concat, raw_wav, broll_out):
            tmp.unlink(missing_ok=True)
        subprocess.run([sys.executable, str(REPO / "scripts/build_review_page.py"), pid], check=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
