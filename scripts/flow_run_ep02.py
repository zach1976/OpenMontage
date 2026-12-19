#!/usr/bin/env python3
"""生成 Ep02（thai-1000-flow-02-refuse · 泰国人说这4句其实在婉拒你）全部 6 段 Google Flow 双语原声镜头。"""
from __future__ import annotations

import hashlib
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PID = "thai-1000-flow-02-refuse"
PROJ = REPO / "projects" / PID
FLOW_CDP = REPO / "projects/_shared/flow_live/flow_cdp.py"
CLIPS_DIR = PROJ / "assets/flow_clips"

SHOTS = [
    ("ep02_00_hook", PROJ / "prompts/ep02_00_hook.txt"),
    ("ep02_01_diao", PROJ / "prompts/ep02_01_diao.txt"),
    ("ep02_02_ogat", PROJ / "prompts/ep02_02_ogat.txt"),
    ("ep02_03_grengjai", PROJ / "prompts/ep02_03_grengjai.txt"),
    ("ep02_04_maipenrai", PROJ / "prompts/ep02_04_maipenrai.txt"),
    ("ep02_05_outro", PROJ / "prompts/ep02_05_outro.txt"),
]


def md5(p: Path) -> str:
    return hashlib.md5(p.read_bytes()).hexdigest()


def run_cdp(*args: str, timeout: int = 900) -> int:
    r = subprocess.run([sys.executable, str(FLOW_CDP), *args], capture_output=True, text=True, timeout=timeout)
    out = (r.stdout + "\n" + r.stderr).strip()
    if out:
        print(f"[flow_cdp {args[0]}] rc={r.returncode}: {out[-260:]}", flush=True)
    return r.returncode


def main() -> int:
    CLIPS_DIR.mkdir(parents=True, exist_ok=True)
    # 没有任何旧片时新建一个干净的 Flow 项目，避免网格混入上一集
    if not list(CLIPS_DIR.glob("ep02_*.mp4")):
        print("▶ 新建 Google Flow 项目（Ep02 独立网格）...", flush=True)
        rc = run_cdp("new")
        if rc != 0:
            return rc

    seen_md5 = {md5(p) for p in CLIPS_DIR.glob("*.mp4") if p.stat().st_size > 100_000}
    for name, prompt_path in SHOTS:
        dst = CLIPS_DIR / f"{name}.mp4"
        if dst.exists() and dst.stat().st_size > 100_000:
            print(f"✓ 跳过已存在：{dst.name} ({dst.stat().st_size} bytes)", flush=True)
            continue
        print(f"▶ 开始生成 {name} ...", flush=True)
        for step in [("send", str(prompt_path)), ("approve",), ("wait", "420"), ("save", str(dst))]:
            rc = run_cdp(*step)
            if rc != 0:
                print(f"✗ {name} 在 {step[0]} 失败 (rc={rc})，停止执行。", file=sys.stderr)
                return rc
        h = md5(dst)
        if h in seen_md5:
            print(f"⚠️ {dst.name} 与已有文件 MD5 重复 ({h})，重试抓取最新缩略图...", flush=True)
            time.sleep(3)
            run_cdp("save", str(dst))
            h = md5(dst)
        seen_md5.add(h)
        print(f"✓ 已保存：{dst.name} ({dst.stat().st_size} bytes · md5={h[:10]})", flush=True)
        time.sleep(4)

    print("✓ Ep02 全部 6 段双语原声镜头已就绪！", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
