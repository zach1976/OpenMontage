#!/usr/bin/env python3
"""高频词批量出片：配音 → 排时间轴 → 渲染 → 校验 → 合并审片页。2026-12-13。

Codex 的沙盒不能联网（edge-tts 解析不了域名）、也起不了 Chromium，所以这一步在本机跑。

    python3 scripts/hf_batch_produce.py <review_name> <pid>...

edge-tts 批量会被限流：串行，缺段的项目留到下一轮再补（轮间 sleep），别加并发重试。
不入库：只出片和审片页，用户审过才 push。
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PY = sys.executable


def run(*a, **kw):
    return subprocess.run([str(x) for x in a], capture_output=True, text=True, **kw)


def tts_done(pid: str) -> bool:
    proj = REPO / "projects" / pid
    s = json.load(open(proj / "artifacts/script.json"))
    units = s["metadata"]["tts_units"]
    d = proj / "artifacts/_audio_durations.json"
    have = json.load(open(d)) if d.exists() else {}
    return all(u["id"] in have for u in units)


def render(pid: str) -> Path:
    proj = REPO / "projects" / pid
    vers = [int(m.group(1)) for p in proj.glob("renders/*_v*.mp4") if (m := re.search(r"_v(\d+)\.mp4$", p.name))]
    out = proj / "renders" / f"{pid.replace('-', '_')}_v{max(vers, default=0) + 1}.mp4"
    r = run("npx", "--prefix", REPO / "remotion-composer", "remotion", "render",
            proj / "composition/index.tsx", "HF", out,
            "--props", proj / "composition/props.json",
            "--public-dir", proj / "composition/public",
            "--codec", "h264", "--crf", "18", "--pixel-format", "yuv420p", "--concurrency", "4",
            cwd=REPO, timeout=1800)
    if r.returncode != 0 or not out.exists():
        raise RuntimeError(r.stderr[-800:])
    return out


def dur(p: Path) -> float:
    r = run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p)
    return float(r.stdout.strip() or 0)


def main() -> int:
    name, pids = sys.argv[1], sys.argv[2:]
    pending = list(pids)
    for rnd in range(1, 9):
        if not pending:
            break
        print(f"=== TTS 第 {rnd} 轮，待补 {len(pending)} 集", flush=True)
        nxt = []
        for pid in pending:
            run(PY, REPO / "scripts/synth_narration.py", pid, timeout=900)
            if not tts_done(pid):
                nxt.append(pid)
            time.sleep(20)
        pending = nxt
        if pending:
            time.sleep(120)
    if pending:
        print("✗ 配音始终没补齐:", pending, flush=True)

    ok = []
    for pid in pids:
        if pid in pending:
            continue
        b = run(PY, REPO / "scripts/hf_build.py", REPO / "projects" / pid)
        if b.returncode != 0:
            print(f"✗ {pid} hf_build: {b.stderr[-300:]}", flush=True)
            continue
        c = run(PY, REPO / "scripts/check_screen_text.py", pid)
        try:
            out = render(pid)
        except Exception as e:  # noqa: BLE001
            print(f"✗ {pid} render: {e}", flush=True)
            continue
        a = run(PY, REPO / "scripts/verify_audio_coverage.py", pid)
        d = dur(out)
        flag = "" if d <= 60 else "  ⚠ 超 60 秒"
        print(f"✓ {pid} {out.name} {d:.1f}s 文字检查rc={c.returncode} 音频rc={a.returncode}{flag}", flush=True)
        ok.append(pid)

    if ok:
        r = run(PY, REPO / "scripts/build_batch_review.py", name, *ok)
        print(r.stdout.strip()[-300:], flush=True)
    print("DONE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
