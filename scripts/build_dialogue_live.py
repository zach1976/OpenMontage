#!/usr/bin/env python3
"""情景对话 · 真人版（豆包生成的真人短片做底片）—— 泰语 No.03「在泰国餐厅要一瓶水」。

完整版（2026-11-24）：钩子 → 四句真人对话（A/B）→ 三段讲解（C/D）→ 再听一遍（B）→ 语尾讲解 → 片尾。
豆包每天免费额度 2 段，A/B 是 11-22 出的，C/D 是 11-24 出的。

  · 底片：projects/_shared/dialogue_live/clips/{A_arrive,B_dialogue}.mp4（doubao_cdp.py 下的，720×1280）
  · 声音：原片 thai-1000-dialogue-03-water 的 d1–d4 / r1–r4（泰语）、hook_zh / outro_zh（晓晓）、series bgm
  · 豆包水印按用户要求抹掉（delogo），AI 声明写在发布文案里、各平台勾 AI 生成

    python3 scripts/build_dialogue_live.py [--render]
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PID = "thai-1000-dialogue-03-water-live"
PROJ = REPO / "projects" / PID
SRC = REPO / "projects/_shared/dialogue_live"
ORIG = REPO / "projects/thai-1000-dialogue-03-water"
CLIPS = {k: SRC / f"clips/{n}.mp4" for k, n in [("A", "A_arrive"), ("B", "B_dialogue"), ("C", "C_bring"), ("D", "D_drink")]}
ICON = REPO / "projects/thai-1000-hfx-01-ao/composition/public/app/app_icon.png"
FPS = 30
DELOGO = "delogo=x=430:y=1185:w=275:h=70,delogo=x=20:y=25:w=235:h=72"

# (段, 源入, 源出, 成片起, 成片止) —— 切点：A 2.75/5.63/8.08，B 3.42/4.88/6.92（scene 检测）
SEGS = [
    ("A", 0.50, 2.10, 0.00, 1.60),    # 街头热浪 → 店门口
    ("A", 3.00, 5.30, 1.60, 3.90),    # 坐下扇风擦汗
    ("A", 6.30, 7.10, 3.90, 4.70),    # 举手示意
    ("A", 8.30, 9.10, 4.70, 5.40),    # 店员走过来
    ("B", 0.60, 2.95, 5.40, 7.75),    # 她开口：ขอน้ำเปล่าหน่อยค่ะ
    ("B", 3.45, 4.85, 7.75, 9.75),    # 店员问：กี่ขวดครับ
    ("B", 4.95, 6.75, 9.75, 11.55),   # 她竖一根手指：หนึ่งขวดค่ะ
    ("B", 7.00, 9.25, 11.55, 13.80),  # 店员点头：ได้ครับ
    # —— 讲解 1：请求公式（C 切点 2.88 / 5.08 / 6.75）——
    ("C", 0.35, 2.85, 13.80, 17.00),  # 开冰柜拿水
    ("C", 2.90, 5.05, 17.00, 19.90),  # 端着水走过去
    ("C", 5.10, 6.70, 19.90, 22.00),  # 水和冰杯放上桌
    ("C", 6.80, 7.90, 22.00, 23.10),  # 开始倒水
    # —— 讲解 2：น้ำเปล่า 要整体记 ——
    ("C", 7.90, 10.00, 23.10, 25.20), # 倒水特写
    ("D", 0.30, 5.80, 25.20, 30.70),  # 大口喝水（D 切点 6.38 / 8.00）
    # —— 讲解 3：几瓶 / 一瓶 / ขวด ——
    ("D", 5.80, 6.35, 30.70, 31.50),
    ("D", 6.40, 8.00, 31.50, 33.80),  # 举瓶子笑、店员竖大拇指
    ("D", 8.00, 10.00, 33.80, 36.60), # 冰水瓶特写
    ("C", 5.10, 6.30, 36.60, 38.30),  # 水瓶放上桌
    # —— 再听一遍 ——
    ("B", 0.60, 2.95, 38.30, 40.70),
    ("B", 3.45, 4.85, 40.70, 42.70),
    ("B", 4.95, 6.75, 42.70, 44.80),
    ("B", 7.00, 9.10, 44.80, 46.90),
    # —— 讲解 4：ค่ะ / ครับ ——
    ("B", 0.60, 2.60, 46.90, 48.90),  # 她（ค่ะ）
    ("A", 8.10, 10.00, 48.90, 51.30), # 店员（ครับ）
    # —— 片尾（模糊底）——
    ("D", 8.00, 10.00, 51.30, 55.60),
]
LINES = [  # 文字取自原片 series_props.json，一个字不改
    dict(role="女顾客", female=True, th="ขอน้ำเปล่าหน่อยค่ะ", rom="考 南包 诺伊 卡", zh="请给我一些水。"),
    dict(role="男店员", female=False, th="กี่ขวดครับ", rom="给 夸特 卡普", zh="几瓶？"),
    dict(role="女顾客", female=True, th="หนึ่งขวดค่ะ", rom="能 夸特 卡", zh="一瓶。"),
    dict(role="男店员", female=False, th="ได้ครับ", rom="代 卡普", zh="好的。"),
]
AT = [5.60, 7.90, 9.95, 11.70]
RAT = [38.60, 40.90, 42.90, 45.00]
# 讲解：(原片 lessons 序号, 音频, 段起, 段止)；音频在段起后 0.5s 进，原片 cueStarts 是相对「段起+1.4s 进音频」的
LESSONS = [(0, "request_zh", 13.80, 23.10), (1, "plain_zh", 23.10, 30.70), (2, "bottle_zh", 30.70, 38.30), (3, "suffix_zh", 46.90, 51.30)]


def run(*a):
    subprocess.run(list(a), check=True)


def dur(p: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True).stdout)


def main() -> int:
    for d in ("artifacts", "assets/segs", "renders", "composition/public/audio", "composition/public/app",
              "composition/public/music", "composition/public/fonts", "composition/public/video"):
        (PROJ / d).mkdir(parents=True, exist_ok=True)
    pub = PROJ / "composition/public"
    parts = []
    for n, (c, a, b, ta, tb) in enumerate(SEGS):
        out = PROJ / f"assets/segs/s{n:02d}.mp4"
        k = min((tb - ta) / (b - a), 1.45)  # 放慢最多 1.45 倍，不够的用最后一帧补（只发生在片尾，那里是模糊底）
        run("ffmpeg", "-y", "-loglevel", "error", "-ss", f"{a}", "-to", f"{b}", "-i", str(CLIPS[c]), "-an",
            "-vf", f"{DELOGO},setpts={k:.4f}*(PTS-STARTPTS),scale=1080:1920:flags=lanczos,fps={FPS},"
                   f"tpad=stop_mode=clone:stop_duration=8,trim=duration={tb - ta:.3f},setpts=PTS-STARTPTS",
            "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(out))
        parts.append(out)
    (PROJ / "assets/segs/list.txt").write_text("".join(f"file '{p}'\n" for p in parts))
    run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(PROJ / "assets/segs/list.txt"),
        "-c", "copy", str(pub / "video/broll.mp4"))
    # 开场环境声：A 段自带的街道/吊扇声
    run("ffmpeg", "-y", "-loglevel", "error", "-i", str(CLIPS["A"]), "-vn", "-af", "loudnorm=I=-24", "-ar", "44100",
        str(pub / "audio/ambient.mp3"))
    # 原片各句响度差了 6dB（r2 偏小，被 verify_audio_coverage 抓出来）→ 每句单独归一到同一响度
    # 女顾客（d1/d3/r1/r3）用户 2026-11-22 要「更年轻」→ 原 Aoede 升 2 个半音（试听页选项 2），语速只快 3%
    young = 2 ** (2 / 12)
    for f in ["d1_th", "d2_th", "d3_th", "d4_th", "r1_th", "r2_th", "r3_th", "r4_th", "hook_zh", "outro_zh",
              "request_zh", "plain_zh", "bottle_zh", "suffix_zh"]:
        src = ORIG / f"assets/audio/{f}.mp3"
        af = "loudnorm=I=-17:TP=-1.5:LRA=7"
        if f in ("d1_th", "d3_th", "r1_th", "r3_th"):
            sr = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=sample_rate",
                                     "-of", "csv=p=0", str(src)], capture_output=True, text=True).stdout)
            af = f"asetrate={sr * young:.0f},aresample={sr},atempo={1 / young * 1.03:.4f}," + af
        run("ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af", af, "-ar", "44100", "-b:a", "192k",
            str(pub / f"audio/{f}.mp3"))
    shutil.copy2(REPO / "remotion-composer/public/series/03/bgm.mp3", pub / "music/bgm.mp3")
    shutil.copy2(ICON, pub / "app/app_icon.png")

    lines = [dict(**l, at=AT[i], dur=round(dur(pub / f"audio/d{i + 1}_th.mp3"), 3), src=f"audio/d{i + 1}_th.mp3")
             for i, l in enumerate(LINES)]
    rlines = [dict(**l, at=RAT[i], dur=round(dur(pub / f"audio/r{i + 1}_th.mp3"), 3), src=f"audio/r{i + 1}_th.mp3")
              for i, l in enumerate(LINES)]
    out_at = 51.65
    total = SEGS[-1][4]
    sp = json.loads((ORIG / "artifacts/series_props.json").read_text())
    lessons = []
    for li, f, a0, a1 in LESSONS:
        L = sp["lessons"][li]
        at = a0 + 0.5
        lessons.append(dict(start=a0, end=a1, at=at, src=f"audio/{f}.mp3", dur=round(dur(pub / f"audio/{f}.mp3"), 3),
                            eyebrow=L["eyebrow"], th=L["th"], rom=L["rom"], zh=L["zh"], note=L.get("note", ""),
                            words=L["words"], cues=[round(at + c - 1.4, 2) for c in L["cueStarts"]]))
    review = ([dict(id="hook", label="钩子", thai="", start=0, end=5.4, title="想要一瓶水 泰语怎么说？", sub="", text="在泰国餐厅，想要一瓶水怎么说？", credit="豆包AI生成")]
              + [dict(id=f"d{i+1}", label=l["role"], thai=l["th"], start=l["at"], end=round(l["at"] + l["dur"], 2), title=l["zh"], sub=l["rom"], text=l["th"], credit="") for i, l in enumerate(lines)]
              + [dict(id=f"lesson{i+1}", label="讲解", thai=L["th"], start=L["start"], end=L["end"], title=L["eyebrow"], sub=L["rom"], text=L["zh"], credit="") for i, L in enumerate(lessons)]
              + [dict(id="replay", label="再听一遍", thai="", start=38.3, end=46.9, title="再听一遍", sub="", text="完整对话再听一遍", credit="")]
              + [dict(id="outro", label="片尾", thai="", start=51.3, end=total, title="泰语千词", sub="", text="泰语千词，在泰国生活够用了。", credit="")])
    review.sort(key=lambda r: r["start"])
    props = dict(width=1080, height=1920, fps=FPS, totalSeconds=total, totalFrames=int(round(total * FPS)),
                 broll="video/broll.mp4", bgm=dict(src="music/bgm.mp3", gain=0.10),
                 ambient=dict(src="audio/ambient.mp3", until=5.6, gain=0.55),
                 hook=dict(at=0.25, src="audio/hook_zh.mp3", t1="想要一瓶水", t2="泰语怎么说？", end=5.4),
                 lines=lines, replay=dict(start=38.3, end=46.9, label="再听一遍"), replayLines=rlines, lessons=lessons,
                 outro=dict(start=51.3, at=out_at, src="audio/outro_zh.mp3", line1="泰语千词", line2="在泰国生活够用了"),
                 speak=[[0.25, 3.73]] + [[l["at"], l["at"] + l["dur"]] for l in lines + rlines] + [[L["at"], L["at"] + L["dur"]] for L in lessons] + [[out_at, out_at + 3.48]],
                 review_timeline=review)
    (PROJ / "composition/props.json").write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    (PROJ / "artifacts/script.json").write_text(json.dumps({
        "version": "1.0", "project_id": PID,
        "sections": [dict(id="hook", text="在泰国餐厅，想要一瓶水怎么说？")]
                    + [dict(id=f"d{i+1}", text=f'{l["role"]}：{l["th"]}（{l["zh"]}）') for i, l in enumerate(LINES)]
                    + [dict(id="outro", text="泰语千词，在泰国生活够用了。")],
        "metadata": {"series": "情景对话 · 真人版", "source_project": ORIG.name}}, ensure_ascii=False, indent=2), encoding="utf-8")
    (PROJ / "artifacts/edit_decisions.json").write_text(json.dumps({
        "version": "1.0", "project_id": PID, "render_runtime": "remotion", "composition_mode": "atelier",
        "renderer_family": "bespoke", "segments": [dict(clip=c, src=[a, b], dst=[ta, tb]) for c, a, b, ta, tb in SEGS],
        "bespoke": {"entry": str(PROJ / "composition/index.tsx"), "composition_id": "DialogueLive",
                    "props_path": str(PROJ / "composition/props.json"), "public_dir": str(pub), "crf": 19}},
        ensure_ascii=False, indent=2), encoding="utf-8")
    (PROJ / "project.json").write_text(json.dumps({"version": "1.0", "project_id": PID,
                                                   "title": "泰语情景对话 · 要一瓶水（真人版）", "pipeline_type": "video-edit"},
                                                  ensure_ascii=False, indent=2), encoding="utf-8")
    comp = PROJ / "composition"
    shutil.copy2(SRC / "DialogueLive.tsx", comp / "DialogueLive.tsx")
    shutil.copy2(REPO / "projects/_shared/CjkFonts.tsx", comp / "CjkFonts.tsx")
    (comp / "index.tsx").write_text('''import React from "react";
import { Composition, registerRoot } from "remotion";
import { DialogueLive } from "./DialogueLive";
registerRoot(() => (
  <Composition id="DialogueLive" component={DialogueLive as any} fps={30} width={1080} height={1920}
    durationInFrames={30} defaultProps={{} as any}
    calculateMetadata={({ props }: any) => ({ durationInFrames: props.totalFrames || 30, fps: 30 })} />
));
''')
    for f in json.loads((REPO / "projects/_shared/fonts/cjk_faces.json").read_text()):
        shutil.copy2(REPO / "projects/_shared/fonts" / f["file"], pub / "fonts" / f["file"])
    print(f"✓ {PID}  {total:.2f}s")

    if "--render" in sys.argv:
        sys.path.insert(0, str(REPO))
        from tools.video.video_compose import VideoCompose
        vers = [int(m.group(1)) for p in PROJ.glob("renders/*_v*.mp4") if (m := re.search(r"_v(\d+)\.mp4$", p.name))]
        out = PROJ / "renders" / f"{PID.replace('-', '_')}_v{max(vers, default=0) + 1}.mp4"
        entry = VideoCompose()._stage_atelier_project((comp / "index.tsx").resolve(), REPO / "remotion-composer")
        r = subprocess.run(["npx", "remotion", "render", str(entry), "DialogueLive", str(out),
                            f"--props={(comp / 'props.json').resolve()}", f"--public-dir={pub.resolve()}",
                            "--codec", "h264", "--crf", "19", "--pixel-format", "yuv420p", "--audio-codec", "aac",
                            "--concurrency", "4", "--timeout=120000"], cwd=REPO / "remotion-composer", capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit(f"渲染失败\n{r.stderr[-2500:]}")
        print("  →", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
