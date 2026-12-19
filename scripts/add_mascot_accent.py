#!/usr/bin/env python3
"""越南语南北口音各集接上吉祥物（2026-12-18 用户指令）：拷 Mascot.tsx / index.tsx、拷姿势图、props 写入 mascot。

    python3 scripts/add_mascot_accent.py viet-1000-accent-01-gi [...]
"""
import json, shutil, struct, sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ACC = REPO / "projects/_shared/accent"
SRC = REPO / "projects/_shared/mascot/viet"

for pid in sys.argv[1:]:
    comp = REPO / "projects" / pid / "composition"
    shutil.copy2(ACC / "Mascot.tsx", comp / "Mascot.tsx")
    shutil.copy2(ACC / "index.tsx", comp / "index.tsx")
    dst = comp / "public/mascot"; dst.mkdir(parents=True, exist_ok=True)
    ar = {}
    for f in sorted(SRC.glob("*.png")):
        if f.stem == "sheet":
            continue
        shutil.copy2(f, dst / f.name)
        w, h = struct.unpack(">II", f.read_bytes()[16:24]); ar[f.stem] = round(w / h, 4)
    pj = comp / "props.json"; d = json.loads(pj.read_text(encoding="utf-8"))
    d["mascot"] = ar; pj.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    print(pid, sorted(ar))
