#!/usr/bin/env python3
"""Unified builder for Vietnamese single-presenter episodes V01-V15 (supports both Doubao 4-clip and Flow 6-clip modes).

Usage:
    python3 scripts/build_viet_single.py v01 --mode=doubao [--dry-props]
    python3 scripts/build_viet_single.py v01 --mode=flow [--no-mascot] [--visual-only]

--visual-only：素材没变、只改画面时用 —— 沿用上一版 composition/props.json 的全部时间轴，
               broll.mp4 已被挪进 _scratch_discard 的就挪回来，不重跑 htdemucs，音轨与上一版同源。

吉祥物（2026-12-18 用户：真人片也要带动画人物）默认开：scripts/real_mascot.py 按人脸检测逐卡选站位，
站在卡片上沿的角上，绝不挡脸；封面和片尾不出。卡片上沿 y 见 CARD_TOP。
中间产物不再 rm：挪到 projects/_scratch_discard/<pid>/<时间>/（can_deleted.md 已登记）。
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ICON = REPO / "projects/_shared/viet_live/app_icon.png"
BGM = REPO / "projects/_shared/bgm/catchphrase_ep01.mp3"  # 12-23 原 public/series 已被磁盘清理搬走
BGM_BY_EP = {"v08": REPO / "projects/_shared/music/flow_viet_30.mp3"}
FPS = 30
DISCARD = REPO / "projects/_scratch_discard"
# 卡片上沿 y（吉祥物脚踩的位置）。V04/V05 的卡是 top 定位；V06–V15 的卡是 bottom:545 定位、高度随内容，
# 约 330–380px，取 1000（略高于实际上沿 → 她最多悬在卡片上方一点，不会压到卡片字）。
# V08 四张卡按当前文案各行均能排下。最高卡约 283px：边框和内距 54，
# 四行高 76.8 + 39 + 60 + 35，行距 4 + 10 + 4；上沿 1920 - 545 - 283 ≈ 1092。
CARD_TOP = {"v04": 1185, "v05": 1188, "v06": 1065, "v07": 1045, "v08": 1092}
CARD_TOP_DEFAULT = 1000
DELOGO_DOUBAO = "delogo=x=20:y=25:w=235:h=72,delogo=x=495:y=1195:w=205:h=55"

COMPONENTS = {
    "v01": ("viet-1000-01-coffee-order", "VietCoffeeV01"),
    "v02": ("viet-1000-02-grab-taxi", "VietTaxiV02"),
    "v03": ("viet-1000-03-bargain", "VietBargainV03"),
    "v04": ("viet-1000-04-yummy-pho", "VietPhoV04"),
    "v05": ("viet-1000-05-praise-cute", "VietCuteV05"),
    # V06–V15：组件各集独立（各自 composition/*.tsx），文案在各集 script_plan.json
    "v06": ("viet-1000-06-hotel-checkin", "VietHotelV06"),
    "v07": ("viet-1000-07-feel-unwell", "VietPharmacyV07"),
    "v08": ("viet-1000-08-rainy-day", "VietRainV08"),
    "v09": ("viet-1000-09-pay-money", "VietReceiptV09"),
    "v10": ("viet-1000-10-lost-help", "VietMapV10"),
    "v11": ("viet-1000-11-miss-remember", "VietNhoV11"),
    "v12": ("viet-1000-12-awkward", "VietBlushV12"),
    "v13": ("viet-1000-13-tired-work", "VietBatteryV13"),
    "v14": ("viet-1000-14-annoyed", "VietTrafficV14"),
    "v15": ("viet-1000-15-add-friend", "VietChatV15"),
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


def stash(p: Path, pid: str):
    """不 rm：挪进 projects/_scratch_discard/<pid>/<时间>/。"""
    if not p.exists():
        return
    dst = DISCARD / pid / time.strftime("%Y%m%d_%H%M%S") / p.name
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(p), str(dst))


def main() -> int:
    key = (sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "v01").lower()
    mode = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--mode=")), "doubao")
    dry_props = "--dry-props" in sys.argv
    with_mascot = "--no-mascot" not in sys.argv
    visual_only = "--visual-only" in sys.argv
    # Flow 偶尔在单段里烧进乱码字幕：--delogo c2=240:1185:300:62（原片 720x1280 坐标，可重复给多个）
    flow_delogo: dict[str, str] = {}
    for a in sys.argv:
        if a.startswith("--delogo="):
            seg, box = a.split("=", 1)[1].split("=", 1)
            x, y, w, h = box.split(":")
            flow_delogo.setdefault(seg, "")
            flow_delogo[seg] += f"delogo=x={x}:y={y}:w={w}:h={h},"

    pid, comp_id = COMPONENTS[key]
    # 2026-12-18 用户：发音必须校验 —— 有 FAIL 的段不许出片，除非显式 --allow-pron-fail
    sys.path.insert(0, str(REPO / "scripts"))
    import verify_pronunciation
    import real_mascot
    sys.argv = verify_pronunciation.gate(pid, sys.argv)
    proj = REPO / "projects" / pid
    pub = proj / "composition/public"
    for d in ("artifacts", "assets/segs", "qa_frames", "renders",
              "composition/public/app", "composition/public/music", "composition/public/video", "composition/public/fonts"):
        (proj / d).mkdir(parents=True, exist_ok=True)

    plan = json.loads((proj / "script_plan.json").read_text(encoding="utf-8"))
    shutil.copy2(ICON, pub / "app/app_icon.png")
    shutil.copy2(REPO / "projects/_shared/CjkFonts.tsx", proj / "composition/CjkFonts.tsx")
    shutil.copy2(REPO / "projects/_shared/VietLiveFonts.tsx", proj / "composition/VietLiveFonts.tsx")
    for f in (REPO / "projects/_shared/fonts").glob("*.woff2"):
        shutil.copy2(f, pub / "fonts" / f.name)
    for f in (REPO / "projects/_shared/viet_live/fonts").glob("*.ttf"):
        shutil.copy2(f, pub / "fonts" / f.name)

    if visual_only:
        broll = pub / "video/broll.mp4"
        if not broll.exists():
            old = sorted(DISCARD.glob(f"{pid}/*/broll.mp4"))
            if not old:
                raise SystemExit("--visual-only 需要上一版的 broll.mp4（composition/public/video/ 或 _scratch_discard/）")
            shutil.move(str(old[-1]), str(broll))
        prev = json.loads((proj / "composition/props.json").read_text(encoding="utf-8"))
        cards, outro_start, hook_end = prev["cards"], prev["outro"]["start"], prev["hook"]["end"]
        total = prev["totalFrames"] / FPS
    elif dry_props:
        hook_end = 3.2
        outro_start = 36.2
        cards = []
        for idx, c in enumerate(plan["cards"]):
            st = hook_end if idx == 0 else 10.0 * idx
            en = 10.0 * (idx + 1) if idx < 3 else outro_start
            cards.append({
                **c, "start": st, "end": en, "dur": round(en - st, 3),
                "vi1": [round(st + 0.9, 3), round(st + 2.4, 3)],
                "zh1": [round(st + 2.4, 3), round(en - 0.15, 3)],
                "vi2": [round(st + 0.9, 3), round(st + 2.4, 3)],
            })
        total = 40.0
    elif mode == "doubao":
        raw_clips = [proj / f"assets/raw/clip{i}.mp4" for i in (1, 2, 3, 4)]
        for p in raw_clips:
            if not p.exists():
                raise SystemExit(f"缺素材：{p}")
        segs, durs = [], []
        for i, src in enumerate(raw_clips, 1):
            out = proj / f"assets/segs/clip{i}.mp4"
            run("ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
                "-vf", f"{DELOGO_DOUBAO},scale=1080:1920:flags=lanczos,fps={FPS}",
                "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k", str(out))
            segs.append(out)
            durs.append(dur(out))
        t1, t2, t3 = durs[0], durs[0] + durs[1], durs[0] + durs[1] + durs[2]
        hook_end = 3.35
        outro_start = t3 + 6.15
        windows = [
            (hook_end, t1),
            (t1, t2),
            (t2, t3),
            (t3, outro_start),
        ]
        cards = []
        for c, (st, en) in zip(plan["cards"], windows):
            cards.append({
                **c, "start": round(st, 3), "end": round(en, 3), "dur": round(en - st, 3),
                "vi1": [round(st + 0.85, 3), round(st + 2.45, 3)],
                "zh1": [round(st + 2.45, 3), round(en - 0.12, 3)],
                "vi2": [round(st + 0.85, 3), round(st + 2.45, 3)],
            })
    else:
        flow_keys = ["hook", "c1", "c2", "c3", "c4", "outro"]
        segs, durs_map = [], {}
        for idx, k in enumerate(flow_keys):
            src = proj / f"assets/flow_clips/{k}.mp4"
            if not src.exists():
                raise SystemExit(f"缺素材：{src}")
            out = proj / f"assets/segs/{idx:02d}_{k}.mp4"
            run("ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
                "-vf", f"{flow_delogo.get(k, '')}scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps={FPS}",
                "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k", str(out))
            segs.append(out)
            durs_map[k] = dur(out)
        # 2026-12-18 用户两次打回：片尾必须口播「越南语千词，在越南生活够用了」，
        # 而且片尾一出现就**去掉人物旁白**，直接上品牌口播 → outro 段只留画面（截到口播长度），音轨换成品牌句
        brand = REPO / "projects/_shared/brand_outro/viet1000_brand_outro_short.mp3"
        bd = dur(brand) + 0.9
        o_seg = segs[-1]
        o_new = proj / f"assets/segs/{len(segs) - 1:02d}_outro_brand.mp4"
        run("ffmpeg", "-y", "-loglevel", "error", "-i", str(o_seg), "-i", str(brand),
            "-filter_complex", "[1:a]adelay=250|250,apad[a]", "-map", "0:v", "-map", "[a]",
            "-t", f"{bd:.2f}", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k", str(o_new))
        segs[-1] = o_new
        durs_map["outro"] = dur(o_new)
        hook_end = round(durs_map["hook"] - 0.12, 3)
        t_cur = durs_map["hook"]
        cards = []
        for idx, c in enumerate(plan["cards"], 1):
            cd = durs_map[f"c{idx}"]
            st, en = round(t_cur, 3), round(t_cur + cd, 3)
            # script_plan 里可写 flow_span=[越南语开口, 越南语收口, 中文开口]（段内秒，人声轨实测）；没写用旧的固定值
            v0, v1, z0 = c.get("flow_span", [0.8, 2.4, 2.4])
            cards.append({
                **c, "start": st, "end": en, "dur": round(cd, 3),
                "vi1": [round(st + v0, 3), round(st + v1, 3)],
                "zh1": [round(st + z0, 3), round(en - 0.12, 3)],
                "vi2": [round(st + v0, 3), round(st + v1, 3)],
            })
            t_cur += cd
        outro_start = round(t_cur, 3)

    if not dry_props and not visual_only:
        lst = proj / "assets/segs/list.txt"
        lst.write_text("".join(f"file '{p}'\n" for p in segs), encoding="utf-8")
        raw_concat = proj / "assets/segs/concat_raw.mp4"
        run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(raw_concat))
        total = dur(raw_concat)

        raw_wav = proj / "assets/segs/raw_audio.wav"
        run("ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_concat), "-vn", "-ar", "44100", "-ac", "2", str(raw_wav))
        demucs_dir = proj / "assets/demucs"
        stash(demucs_dir, pid)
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
        bgm = BGM_BY_EP.get(key, BGM)
        loop_args = ["-stream_loop", "-1"] if key in BGM_BY_EP else []
        run(
            "ffmpeg", "-y", "-loglevel", "error", *loop_args, "-i", str(bgm), "-t", f"{total + 0.5:.2f}",
            "-af", f"loudnorm=I=-14:TP=-2,afade=t=in:d=0.4,afade=t=out:st={total - 1.8:.2f}:d=1.8",
            "-ar", "44100", "-b:a", "192k", str(pub / "music/bgm.mp3"),
        )

    props = {
        "totalFrames": round(total * FPS),
        "broll": "video/broll.mp4",
        "bgm": {"src": "music/bgm.mp3", "gain": 0.09 if key in BGM_BY_EP else 0.04},
        "hook": {"start": 0.0, "dur": round(hook_end, 3), "poster": plan["hook"]["poster"], "end": round(hook_end, 3)},
        "cards": cards,
        "outro": {
            "start": round(outro_start, 3),
            "dur": round(total - outro_start, 3),
            "line1": "越南语千词",
            "line2": "在越南生活够用了",
        },
    }
    real_mascot.install(proj, "viet")     # index.tsx 总是 import RealMascot，dry-props 也要有这个文件
    if with_mascot and not dry_props:
        props["mascot"] = real_mascot.plan(
            pub / "video/broll.mp4",
            [{"id": c["id"], "start": c["start"], "end": c["end"], "speak": c["vi1"], "side": c.get("mascot_side")}
             for c in cards],
            card_top=CARD_TOP.get(key, CARD_TOP_DEFAULT), lang="viet", hide_at=outro_start,
            report=proj / "artifacts/mascot_plan.json")
    (proj / "composition/props.json").write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    (proj / "composition/index.tsx").write_text(real_mascot.wrap_index(comp_id), encoding="utf-8")
    (proj / "project.json").write_text(
        json.dumps({"version": "1.0", "project_id": pid, "title": plan["title"], "pipeline_type": "video-edit"},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (proj / "artifacts/script.json").write_text(
        json.dumps({
            "version": "1.0", "project_id": pid,
            "sections": [{"id": "hook", "text": plan["hook"]["narration_zh"]}]
                        + [{"id": f"c{it['id']:02d}", "text": f"{it['viet']}：{it['narration_zh']}"} for it in cards]
                        + [{"id": "outro", "text": "越南语千词，在越南生活够用了"}],
            "metadata": {"series": plan["series"], "title": plan["title"]},
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    chk = subprocess.run([sys.executable, str(REPO / "scripts/check_screen_text.py"), pid], capture_output=True, text=True)
    print(chk.stdout.strip())
    if chk.returncode != 0:
        raise SystemExit(chk.stderr or "check_screen_text failed")

    if dry_props:
        stash(pub / "fonts", pid)
        return 0

    vers = [int(m.group(1)) for p in proj.glob("renders/*_v*.mp4") if (m := re.search(r"_v(\d+)\.mp4$", p.name))]
    out_mp4 = proj / "renders" / f"{pid.replace('-', '_')}_v{max(vers, default=0) + 1}.mp4"
    run(
        "npx", "--prefix", str(REPO / "remotion-composer"), "remotion", "render",
        str(proj / "composition/index.tsx"), comp_id, str(out_mp4),
        "--props", str(proj / "composition/props.json"),
        "--public-dir", str(pub),
        "--codec", "h264", "--crf", "18", "--pixel-format", "yuv420p", "--concurrency", "4", "--timeout", "240000",  # 12-24 机器忙时字体加载超 30 秒会整片失败
    )
    print(f"  → 成片: {out_mp4}", flush=True)
    if with_mascot:
        real_mascot.check(proj)

    qa_times = [("cover", 0.0)] + [(f"card{it['id']}", round(it["start"] + 3.2, 2)) for it in cards] + [("outro", round(outro_start + 1.5, 2))]
    for name, ts in qa_times:
        run("ffmpeg", "-y", "-loglevel", "error", "-ss", str(ts), "-i", str(out_mp4), "-vframes", "1", str(proj / f"qa_frames/{name}.jpg"))
    shutil.copy2(proj / "qa_frames/cover.jpg", proj / "artifacts/_poster.jpg")

    run(sys.executable, str(REPO / "scripts/build_review_page.py"), pid)

    for p in (proj / "assets/segs", proj / "assets/demucs", pub / "video/broll.mp4", pub / "fonts"):
        stash(p, pid)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
