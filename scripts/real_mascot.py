#!/usr/bin/env python3
"""真人片（豆包 / Flow 演员口播）的吉祥物叠加层 —— 站位自动算，默认开启。

2026-12-18 用户：「最近的这一批需要检查一下，尽可能的都带上动画人物形象」。
动画/教学片早就有她了，缺的是真人片。真人片的规矩：

  * 绝不挡演员的脸和嘴：逐张卡在 broll 上做人脸检测（OpenCV Haar，本地零费用），
    选离脸远的那个下角；脸太宽就往边上贴、缩小；实在放不下这张卡就不出（记在 mascot_plan）。
  * 封面第 0 帧不出。片尾也出（2026-12-18 用户：「结尾部分最好也出现动画人物」）：站在
    「在X生活够用了」下方正中（OUTRO_SPOT），先指着品牌再点赞；片尾仍然不加任何文字。
    片尾版式不同的 builder 传 outro_spot=…，不要她就传 outro_spot=None。
  * 站在卡片上沿的角上（脚踩卡片顶边），尽量落在 y 240–1380，不压卡片文字。
  * 动作：卡片出现指着 → 说泰语/越南语时张嘴领读 → 跟读空档（有的话）侧耳听 → 卡片末尾点赞。

画的部分在 projects/_shared/mascot/RealMascot.tsx。各集的创意组件一行不改：
index.tsx 用 wrap_index() 生成的包装层把 <RealMascot> 叠在组件上面。

接进 builder（build_doubao_funny.py / build_viet_single.py 已接；新写的真人片 builder 照抄）：

    import real_mascot
    real_mascot.install(proj, "thai")                       # 拷姿势图 + RealMascot.tsx
    props["mascot"] = real_mascot.plan(broll, cards, card_top=1150, lang="thai", hide_at=outro_start,
                                       report=proj / "artifacts/mascot_plan.json")
    index_src = real_mascot.wrap_index(comp)                # 代替原来的 index.tsx 文本
    ...渲染完...
    real_mascot.check(proj)                                 # 逐 0.2 秒复核：她的框和脸框不许相交

cards 里每张要有 start / end（秒，全片时间），speak=[a,b]（演员说外语的时间窗），可选 gap=[a,b]（跟读空档）。
关掉：props 里不写 mascot（或 builder 加 --no-mascot）。

CLI：
    python3 scripts/real_mascot.py check <project_id>       # 对已渲片子复核，写 artifacts/mascot_check.json
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SHARED = REPO / "projects/_shared/mascot"
POSES = ("point", "speak", "listen", "thumbs")
FRAME_W = 1080
# 没检出脸时按演员居中口播的常见位置兜底（x 300–780, y 330–1080）
DEFAULT_FACE = (300, 330, 780, 1080)
EDGE_MARGINS = (40, 22, 12)
HEIGHTS = (440, 420, 400, 380, 360, 340, 320)   # 320 只在演员整张卡左右晃、两边都紧时用（V05 第 2 张）
OUTRO_SPOT = {"cx": 540, "bottom": 1560, "h": 400, "flip": False}   # 片尾：品牌字（止于 y≈1130）下方
FACE_PAD = 26          # 脸框四周再让出的像素
CHIN_EXTRA = 0.14      # Haar 框底边大约在嘴下沿，往下再让出一截下巴


def _ar(lang: str) -> dict[str, float]:
    from PIL import Image
    out = {}
    for p in POSES:
        im = Image.open(SHARED / lang / f"{p}.png")
        out[p] = round(im.size[0] / im.size[1], 4)
    return out


def install(proj: Path, lang: str) -> None:
    """拷姿势图到 composition/public/mascot/，拷 RealMascot.tsx 到 composition/。"""
    dst = proj / "composition/public/mascot"
    dst.mkdir(parents=True, exist_ok=True)
    for p in POSES:
        shutil.copy2(SHARED / lang / f"{p}.png", dst / f"{p}.png")
    shutil.copy2(SHARED / "RealMascot.tsx", proj / "composition/RealMascot.tsx")


def wrap_index(comp: str) -> str:
    return (
        'import React from "react";\n'
        'import { AbsoluteFill, Composition, registerRoot } from "remotion";\n'
        f'import {{ {comp} }} from "./{comp}";\n'
        'import { RealMascot } from "./RealMascot";\n'
        '// 吉祥物叠加层（scripts/real_mascot.py）：组件本身不改，props.mascot 没有就不画\n'
        f'const WithMascot: React.FC<any> = (p) => (\n'
        f'  <AbsoluteFill><{comp} {{...p}} /><RealMascot m={{p.mascot}} /></AbsoluteFill>\n'
        ');\n'
        'registerRoot(() => (\n'
        f'  <Composition id="{comp}" component={{WithMascot}} fps={{30}} width={{1080}} height={{1920}}\n'
        '    durationInFrames={30} defaultProps={{} as any}\n'
        '    calculateMetadata={({ props }: any) => ({ durationInFrames: props.totalFrames || 30, fps: 30 })} />\n'
        '));\n'
    )


# ---------------------------------------------------------------------------
# 人脸
# ---------------------------------------------------------------------------
_casc = None
_eyes = None


def _faces_at(cap, t: float) -> list[tuple[int, int, int, int]]:
    """t 秒那一帧里的脸（x0,y0,x1,y1）。框的上半截里要检得出眼睛才算脸
    （Ep20 的粉色小风扇、胸口的格纹都被 Haar 当过脸），再只留最大那张和跟它差不多大的。"""
    import cv2
    global _casc, _eyes
    if _casc is None:
        _casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        _eyes = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_eye.xml")
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, fr = cap.read()
    if not ok:
        return []
    g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
    fs = _casc.detectMultiScale(g, 1.1, 6, minSize=(140, 140))
    fs = [(x, y, w, h) for (x, y, w, h) in fs
          if len(_eyes.detectMultiScale(g[y:y + h * 6 // 10, x:x + w], 1.1, 4, minSize=(w // 10, w // 10)))]
    if not len(fs):
        return []
    big = max(int(w) for (_, _, w, _) in fs)
    return [(int(x), int(y), int(x + w), int(y + h)) for (x, y, w, h) in fs if w >= big * 0.6]


def _pad(b):
    x0, y0, x1, y1 = b
    return (x0 - FACE_PAD, y0 - FACE_PAD, x1 + FACE_PAD, y1 + int((y1 - y0) * CHIN_EXTRA) + FACE_PAD)


def _union(bs):
    return (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))


def _hit(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def face_box(cap, start: float, end: float, n: int | None = None):
    n = n or max(12, int((end - start) / 0.35))     # 每 0.35 秒一帧：演员转头/前倾也要算进来
    boxes, found = [], 0
    for k in range(n):
        fs = _faces_at(cap, start + (end - start) * (k + 0.5) / n)
        if fs:
            found += 1
            boxes += [_pad(b) for b in fs]
    if found < n * 0.3:          # 侧脸/低头检不出 → 并上默认脸区，宁可保守
        boxes.append(_pad(DEFAULT_FACE))
    return _union(boxes), found


def mascot_box(spot: dict, ar_max: float, k: float = 1.08):
    # 入场弹簧会过冲一点、常驻还有上下浮 → 选站位时框放大 8% 再比；复核"真碰到"时用 k=1（实际画出来的框）
    w = spot["h"] * ar_max * k
    return (spot["cx"] - w / 2, spot["bottom"] - spot["h"] * k - 6, spot["cx"] + w / 2, spot["bottom"] + 6)


def plan(broll: Path, cards: list[dict], card_top, lang: str, hide_at: float, report: Path | None = None,
         outro_spot: dict | None = OUTRO_SPOT) -> dict:
    """cards: [{start,end,speak,gap?}]；card_top: 卡片上沿 y（数字，或每张卡一个的列表）。返回 props.mascot。"""
    import cv2
    ar = _ar(lang)
    ar_max = max(ar.values())
    cap = cv2.VideoCapture(str(broll))
    tops = card_top if isinstance(card_top, (list, tuple)) else [card_top] * len(cards)
    out, rep, prev_side = [], [], None
    for c, top in zip(cards, tops):
        fb, found = face_box(cap, c["start"], min(c["end"], hide_at))
        fcx = (fb[0] + fb[2]) / 2
        far = "L" if fcx > FRAME_W / 2 else "R"
        order = [c["side"]] if c.get("side") else ([prev_side] if prev_side else [])
        order += [s for s in (far, "R", "L") if s not in order]
        best = None
        for sd in order:
            for h in HEIGHTS:
                ok = None
                for mg in EDGE_MARGINS:
                    w = h * ar_max
                    cx = FRAME_W - mg - w / 2 if sd == "R" else mg + w / 2
                    spot = {"cx": round(cx), "bottom": int(top) + 6, "h": h, "flip": sd == "L"}
                    if not _hit(mascot_box(spot, ar_max), fb):
                        ok = spot
                        break
                if ok:
                    if best is None or ok["h"] > best["h"] + 30:   # 换边要明显更大才换（同侧连续不跳）
                        best = ok
                    break
            if best and best["h"] >= 400:
                break
        side = None if best is None else ("L" if best["flip"] else "R")
        prev_side = side or prev_side
        out.append({"start": round(c["start"], 3), "end": round(c["end"], 3),
                     "speak": c.get("speak"), "gap": c.get("gap"), "spot": best})
        rep.append({"card": c.get("id"), "start": round(c["start"], 2), "face": [int(v) for v in fb],
                    "face_frames": found, "spot": best, "side": side,
                    "note": "" if best else "两侧都会碰到脸，这张卡不出"})
    cap.release()
    if report:
        report.write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"dir": "mascot", "ar": ar, "cards": out, "hideAt": round(hide_at, 3),
            "outro": {"start": round(hide_at, 3), "spot": outro_spot} if outro_spot else None}


def check(proj: Path, step: float = 0.2, broll: Path | None = None) -> list[dict]:
    """在 broll 上每 step 秒重测一次脸，和她当时的框比。
    overlaps = 她实际画出来的框碰到检测到的脸框（真挡脸，必须为 0）；
    margin = 只碰到脸框外加的 26px 安全边 / 8% 过冲余量（没挡脸，记下来人工看一眼）。"""
    import cv2
    props = json.loads((proj / "composition/props.json").read_text(encoding="utf-8"))
    m = props.get("mascot")
    if not m:
        print(f"{proj.name}: 没有 mascot")
        return []
    ar_max = max(m["ar"].values())
    cap = cv2.VideoCapture(str(broll or (proj / "composition/public" / props["broll"])))
    bad, near, n = [], [], 0
    for c in m["cards"]:
        if not c["spot"]:
            continue
        box, box_safe = mascot_box(c["spot"], ar_max, 1.0), mascot_box(c["spot"], ar_max)
        t = c["start"]
        while t < min(c["end"], m["hideAt"]):
            n += 1
            for fb in _faces_at(cap, t):
                rec = {"t": round(t, 2), "face": list(fb), "mascot": [round(v) for v in box]}
                if _hit(box, fb):
                    bad.append(rec)
                elif _hit(box_safe, _pad(fb)):
                    near.append(rec)
            t += step
    cap.release()
    res = {"samples": n, "overlaps": bad, "margin": near, "ok": not bad,
           "skipped_cards": [i + 1 for i, c in enumerate(m["cards"]) if not c["spot"]]}
    (proj / "artifacts/mascot_check.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{proj.name}: 吉祥物 vs 人脸 {n} 个采样点，挡脸 {len(bad)}，进安全边 {len(near)}" + (f"，不出的卡 {res['skipped_cards']}" if res["skipped_cards"] else ""))
    return bad


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "check":
        bad = []
        for pid in sys.argv[2:]:
            bad += check(REPO / "projects" / pid)
        raise SystemExit(2 if bad else 0)
    print(__doc__)
