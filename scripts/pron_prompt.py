#!/usr/bin/env python3
"""AI 演员提示词的「不给谐音」规则（2026-12-18 用户：「所有的泰语发音和越南语的发音需要做校验，不要给人物谐音」）。

- has_homophone(text)：提示词里还在让演员念中文谐音 → 返回命中的片段（空列表＝干净）。
- to_native(text)：把「用泰语腔调说“怒 盼 泰，”（泰语 นวดแผนไทย，发音就是…）」改写成
  「用标准泰语（清晰、慢一点、声调准确）说“นวดแผนไทย，”」。
- expected_strings(text, lang)：从提示词里抽出演员要说的泰文 / 越南语原文（verify_pronunciation.py 用）。

画面上给观众看的谐音（高频词卡、词卡 xie 字段）是另一回事，不归这里管。

    python3 scripts/pron_prompt.py --fix projects/<pid>/doubao_clips.json [...]   # 只改还没拍的段
    python3 scripts/pron_prompt.py --check projects/<pid>/doubao_clips.json [...]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

TH = "฀-๿"
CJK = "一-鿿"
NATIVE_TH = "用标准泰语（清晰、慢一点、声调准确）说"
NATIVE_VI = "用标准越南语（清晰、慢一点、声调准确）说"

HEAD_TH = ("台词与口型（全程自然清晰的原声直出，无背景音乐，普通话标准清晰；泰语部分直接用标准泰语念引号里的泰文原文，"
           "发音清晰、语速慢一点、声调准确，口型完全同步）：\n")

# 让演员念中文近似音的写法（命中任何一条就不许提交）
_MARKERS = [
    r"腔调", r"近似读音", r"近似音", r"发音就是", r"读作", r"谐音", r"中文读音",
    # “เผ็ด，”（配）：泰文引号后面跟一个只含汉字的括号
    rf"[{TH}][^”\"]*[”\"]\s*（[{CJK} ]+）",
    # （麦 沙掰）这种「汉字 空格 汉字」的注音括号
    rf"（[{CJK}]{{1,3}}(?: [{CJK}]{{1,3}})+）",
]
_MARK_RE = re.compile("|".join(f"(?:{m})" for m in _MARKERS))


_OLD_HEAD_CLAUSE = "泰语台词用泰语腔调念引号里的中文近似读音，括号里的泰文只作参考不要念出来"
NEW_HEAD_CLAUSE = "泰语台词直接用标准泰语念引号里的泰文原文，发音清晰、语速慢一点、声调准确"


def native_head(head: str) -> str:
    """只换掉「念中文近似读音」那一句，其余（POV、不说话时闭嘴）原样保留；换不掉就用默认头。"""
    new = head.replace(_OLD_HEAD_CLAUSE, NEW_HEAD_CLAUSE)
    return new if not has_homophone(new) else HEAD_TH


def has_homophone(text: str) -> list[str]:
    return [m.group(0) for m in _MARK_RE.finditer(text or "")]


_REWRITE = re.compile(
    rf"用泰语腔调说“(?P<homo>[^”]*?)(?P<p>[，,。！!]?)”\s*（泰语\s*(?P<th>[{TH}][{TH} ]*?)\s*(?:[，,][^）]*)?）"
)


def _native_th(homo: str, th: str) -> str:
    th = th.strip()
    parts = [p.strip() for p in re.split(r"[，,、]", homo) if p.strip()]
    th_parts = th.split()
    if len(parts) > 1 and len(th_parts) == len(parts):
        return "，".join(th_parts)
    if len(parts) > 1 and len(set(parts)) == 1 and len(th_parts) == 1:
        return "，".join([th] * len(parts))      # “麦 奔 莱，麦 奔 莱” → ไม่เป็นไร，ไม่เป็นไร
    return th


def to_native(text: str) -> str:
    out = _REWRITE.sub(lambda m: f"{NATIVE_TH}“{_native_th(m.group('homo'), m.group('th'))}{m.group('p')}”", text)
    return out


def expected_strings(text: str, lang: str) -> list[str]:
    """演员要说出口的外语原文。泰语：所有泰文片段；越南语：引号里不含汉字、含拉丁字母的片段。"""
    seen: list[str] = []
    if lang == "th":
        for m in re.finditer(rf"[{TH}]+(?:[ ，,、]+[{TH}]+)*", text):
            s = m.group(0)
            if s not in seen:
                seen.append(s)
    else:
        for m in re.finditer(r"[“\"]([^”\"]+)[”\"]", text):
            s = m.group(1).strip()
            if re.search(f"[{CJK}]", s) or not re.search(r"[A-Za-zÀ-ỹ]", s):
                continue
            if s not in seen:
                seen.append(s)
    return seen


def fix_clips_json(path: Path, write: bool = True) -> dict:
    """只改还没拍的段（assets/raw/<name>.mp4 不在）。已拍的段原样留着，返回清单。"""
    cfg = json.loads(path.read_text(encoding="utf-8"))
    raw = path.parent / "assets/raw"
    rep = {"pid": path.parent.name, "rewritten": [], "shot_homophone": [], "head_fixed": False, "left": []}
    lang = "vi" if path.parent.name.startswith("viet") else "th"
    for c in cfg["clips"]:
        shot = (raw / f"{c['name']}.mp4").exists()
        if shot:
            sent = raw.parent / "prompts" / f"{c['name']}.txt"
            if has_homophone(sent.read_text(encoding="utf-8") if sent.exists() else c["lines"]):
                rep["shot_homophone"].append(c["name"])
            continue
        if has_homophone(c["lines"]):
            new = to_native(c["lines"])
            if new != c["lines"]:
                c["lines"] = new
                rep["rewritten"].append(c["name"])
            if has_homophone(new):
                rep["left"].append((c["name"], has_homophone(new)))
    if lang == "th" and has_homophone(cfg.get("head", "")):
        cfg["head"] = native_head(cfg["head"])
        rep["head_fixed"] = True
    if write and (rep["rewritten"] or rep["head_fixed"]):
        path.write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    return rep


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "--check"
    bad = 0
    for p in sys.argv[2:]:
        rep = fix_clips_json(Path(p), write=(mode == "--fix"))
        print(json.dumps(rep, ensure_ascii=False))
        bad += len(rep["left"])
    return 2 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())


def guard(text: str, where: str = "") -> None:
    """★ 2026-12-19 用户：「一定要定死，绝对不可以给谐音」。所有往豆包 / Flow 提交提示词的最底层函数都调它，
    命中谐音写法直接退出码 5，不提交。不要绕过、不要加开关；文案有问题就改文案（--fix）。"""
    bad = has_homophone(text)
    if bad:
        print(f"⛔ {where} 提示词里有中文谐音写法 {bad}，拒绝提交。只许写泰文/越南文原文。", flush=True)
        raise SystemExit(5)
