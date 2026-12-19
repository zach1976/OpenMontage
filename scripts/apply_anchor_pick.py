#!/usr/bin/env python3
"""把定妆照挑选页复制出来的结果落地：选中的候选 → assets/raw/anchor.png。
即梦图左上角有「AI生成」角标：按 build 时的约定裁掉顶部 7%（再等比补回 9:16，人物居中不受影响）。

    pbpaste | python3 scripts/apply_anchor_pick.py -
    python3 scripts/apply_anchor_pick.py "定妆照选择 thai-1000-18-spicy=anchor_cand_A_1 ..."
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parent.parent


def main() -> int:
    text = sys.stdin.read() if sys.argv[1:] == ["-"] else " ".join(sys.argv[1:])
    picks = re.findall(r"([a-z0-9-]+)=(anchor_cand_[A-Za-z0-9_]+)", text)
    if not picks:
        print("没解析到选择结果", file=sys.stderr)
        return 2
    for pid, name in picks:
        raw = REPO / "projects" / pid / "assets/raw"
        src = raw / f"{name}.png"
        if not src.exists():
            print(f"✗ {pid}: 找不到 {src.name}", file=sys.stderr)
            continue
        im = Image.open(src).convert("RGB")
        w, h = im.size
        # 角标在左上角约 (0..18% w, 0..6% h)：裁掉顶部 7%，左右对称裁到仍是 9:16
        top = round(h * 0.07)
        nh = h - top
        nw = round(nh * 9 / 16)
        left = max(0, (w - nw) // 2)
        im = im.crop((left, top, left + min(nw, w), h))
        im.save(raw / "anchor.png")
        (raw / "anchor_source.txt").write_text(f"{name}.png（用户在挑选页选定）\n", encoding="utf-8")
        print(f"✓ {pid}: {name} → anchor.png {im.size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
