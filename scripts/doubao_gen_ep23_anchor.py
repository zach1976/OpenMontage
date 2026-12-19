#!/usr/bin/env python3
"""Ep23 叠词（thai-1000-23-double）主持人定妆照候选：豆包免费出图（Seedream），3 个造型各 1 张。
产出 assets/raw/anchor_cand_{A,B,C}.png，用户挑定后再改名 anchor.png（SERIES_RULES：新人物先定妆、等确认）。"""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import doubao_run_ep17 as db
from doubao_gen_viet_portraits import gen_one

REPO = Path(__file__).resolve().parent.parent
RAW = REPO / "projects/thai-1000-23-double/assets/raw"
TAB = sys.argv[1] if len(sys.argv) > 1 else "C4AE38C00A38C90DBE653381A7B210EE"
TAIL = "直视镜头自然微笑，人物居中、头顶上方留白充足，真实皮肤质感，无美颜磨皮、无韩系冷白滤镜，画面里没有任何文字、招牌字、水印。"
CANDS = {
    "A": "只生成单张完整竖屏9:16真人实拍半身肖像照（严禁拼图或分屏）：地道泰国本土长相，一位22岁甜美俏皮的泰国女生，自然健康小麦肤色、圆圆的笑眼、齐刘海、乌黑长发扎成两个低双马尾，身穿奶白色短袖T恤配浅粉色背带裙，站在曼谷水果冷饮小摊前（身后碎冰上摆着芒果、西瓜和椰子，彩色遮阳伞，背景柔和虚化）。" + TAIL,
    "B": "只生成单张完整竖屏9:16真人实拍半身肖像照（严禁拼图或分屏）：地道泰国本土长相，一位24岁开朗爱笑的泰国女生，自然暖蜜肤色、明亮大眼、黑色短波波头、戴一对小圆耳钉，身穿薄荷绿短袖针织开衫，坐在曼谷老城区街边奶茶铺的木凳上（身后不锈钢冷饮柜和暖黄灯串柔和虚化）。" + TAIL,
    "C": "只生成单张完整竖屏9:16真人实拍半身肖像照（严禁拼图或分屏）：地道泰国本土长相，一位25岁温柔可爱的泰国女生，自然小麦肤色、弯弯笑眼、乌黑微卷长发半扎一个小丸子，身穿浅黄色泡泡袖短袖上衣，站在曼谷夜市小吃摊旁（身后暖黄串灯、热气腾腾的锅和人群柔和虚化）。" + TAIL,
}

def main():
    cdp = db.connect(TAB)
    try:
        for k, p in CANDS.items():
            out = RAW / f"anchor_cand_{k}.png"
            if out.exists() and out.stat().st_size > 30_000:
                print("skip", out); continue
            gen_one(cdp, f"Ep23-{k}", p, out)
    finally:
        cdp.close()

if __name__ == "__main__":
    main()
