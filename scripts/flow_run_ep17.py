#!/usr/bin/env python3
"""Resumable daily Google Flow runner for Ep17 (thai-1000-17-taxi).

- Checks remaining Flow credits before every clip; exits cleanly with code 4 if < 10.
- Approved anchor.png is attached to all 6 clips (hook, c1..c4, outro) to lock face, hair, white linen shirt + sunglasses, and Bangkok pink/yellow taxi street background.
- Saves clips to assets/flow_clips/ so it never collides with Doubao's assets/raw/.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FC = REPO / "projects/_shared/flow_live/flow_cdp.py"
PID = "thai-1000-17-taxi"
PROJ = REPO / "projects" / PID
FLOW_CLIPS = PROJ / "assets/flow_clips"
PROMPTS = PROJ / "assets/flow_prompts"
ANCHOR = PROJ / "assets/raw/anchor.png"
MIN_CREDITS = 10

CHAR = (
    "Vertical 9:16 single-shot medium close-up of a handsome, easygoing 28-year-old Thai man with warm tan skin, "
    "short neat natural black hair, relaxed sunny smile, wearing a crisp white linen short-sleeve button-down shirt "
    "with black sunglasses hooked on the front placket, standing on a bright Bangkok street with a pink Bangkok taxi "
    "and a yellow-green taxi softly blurred behind him. "
    "Keep the exact same man, hair, white linen shirt with hooked sunglasses, and Bangkok taxi street background as the attached reference image. "
    "Natural daylight bokeh, handheld smartphone vlog realism. "
    "CRITICAL: STRICTLY NO on-screen text, NO subtitles, NO captions, NO Chinese or Thai characters anywhere in the frame. "
    "Clear natural close-mic male voice, NO background music, exact lip-sync."
)

CLIPS = [
    ("hook", f"{CHAR} Action: He gestures casually toward the pink taxi behind him with a friendly knowing smile. "
     'Speech (clear natural Mandarin): "去泰国打车说错话，小心直接被绕路！记住这四句，上车直接用！" '
     "Generate video directly in 9:16 vertical format (720p, 8s)."),
    ("c1", f"{CHAR} Action: He raises one finger with a warm confident grin, leaning slightly toward the camera. "
     'Speech (Mandarin + authentic Thai): "第一句，" then clear authentic Thai "เปิดมิเตอร์ไหม，" pause 0.4s, then Mandarin "打表吗？上车前先问这句，司机不敢乱喊一口价。" '
     "Generate video directly in 9:16 vertical format (720p, 8s)."),
    ("c2", f"{CHAR} Action: He raises two fingers, then points straight ahead down the street with an easy smile. "
     'Speech (Mandarin + authentic Thai): "第二句，" then clear authentic Thai "ตรงไป，" pause 0.4s, then Mandarin "一直往前开！过路口指一下前方说这句，不怕绕远路。" '
     "Generate video directly in 9:16 vertical format (720p, 8s)."),
    ("c3", f"{CHAR} Action: He raises three fingers, then taps downward lightly toward the curb as if signaling a stop. "
     'Speech (Mandarin + authentic Thai): "第三句，" then clear authentic Thai "จอดตรงนี้，" pause 0.4s, then Mandarin "就停这里！看到目的地提前说，精准下车不坐过头。" '
     "Generate video directly in 9:16 vertical format (720p, 8s)."),
    ("c4", f"{CHAR} Action: He raises four fingers and gives a relaxed generous wave of his hand with a grin. "
     'Speech (Mandarin + authentic Thai): "第四句，" then clear authentic Thai "ไม่ต้องทอน，" pause 0.4s, then Mandarin "不用找了！零头不多大方说这句，下车体面又地道。" '
     "Generate video directly in 9:16 vertical format (720p, 8s)."),
    ("outro", f"{CHAR} Action: He smiles warmly, nods, and gives a friendly wave toward the camera. "
     'Speech (clear natural Mandarin): "这四句泰国打车实用口语学会了吗？点个收藏，去曼谷打车直接用！" '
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


def main() -> int:
    FLOW_CLIPS.mkdir(parents=True, exist_ok=True)
    PROMPTS.mkdir(parents=True, exist_ok=True)
    if not (ANCHOR.exists() and ANCHOR.stat().st_size > 20_000):
        raise SystemExit(f"Approved anchor missing: {ANCHOR}")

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
        st["anchor_uploaded"] = False
        stf.write_text(json.dumps(st, ensure_ascii=False, indent=1))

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
        out = FLOW_CLIPS / f"{name}.mp4"
        if out.exists() and out.stat().st_size > 200_000:
            print(f"→ {name} already done ({out.stat().st_size // 1024} KB), skip", flush=True)
            continue

        creds = get_credits()
        print(f"\n=== {PID} / {name} (credits={creds}) ===", flush=True)
        if creds < MIN_CREDITS:
            print(f"⏸ 积分不足（剩余 {creds} < {MIN_CREDITS}），今日优雅停机，明天重置后续跑剩余片段！", flush=True)
            return 4

        pf = PROMPTS / f"{name}.txt"
        pf.write_text(prompt, encoding="utf-8")

        for attempt in (1, 2):
            ra = fc("attach", str(ANCHOR), timeout=60)
            print(f"  [try {attempt}] attach:", ra.stdout.strip(), ra.stderr.strip(), flush=True)
            if ra.returncode != 0:
                print("  ⚠ anchor attach failed, stopping so character doesn't drift", flush=True)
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
            if r.returncode == 0:
                break
            if r.returncode == 6 and attempt == 1:
                print("  ↻ transient Flow generation error (0 credits deducted), retrying once...", flush=True)
                time.sleep(5)
                continue
            return r.returncode

        r = fc("save", str(out), timeout=180)
        print("  save:", r.stdout.strip(), r.stderr.strip(), flush=True)
        if r.returncode != 0:
            return r.returncode

        time.sleep(5)

    print(f"\n🎉 {PID} ALL 6 CLIPS COMPLETE!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
