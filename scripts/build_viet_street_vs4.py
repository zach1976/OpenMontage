#!/usr/bin/env python3
"""VS4 viet-street-04-small-joy：在河内问「最近让你最开心的一件小事是什么？」

    python3 scripts/build_viet_street_vs4.py [--keep] [--no-render]
流程见 scripts/viet_street_build.py；版式在 composition/VietStreetVS4.tsx。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from viet_street_build import Cfg, build  # noqa: E402

CFG = Cfg(
    pid="viet-street-04-small-joy",
    slug="viet_street_04_small_joy",
    comp="VietStreetVS4",
    intro_text="在河内，问最近最开心的一件小事是什么？",
    freeze_t=2.75,  # 第一位（女大学生）看镜头微笑的那一帧
)

if __name__ == "__main__":
    build(CFG, render="--no-render" not in sys.argv, keep="--keep" in sys.argv)
