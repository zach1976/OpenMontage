#!/usr/bin/env python3
"""连续生成 Ep04 + Ep05 全部 12 段 Google Flow 双语原声镜头，并自动降噪渲染两集。
内置偶发抖动自愈：若某段出现 Something went wrong / approve 超时，自动新建干净 Flow 项目重试一次。"""
from __future__ import annotations

import hashlib
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FLOW_CDP = REPO / "projects/_shared/flow_live/flow_cdp.py"

BATCH = [
    (
        "ep04",
        "thai-1000-flow-04-coquettish",
        [
            ("ep04_00_hook", "ep04_00_hook.txt"),
            ("ep04_01_ngon", "ep04_01_ngon.txt"),
            ("ep04_02_khitthueng", "ep04_02_khitthueng.txt"),
            ("ep04_03_jairaai", "ep04_03_jairaai.txt"),
            ("ep04_04_nanana", "ep04_04_nanana.txt"),
            ("ep04_05_outro", "ep04_05_outro.txt"),
        ],
    ),
    (
        "ep05",
        "thai-1000-flow-05-sarcasm",
        [
            ("ep05_00_hook", "ep05_00_hook.txt"),
            ("ep05_01_laewngai", "ep05_01_laewngai.txt"),
            ("ep05_02_roekha", "ep05_02_roekha.txt"),
            ("ep05_03_taamjai", "ep05_03_taamjai.txt"),
            ("ep05_04_rueang", "ep05_04_rueang.txt"),
            ("ep05_05_outro", "ep05_05_outro.txt"),
        ],
    ),
]


def md5(p: Path) -> str:
    return hashlib.md5(p.read_bytes()).hexdigest()


def run_cdp(*args: str, timeout: int = 900) -> int:
    r = subprocess.run([sys.executable, str(FLOW_CDP), *args], capture_output=True, text=True, timeout=timeout)
    out = (r.stdout + "\n" + r.stderr).strip()
    if out:
        print(f"[flow_cdp {args[0]}] rc={r.returncode}: {out[-220:]}", flush=True)
    return r.returncode


def run_episode(ep: str, pid: str, shots: list[tuple[str, str]]) -> int:
    proj = REPO / "projects" / pid
    clips_dir = proj / "assets/flow_clips"
    clips_dir.mkdir(parents=True, exist_ok=True)

    seen_md5 = {md5(p) for p in clips_dir.glob("*.mp4") if p.stat().st_size > 100_000}
    need = [(n, proj / "prompts" / fn) for n, fn in shots if not ((clips_dir / f"{n}.mp4").exists() and (clips_dir / f"{n}.mp4").stat().st_size > 100_000)]
    if need:
        print(f"\n=== [{ep}] 新建独立 Google Flow 项目（待生成 {len(need)} 段） ===", flush=True)
        if run_cdp("new") != 0:
            return 1

    for name, fn in shots:
        prompt_path = proj / "prompts" / fn
        dst = clips_dir / f"{name}.mp4"
        if dst.exists() and dst.stat().st_size > 100_000:
            print(f"✓ 跳过已存在：{dst.name}", flush=True)
            continue
        ok = False
        for attempt in range(2):
            print(f"▶ [{ep}] 生成 {name} (attempt {attempt + 1})...", flush=True)
            rc = run_cdp("send", str(prompt_path))
            if rc == 0:
                rc = run_cdp("approve")
            if rc == 0:
                rc = run_cdp("wait", "420")
            if rc == 0:
                rc = run_cdp("save", str(dst))
            if rc == 0 and dst.exists() and dst.stat().st_size > 100_000:
                h = md5(dst)
                if h in seen_md5:
                    time.sleep(3)
                    run_cdp("save", str(dst))
                    h = md5(dst)
                seen_md5.add(h)
                print(f"✓ [{ep}] 已保存：{dst.name} ({dst.stat().st_size} bytes · md5={h[:10]})", flush=True)
                ok = True
                break
            if rc in (4, 5):  # 额度不足或真人验证：立刻停机
                print(f"✗ [{ep}] 触发保护退出 rc={rc}，停止批次。", file=sys.stderr)
                return rc
            print(f"⚠️ [{ep}] {name} 遇偶发错误 rc={rc}，切新 Flow 项目重试...", flush=True)
            run_cdp("new")
            time.sleep(4)
        if not ok:
            print(f"✗ [{ep}] {name} 两次均失败，停止执行。", file=sys.stderr)
            return 1
        time.sleep(4)

    print(f"▶ [{ep}] 6 段镜头已齐，开始 htdemucs 降噪 + Remotion 渲染...", flush=True)
    r = subprocess.run([sys.executable, str(REPO / "scripts/build_flow_ep04_ep05.py"), ep, "--render"])
    return r.returncode


def main() -> int:
    for ep, pid, shots in BATCH:
        rc = run_episode(ep, pid, shots)
        if rc != 0:
            return rc
    print("\n🎉 Ep04 与 Ep05 全部生成、降噪并渲染完成！", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
