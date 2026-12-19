#!/usr/bin/env python3
"""一键驱动 Google Flow 生成 thai-1000-flow-01-mankhiao 的 3 段 9:16 镜头并自动合成渲染。

完全沿用 doubao_daily.py 的防冲突与停机守卫机制：
  · Chrome 锁被占（rc 3）排队等待（最多 90 分钟）
  · 出现登录过期 / 人机验证（rc 5）或额度不足（rc 4）立即停止并汇报
  · 已下载好的镜头自动跳过，支持断点续跑
  · 3 段全部落盘后自动调用 scripts/build_flow_mankhiao.py --render 渲染成片并生成 review.html

用法：
    python3 scripts/flow_run_mankhiao.py
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PID = "thai-1000-flow-01-mankhiao"
PROJ = REPO / "projects" / PID
FLOW_CDP = REPO / "projects/_shared/flow_live/flow_cdp.py"
CLIPS_DIR = PROJ / "assets/flow_clips"
SHOTS = [
    ("shot_01_hook", PROJ / "prompts/shot_01_hook.txt"),
    ("shot_02_cafe_react", PROJ / "prompts/shot_02_cafe_react.txt"),
    ("shot_03_sweet_outro", PROJ / "prompts/shot_03_sweet_outro.txt"),
]
LOCK_WAIT = 90 * 60


def run_cdp(*args: str, timeout: int = 1200) -> int:
    t0 = time.time()
    while True:
        r = subprocess.run(
            [sys.executable, str(FLOW_CDP), *args],
            capture_output=True, text=True, timeout=timeout,
        )
        out = (r.stdout + "\n" + r.stderr).strip()
        if r.returncode == 3 and time.time() - t0 < LOCK_WAIT:
            print(f"[wait] .lock-chrome 被占，90 秒后重试 ({args[0]})...", flush=True)
            time.sleep(90)
            continue
        if out:
            print(f"[flow_cdp {args[0]}] rc={r.returncode}: {out[-300:]}", flush=True)
        return r.returncode


def main() -> int:
    CLIPS_DIR.mkdir(parents=True, exist_ok=True)
    for name, prompt_path in SHOTS:
        dst = CLIPS_DIR / f"{name}.mp4"
        if dst.exists() and dst.stat().st_size > 100_000:
            print(f"✓ 跳过已存在镜头：{dst.name} ({dst.stat().st_size} bytes)", flush=True)
            continue
        print(f"▶ 开始生成 {name} ...", flush=True)
        rc = run_cdp("send", str(prompt_path))
        if rc != 0:
            print(f"✗ send 失败 (rc={rc})，停止执行。", file=sys.stderr)
            return rc
        rc = run_cdp("approve")
        if rc != 0:
            print(f"✗ approve 失败 (rc={rc})，停止执行。", file=sys.stderr)
            return rc
        rc = run_cdp("wait", "600")
        if rc != 0:
            print(f"✗ wait 失败 (rc={rc})，停止执行。", file=sys.stderr)
            return rc
        rc = run_cdp("save", str(dst))
        if rc != 0:
            print(f"✗ save 失败 (rc={rc})，停止执行。", file=sys.stderr)
            return rc
        print(f"✓ 已保存：{dst}", flush=True)
        time.sleep(5)

    print("▶ 3 段 Flow 镜头已全部就绪，开始 Remotion 渲染与审片页生成...", flush=True)
    r = subprocess.run([sys.executable, str(REPO / "scripts/build_flow_mankhiao.py"), "--render"])
    return r.returncode


if __name__ == "__main__":
    raise SystemExit(main())
