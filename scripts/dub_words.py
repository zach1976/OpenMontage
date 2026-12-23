#!/usr/bin/env python3
"""只换声音、不重拍：把 AI 演员念错的泰语词，用干净的发音盖在原来那一小段上（2026-12-18 用户：「泰语有问题的可以只修改声音吗？」）。

在 htdemucs 分出来的人声轨上做：
  1. 原人声只在这个词的时间段里压到 0（两头 25ms 余弦淡入淡出），背景乐 / 环境声不动；
  2. 新发音按段长做 atempo（只在 0.8–1.25 之间，超出就不硬拉），从演员开口的那一刻起放，
     响度对齐原来这一段的人声；新发音比段长还长时，静音区跟着往后延；
  3. 合回去以后走原来那条 highpass / afftdn / 混背景 / loudnorm 链（在 build_doubao_funny.py 里）。

替换发音的来源，按顺序：
  ① thai1000 app 自带录音（Azure Premwadee，女声，和女演员同性别）：assets/audio/md5(词)[:12]_word.mp3；
  ② edge-tts th-TH-PremwadeeNeural（同一个音色），缓存在 projects/<pid>/assets/dub/，下次重建不联网；
  ③ th-TH-NiwatNeural（男声）只作最后兜底，报告里会标出来。
  男演员（EPS[pid]["actor"] == "male"）跳过①②，直接用 Niwat 男声。

配置写在 build_doubao_funny.py 的 EPS[pid]["dub"]：[{clip, start, end, th}]，start/end 是演员念这个词的
人声起止（相对 assets/raw/clipN.mp4，秒）。

    python3 scripts/dub_words.py check <pid> <新成片.mp4> [<上一版成片.mp4>]   # 渲完后核：whisper 听 + 原声残留 + 爆音
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

REPO = Path(__file__).resolve().parent.parent
APP_AUDIO = Path.home() / "projects/lang1000-account-card/apps/thai1000/assets/audio"
SR = 44100
FADE = 0.025          # 原声压掉时两头的淡入淡出
PAD = 0.03            # 静音区比人声起止各多出这么多
DUB_FADE = 0.012      # 新发音自身首尾的淡入淡出
TEMPO_MIN, TEMPO_MAX = 0.8, 1.25
TRIM = ("silenceremove=start_periods=1:start_silence=0.03:start_threshold=-48dB:detection=peak,areverse,"
        "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-48dB:detection=peak,areverse")


def _ff(*a: str):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True)


def _read(p: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def source(proj: Path, th: str, prefer: str | None = None) -> tuple[Path, str]:
    """返回（原始发音文件，来源说明）。edge-tts 的结果存进项目，保证可复现。
    prefer="edge"：跳过 app 录音（用户听了 app 那条觉得不对时用，比如 อิ่ม 太短像 อิน）。
    prefer="male"：男演员（2026-12-19 Ep26/27 泰男）—— app 录音和 Premwadee 都是女声，男脸配女声更怪，
                   直接用 edge-tts th-TH-NiwatNeural 男声。"""
    h = hashlib.md5(th.encode()).hexdigest()[:12]
    # "male@+10%"：指定语速（演员这一段太短、atempo 封顶 1.25 还会盖到后面的普通话时用），缓存文件名带上语速
    rates, rtag = ("-15%", "-10%", "+0%"), ""
    if prefer and "@" in prefer:
        prefer, r0 = prefer.split("@", 1)
        rates, rtag = (r0,), "_r" + r0.replace("%", "").replace("+", "p").replace("-", "m")
    app = APP_AUDIO / f"{h}_word.mp3"
    if app.exists() and prefer not in ("edge", "male"):
        return app, "app"
    d = proj / "assets/dub"
    d.mkdir(parents=True, exist_ok=True)
    # Premwadee 对个别文本在某个语速下固定不出音频（หน้าไม่อาย 在 -15% 必败、-10% 就出），先换语速再退男声
    voices = (("th-TH-NiwatNeural", "edge-niwat"),) if prefer == "male" else \
        (("th-TH-PremwadeeNeural", "edge-premwadee"), ("th-TH-NiwatNeural", "edge-niwat"))
    for voice, tag in voices:
        out = d / f"{tag}_{h}{rtag}.mp3"
        if out.exists() and out.stat().st_size > 1000:
            return out, tag
        for rate in rates:
            r = subprocess.run(["edge-tts", "--voice", voice, f"--rate={rate}", "--text", th, "--write-media", str(out)],
                               capture_output=True, text=True, timeout=60)
            if r.returncode == 0 and out.exists() and out.stat().st_size > 1000:
                return out, tag
    raise SystemExit(f"「{th}」app 里没有录音，edge-tts 也合不出来")


def _prep(src: Path, tempo: float | None) -> np.ndarray:
    """去首尾静音 →（可选）atempo → 44.1k 立体声 float。"""
    af = TRIM + (f",atempo={tempo:.4f}" if tempo else "")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-af", af, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def _tempo(x: np.ndarray, tempo: float) -> np.ndarray:
    if abs(tempo - 1) < 0.01:
        return x.copy()
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-",
                        "-af", f"atempo={tempo:.4f}", "-f", "f32le", "-"], input=x.astype(np.float32).tobytes(),
                       capture_output=True, check=True).stdout
    return np.frombuffer(r, np.float32).reshape(-1, 2).copy()


def _split(w: np.ndarray, lens: list[float]) -> list[np.ndarray]:
    """切成 len(lens) 段：取能量最深的 n-1 个谷（10ms 帧，互相隔开 ≥80ms、离两头 ≥50ms）当切点。"""
    if len(lens) == 1:
        return [w]
    e = np.sqrt((w.mean(1)[:len(w) // 441 * 441].reshape(-1, 441) ** 2).mean(1))
    e = np.convolve(e, np.ones(3) / 3, mode="same")
    cand = [i for i in range(5, len(e) - 5) if e[i] <= e[i - 1] and e[i] <= e[i + 1]]
    cuts: list[int] = []
    for i in sorted(cand, key=lambda i: e[i]):
        if all(abs(i - c) >= 8 for c in cuts):
            cuts.append(i)
        if len(cuts) == len(lens) - 1:
            break
    cuts = [0, *sorted(cuts), len(e)]
    return [w[cuts[i] * 441:cuts[i + 1] * 441] for i in range(len(lens))]


def _rms_active(x: np.ndarray) -> float:
    """只算有声的帧（比本段峰值低 30dB 以内的 10ms 帧），不让段内停顿把响度拉低。"""
    m = x.mean(1)
    n = len(m) // 441 * 441
    if n == 0:
        return 1e-6
    fr = np.sqrt((m[:n].reshape(-1, 441) ** 2).mean(1)) + 1e-9
    act = fr[fr > fr.max() * 10 ** (-30 / 20)]
    return float(np.sqrt((act ** 2).mean()))


def _cos(n: int) -> np.ndarray:
    return 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, max(n, 1)))


def apply(proj: Path, dubs: list[dict], clip_starts: list[float], vocals: Path, out: Path) -> list[dict]:
    """在人声轨上盖词，写 out（wav），返回逐词报告（也写 artifacts/dub_report.json）。"""
    v = sf.read(str(vocals), dtype="float32", always_2d=True)[0]
    if v.shape[1] == 1:
        v = np.repeat(v, 2, 1)
    gain = np.ones(len(v), np.float32)
    add = np.zeros_like(v)
    report = []
    for k, d in enumerate(dubs, 1):
        off = clip_starts[d["clip"] - 1]
        a, b = off + d["start"], off + d["end"]
        src, how = source(proj, d["th"], d.get("src"))
        w0 = _prep(src, None)
        L, T = len(w0) / SR, b - a
        want = L / T
        ia = int(a * SR)
        ref = _rms_active(v[ia:int(b * SR)])
        # syl：演员一个音节一个音节断开念（「火、嘎、班」）时，把新发音按能量谷切成同样几段，各自对上演员开口的时刻
        syl = [(off + x, off + y) for x, y in d.get("syl", [(d["start"], d["end"])])]
        parts = _split(w0, [y - x for x, y in syl])
        tempos, dub_end = [], a
        for (sa, sb), part in zip(syl, parts):
            tp = min(TEMPO_MAX, max(TEMPO_MIN, (len(part) / SR) / (sb - sa)))
            w = _tempo(part, tp)
            f = min(int(DUB_FADE * SR), len(w) // 4)
            w[:f] *= _cos(f)[:, None]
            w[-f:] *= _cos(f)[::-1, None]
            w *= ref / _rms_active(w0)
            j = int(sa * SR)
            add[j:j + len(w)] += w[:len(add) - j]
            dub_end = max(dub_end, sa + len(w) / SR)
            tempos.append(round(tp, 3))
        tempo, g = tempos[0] if len(tempos) == 1 else tempos, ref / _rms_active(w0)
        m0, m1 = a - PAD, max(b, dub_end) + PAD
        i0, i1, nf = int(m0 * SR), int(m1 * SR), int(FADE * SR)
        gain[i0:i1] = 0
        gain[i0 - nf:i0] = np.minimum(gain[i0 - nf:i0], _cos(nf)[::-1])
        gain[i1:i1 + nf] = np.minimum(gain[i1:i1 + nf], _cos(nf))
        report.append({"k": k, "clip": d["clip"], "th": d["th"], "source": how, "src_file": str(src),
                       "clip_span": [d["start"], d["end"]], "span": [round(a, 3), round(b, 3)],
                       "mute": [round(m0, 3), round(m1, 3)], "dub": [round(a, 3), round(dub_end, 3)],
                       "src_len": round(L, 3), "tempo": tempo, "tempo_wanted": round(want, 3),
                       "overrun": round(max(0.0, dub_end - b), 3), "gap": round(max(0.0, b - dub_end), 3),
                       "gain_db": round(float(20 * np.log10(g)), 1)})
    mixed = v * gain[:, None] + add
    # 残留：被压掉的原声 vs 盖上去的新发音（都在人声轨上量，和成片里的比例一致）
    for r in report:
        i0, i1 = int(r["mute"][0] * SR), int(r["mute"][1] * SR)
        res = v[i0:i1] * gain[i0:i1, None]
        r["residual_db"] = round(float(20 * np.log10((np.sqrt((res ** 2).mean()) + 1e-9) /
                                              (np.sqrt((add[i0:i1] ** 2).mean()) + 1e-9))), 1)
    peak = float(np.abs(mixed).max())
    if peak > 0.99:
        mixed *= 0.99 / peak
    sf.write(str(out), mixed, SR, subtype="FLOAT")
    (proj / "artifacts/dub_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return report


def covered(dubs: list[dict], clip: str, span: list[float]) -> bool:
    """发音校验里的某一项（clipN + 粗时间段）是不是已经被某个 dub 盖住。"""
    n = int(re.sub(r"\D", "", clip))
    return any(d["clip"] == n and d["start"] < span[1] and d["end"] > span[0] for d in dubs)


# ───────────────────────── 渲完后核 ─────────────────────────
def check(pid: str, new: Path, old: Path | None) -> int:
    sys.path.insert(0, str(REPO / "scripts"))
    import verify_pronunciation as vp
    proj = REPO / "projects" / pid
    rep = json.loads((proj / "artifacts/dub_report.json").read_text(encoding="utf-8"))
    A = _read(new).mean(1)
    B = _read(old).mean(1) if old else None
    import whisper
    bad = 0
    for r in rep:
        a, b = r["mute"]
        # ① whisper：成片里这一段（前后各留 0.25s）按泰语解，跟原文比
        lo, hi = max(0.0, a - 0.25), b + 0.25
        seg = A[int(lo * SR):int(hi * SR)]
        s16 = whisper.audio.resample(seg, SR, 16000) if hasattr(whisper.audio, "resample") else \
            np.interp(np.arange(0, len(seg), SR / 16000), np.arange(len(seg)), seg).astype(np.float32)
        best = None
        for pad in (0.0, 0.6):
            x = np.concatenate([np.zeros(int(pad * 16000), np.float32), s16, np.zeros(int(pad * 16000), np.float32)])
            d = vp.decode_span(x, "th", r["th"])
            sim = vp.score(r["th"], d["heard"], "th", d)
            if best is None or sim > best[0]:
                best = (sim, d)
        sim, d = best
        r["after"] = {"heard": d["heard"], "sim": round(sim, 3), "tones": d.get("tones"),
                      "status": vp.judge(sim, d, "th")}
        # 基线：同一条干净发音单独拿去听。whisper 对单个泰语短词本来就常听偏（干净的 ใกล้ 也会写成 ปลาย），
        # 所以「换后」只要不比基线差，就不算问题
        w0 = _prep(Path(r["src_file"]), None).mean(1)
        b16 = np.interp(np.arange(0, len(w0), SR / 16000), np.arange(len(w0)), w0).astype(np.float32)
        b16 = np.concatenate([np.zeros(9600, np.float32), b16, np.zeros(9600, np.float32)])
        db_ = vp.decode_span(b16, "th", r["th"])
        bsim = vp.score(r["th"], db_["heard"], "th", db_)
        r["src_whisper"] = {"heard": db_["heard"], "sim": round(bsim, 3), "status": vp.judge(bsim, db_, "th")}
        rank = {"PASS": 2, "WARN": 1, "FAIL": 0}
        hear_ok = r["after"]["status"] != "FAIL" or rank[r["after"]["status"]] >= rank[r["src_whisper"]["status"]] \
            or sim >= bsim
        # ② 原声还剩多少：新旧成片同一段做相关（画面同源、时间轴一致）；段外做对照
        if B is not None:
            i0, i1 = int(a * SR), int(b * SR)
            x, y = A[i0:i1], B[i0:i1]
            corr = float(np.dot(x, y) / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-9))
            j0, j1 = int((a - 1.2) * SR), int((a - 0.3) * SR)
            ref = float(np.dot(A[j0:j1], B[j0:j1]) / (np.linalg.norm(A[j0:j1]) * np.linalg.norm(B[j0:j1]) + 1e-9))
            r["corr_vs_old"] = round(corr, 3)
            r["corr_outside"] = round(ref, 3)
        # ③ 爆音：静音区两个边缘 ±15ms 内的最大样本跳变，跟前后 0.5s 的 99.9 分位比
        clicks = []
        for t in (a, b):
            c = int(t * SR)
            edge = np.abs(np.diff(A[c - 662:c + 662])).max()
            ctx = np.abs(np.diff(np.concatenate([A[c - 22050:c - 662], A[c + 662:c + 22050]])))
            clicks.append(round(float(edge / (np.quantile(ctx, 0.999) + 1e-9)), 2))
        r["click_ratio"] = clicks
        ok = hear_ok and max(clicks) < 1.5 and r.get("corr_vs_old", 0) < 0.5
        r["ok"] = ok
        bad += not ok
        print(f"{pid} #{r['k']} clip{r['clip']} {r['th']:<14} {r['source']:<15} 听到「{d['heard']}」 sim={sim:.2f} "
              f"{r['after']['status']}（干净源单听：{r['src_whisper']['heard']} {r['src_whisper']['status']}）  残留{r['residual_db']}dB  相关{r.get('corr_vs_old')}/{r.get('corr_outside')}  "
              f"爆音比{clicks}  {'OK' if ok else '⚠'}")
    (proj / "artifacts/dub_check.json").write_text(json.dumps(
        {"render": str(new.relative_to(REPO)), "old": str(old.relative_to(REPO)) if old else None, "items": rep},
        ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "check":
        raise SystemExit(check(sys.argv[2], Path(sys.argv[3]).resolve(),
                               Path(sys.argv[4]).resolve() if len(sys.argv) > 4 else None))
    print(__doc__)
