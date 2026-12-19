#!/usr/bin/env python3
"""ThaiLearningCards 产线（实拍招牌识字等）接上吉祥物（2026-12-18 用户指令：新一批每条都要有动画人物）。

拷姿势图到 remotion-composer/public/mascot/<lang>/，各集 props.json 写入 mascot（姿势 → 宽/高）、mascotDir，
并给每个跟读词算出 drillAt（再念一遍 + 跟读空档开始的时刻，人物在这里换成「领读」）。
同时写一份 props.outro（片尾只许 icon ＋ 品牌名 ＋ 定位句，供 check_screen_text 核）。
**assemble_thai_learning_batch.py 重跑后要再跑一次本脚本**（assemble 会重写 props.json）。

    python3 scripts/add_mascot_signboard.py viet-signboard-real-202612 [--lang viet]
"""
import argparse, json, shutil, struct, subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def dur(p: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True, check=True).stdout)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("project_id")
    ap.add_argument("--lang", default="viet")
    a = ap.parse_args()
    src = REPO / "projects/_shared/mascot" / a.lang
    rel = f"mascot/{a.lang}"
    dst = REPO / "remotion-composer/public" / rel
    dst.mkdir(parents=True, exist_ok=True)
    ar = {}
    for f in sorted(src.glob("*.png")):
        if f.stem == "sheet":
            continue
        shutil.copy2(f, dst / f.name)
        w, h = struct.unpack(">II", f.read_bytes()[16:24])
        ar[f.stem] = round(w / h, 4)
    proj = REPO / "projects" / a.project_id
    audio = proj / "assets/audio"
    for pj in sorted(proj.glob("composition/ep*/props.json")):
        eid = pj.parent.name
        d = json.loads(pj.read_text())
        d["mascot"], d["mascotDir"] = ar, rel
        for i, item in enumerate(d["items"], 1):
            for j, (w, wt) in enumerate(zip(item.get("breakdown", []), item.get("wordTimings", [])), 1):
                if w.get("drill"):    # 与 assemble 同一算法：0.3 留白 + 再念一遍 + max(0.9, td+0.35) 跟读空档
                    td = dur(audio / f"{eid}_{i:02d}_word{j:02d}_th_x.mp3")
                    wt["drillAt"] = round(wt["end"] - td - max(0.9, td + 0.35) - 0.05, 3)
                else:
                    wt.pop("drillAt", None)
        vi = "越南语" in d["seriesName"]
        d["outro"] = {"brand": "越南语千词" if vi else "泰语千词", "slogan": "在越南生活够用了" if vi else "在泰国生活够用了"}
        pj.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
        print(eid, "mascot", sorted(ar), "drills", sum("drillAt" in wt for it in d["items"] for wt in it.get("wordTimings", [])))


if __name__ == "__main__":
    main()
