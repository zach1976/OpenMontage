#!/usr/bin/env python3
"""Verify Vietnamese raw clips duration, audio stream, and spoken Vietnamese transcript via faster-whisper."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def probe(p: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", str(p)],
        capture_output=True, text=True, check=True,
    ).stdout
    return json.loads(out)


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python3 scripts/verify_viet_audio.py <project_id> [more...]")
        return 1

    from faster_whisper import WhisperModel
    model = WhisperModel("small", device="cpu", compute_type="int8")

    for pid in sys.argv[1:]:
        raw = REPO / "projects" / pid / "assets/raw"
        clips = sorted(raw.glob("part*.mp4"))
        print(f"\n=== {pid} ({len(clips)} clips) ===", flush=True)
        for c in clips:
            info = probe(c)
            dur = float(info["format"]["duration"])
            streams = [s["codec_type"] for s in info.get("streams", [])]
            segs, meta = model.transcribe(str(c), language="vi", beam_size=3)
            txt = " | ".join(f"[{s.start:.1f}-{s.end:.1f}s] {s.text.strip()}" for s in segs)
            print(f"  {c.name}: dur={dur:.2f}s streams={streams} -> {txt}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
