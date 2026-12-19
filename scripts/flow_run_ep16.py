#!/usr/bin/env python3
"""Resumable daily Google Flow runner for Ep16 (thai-1000-16-bar-refuse).

- Checks remaining Flow credits before every clip; exits cleanly with code 4 if < 24.
- 定妆照 anchor.png 已由用户审定，所有段（含 hook）都挂它 to lock face, hairstyle, outfit, and background across days.
- Skips already-downloaded clips so running again tomorrow resumes seamlessly.
"""
from __future__ import annotations

import json
import subprocess
import sys
import os
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FC = REPO / "projects/_shared/flow_live/flow_cdp.py"
PID = "thai-1000-16-bar-refuse"
PROJ = REPO / "projects" / PID
RAW = PROJ / "assets/raw"
PROMPTS = PROJ / "assets/prompts"
ANCHOR = RAW / "anchor.png"
MIN_CREDITS = 10  # 2026-12-05 实测新版 Flow 每段 8s 扣 10

CHAR = (
    "Vertical 9:16 single-shot medium close-up of a relaxed, charming 29-year-old Thai man with warm tan skin, "
    "slightly messy short black hair, easy friendly smile, wearing a dark navy textured short-sleeve Cuban-collar shirt, "
    "sitting at a wooden table in a Bangkok open-air bar at night with warm string lights and tropical plants softly blurred behind him. "
    "Keep the exact same man, hair, navy shirt and bar background as the attached reference image. "
    "Warm natural bokeh, handheld smartphone vlog realism. "
    "CRITICAL: STRICTLY NO on-screen text, NO subtitles, NO captions, NO Chinese or Thai characters anywhere in the frame. "
    "Clear natural close-mic male voice, NO background music, exact lip-sync."
)

CLIPS = [
    ("hook", f"{CHAR} Action: He leans toward the camera with a knowing grin and waves one hand as if refusing another glass. "
     'Speech (clear natural Mandarin): "在泰国酒吧被朋友一直劝酒？别硬喝！学会这四句，体面又不扫兴！" '
     "Generate video directly in 9:16 vertical format (720p, 8s)."),
    ("c1", f"{CHAR} Action: He raises one finger, then waves his hand with a tired laugh. "
     'Speech (Mandarin + authentic Thai): "第一句，" then clear authentic Thai "ไม่ไหวแล้ว，" pause 0.4s, then Mandarin "不行了，喝不动啦！摆摆手一说，朋友都懂。" '
     "Generate video directly in 9:16 vertical format (720p, 8s)."),
    ("c2", f"{CHAR} Action: He raises two fingers and squints playfully, pretending to be a little tipsy. "
     'Speech (Mandarin + authentic Thai): "第二句，" then clear authentic Thai "เมาแล้ว，" pause 0.4s, then Mandarin "我醉了！装一下也行，泰国朋友就不会再灌你。" '
     "Generate video directly in 9:16 vertical format (720p, 8s)."),
    ("c3", f"{CHAR} Action: He raises three fingers and gives a soft apologetic smile, hands pressed together politely. "
     'Speech (Mandarin + authentic Thai): "第三句，" then clear authentic Thai "ขอกลับก่อนนะ，" pause 0.4s, then Mandarin "我先回去啦！加个นะ语气软，不伤感情。" '
     "Generate video directly in 9:16 vertical format (720p, 8s)."),
    ("c4", f"{CHAR} Action: He raises four fingers and shrugs with a confident grin, tapping his wrist like a watch. "
     'Speech (Mandarin + authentic Thai): "第四句，" then clear authentic Thai "พรุ่งนี้มีงาน，" pause 0.4s, then Mandarin "明天要上班！终极理由，谁都没法反驳。" '
     "Generate video directly in 9:16 vertical format (720p, 8s)."),
    ("outro", f"{CHAR} Action: He smiles warmly, nods and points toward the viewer. "
     'Speech (clear natural Mandarin): "下次被劝酒，就用这四句全身而退！点个收藏，去泰国直接用！" '
     "Generate video directly in 9:16 vertical format (720p, 8s)."),
]


def fc(*args: str, timeout: int = 600) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(FC), *args],
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def get_credits() -> int:
    r = fc("credits", timeout=60)
    if r.returncode != 0:
        print("✗ failed to read credits:", r.stderr.strip(), flush=True)
        sys.exit(r.returncode)
    data = json.loads(r.stdout.strip().splitlines()[-1])
    return int(data["credits"])


