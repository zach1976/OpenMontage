#!/usr/bin/env python3
"""seed_viet_new5_1219 的单集项目收尾：把批量底盘（composition/ep01/props.json + publish_batch.json）
摊平成单项目结构，好让 check_screen_text / verify_audio_coverage / build_review_page / build_batch_review /
push_to_videopublisher 都按普通项目处理。

- composition/props.json  = ep01/props.json ＋ speak（speechRanges 转成 [[起, 止], ...]，verify_audio_coverage 用）
- artifacts/publish.json  = publish_batch.json 里那一条
- renders/<slug>_v1.mp4    = renders/ep01.mp4 的硬链接副本（文件名带版本，审片页和 push 取最新一版）

    python3 scripts/finalize_viet_new5_1219.py <pid> [...]
"""
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

for pid in sys.argv[1:]:
    proj = REPO / "projects" / pid
    d = json.loads((proj / "composition/ep01/props.json").read_text())
    d["speak"] = [[r["start"], r["end"]] for r in d.get("speechRanges", [])]
    (proj / "composition/props.json").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
    pub = json.loads((proj / "artifacts/publish_batch.json").read_text())["episodes"][0]
    (proj / "artifacts/publish.json").write_text(json.dumps(pub, ensure_ascii=False, indent=1) + "\n")
    src = proj / "renders/ep01.mp4"
    if src.exists():
        n = 1
        while (proj / f"renders/{pub['slug']}_v{n}.mp4").exists() and \
                os.stat(proj / f"renders/{pub['slug']}_v{n}.mp4").st_ino != os.stat(src).st_ino:
            n += 1
        dst = proj / f"renders/{pub['slug']}_v{n}.mp4"
        if not dst.exists():
            os.link(src, dst)
        print(pid, d["durationSeconds"], "s →", dst.name)
