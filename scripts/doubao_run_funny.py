#!/usr/bin/env python3
"""趣味泰语单人口播通用豆包 runner：读 projects/<pid>/doubao_clips.json（char + clips），复用 doubao_run_ep15 流程。
已完成的段跳过；额度用完退出码 4。
    python3 -u scripts/doubao_run_funny.py <pid> [tab_id]
"""
from __future__ import annotations
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import doubao_run_ep15 as base
import pron_prompt

REPO = Path(__file__).resolve().parent.parent
# 2026-12-18 用户：「不要给人物谐音」—— 演员只拿泰文原文，不再给中文近似读音（规则与检查在 pron_prompt.py）
HEAD = pron_prompt.HEAD_TH
TAIL = "要求：全程单镜头不切镜，人物长相发型服装与参考图保持100%一致，表情生动，无任何画面文字或字幕。"

def main() -> int:
    pid = sys.argv[1]
    proj = REPO / "projects" / pid
    cfg = json.loads((proj / "doubao_clips.json").read_text(encoding="utf-8"))
    base.PROJ = proj
    base.PROMPTS = proj / "assets/prompts"
    base.RAW = proj / "assets/raw"
    base.ANCHOR = base.RAW / "anchor.png"
    # 2026-12-18：doubao_clips.json 可带自己的 head / tail（POV 小剧情、越南语集用），不带就用上面的默认值
    head, tail = cfg.get("head", HEAD), cfg.get("tail", TAIL)
    base.CLIPS = [(c["name"], f"{cfg['char']}\n{head}{c['lines']}\n{tail}") for c in cfg["clips"]]
    # 还没拍的段里只要还在教演员念谐音，就不提交（已拍的段会被 base 跳过，不检查）
    bad = [(n, pron_prompt.has_homophone(pr)) for n, pr in base.CLIPS
           if not (base.RAW / f"{n}.mp4").exists() and pron_prompt.has_homophone(pr)]
    if bad:
        print(f"⛔ {pid} 提示词里还有中文谐音写法，拒绝提交：{bad}\n"
              f"   先跑 python3 scripts/pron_prompt.py --fix projects/{pid}/doubao_clips.json", flush=True)
        return 5
    if len(sys.argv) > 2:
        sys.argv = [sys.argv[0], sys.argv[2]]
    else:
        sys.argv = [sys.argv[0]]
    return base.main()

if __name__ == "__main__":
    raise SystemExit(main())
