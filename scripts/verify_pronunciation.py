#!/usr/bin/env python3
"""AI 演员片段的泰语 / 越南语发音校验（2026-12-18 用户：「所有的泰语发音和越南语的发音需要做校验」）。

每段片子（豆包 assets/raw/clipN.mp4、Flow assets/flow_clips/*.mp4）从提示词里取出演员该说的外语原文，
在音频里定位后用 Whisper large-v3-turbo（fp16=False）按 th / vi 单独转写那一小段，和原文逐字符比：

1. 整段先按中文转一遍（带逐词时间），用提示词里外语前后那两句普通话当锚点，夹出外语那一段；
   没有普通话锚点（POV 小剧情）就取上一个锚点到片尾。
2. 那一段按 th / vi 解码（beam 5，禁汉字 / 假名 token），与原文做「子串编辑距离」：sim = 1 − 距离 / 原文长度。
   泰语按读音比：字符相似度与 RTGS 罗马音相似度取高者；1–3 音节短词另比声调（pythainlp 推声调）。
   越南语保留声调符号（Ngon ≠ Ngốn）。
3. 配音教学片（artifacts/script.json 的 tts_units）每个 th/vi/vn/vs 单元单独核，按本集基线定级（judge_tts_batch）。

演员片段判定（按 Ep19 ใกล้、Flow v04/v05 校准）：
    PASS  sim ≥ 0.75（短词声调还要对得上）
    WARN  0.45 ≤ sim < 0.75；或 Whisper 没解出东西但原文强制解码概率 ≥ −2.5
    FAIL  其余；单音节词声调对不上也 FAIL

    python3 scripts/verify_pronunciation.py <pid> [<pid> ...] [--if-stale] [--requeue]
      --if-stale  片段没变就不重跑（批量脚本用）
      --requeue   FAIL 的段挪到 _pron_fail/ 让批量脚本重拍一次（每段最多一次，且只限用原文提示词拍的段）
结果写 projects/<pid>/artifacts/pron_check.json；FAIL 汇总到 projects/_shared/flow_live/pron_fail.json。
有 FAIL 退出码 2。
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import pron_prompt  # noqa: E402

FAIL_LIST = REPO / "projects/_shared/flow_live/pron_fail.json"
WHISPER_PY = "/opt/homebrew/anaconda3/bin/python3"   # 装了 openai-whisper 的那个；launchd 的 venv 没有
MODEL_NAME = "large-v3-turbo"
CHECK_VERSION = "2026-12-18c"   # 判定规则变了就改这里，--if-stale 会把旧结果当过期重跑
PASS_SIM, WARN_SIM, LP_FLOOR = 0.75, 0.45, -2.5
SR = 16000
TH = "฀-๿"
CJK = "一-鿿"
TTS_LANG = {"th": "th", "vi": "vi", "vn": "vi", "vs": "vi"}   # vn / vs＝越南语北音 / 南音（口音系列）
FLOW_ORDER = ["hook", "c1", "c2", "c3", "c4", "outro"]
_model = None


# ───────────────────────── 提示词 → 要核的外语 + 前后普通话锚点 ─────────────────────────
def _items_from_lines(lines: str) -> list[dict]:
    """按出现顺序列出引号里的话：zh＝普通话（锚点），fx＝外语（要核）。谐音引号丢掉。"""
    text = pron_prompt.to_native(lines)
    toks: list[tuple[int, int, str, str]] = []
    for m in re.finditer(r"[“\"]([^”\"]+)[”\"]", text):
        s = m.group(1).strip()
        if re.search(f"[{TH}]", s):
            toks.append((m.start(), m.end(), "fx", s))
        elif re.search(f"[{CJK}]", s):
            rest = text[m.end():m.end() + 45]
            if re.match(r"[^“\"]*（泰语", rest):     # 谐音引号：后面紧跟（泰语 …）
                continue
            toks.append((m.start(), m.end(), "zh", s))
        elif re.search(r"[A-Za-zÀ-ỹ]", s):
            toks.append((m.start(), m.end(), "fx", s))
    # 不在引号里的泰文（老写法「（泰语 เหนื่อย，读作…）」）
    for m in re.finditer(rf"[{TH}]+(?:[ ，,、]+[{TH}]+)*", text):
        if not any(a <= m.start() < b for a, b, _, _ in toks):
            toks.append((m.start(), m.end(), "fx", m.group(0)))
    toks.sort()
    return [{"kind": k, "text": s} for _, _, k, s in toks]


def _neighbor_zh(items: list[dict], k: int, step: int) -> str | None:
    """紧挨着这句外语的普通话（≥2 个汉字；「前面不要加“爱”」这种一个字的提示不算）。碰到别的外语就停。"""
    j = k + step
    while 0 <= j < len(items) and items[j]["kind"] == "zh":
        if len(re.findall(f"[{CJK}]", items[j]["text"])) >= 2:
            return items[j]["text"]
        j += step
    return None


def sources(pid: str) -> list[dict]:
    """[{clip, file, prompt_file, items}]"""
    proj = REPO / "projects" / pid
    out: list[dict] = []
    cj = proj / "doubao_clips.json"
    if cj.exists():
        cfg = json.loads(cj.read_text(encoding="utf-8"))
        for c in cfg["clips"]:
            items = c.get("expect")
            items = ([{"kind": "fx", "text": t} for t in items] if items else _items_from_lines(c["lines"]))
            out.append({"clip": c["name"], "file": proj / f"assets/raw/{c['name']}.mp4",
                        "prompt_file": proj / f"assets/prompts/{c['name']}.txt", "lines": c["lines"], "items": items})
    else:
        try:
            import doubao_run_viet_single as dvs  # 越南语单人口播（豆包）
            cfg = next((v for v in dvs.CONFIGS.values() if v["pid"] == pid), None)
        except Exception:
            cfg = None
        if cfg and (proj / "assets/raw/clip1.mp4").exists():
            for name, prompt in dvs.build_4_prompts(cfg):
                out.append({"clip": name, "file": proj / f"assets/raw/{name}.mp4",
                            "prompt_file": proj / f"assets/prompts/{name}.txt", "lines": prompt,
                            "items": _items_from_lines(prompt.split("\n", 1)[1])})
    # TTS 配音的教学片：artifacts/script.json 里每个泰语 / 越南语配音单元单独核（整段就是这句，不用找锚点）
    sj = proj / "artifacts/script.json"
    if sj.exists():
        try:
            units = json.loads(sj.read_text(encoding="utf-8")).get("metadata", {}).get("tts_units", [])
        except Exception:
            units = []
        for u in units:
            lang = TTS_LANG.get(u.get("lang", ""))
            if not lang or not u.get("text"):
                continue
            ad = proj / "assets/audio"
            f = next((ad / f"{u['id']}{suf}.mp3" for suf in ("_x", "", "_raw") if (ad / f"{u['id']}{suf}.mp3").exists()),
                     ad / f"{u['id']}_x.mp3")
            out.append({"clip": f"tts/{u['id']}", "file": f, "prompt_file": sj, "lines": u["text"], "tts": True,
                        "items": [{"kind": "fx", "text": u["text"], "lang": lang}]})
    fdir = proj / "assets/flow_clips"
    if fdir.exists() and any(fdir.glob("*.mp4")):
        try:
            import flow_run_viet_single as frs
            spec = next((v for v in frs.FLOW_SPECS.values() if v["pid"] == pid), None)
        except Exception:
            spec = None
        if spec:
            segs = dict(zip(FLOW_ORDER, [spec["hook"], *spec["cards"], spec["outro"]]))
            for name, card in segs.items():
                out.append({"clip": f"flow/{name}", "file": fdir / f"{name}.mp4",
                            "prompt_file": proj / f"assets/flow_prompts/{name}.txt", "lines": card,
                            "items": _items_from_lines(card)})
    return out


# ───────────────────────── 文本归一与子串编辑距离 ─────────────────────────
def norm(s: str, lang: str) -> str:
    s = unicodedata.normalize("NFC", s).lower()
    if lang == "th":
        s = s.replace("ํา", "ำ")
        s = "".join(ch for ch in s if "ก" <= ch <= "๎" and ch not in "ฯ฿ๆ")
        # 同音异写归一（Whisper 常按读音拼）：ใ/ไ 同音；จัย＝ใจ、มั่ย＝ไม่；คัม＝คำ
        s = s.replace("ใ", "ไ")
        s = re.sub("([ก-ฮ])ั([่-๋]?)ย", "ไ\\1\\2", s)
        s = re.sub("([ก-ฮ])ั([่-๋]?)ม", "\\1\\2ำ", s)
        return s
    s = re.sub(r"[^\w\s]", " ", s)
    return " ".join(re.sub(r"\d", "", s).split())


def sub_match(pat: str, txt: str) -> tuple[float, int, int]:
    """pat 在 txt 里最像的那一段（子串编辑距离）。返回 (sim, 起, 止)。"""
    m, n = len(pat), len(txt)
    if m == 0:
        return 1.0, 0, 0
    if n == 0:
        return 0.0, 0, 0
    prev = [0] * (n + 1)
    start_prev = list(range(n + 1))
    for i in range(1, m + 1):
        cur = [i] + [0] * n
        start_cur = [0] * (n + 1)
        for j in range(1, n + 1):
            c = 0 if pat[i - 1] == txt[j - 1] else 1
            best, st = prev[j - 1] + c, start_prev[j - 1]
            if prev[j] + 1 < best:
                best, st = prev[j] + 1, start_prev[j]
            if cur[j - 1] + 1 < best:
                best, st = cur[j - 1] + 1, start_cur[j - 1]
            cur[j], start_cur[j] = best, st
        prev, start_prev = cur, start_cur
    j = min(range(n + 1), key=lambda k: (prev[k], k))
    return max(0.0, 1 - prev[j] / m), start_prev[j], j


# ───────────────────────── Whisper ─────────────────────────
def model():
    global _model
    if _model is None:
        import whisper
        _model = whisper.load_model(MODEL_NAME)
    return _model


_dmodel = None


def dmodel():
    """解码 / 强制解码用的模型：有 Apple GPU 就放 MPS（同一段 0.8 秒 vs CPU 11 秒）。
    逐词时间戳（zh_words）在 MPS 上跑不了（alignment_heads 是稀疏张量），那一步仍用 CPU 的 model()。"""
    global _dmodel
    if _dmodel is None:
        import torch
        import whisper
        if torch.backends.mps.is_available() and os.environ.get("PRON_NO_MPS") != "1":
            m = whisper.load_model(MODEL_NAME, device="cpu")
            m.register_buffer("alignment_heads", m.alignment_heads.to_dense(), persistent=False)
            _dmodel = m.to("mps")
        else:
            _dmodel = model()
    return _dmodel


def zh_words(audio) -> list[tuple[str, float, float]]:
    r = model().transcribe(audio, language="zh", fp16=False, word_timestamps=True,
                           initial_prompt="以下是普通话的句子，使用简体中文。",
                           condition_on_previous_text=False, temperature=0)
    return [(w["word"], float(w["start"]), float(w["end"])) for s in r["segments"] for w in s.get("words", [])]


def _chars(words):
    """逐字展开：只留汉字，每个字带所在词的时间。"""
    out = []
    for w, a, b in words:
        cs = [ch for ch in w if re.match(f"[{CJK}]", ch)]
        for k, ch in enumerate(cs):
            out.append((ch, a + (b - a) * k / max(1, len(cs)), a + (b - a) * (k + 1) / max(1, len(cs))))
    return out


def locate(anchor: str, chars, from_idx: int, tail: bool, n: int = 6) -> tuple[int, int] | None:
    a = "".join(re.findall(f"[{CJK}]", anchor))
    if not a:
        return None
    a = a[-n:] if tail else a[:n]
    txt = "".join(c for c, _, _ in chars[from_idx:])
    sim, s, e = sub_match(a, txt)
    if sim < 0.5 or e <= s:
        return None
    return from_idx + s, from_idx + e


_CJK_IDS: list[int] | None = None


def _cjk_ids(tok) -> list[int]:
    """泰语 / 越南语解码时禁掉含汉字、假名、韩文的 token（不然整段被写成「破寨」「麦莎白」）。"""
    global _CJK_IDS
    if _CJK_IDS is None:
        bad = re.compile("[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\uff00-\uffef]")
        enc = tok.encoding
        _CJK_IDS = [i for i in range(enc.n_vocab) if i < tok.eot and bad.search(enc.decode([i]))]
    return _CJK_IDS


def decode_span(audio, lang: str, expect: str) -> dict:
    import torch
    import whisper
    m = dmodel()
    seg = whisper.pad_or_trim(audio)
    mel = whisper.log_mel_spectrogram(seg, n_mels=m.dims.n_mels).to(m.device)
    tok = whisper.tokenizer.get_tokenizer(True, num_languages=m.num_languages, language=lang, task="transcribe")
    n_exp = len(tok.encode(" " + expect))
    opts = whisper.DecodingOptions(language=lang, without_timestamps=True, fp16=False, beam_size=5,
                                   sample_len=min(200, n_exp * 3 + 12), suppress_tokens=[-1, *_cjk_ids(tok)])
    with torch.no_grad():
        feats = m.embed_audio(mel[None])          # 编码器只跑一次，解码和两次强制解码共用
    res = whisper.decode(m, feats, opts)[0]
    heard = res.text.strip()

    def lp(text: str) -> float:
        ids = list(tok.sot_sequence_including_notimestamps) + tok.encode(" " + text.strip()) + [tok.eot]
        with torch.no_grad():
            logits = m.logits(torch.tensor([ids[:-1]], device=feats.device), feats)[0]
            logp = torch.log_softmax(logits.float(), -1)
        k0 = len(tok.sot_sequence_including_notimestamps) - 1
        tgt = ids[k0 + 1:]
        logp = logp.cpu()
        vals = [logp[k0 + i, t].item() for i, t in enumerate(tgt)]
        return sum(vals) / len(vals)

    lp_exp = lp(re.sub(r"[，,。.!！?？]+", " ", expect).strip())
    lp_free = lp(heard) if heard else lp_exp
    return {"expect": expect, "heard": heard, "lp_exp": round(lp_exp, 3), "lp_free": round(lp_free, 3),
            "lp_gap": round(max(0.0, lp_free - lp_exp), 3)}


HALLU = re.compile(r"subscribe|đăng ký|theo dõi|cảm ơn các bạn|hẹn gặp lại|ghiền mì gõ|ติดตาม|ขอบคุณที่รับชม|กดไลค์|"
                   r"กดซับ|amara|字幕|謝謝|观看|訂閱|ご視聴", re.I)


def unusable(heard: str, lang: str) -> bool:
    """Whisper 没听出东西：空、YouTube 套话幻觉、或者写成了别的文字（泰语解码却出汉字）。"""
    if not heard.strip() or HALLU.search(heard):
        return True
    if lang == "th":
        return not re.search(f"[{TH}]", heard)
    return not re.search(r"[A-Za-zÀ-ỹ]", heard)


_TH_TOOLS = None


def _th_tools():
    global _TH_TOOLS
    if _TH_TOOLS is None:
        from pythainlp.transliterate import romanize
        from pythainlp.tokenize import syllable_tokenize
        from pythainlp.util import tone_detector
        _TH_TOOLS = (romanize, syllable_tokenize, tone_detector)
    return _TH_TOOLS


def _thai_only(s: str) -> str:
    return "".join(re.findall(f"[{TH}]+", s))


def _tones(s: str) -> list[str]:
    _, syl, tone = _th_tools()
    out = []
    for x in syl(_thai_only(s)):
        try:
            out.append(tone(x) or "?")
        except Exception:
            out.append("?")
    return out


def score(expect: str, heard: str, lang: str, d: dict) -> float:
    """返回 sim，并在 d 里记 sim_char / sim_rom / n_syl / tone_mismatch。
    泰语：Whisper 常按读音拼（หน้า→น่า、ใจ→จัย），所以字符相似度和 RTGS 罗马音相似度取高的；
    声调另算：按「辅音类＋声调符」推出每个音节的声调（pythainlp），1–3 个音节的短词逐个比。"""
    exp_n, h = norm(expect, lang), norm(heard, lang)
    sim, _, _ = sub_match(exp_n, h)
    d["sim_char"] = round(sim, 3)
    if lang != "th":
        return sim
    romanize, _, _ = _th_tools()
    try:
        re_, rh = romanize(_thai_only(expect), engine="royin"), romanize(_thai_only(heard), engine="royin")
        rsim = sub_match(re_, rh)[0] if rh else 0.0
    except Exception:
        rsim = 0.0
    d["sim_rom"] = round(rsim, 3)
    te, th_ = _tones(expect), _tones(heard)
    d["n_syl"] = len(te)
    if sim < 1.0 and 1 <= len(te) <= 3 and th_:
        d["tone_mismatch"] = not any(th_[i:i + len(te)] == te for i in range(len(th_) - len(te) + 1))
        d["tones"] = f"{''.join(te)}→{''.join(th_)}"
    return max(sim, rsim)


def judge(sim: float, d: dict, lang: str) -> str:
    if d.get("tone_mismatch") and sim >= WARN_SIM:
        # 单音节词声调对不上＝说成了另一个词（Ep19 ใกล้ 近 念成 ไกล 远）→ FAIL；2–3 个音节只降到 WARN 交人工
        return "FAIL" if d.get("n_syl", 9) == 1 else "WARN"
    if sim >= PASS_SIM:
        return "PASS"
    if sim >= WARN_SIM:
        return "WARN"
    # 只有 Whisper 根本没解出东西（幻觉 / 写成别的文字）时，才看原文的强制解码概率：还过得去就交人工（WARN）
    if unusable(d["heard"], lang) and d["lp_exp"] >= LP_FLOOR:
        return "WARN"
    return "FAIL"


def _check_tts(src: dict, rec: dict, audio) -> dict:
    """配音单元：整段就是这句。前后垫 0.6 秒静音（裁得很紧的短词 Whisper 容易听漏），原样 / 垫静音各解一次取好的。"""
    import numpy as np
    it = src["items"][0]
    lang = it["lang"]
    pad = np.zeros(int(0.6 * SR), dtype=audio.dtype)
    exp_n = norm(it["text"], lang)
    best = None
    for a in (np.concatenate([pad, audio, pad]), audio):
        d = decode_span(a, lang, it["text"])
        sim = score(it["text"], d["heard"], lang, d)
        if best is None or (sim, -d["lp_gap"]) > (best[0], -best[1]["lp_gap"]):
            best = (sim, d)
        if sim >= PASS_SIM:
            break
    sim, d = best
    # 音量 / 时长：配音单元最现实的坏法是没声、被截断、挂错文件
    rms_db = float(20 * np.log10(np.sqrt(np.mean(audio.astype("float64") ** 2)) + 1e-9))
    dur = len(audio) / SR
    n_syl = d.get("n_syl") or max(1, len(exp_n.split()))   # 泰语用 pythainlp 音节数，越南语一词一音节
    min_dur = 0.12 + 0.10 * n_syl                            # 越南语 giúp 南音 0.26 秒是正常的，不能按字母数算
    rec["items"].append({"expect": it["text"], "lang": lang, "span": [0, round(dur, 2)], "anchors": "tts",
                         "sim": round(sim, 3), **d, "rms_db": round(rms_db, 1), "min_dur": round(min_dur, 2),
                         "status": "PENDING"})     # 定级要等整集的基线，见 judge_tts_batch()
    rec["status"] = "PENDING"
    return rec


TTS_LP_MARGIN, TTS_LP_FAR, TTS_SILENT_DB = 0.8, 1.6, -45.0


def judge_tts_batch(recs: list[dict]) -> None:
    """配音单元按「这一集自己的基线」定级（2026-12-18 校准）。
    配音是照原文合成的，念成别的词的可能性很小；现实的坏法是没声、截断、挂错文件。所以：
      基线＝同一集同一语言所有单元「原文强制解码平均对数概率」的中位数（大部分单元是好的）。
      PASS：音近（字符或罗马音 sim ≥ 0.75，且短词声调对得上）或 原文概率 ≥ 基线 − 0.8
      FAIL：没声（< −45 dBFS）/ 比该有的时长短（截断）/ 多音节且 sim < 0.45 且 原文概率 < 基线 − 1.6（像挂错了文件）
      其余 WARN；单音节最多 WARN（Whisper 对单个短词常拼成同音别字：หัว→หวะ、หน้า→น่า）。"""
    import statistics
    items = [(r, i) for r in recs if r["clip"].startswith("tts/") for i in r.get("items", [])]
    for lang in {i["lang"] for _, i in items}:
        lps = [i["lp_exp"] for _, i in items if i["lang"] == lang]
        base = statistics.median(lps)
        for r, i in items:
            if i["lang"] != lang:
                continue
            i["lp_base"] = round(base, 3)
            dur = i["span"][1]
            single = i.get("n_syl", len(i["expect"].split())) <= 1
            close = i["sim"] >= PASS_SIM and not i.get("tone_mismatch")
            if i["rms_db"] < TTS_SILENT_DB or dur < i["min_dur"]:
                st, why = "FAIL", "没声或被截断"
            elif close or i["lp_exp"] >= base - TTS_LP_MARGIN:
                st, why = "PASS", "音近" if close else "原文概率不低于本集基线"
            elif (not single) and i["sim"] < WARN_SIM and i["lp_exp"] < base - TTS_LP_FAR:
                st, why = "FAIL", "听到的是别的词且原文概率远低于基线（疑似挂错文件）"
            else:
                st, why = "WARN", "人工听一下"
            i["status"], i["why"] = st, why
            r["status"] = next(s for s in ("FAIL", "WARN", "PASS") if any(x["status"] == s for x in r["items"]))


def check_clip(src: dict) -> dict:
    import whisper
    f: Path = src["file"]
    fx = [i for i in src["items"] if i["kind"] == "fx"]
    rec = {"clip": src["clip"], "file": str(f.relative_to(REPO)), "items": []}
    if not f.exists():
        rec["status"] = "MISSING"
        return rec
    st = f.stat()
    rec.update(size=st.st_size, mtime=int(st.st_mtime))
    if not fx:
        rec["status"] = "SKIP"
        return rec
    audio = whisper.load_audio(str(f))
    dur = len(audio) / SR
    if src.get("tts"):
        return _check_tts(src, rec, audio)
    words = zh_words(audio)
    chars = _chars(words)
    rec["zh_transcript"] = "".join(w for w, _, _ in words)
    items = src["items"]
    cursor, t_cursor = 0, 0.0
    for k, it in enumerate(items):
        if it["kind"] != "fx":
            continue
        lang = "th" if re.search(f"[{TH}]", it["text"]) else "vi"
        prev_zh = _neighbor_zh(items, k, -1)
        next_zh = _neighbor_zh(items, k, +1)
        t0, t1, how = t_cursor, dur, []
        nidx = len(chars)
        # 先找后面那句普通话（解释句长、好认），再在它前面找「第X个」——反过来找，短锚点容易错配到后文
        if next_zh:
            loc = locate(next_zh, chars, cursor, tail=False, n=8)
            if loc:
                nidx, t1 = loc[0], chars[loc[0]][1]
                how.append("next")
        if prev_zh:
            loc = locate(prev_zh, chars[:nidx], cursor, tail=True)
            if loc:
                t0 = chars[loc[1] - 1][2]
                how.append("prev")
        if "prev" not in how and "next" in how:
            t0 = max(t_cursor, t1 - 3.0)
        if "next" not in how and "prev" in how and next_zh:
            t1 = min(dur, t0 + 3.5)
        if t1 - t0 < 0.4:            # 锚点挤在一起：放宽到前后各 1 秒
            t0, t1 = max(0.0, t0 - 1.0), min(dur, t1 + 1.0)
        exp_n = norm(it["text"], lang)
        best = None
        # 同一段取三种边界（紧 / 放宽 / 收窄），取最像的那次：Whisper 对短词的边界很敏感
        for pa, pb in ((0.15, 0.15), (0.45, 0.45), (-0.1, 0.35)):
            a, b = max(0.0, t0 - pa), min(dur, t1 + pb)
            if b - a < 0.3:
                continue
            d = decode_span(audio[int(a * SR):int(b * SR)], lang, it["text"])
            sim = score(it["text"], d["heard"], lang, d)
            if best is None or (sim, -d["lp_gap"]) > (best[0], -best[1]["lp_gap"]):
                best = (sim, d, a, b)
        sim, d, a, b = best
        status = judge(sim, d, lang)
        rec["items"].append({"expect": it["text"], "lang": lang, "span": [round(a, 2), round(b, 2)],
                             "anchors": "+".join(how) or "none", "sim": round(sim, 3), **d, "status": status})
        if "next" in how:
            cursor = nidx
        t_cursor = t1
    order = ["FAIL", "WARN", "PASS"]
    rec["status"] = next((s for s in order if any(i["status"] == s for i in rec["items"])), "SKIP")
    return rec


# ───────────────────────── 结果、重拍队列 ─────────────────────────
def _sent_prompt(src: dict) -> str:
    p: Path = src["prompt_file"]
    return p.read_text(encoding="utf-8") if p.exists() else src["lines"]


def requeue(pid: str, src: dict, rec: dict, fails: list) -> str:
    """FAIL 的段：用原文提示词拍的、且还没重拍过 → 挪到 _pron_fail/ 让批量脚本重拍一次。"""
    proj = REPO / "projects" / pid
    cnt_f = proj / "artifacts/pron_requeue.json"
    cnt = json.loads(cnt_f.read_text(encoding="utf-8")) if cnt_f.exists() else {}
    if src.get("tts"):
        return "needs_manual（配音单元：换 app 录音或重合成）"
    if pron_prompt.has_homophone(_sent_prompt(src)):
        return "needs_manual（这段是用谐音提示词拍的，按规矩不自动重拍）"
    if cnt.get(src["clip"], 0) >= 1:
        return "needs_manual（已自动重拍过一次，仍 FAIL）"
    f: Path = src["file"]
    dst_dir = f.parent / "_pron_fail"
    dst_dir.mkdir(exist_ok=True)
    dst = dst_dir / f"{f.stem}_{time.strftime('%Y%m%d_%H%M%S')}{f.suffix}"
    shutil.move(str(f), str(dst))
    cnt[src["clip"]] = cnt.get(src["clip"], 0) + 1
    cnt_f.parent.mkdir(parents=True, exist_ok=True)
    cnt_f.write_text(json.dumps(cnt, ensure_ascii=False, indent=1), encoding="utf-8")
    return f"requeued → {dst.relative_to(REPO)}"


def record_fails(pid: str, recs: list[dict], actions: dict[str, str]) -> None:
    import fcntl
    FAIL_LIST.parent.mkdir(parents=True, exist_ok=True)
    with open(FAIL_LIST.with_suffix(".lock"), "w") as lk:   # 批量脚本和手动跑可能同时写
        fcntl.flock(lk, fcntl.LOCK_EX)
        _record_fails(pid, recs, actions)


def _record_fails(pid: str, recs: list[dict], actions: dict[str, str]) -> None:
    data = json.loads(FAIL_LIST.read_text(encoding="utf-8")) if FAIL_LIST.exists() else {"items": []}
    keep = [x for x in data["items"] if not (x["pid"] == pid and x["clip"] in {r["clip"] for r in recs})]
    for r in recs:
        if r["status"] != "FAIL":
            continue
        bad = [i for i in r["items"] if i["status"] == "FAIL"]
        keep.append({"pid": pid, "clip": r["clip"], "file": r["file"], "mtime": r.get("mtime"),
                     "expect": [i["expect"] for i in bad], "heard": [i["heard"] for i in bad],
                     "sim": [i["sim"] for i in bad], "action": actions.get(r["clip"], "listed"),
                     "at": time.strftime("%F %T")})
    data["items"] = keep
    data["updated"] = time.strftime("%F %T")
    FAIL_LIST.parent.mkdir(parents=True, exist_ok=True)
    FAIL_LIST.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def is_stale(pid: str) -> bool:
    pj = REPO / "projects" / pid / "artifacts/pron_check.json"
    if not pj.exists():
        return True
    prev = json.loads(pj.read_text(encoding="utf-8"))
    if prev.get("version") != CHECK_VERSION:
        return True
    old = {c["clip"]: (c.get("size"), c.get("mtime")) for c in prev["clips"]}
    for src in sources(pid):
        f = src["file"]
        cur = (f.stat().st_size, int(f.stat().st_mtime)) if f.exists() else (None, None)
        if old.get(src["clip"], (None, None)) != cur:
            return True
    return False


def verify(pid: str, do_requeue: bool = False) -> list[dict]:
    srcs = sources(pid)
    recs = [check_clip(s) for s in srcs]
    judge_tts_batch(recs)
    actions: dict[str, str] = {}
    if do_requeue:
        for s, r in zip(srcs, recs):
            if r["status"] == "FAIL":
                actions[r["clip"]] = requeue(pid, s, r, [])
                r["action"] = actions[r["clip"]]
    out = {"pid": pid, "version": CHECK_VERSION, "checked_at": time.strftime("%F %T"), "model": f"whisper {MODEL_NAME} fp16=False",
           "thresholds": {"pass_sim": PASS_SIM, "warn_sim": WARN_SIM, "lp_floor_if_unusable": LP_FLOOR},
           "summary": {s: sum(r["status"] == s for r in recs) for s in ("PASS", "WARN", "FAIL", "SKIP", "MISSING")},
           "clips": recs}
    pj = REPO / "projects" / pid / "artifacts/pron_check.json"
    pj.parent.mkdir(parents=True, exist_ok=True)
    pj.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    record_fails(pid, recs, actions)
    return recs


def print_table(pid: str, recs: list[dict]) -> None:
    print(f"\n■ {pid}")
    print(f"  {'段':<11}{'状态':<6}{'sim':>6}{'lp差':>6}  应说 → 听到")
    for r in recs:
        if not r["items"]:
            print(f"  {r['clip']:<11}{r['status']:<6}")
            continue
        for i in r["items"]:
            print(f"  {r['clip']:<11}{i['status']:<6}{i['sim']:>6.2f}{i['lp_gap']:>6.2f}  {i['expect']} → {i['heard']}")
        if r.get("action"):
            print(f"  {'':<11}↳ {r['action']}")


# ───────────────────────── 构建脚本用的闸门 ─────────────────────────
def gate(pid: str, argv: list[str]) -> list[str]:
    """build_*.py 开头调用：没校验过就先校验；有 FAIL 且没给 --allow-pron-fail 就拒绝构建。返回去掉该参数的 argv。"""
    allow = "--allow-pron-fail" in argv
    argv = [a for a in argv if a != "--allow-pron-fail"]
    pj = REPO / "projects" / pid / "artifacts/pron_check.json"
    if is_stale(pid):
        print(f"[发音校验] {pid} 还没校验或片段有变，先跑一遍……", flush=True)
        py = sys.executable
        try:
            import whisper  # noqa: F401
        except Exception:
            py = WHISPER_PY
        subprocess.run([py, str(REPO / "scripts/verify_pronunciation.py"), pid], check=False)
    if not pj.exists():
        return argv
    data = json.loads(pj.read_text(encoding="utf-8"))
    fails = [(c["clip"], i["expect"], i["heard"]) for c in data["clips"] for i in c.get("items", []) if i["status"] == "FAIL"]
    if fails and not allow:
        print(f"⛔ {pid} 有发音 FAIL 的段，拒绝构建：", flush=True)
        for c, e, h in fails:
            print(f"   {c}: 应说 {e} → 听到 {h}")
        print("   重拍后再建；确认要先出片看效果，加 --allow-pron-fail")
        raise SystemExit(3)
    if fails:
        print(f"⚠ {pid} 有 {len(fails)} 处发音 FAIL，按 --allow-pron-fail 继续构建", flush=True)
    return argv


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if_stale, do_requeue = "--if-stale" in sys.argv, "--requeue" in sys.argv
    any_fail = False
    for pid in args:
        if if_stale and not is_stale(pid):
            print(f"■ {pid} 片段没变，跳过（看 artifacts/pron_check.json）")
            pj = json.loads((REPO / "projects" / pid / "artifacts/pron_check.json").read_text(encoding="utf-8"))
            any_fail |= any(c["status"] == "FAIL" for c in pj["clips"])
            continue
        recs = verify(pid, do_requeue)
        print_table(pid, recs)
        any_fail |= any(r["status"] == "FAIL" for r in recs)
    return 2 if any_fail else 0


if __name__ == "__main__":
    os.environ.setdefault("PYTHONWARNINGS", "ignore")
    import warnings
    warnings.filterwarnings("ignore")
    raise SystemExit(main())
