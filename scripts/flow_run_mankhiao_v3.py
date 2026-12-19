#!/usr/bin/env python3
"""生成 v3（全片零外挂 TTS · Google Flow 原生中泰双语口型直出）所需的 5 段新镜头。

已复用：test_01_bilingual_mankhiao.mp4（词 1：น่าหมั่นเขี้ยว）
本次生成（5 × 24 = 120 credits）：
  · v3_00_hook.mp4      — 钩子（中文原声）
  · v3_02_taailaew.mp4  — 词 2（ตายแล้ว น่ารักจัง 双语原声）
  · v3_03_baa.mp4       — 词 3（บ้าเอ๊ย 双语原声）
  · v3_04_aitaao.mp4    — 词 4（ไอ้ต้าว 双语原声）
  · v3_05_outro.mp4     — 片尾（中文原声）
"""
from __future__ import annotations

import hashlib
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
    ("v3_00_hook", PROJ / "prompts/v3_00_hook.txt"),
    ("v3_02_taailaew", PROJ / "prompts/v3_02_taailaew.txt"),
    ("v3_03_baa", PROJ / "prompts/v3_03_baa.txt"),
    ("v3_04_aitaao", PROJ / "prompts/v3_04_aitaao.txt"),
    ("v3_05_outro", PROJ / "prompts/v3_05_outro.txt"),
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
            print(f"⚠️ 警告：{dst.name} 与已有文件 MD5 重复 ({h})，尝试重新进入网格保存最新缩略图...", flush=True)
            time.sleep(3)
            run_cdp("save", str(dst))
            h = md5(dst)
        seen_md5.add(h)
        print(f"✓ 已保存：{dst.name} ({dst.stat().st_size} bytes · md5={h[:10]})", flush=True)
        time.sleep(4)

    print("✓ v3 全部 5 段新镜头已就绪！", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
