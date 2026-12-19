#!/usr/bin/env python3
"""枕边推广片 03 · 用户视角写实版「谁懂啊，那个某果短剧」。

用户 2026-11-21：02（开发者自述）表现不好、已全平台删除；改成用户口吻，画面要写实。
  · 旁白：用户自己录的一整条（Downloads/谁懂啊就是那个某.mp3，女声 F0≈297Hz → 主角定为 26 岁左右的女生）。
    「下载」两处已由用户重录成「没装前 / 安装之后」（导流红线，抖音 ASR 扫音频）。
  · 画面：ChatGPT 同一会话出的写实照片（projects/_shared/bedside/drama_src/，提示词页 drama_prompts.html）。
  · 屏蔽页文案逐字取自 bedside 源码（见 build_bedside_promo.py 的说明）。

时间点是 whisper 逐字时间戳量出来的句界（旁白挂在 0 秒）。

    python3 scripts/build_bedside_drama.py [--render]
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
HOOK = "--hook" in sys.argv   # 04：短剧台词开场（同一条录音重排）
PID = "bedside-promo-04-drama-hook" if HOOK else "bedside-promo-03-drama-user"
PROJ = REPO / "projects" / PID
VOICE_ORIG = REPO / "projects/bedside-promo-03-drama-user/assets/audio/voice_user.mp3"
SRC = REPO / "projects/_shared/bedside"
SHARED = REPO / "projects/_shared"
PHOTOS = SRC / "drama_src"
VOICE_IN = Path.home() / "Downloads/谁懂啊就是那个某.mp3"
ICON = Path.home() / "projects/bedside/Bedside/Resources/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png"
PHONE = Path.home() / "projects/shared_image/device_frames/frames/phone_center.png"
MUSIC = REPO / "projects/thai-1000-zen-01-impermanence/assets/music/m_ambient.mp3"
FPS = 30
END_CARD = 2.6

# (id, 起, 止, 旁白原文)
LINES = [
    ("hook",     0.00,  1.70, "谁懂啊！就是那个某果短剧。"),
    ("friends",  1.70,  5.20, "我身边的朋友都在看，男的女的都有。短剧是真的太上头了。"),
    ("before",   5.20,  8.04, "没装前，我特嫌弃别人看这么没智商的AI短剧。"),
    ("after",    8.04,  9.78, "安装之后：别打扰我看剧！"),
    ("drama",    9.78, 12.84, "我要重生！我要成仙！我要复仇！我要主宰一切！"),
    ("hooked",  12.84, 14.78, "妈呀，服了自己，中毒不浅。"),
    ("night",   14.78, 17.24, "自从装上它，我每天都看到凌晨三点，"),
    ("tired",   17.24, 18.32, "身体开始不舒服了。"),
    ("friend",  18.32, 20.30, "后来朋友给我推荐了一个叫枕边的app，"),
    ("limit",   20.30, 22.52, "连着看满十五分钟，它就强制暂停。"),
    ("sleep",   22.52, 24.94, "而且一到睡觉的时间，也会自动暂停。"),
    ("outro",   24.94, 27.10, "现在，总算不用担心睡不好觉了。"),
]


def P(k: str) -> str:
    return f"photo/drama_{k}.png"


def beats(voice_end: float) -> list[dict]:
    T = {k: (a, b) for k, a, b, _ in LINES}
    out = [
        dict(id="hook", kind="photo", img=P("p0_hook"), cap="谁懂啊！", capTop=700, capSize=170,
             cap2="某果短剧太上头", cap2Top=930, zoom=[1.0, 1.06]),
        dict(id="friends", kind="photo", img=P("p1_friends"), cap="身边人都在追", hi="都在追", zoom=[1.08, 1.16]),
        dict(id="before", kind="photo", img=P("p2_before"), cap="没装之前：嫌弃", hi="嫌弃", zoom=[1.05, 1.14]),
        dict(id="after", kind="photo", img=P("p3_after"), cap="别打扰我看剧！", hi="别打扰", zoom=[1.1, 1.2]),
        dict(id="drama", kind="drama", img=P("p3_scene"),
             lines=[[0.0, "我要重生"], [0.68, "我要成仙"], [1.42, "我要复仇"], [2.08, "我要主宰一切"]]),
        dict(id="hooked", kind="photo", img=P("p4_facepalm"), cap="中毒不浅", hi="中毒", zoom=[1.04, 1.12]),
        dict(id="night", kind="photo", img=P("p5_3am"), cap="每天看到凌晨三点", hi="凌晨三点", clock=True, zoom=[1.06, 1.16]),
        dict(id="tired", kind="photo", img=P("p5_tired"), cap="身体不舒服了", hi="不舒服", zoom=[1.08, 1.14]),
        dict(id="friend", kind="photo", img=P("p6_friend"), cap="朋友推荐了枕边", hi="枕边", icon=True, zoom=[1.04, 1.12]),
        dict(id="limit", kind="limit", img=P("p3_scene"), bg=P("p3_after"), cap="看满15分钟就暂停", hi="暂停", lock=1.25),
        dict(id="sleep", kind="sleep", img=P("p3_scene"), bg=P("p5_3am"), cap="到点自动暂停", hi="自动暂停", lock=1.0),
        dict(id="outro", kind="photo", img=P("p9_morning"), cap="终于睡好觉了", hi="睡好觉", zoom=[1.02, 1.1]),
    ]
    for b in out:
        b["start"], b["end"] = T[b["id"]]
    # 睡觉那段：屏蔽页弹出后，后半截切到她安稳睡着
    s = next(b for b in out if b["id"] == "sleep")
    cut = round(s["start"] + 2.05, 2)
    out.insert(out.index(s) + 1, dict(id="asleep", kind="photo", img=P("p8_sleep"), start=cut, end=s["end"], zoom=[1.04, 1.08]))
    s["end"] = cut
    o = out[-1]
    o["end"] = max(o["end"], round(voice_end + 0.25, 2))
    out.append(dict(id="end", kind="end", img=P("p9_morning"), start=o["end"], end=round(o["end"] + END_CARD, 2)))
    return out


# 04 的拼接：「我要复仇！我要主宰一切！」(原 11.30–12.94) 提到最前 → 停 0.25s → 原 0–11.30 → 原 12.94–结尾
# 两刀都落在 silencedetect 量到的静音中点。
CUT_A, CUT_B, GAP = 11.30, 12.94, 0.25
SH1 = (CUT_B - CUT_A) + GAP          # 原 0–11.30 整体后移
SH2 = SH1 + CUT_A - CUT_B            # 原 12.94 之后后移


def hook_lines() -> list[tuple]:
    m = lambda o: round(o + (SH1 if o < CUT_A else SH2), 2)
    return [("hook", 0.0, SH1, "我要复仇！我要主宰一切！"),
            ("night0", SH1, m(1.70), "谁懂啊！就是那个某果短剧。"),
            ("friends", m(1.70), m(5.20), LINES[1][3]), ("before", m(5.20), m(8.04), LINES[2][3]),
            ("after", m(8.04), m(9.78), LINES[3][3]), ("drama", m(9.78), m(11.30), "我要重生！我要成仙！"),
            ("hooked", m(12.94), m(14.78), LINES[5][3]), ("night", m(14.78), m(18.32), "自从装上它，我每天都看到凌晨三点，身体开始不舒服了。"),
            ("friend", m(18.32), m(20.30), LINES[8][3]), ("limit", m(20.30), m(22.52), LINES[9][3]),
            ("sleep", m(22.52), m(24.94), LINES[10][3]), ("outro", m(24.94), m(27.10), LINES[11][3])]


def hook_beats(voice_end: float) -> list[dict]:
    L = hook_lines()
    T = {k: (a, b) for k, a, b, _ in L}
    out = [
        dict(id="hook", kind="drama", img=P("p3_scene"), cap="短剧上头", capTop=660, capSize=150,
             cap2="看到凌晨3点", cap2Top=860, lines=[[0.0, "我要复仇"], [0.56, "我要主宰一切"]]),
        dict(id="night0", kind="photo", img=P("p5_3am"), cap="谁懂啊！", clock=True, cap2="某果短剧", cap2Top=870,
             cap2At=0.66, zoom=[1.05, 1.16]),
        dict(id="friends", kind="photo", img=P("p1_friends"), cap="身边人都在追", hi="都在追", zoom=[1.08, 1.16]),
        dict(id="before", kind="photo", img=P("p2_before"), cap="没装之前：嫌弃", hi="嫌弃", zoom=[1.05, 1.14]),
        dict(id="after", kind="photo", img=P("p3_after"), cap="别打扰我看剧！", hi="别打扰", zoom=[1.1, 1.2]),
        dict(id="drama", kind="drama", img=P("p3_scene"), lines=[[0.0, "我要重生"], [0.68, "我要成仙"]]),
        dict(id="hooked", kind="photo", img=P("p4_facepalm"), cap="中毒不浅", hi="中毒", zoom=[1.04, 1.12]),
        dict(id="night", kind="photo", img=P("p5_tired"), cap="天天熬到凌晨三点", hi="凌晨三点",
             cap2="身体不舒服了", cap2Top=500, cap2At=2.46, zoom=[1.04, 1.16]),
        dict(id="friend", kind="photo", img=P("p6_friend"), cap="朋友推荐了枕边", hi="枕边", icon=True, zoom=[1.04, 1.12]),
        dict(id="limit", kind="limit", img=P("p3_scene"), bg=P("p3_after"), cap="看满15分钟就暂停", hi="暂停", lock=1.25),
        dict(id="sleep", kind="sleep", img=P("p3_scene"), bg=P("p5_3am"), cap="到点自动暂停", hi="自动暂停", lock=1.0),
        dict(id="outro", kind="photo", img=P("p9_morning"), cap="终于睡好觉了", hi="睡好觉", zoom=[1.02, 1.1]),
    ]
    for b in out:
        b["start"], b["end"] = T[b["id"]]
    for i in range(len(out) - 1):  # 「重生/成仙」与「妈呀」之间原本隔着被挪走的那句：前一段延到下一段开头
        out[i]["end"] = out[i + 1]["start"]
    s = next(b for b in out if b["id"] == "sleep")
    cut = round(s["start"] + 2.05, 2)
    out.insert(out.index(s) + 1, dict(id="asleep", kind="photo", img=P("p8_sleep"), start=cut, end=s["end"], zoom=[1.04, 1.08]))
    s["end"] = cut
    o = out[-1]
    o["end"] = max(o["end"], round(voice_end + 0.25, 2))
    out.append(dict(id="end", kind="end", img=P("p9_morning"), start=o["end"], end=round(o["end"] + END_CARD, 2)))
    return out


def probe(p: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True).stdout)


def main() -> int:
    for d in ("artifacts", "assets/audio", "renders", "composition/public/audio", "composition/public/photo",
              "composition/public/app", "composition/public/music", "composition/public/fonts"):
        (PROJ / d).mkdir(parents=True, exist_ok=True)
    pub = PROJ / "composition/public"
    shutil.copy2(ICON, pub / "app/app_icon.png")
    shutil.copy2(PHONE, pub / "app/phone_center.png")
    bb = hook_beats(27.0) if HOOK else beats(27.0)
    need = sorted({b["img"] for b in bb} | {b.get("bg") for b in bb if b.get("bg")})
    missing = [n for n in need if not (PHOTOS / Path(n).name).exists()]
    if missing:
        print("✗ 还缺照片：", ", ".join(missing))
        return 1
    for n in need:  # 统一成 1080×1920（ChatGPT 出 1024×1536，2:3 → 裁成 9:16）
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(PHOTOS / Path(n).name), "-vf",
                        "scale=1280:1920:force_original_aspect_ratio=increase,crop=1080:1920", str(pub / n)], check=True)

    # 旁白：用户录音整条，归一到 −16 LUFS
    raw = PROJ / "assets/audio/voice_user.mp3"
    if HOOK:
        shutil.copy2(VOICE_ORIG, raw)
    elif VOICE_IN.exists():
        shutil.copy2(VOICE_IN, raw)
    voice = pub / "audio/voice.mp3"
    af = "loudnorm=I=-16:TP=-1.5:LRA=11"
    if HOOK:  # A + 静音 + 原 0–CUT_A + 原 CUT_B–；每段两头 15ms 淡入淡出防爆音
        fc = (f"[0:a]atrim={CUT_A}:{CUT_B},asetpts=PTS-STARTPTS,afade=t=in:d=0.015,areverse,afade=t=in:d=0.015,areverse[a];"
              f"anullsrc=r=24000:cl=mono,atrim=0:{GAP}[g];"
              f"[0:a]atrim=0:{CUT_A},asetpts=PTS-STARTPTS,areverse,afade=t=in:d=0.015,areverse[b];"
              f"[0:a]atrim={CUT_B},asetpts=PTS-STARTPTS,afade=t=in:d=0.015[c];"
              f"[a][g][b][c]concat=n=4:v=0:a=1,{af}[o]")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-filter_complex", fc, "-map", "[o]",
                        "-ar", "44100", "-b:a", "192k", str(voice)], check=True)
    else:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", af,
                        "-ar", "44100", "-b:a", "192k", str(voice)], check=True)
    vdur = probe(voice)
    bs = hook_beats(vdur) if HOOK else beats(vdur)
    lines = hook_lines() if HOOK else LINES
    total = bs[-1]["end"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(MUSIC), "-t", str(total + 0.5),
                    "-af", f"loudnorm=I=-14:TP=-2,afade=t=in:d=0.3,afade=t=out:st={total - 1.8:.2f}:d=1.8",
                    "-ar", "44100", "-b:a", "192k", str(pub / "music/bgm.mp3")], check=True)

    text = {k: t for k, _, _, t in lines}
    review = [dict(id=b["id"], label=b["kind"], thai="", start=b["start"], end=b["end"],
                   title=b.get("cap") or " / ".join(l for _, l in b.get("lines", [])) or "枕边",
                   sub=b.get("img", ""), text=text.get(b["id"], ""), credit="") for b in bs]
    props = dict(width=1080, height=1920, fps=FPS, totalSeconds=round(total, 3), totalFrames=int(round(total * FPS)),
                 voice=dict(src="audio/voice.mp3", at=0), bgm=dict(src="music/bgm.mp3", gain=0.10),
                 speak=[[a, b] for _, a, b, _ in lines], beats=bs, review_timeline=review)
    (PROJ / "composition/props.json").write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")

    script = {"version": "1.0", "project_id": PID,
              "sections": [dict(id=k, text=t) for k, _, _, t in lines],
              "metadata": {"series": "枕边 · 推广", "angle": "用户视角 · 短剧上头" + (" · 台词开场" if HOOK else ""),
                           "tts": {"engine": "user_recording", "file": "assets/audio/voice_user.mp3"}}}
    (PROJ / "artifacts/script.json").write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")
    (PROJ / "artifacts/_audio_durations.json").write_text(json.dumps({"voice": round(vdur, 3)}), encoding="utf-8")
    (PROJ / "project.json").write_text(json.dumps({"version": "1.0", "project_id": PID,
                                                   "title": "枕边 · 短剧上头（用户视角）", "pipeline_type": "photo-story"},
                                                  ensure_ascii=False, indent=2), encoding="utf-8")
    (PROJ / "artifacts/edit_decisions.json").write_text(json.dumps({
        "version": "1.0", "project_id": PID, "render_runtime": "remotion", "composition_mode": "atelier",
        "renderer_family": "bespoke",
        "bespoke": {"entry": str(PROJ / "composition/index.tsx"), "composition_id": "Drama",
                    "props_path": str(PROJ / "composition/props.json"), "public_dir": str(pub), "crf": 19,
                    "art_direction": "projects/_shared/bedside/Drama.tsx —— ChatGPT 写实照片 + 推近/手持晃动 + 抖音口播白字黑边"}},
        ensure_ascii=False, indent=2), encoding="utf-8")

    comp = PROJ / "composition"
    shutil.copy2(SRC / "Drama.tsx", comp / "Drama.tsx")
    shutil.copy2(SRC / "index_drama.tsx", comp / "index.tsx")
    shutil.copy2(SRC / "CjkFonts.tsx", comp / "CjkFonts.tsx") if (SRC / "CjkFonts.tsx").exists() else \
        shutil.copy2(SHARED / "CjkFonts.tsx", comp / "CjkFonts.tsx")
    for f in json.loads((SHARED / "fonts/cjk_faces.json").read_text()):
        shutil.copy2(SHARED / "fonts" / f["file"], pub / "fonts" / f["file"])
    print(f"✓ {PID}  {total:.2f}s  （旁白 {vdur:.2f}s）")

    if "--render" in sys.argv:
        sys.path.insert(0, str(REPO))
        from tools.video.video_compose import VideoCompose
        vers = [int(m.group(1)) for p in PROJ.glob("renders/*_v*.mp4") if (m := re.search(r"_v(\d+)\.mp4$", p.name))]
        out = PROJ / "renders" / f"{PID.replace('-', '_')}_v{max(vers, default=0) + 1}.mp4"
        entry = VideoCompose()._stage_atelier_project((comp / "index.tsx").resolve(), REPO / "remotion-composer")
        r = subprocess.run(["npx", "remotion", "render", str(entry), "Drama", str(out),
                            f"--props={(comp / 'props.json').resolve()}", f"--public-dir={pub.resolve()}",
                            "--codec", "h264", "--crf", "19", "--pixel-format", "yuv420p", "--audio-codec", "aac",
                            "--concurrency", "4", "--timeout=120000"], cwd=REPO / "remotion-composer", capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit(f"渲染失败\n{r.stderr[-2500:]}")
        print("  →", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
