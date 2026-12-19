#!/usr/bin/env python3
"""Resumable daily Google Flow runner for Ep09 (thai-1000-flow-09-bargain).

- Checks remaining Flow credits before every clip; exits cleanly with code 4 if < 24.
- Generates `hook` first, extracts `anchor.png` from `hook.mp4`, then attaches `anchor.png`
  as an ingredient for `c1..outro` to lock face, hairstyle, outfit, and background across days.
- Skips already-downloaded clips so running again tomorrow resumes seamlessly.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FC = REPO / "projects/_shared/flow_live/flow_cdp.py"
PID = "thai-1000-flow-09-bargain"
PROJ = REPO / "projects" / PID
RAW = PROJ / "assets/raw"
PROMPTS = PROJ / "assets/prompts"
ANCHOR = RAW / "anchor.png"
MIN_CREDITS = 24

CHAR = (
    "Vertical 9:16 single-shot medium close-up of a cheerful 25-year-old Thai woman with a sleek low bun "
    "secured with a dark wooden hairpin, no bangs, small gold hoop earrings, wearing a terracotta-rust linen top, "
    "standing at a warm Chiang Mai weekend craft market stall at dusk with woven bamboo lanterns softly blurred "
    "in the background. Warm golden natural bokeh, handheld smartphone vlog realism. "
    "CRITICAL: STRICTLY NO on-screen text, NO subtitles, NO captions, NO Chinese or Thai characters anywhere in the frame. "
    "Clear natural close-mic female voice, NO background music, exact lip-sync."
)

CLIPS = [
    (
        "hook",
        f"{CHAR} "
        "Action: She holds up a hand gently with a playful knowing smile straight to camera. "
        'Speech (clear natural Mandarin): "去泰国夜市砍价，千万别直接说太贵！学会这四句，老板立刻给你底价！" '
        "Generate video directly in 9:16 vertical format (720p, 8s).",
    ),
    (
        "c1",
        f"{CHAR} "
        "Keep the exact same woman, sleek low bun with wooden hairpin, terracotta-rust linen top, and warm craft market background from the attached reference image. "
        "Action: She raises one finger with a warm friendly smile to camera. "
        'Speech (Mandarin + authentic Thai): "第一句，" then clear authentic Thai "ลดหน่อยได้ไหม，" pause 0.4s, then Mandarin "能便宜一点吗？语气超礼貌，夜市最百搭！" '
        "Generate video directly in 9:16 vertical format (720p, 8s).",
    ),
    (
        "c2",
        f"{CHAR} "
        "Keep the exact same woman, sleek low bun with wooden hairpin, terracotta-rust linen top, and warm craft market background from the attached reference image. "
        "Action: She raises two fingers and tilts her head with a gentle apologetic smile to camera. "
        'Speech (Mandarin + authentic Thai): "第二句，" then clear authentic Thai "แพงไปหน่อย，" pause 0.4s, then Mandarin "有点小贵哦！加个หน่อย语气软软的，老板绝不生气！" '
        "Generate video directly in 9:16 vertical format (720p, 8s).",
    ),
    (
        "c3",
        f"{CHAR} "
        "Keep the exact same woman, sleek low bun with wooden hairpin, terracotta-rust linen top, and warm craft market background from the attached reference image. "
        "Action: She raises three fingers and gestures playfully like holding two items, smiling brightly. "
        'Speech (Mandarin + authentic Thai): "第三句，" then clear authentic Thai "ซื้อสองอันลดได้ไหม，" pause 0.4s, then Mandarin "买两个能打折吗？这招摊主最吃，基本直接给好价！" '
        "Generate video directly in 9:16 vertical format (720p, 8s).",
    ),
    (
        "c4",
        f"{CHAR} "
        "Keep the exact same woman, sleek low bun with wooden hairpin, terracotta-rust linen top, and warm craft market background from the attached reference image. "
        "Action: She raises four fingers and gives a cheeky wink as if about to stroll away. "
        'Speech (Mandarin + authentic Thai): "第四句，" then clear authentic Thai "เดี๋ยวเดินดูก่อนนะ，" pause 0.4s, then Mandarin "我再逛逛看！转身大法一用，老板马上喊你回来！" '
        "Generate video directly in 9:16 vertical format (720p, 8s).",
    ),
    (
        "outro",
        f"{CHAR} "
        "Keep the exact same woman, sleek low bun with wooden hairpin, terracotta-rust linen top, and warm craft market background from the attached reference image. "
        "Action: She smiles warmly, nods, and points playfully toward the viewer. "
        'Speech (clear natural Mandarin): "你去泰国夜市砍过最狠的一次是多少？点个收藏，下次逛街直接用！" '
        "Generate video directly in 9:16 vertical format (720p, 8s).",
    ),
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

    # Start a new Flow project only if no clip has been saved yet for Ep09
    have_any = any((RAW / f"{name}.mp4").exists() for name, _ in CLIPS)
    if not have_any:
        creds = get_credits()
        print(f"Google Flow credits: {creds}", flush=True)
        if creds < MIN_CREDITS:
            print(f"✗ 积分不足（{creds} < {MIN_CREDITS}），今日收工，明天重置后续跑。", flush=True)
            return 4
        r = fc("new", timeout=90)
        print("new:", r.stdout.strip(), r.stderr.strip(), flush=True)
        if r.returncode != 0:
            return r.returncode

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

        if name != "hook":
            ensure_anchor()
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
