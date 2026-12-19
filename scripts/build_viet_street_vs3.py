#!/usr/bin/env python3
"""VS3 viet-street-03-day-off：在西贡问「如果明天不用上班，最想做什么？」

    python3 scripts/build_viet_street_vs3.py [--keep] [--no-render]
流程见 scripts/viet_street_build.py；版式在 composition/VietStreetVS3.tsx。
注意 assets/raw/part1_take1.mp4 是废弃旧条，不用、不删。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from viet_street_build import Cfg, build  # noqa: E402

CFG = Cfg(
    pid="viet-street-03-day-off",
    slug="viet_street_03_day_off",
    comp="VietStreetVS3",
    intro_text="在西贡，问如果明天不用上班，最想做什么？",
    freeze_t=3.8,  # 第一位（上班族女生）开怀笑的那一帧；她的镜头 4.5s 就切，预告第一刀要在切点前收住
)

if __name__ == "__main__":
    build(CFG, render="--no-render" not in sys.argv, keep="--keep" in sys.argv)