def ensure_anchor():
    if ANCHOR.exists() and ANCHOR.stat().st_size > 20_000:
        return
    hook = RAW / "hook.mp4"
    if not hook.exists():
        return
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", "2.0", "-i", str(hook), "-frames:v", "1", str(ANCHOR)],
        check=True,
    )
    print(f"  ✓ extracted anchor frame: {ANCHOR.name} ({ANCHOR.stat().st_size // 1024} KB)", flush=True)


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    PROMPTS.mkdir(parents=True, exist_ok=True)

    # 每个 Flow 号各有自己的项目：本号状态文件里还没有 Ep16 项目就新建一个
    acct = os.environ.get("FLOW_ACCOUNT", "")
    stf = Path.home() / ".cache/google_flow" / (f"video_state_{acct}.json" if acct else "video_state.json")
    st = json.loads(stf.read_text()) if stf.exists() else {}
    if st.get("ep") != PID:
        creds = get_credits()
        print(f"Google Flow credits: {creds}", flush=True)
        if creds < MIN_CREDITS:
            print(f"✗ 积分不足（{creds} < {MIN_CREDITS}），今日收工，明天重置后续跑。", flush=True)
            return 4
        r = fc("new", timeout=90)
        print("new:", r.stdout.strip(), r.stderr.strip(), flush=True)
        if r.returncode != 0:
            return r.returncode
        st = json.loads(stf.read_text()) if stf.exists() else {}
        st["ep"] = PID
        stf.write_text(json.dumps(st, ensure_ascii=False, indent=1))

    # 新项目里没有素材，attach 无物可加：先把已审定的定妆照上传进本号的项目
    st = json.loads(stf.read_text()) if stf.exists() else {}
    if not st.get("anchor_uploaded"):
        r = fc("upload", str(ANCHOR), timeout=120)
        print("upload:", r.stdout.strip(), r.stderr.strip(), flush=True)
        if r.returncode == 6:
            print("⏸ 等用户在 Flow 页面点 I agree 后重跑", flush=True)
            return 6
        if r.returncode != 0:
            return r.returncode
        st = json.loads(stf.read_text()) if stf.exists() else {}
        st["anchor_uploaded"] = True
        stf.write_text(json.dumps(st, ensure_ascii=False, indent=1))

    for name, prompt in CLIPS:
        out = RAW / f"{name}.mp4"
        if out.exists() and out.stat().st_size > 200_000:
            print(f"→ {name} already done ({out.stat().st_size // 1024} KB), skip", flush=True)
            if name == "hook":
                ensure_anchor()
            continue

        creds = get_credits()
        print(f"\n=== {PID} / {name} (credits={creds}) ===", flush=True)
        if creds < MIN_CREDITS:
            print(f"⏸ 积分不足（剩余 {creds} < {MIN_CREDITS}），今日优雅停机，明天重置后续跑剩余片段！", flush=True)
            return 4

        pf = PROMPTS / f"{name}.txt"
        pf.write_text(prompt, encoding="utf-8")

        if True:
            if ANCHOR.exists():
                ra = fc("attach", str(ANCHOR), timeout=60)
                print("  attach:", ra.stdout.strip(), ra.stderr.strip(), flush=True)
                if ra.returncode != 0:
                    print("  ⚠ anchor attach failed, stopping so hairstyle doesn't drift", flush=True)
                    return ra.returncode

        r = fc("send", str(pf), timeout=90)
        if r.returncode != 0:
            print("  ✗ send failed:", r.stdout.strip(), r.stderr.strip(), flush=True)
            return r.returncode
        print("  sent", flush=True)

        r = fc("approve", timeout=120)
        print("  approve:", r.stdout.strip(), r.stderr.strip(), flush=True)
        if r.returncode != 0:
            return r.returncode

        r = fc("wait", "480", timeout=520)
        print("  wait:", r.stdout.strip(), r.stderr.strip(), flush=True)
        if r.returncode != 0:
            return r.returncode

        r = fc("save", str(out), timeout=180)
        print("  save:", r.stdout.strip(), r.stderr.strip(), flush=True)
        if r.returncode != 0:
            return r.returncode

        if name == "hook":
            ensure_anchor()
        time.sleep(5)

    print(f"\n🎉 {PID} ALL 6 CLIPS COMPLETE!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
