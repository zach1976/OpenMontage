#!/usr/bin/env python3
"""越南语高频词：重做已发布的 15 个词，也可用同一版式生成新词。

与泰语那批（`gen_hf_remake.py`）是同一套做法，只换语言层：
内容逐条沿用 `lang1000/.../vietnamese/viet_highfreq.py`（12 条 + 谐音，已发布过），
**一个字不重编**；改的是罗马音→谐音（越南语老版本来就是谐音）、按词分开显示、
12 条分三组每组连读跟读、换底色、加 Wikimedia 实拍配图。

两处和泰语不同：
  · **越南语本来就用空格分词**，所以显示分词是天然安全的，不需要覆盖表。
  · 老脚本**没有汉字 icon**（泰语那批有）。这里从中文释义里推：
    去掉目标词的意思，取第一个还没被本集占用的字 —— 同一集 12 个 icon 不重复才有锚点作用。

    python3 scripts/gen_vhf_remake.py          # 全部 15 个
    python3 scripts/gen_vhf_remake.py o co     # 只做某几个
    python3 scripts/gen_vhf_remake.py --new   # 仅生成第 16–25 集
"""
import argparse
import ast, json, re, shutil, subprocess, sys
from collections import Counter, defaultdict
from pathlib import Path
from unicodedata import normalize

from viet_hf_new_data import CORPUS, EPISODES, LOANWORD_READINGS, NEW_READINGS

REPO = Path(__file__).resolve().parent.parent
OLDV = Path.home() / "projects/lang1000/marketing/video/vietnamese"
TEMPLATE = REPO / "projects" / "thai-1000-hf-04-laew"
VIETFONT = REPO / "projects" / "viet-1000-name-01-nguyen" / "composition/public/fonts"
VIET_TEMPLATE = REPO / "projects/viet-1000-hfx-01-o/composition"
BGM_TARGET_DB = -13.8

# 配色每集不同，且与泰语那 16 支全部错开
WORDS = {
 "o":    dict(ink="#0B1512", ink2="#152621", accent="#7ED8C0", photo="Hanoi old quarter street",
              groups=["在哪里","在什么地方","住 · 留下"], t1="越南语说在", t2="一个字全包"),
 "co":   dict(ink="#1C1208", ink2="#301F10", accent="#F5C542", photo="Vietnam market fruit stall",
              groups=["有什么","有没有 · 有了","可以 · 也许"], t1="问有没有", t2="越南人只用一个字"),
 "di":   dict(ink="#0A1220", ink2="#14213A", accent="#FF8C5A", photo="Vietnam motorbike traffic Saigon",
              groups=["去哪儿","怎么走","回去 · 去做什么"], t1="在越南出行", t2="先会这个字"),
 "la":   dict(ink="#180A18", ink2="#2C142C", accent="#E8A0E0", photo="Vietnamese people ao dai",
              groups=["我是 · 是谁","是什么身份","正是 · 不是"], t1="自我介绍", t2="从这个字开始"),
 "muon": dict(ink="#1A1006", ink2="#2E1D0E", accent="#FFB06A", photo="Vietnamese coffee cafe",
              groups=["想吃想喝","想做什么","不想 · 很想"], t1="越南语说我想", t2="就这一个字"),
 "cho":  dict(ink="#0E1A18", ink2="#1A302C", accent="#8FE0D0", photo="Vietnam street vendor giving",
              groups=["给谁","给我什么","让 · 允许"], t1="越南语的给", t2="管得比中文宽"),
 "duoc": dict(ink="#0A1428", ink2="#132444", accent="#6FB8FF", photo="Ha Long Bay Vietnam",
              groups=["行不行","能不能做","做得到 · 没问题"], t1="越南语说可以", t2="十二种说法"),
 "lam":  dict(ink="#1A1608", ink2="#2C2712", accent="#DCC84A", photo="Vietnamese cooking kitchen",
              groups=["做什么","正在做 · 做完","客套与本事"], t1="一个做字", t2="干什么都能说"),
 "an":   dict(ink="#140C08", ink2="#261610", accent="#FF7A45", photo="Pho Vietnamese noodle soup",
              groups=["吃什么","吃到什么程度","去哪吃"], t1="越南人打招呼", t2="先问吃了没"),
 "den":  dict(ink="#0C1018", ink2="#161E2C", accent="#9FD0F0", photo="Vietnam train station Hanoi",
              groups=["到哪里","到点了没","刚到 · 来接"], t1="越南语说到", t2="也说来"),
 "biet": dict(ink="#101418", ink2="#1C242C", accent="#7ADCF0", photo="Vietnamese school classroom",
              groups=["知不知道","会不会","告知 · 才知道"], t1="越南语说知道", t2="也说会"),
 "lay":  dict(ink="#161010", ink2="#281C1C", accent="#F09090", photo="Vietnam market shopping bag",
              groups=["拿什么","取钱取票","嫁娶 · 取回"], t1="越南语的拿", t2="还能说嫁娶"),
 "xin":  dict(ink="#0E1410", ink2="#1A281E", accent="#B8E060", photo="Vietnamese people greeting",
              groups=["最常用的客气话","请求帮忙","请假 · 求职"], t1="在越南开口", t2="先学这个字"),
 "xem":  dict(ink="#12081A", ink2="#22102E", accent="#C08CFF", photo="Vietnam cinema street night",
              groups=["看什么","怎么看","看病 · 再看"], t1="一个看字", t2="越南人用出十二种"),
 "tot":  dict(ink="#0A1608", ink2="#142812", accent="#B8E870", photo="Vietnamese woman smiling",
              groups=["夸人夸事","好在哪里","做得好 · 睡得好"], t1="越南人夸人", t2="离不开这个字"),
}
SLUG2EP = {"o":"ep01_o","co":"ep02_co","di":"ep03_di","la":"ep04_la","muon":"ep05_muon",
           "cho":"ep06_cho","duoc":"ep07_duoc","lam":"ep08_lam","an":"ep09_an","den":"ep10_den",
           "biet":"ep11_biet","lay":"ep12_lay","xin":"ep13_xin","xem":"ep14_xem","tot":"ep15_tot"}
ICON_OVERRIDE = {"Có ai?": "谁", "Có rồi": "了"}    # 启发式撞车的两条，手工定


def load_old() -> dict:
    src = (OLDV / "viet_highfreq.py").read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r"EP\d+_\w+\s*=\s*HFEpisode\((.*?)\n\)\n", src, re.S):
        b = m.group(1)
        g = lambda k: (re.search(rf'{k}\s*=\s*"([^"]*)"', b) or [None, None])[1]
        pm = re.search(r"pages\s*=\s*(\[.*?\]),?\s*$", b, re.S)
        out[g("slug")] = dict(word=g("word"), zh=g("word_zh"),
                              pages=ast.literal_eval(pm.group(1)))
    return out


def make_icons(ep: dict) -> list[str]:
    """汉字 icon（老越南语脚本没有，这里从中文释义推）。
    同一集 12 个必须互不相同 —— 重复了就不是锚点了。"""
    used, out = set(), []
    for pg in ep["pages"]:
        for vi, _xie, zh in pg:
            if vi in ICON_OVERRIDE:
                out.append(ICON_OVERRIDE[vi]); used.add(ICON_OVERRIDE[vi]); continue
            strip = zh
            for c in ep["zh"]:
                strip = strip.replace(c, "", 1)
            for ch in list(strip.strip("的了着 ")) + list(zh):
                if ch.strip() and ch not in used:
                    used.add(ch); out.append(ch); break
            else:
                out.append(zh[0])
    assert len(set(out)) == 12, (ep["word"], out)
    return out


def split_viet(chunk: str, target: str) -> list[str]:
    """越南语本来就用空格分词，直接按空格切；目标词单独成段供高亮。"""
    parts = chunk.split()
    assert " ".join(parts) == chunk.strip(), (chunk, parts)
    return parts


def folded(text: str) -> str:
    return normalize("NFC", text).casefold()


def old_readings(old: dict) -> dict[str, str]:
    readings = defaultdict(Counter)
    for ep in old.values():
        for page in ep["pages"]:
            for vi, xie, _ in page:
                syllables = re.findall(r"[^\W\d_]+", folded(vi))
                for syllable, ch in zip(syllables, xie.split(), strict=True):
                    readings[syllable][ch] += 1
    # One published syllable (đây) has two spellings. Use its commonest one.
    return {syllable: choices.most_common(1)[0][0] for syllable, choices in readings.items()}


def prepare_new(spec: dict, corpus: dict, readings: dict) -> dict:
    word = normalize("NFC", spec["word"])
    term = re.compile(rf"(?<!\w){re.escape(folded(word))}(?!\w)")
    assert len(spec["groups"]) == len(spec["sources"]) == 3
    assert all(0 < len(title) <= 8 for title in spec["groups"])
    t1, t2 = spec["cover"]
    assert t1 and t2 and len(t1 + t2) <= 12 and "越南" in t1 + t2

    pages, sources = [], {}
    seen = set()
    for pi, source_page in enumerate(spec["sources"], 1):
        assert len(source_page) == 4
        page = []
        for ri, (vi, zh, corpus_id) in enumerate(source_page, 1):
            vi = normalize("NFC", vi)
            chunk = folded(vi)
            assert term.search(chunk) and chunk not in seen, (word, vi)
            seen.add(chunk)
            entry = corpus[corpus_id]
            assert entry["status"] != "issue", corpus_id
            phrase = re.compile(rf"(?<!\w){re.escape(chunk)}(?!\w)")
            field, gloss_field = next(
                ((field, gloss_field) for field, gloss_field in (
                    ("target_text", "chinese_translation"),
                    ("example_sentence_target", "example_sentence_chinese"),
                ) if phrase.search(folded(entry[field] or "")) and entry[gloss_field]),
                (None, None),
            )
            assert field is not None, (vi, corpus_id)
            reading = [readings[token] for token in chunk.split()]
            xie = " ".join(reading)
            assert all(re.fullmatch(r"[\u3400-\u9fff]", char) for char in xie.split()), (vi, xie)
            page.append((vi, xie, zh))
            sources[f"p{pi}r{ri}"] = {
                "corpus_id": corpus_id, "field": field,
                "corpus_vietnamese": normalize("NFC", entry[field]),
                "corpus_chinese": entry[gloss_field],
                "vi": vi, "xie": xie, "zh": zh,
            }
        pages.append(page)
    ep = dict(word=word, zh=spec["zh"], xie=readings[folded(word)], pages=pages, sources=sources)
    make_icons(ep)
    return ep


def copy_new_assets(proj: Path, photo_from: str) -> None:
    comp = proj / "composition"
    for name in ("index.tsx", "HF.tsx", "CjkFonts.tsx"):
        shutil.copy2(VIET_TEMPLATE / name, comp / name)
    # The same table layout, with denser type for longer corpus chunks.
    hf = comp / "HF.tsx"
    src = hf.read_text(encoding="utf-8")
    replacements = (
        ('padding: "0 26px", opacity: state', 'padding: "0 22px", boxSizing: "border-box", opacity: state'),
        ('width: 190, marginLeft: 22, fontFamily: ZH, fontSize: 44',
         'flex: "0 0 174px", marginLeft: 16, fontFamily: ZH, fontSize: Math.min(44, 162 / r.zh.length)'),
        ('marginRight: 26 }} />', 'marginRight: 16, flexShrink: 0 }} />'),
        ('gap: 18, fontFamily: TH,\n                    fontSize: on ? 50 : 45',
         'gap: r.thParts.length > 4 ? 8 : 12, fontFamily: TH,\n'
         '                    fontSize: Math.min(on ? 50 : 45, 540 / r.th.length)'),
        ('minWidth: 120, height: on ? 64 : "auto", padding: on ? "0 22px" : 0',
         'flexShrink: 0, minWidth: 116, height: on ? 64 : "auto", padding: on ? "0 12px" : 0'),
        ('fontSize: 36, color: txt, whiteSpace: "nowrap"',
         'fontSize: Math.min(36, 168 / r.xie.split(" ").length), color: txt, whiteSpace: "nowrap"'),
        ('width: 44, textAlign: "right"', 'width: 38, flexShrink: 0, textAlign: "right"'),
    )
    for before, after in replacements:
        assert src.count(before) == 1, before
        src = src.replace(before, after)
    hf.write_text(src, encoding="utf-8")
    # 2026-12-18：越南语高频词也带吉祥物
    subprocess.run([sys.executable, str(REPO / "scripts/add_mascot_hf.py"), str(hf)], check=True)

    pdst = comp / "public/img/photo.jpg"
    pdst.parent.mkdir(parents=True, exist_ok=True)
    if photo_from.startswith("query:"):          # 第三批：自己的 Wikimedia 配图
        if not pdst.exists():
            cr = fetch_photo_new(photo_from[6:], pdst, proj / "assets" / "photo_raw")
            if cr:
                (proj / "artifacts/photo_credit.json").write_text(
                    json.dumps(cr, ensure_ascii=False, indent=2), encoding="utf-8")
        return
    donor = REPO / "projects" / photo_from
    shutil.copy2(donor / "composition/public/img/photo.jpg", pdst)
    credit = json.loads((donor / "artifacts/photo_credit.json").read_text(encoding="utf-8"))
    credit["cached_from"] = photo_from
    (proj / "artifacts/photo_credit.json").write_text(
        json.dumps(credit, ensure_ascii=False, indent=2), encoding="utf-8")


def normalize_bgm(src: Path, dst: Path) -> None:
    out = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src),
                          "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    adj = BGM_TARGET_DB - float(re.search(r"mean_volume:\s*(-?[\d.]+)", out).group(1))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
                    "-af", f"volume={adj:.2f}dB", "-b:a", "192k", str(dst)], check=True)


def fetch_photo(query: str, dst: Path) -> dict | None:
    sys.path.insert(0, str(REPO))
    from tools.video.stock_sources.wikimedia import WikimediaSource
    from tools.video.stock_sources.base import SearchFilters
    w = WikimediaSource()
    for c in w.search(query, SearchFilters(kind="image", per_page=6)):
        try:
            w.download(c, dst)
            if dst.exists() and dst.stat().st_size > 40000:
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(dst),
                                "-vf", "scale=1080:-2,eq=saturation=0.42:contrast=1.06,"
                                       "gblur=sigma=0.6", str(dst.with_suffix(".jpg"))], check=True)
                return dict(query=query, source_url=c.source_url)
        except Exception:
            continue
    return None


def fetch_photo_new(query: str, dst: Path, raw_dir: Path) -> dict | None:
    """同上，但原图先下到 raw_dir 再压成 dst（不在原文件上就地改写）。"""
    sys.path.insert(0, str(REPO))
    from tools.video.stock_sources.wikimedia import WikimediaSource
    from tools.video.stock_sources.base import SearchFilters
    w = WikimediaSource()
    raw_dir.mkdir(parents=True, exist_ok=True)
    for i, c in enumerate(w.search(query, SearchFilters(kind="image", per_page=6))):
        raw = raw_dir / f"original_{i}"
        try:
            w.download(c, raw)
            if raw.exists() and raw.stat().st_size > 40000:
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw),
                                "-vf", "scale=1080:-2,eq=saturation=0.42:contrast=1.06,"
                                       "gblur=sigma=0.6", "-frames:v", "1", str(dst)], check=True)
                return dict(query=query, source_url=c.source_url, credit=c.source_url)
        except Exception:
            continue
    return None


def build(slug: str, no: int, W: dict, ep: dict, *, new: bool = False) -> None:
    pid = f"viet-1000-hfx-{no:02d}-{slug}"
    proj = REPO / "projects" / pid
    (proj / "artifacts").mkdir(parents=True, exist_ok=True)
    (proj / "renders").mkdir(exist_ok=True)
    for sub in ("composition/public/fonts", "composition/public/app"):
        if not (proj / sub).exists():
            shutil.copytree(TEMPLATE / sub, proj / sub)
    # app icon 必须取越南语千词的。TEMPLATE 是泰语高频词，整目录拷过来就成了泰语图标 ——
    # 2026-10-21 发现 viet-1000-hfx 01–15 片尾全是「越南语千词」配泰语千词图标。
    shutil.copy2(REPO / "projects/viet-1000-name-01-nguyen/composition/public/app/app_icon.png",
                 proj / "composition/public/app/app_icon.png")
    for f in ("BeVietnamPro-Bold.ttf", "BeVietnamPro-SemiBold.ttf"):
        shutil.copy2(VIETFONT / f, proj / "composition/public/fonts" / f)
    (proj / "composition/public/music").mkdir(parents=True, exist_ok=True)
    normalize_bgm(TEMPLATE / "composition/public/music/bgm.mp3",
                  proj / "composition/public/music/bgm.mp3")

    pdst = proj / "composition/public/img/photo.jpg"
    pdst.parent.mkdir(parents=True, exist_ok=True)
    if new:
        copy_new_assets(proj, W.get("photo_from") or f'query:{W["photo_query"]}')
        (proj / "artifacts/sources.json").write_text(json.dumps({
            "corpus": CORPUS.name, "rows": ep["sources"],
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        origin = f"新编自越南语千词语料 {CORPUS.name}，逐条出处见 sources.json。"
    else:
        origin = (f'重做自 lang1000/.../vietnamese/viet_highfreq.py 的 {SLUG2EP[slug]}（已发布）。'
                  "12 条用法与谐音逐条沿用，一个字不重编；汉字 icon 由中文释义推出（老脚本没有）。")
    if not new and not pdst.exists():
        cr = fetch_photo(W["photo"], pdst)
        if cr:
            (proj / "artifacts/photo_credit.json").write_text(
                json.dumps(cr, ensure_ascii=False, indent=2), encoding="utf-8")

    icons = make_icons(ep)
    flat = [r for pg in ep["pages"] for r in pg]
    sections, units, rows = [], [], []
    sections.append(dict(id="s00_hook", text=f'越南语高频词：{ep["word"]}。一个词，十二种用法。'))
    units += [dict(id="s00_hook_a", section="s00_hook", lang="zh", text="越南语高频词"),
              dict(id="s00_hook_b", section="s00_hook", lang="vi", text=ep["word"]),
              dict(id="s00_hook_c", section="s00_hook", lang="zh", text="一个词，十二种用法。")]
    for pi in range(3):
        title = W["groups"][pi]
        sections.append(dict(id=f"p{pi+1}_title", text=title))
        units.append(dict(id=f"p{pi+1}_title_zh", section=f"p{pi+1}_title", lang="zh", text=title))
        grp = flat[pi * 4:(pi + 1) * 4]
        for ri, (vi, xie, zh) in enumerate(grp, 1):
            rid = f"p{pi+1}r{ri}"
            sections.append(dict(id=rid, text=f"{zh} → {vi}"))
            units += [dict(id=f"{rid}_zh", section=rid, lang="zh", text=zh),
                      dict(id=f"{rid}_vi", section=rid, lang="vi", text=vi)]
            rows.append(dict(id=rid, page=pi + 1, icon=icons[pi * 4 + ri - 1], zh=zh, th=vi,
                             thParts=split_viet(vi, ep["word"]), rom="", xie=xie))
        sections.append(dict(id=f"p{pi+1}_echo", text="（本组四条连读一遍，跟读）"))
        units.append(dict(id=f"p{pi+1}_echo_vi", section=f"p{pi+1}_echo", lang="vi",
                          text="，".join(r[0] for r in grp)))
    sections.append(dict(id="s10_outro", text="越南语千词，在越南生活够用了。"))
    units.append(dict(id="s10_outro_zh", section="s10_outro", lang="zh",
                      text="越南语千词，在越南生活够用了。"))

    (proj / "artifacts/script.json").write_text(json.dumps({
        "version": "1.0", "project_id": pid, "sections": sections,
        "metadata": {
            "word": {"th": ep["word"], "rom": "", "zh": ep["zh"],
                     "xie": ep["xie"] if new else flat[0][1].split()[0]},
            "origin": origin,
            "tts": {"engine": "edge",
                    "voices": {"zh": "zh-CN-XiaoxiaoNeural", "vi": "vi-VN-HoaiMyNeural"},
                    "rates": {"vi": "-22%"}},
            "tts_units": units,
            "pages": [{"title": W["groups"][i],
                       "rows": [r["id"] for r in rows if r["page"] == i + 1]} for i in range(3)],
            "rows": rows,
            "badge": f"越南语高频词 · No.{no:02d}",
            "poster": {"t1": W["t1"], "t2": W["t2"]},
            "palette": {"ink": W["ink"], "ink2": W["ink2"], "accent": W["accent"]},
            "photo": W["photo"],
        }}, ensure_ascii=False, indent=2), encoding="utf-8")
    (proj / "project.json").write_text(json.dumps({
        "version": "1.0", "project_id": pid,
        "title": f'越南语千词 · 高频词 {no:02d} {ep["word"]}' + ("" if new else "（老版式重做）"),
        **({"series_id": 2} if new else {}),
        "pipeline_type": "animated-explainer"}, ensure_ascii=False, indent=2), encoding="utf-8")
    (proj / "artifacts/edit_decisions.json").write_text(json.dumps({
        "version": "1.0", "project_id": pid, "render_runtime": "remotion",
        "composition_mode": "atelier", "renderer_family": "bespoke",
        "bespoke": {"entry": str(proj / "composition/index.tsx"), "composition_id": "HF",
                    "props_path": str(proj / "composition/props.json"),
                    "public_dir": str(proj / "composition/public"), "crf": 18,
                    "art_direction": f'底 {W["ink"]} / 强色 {W["accent"]}；配图「{W["photo"]}」压在表格下方。'
                                     "版式与泰语高频词重做批一致（格式化栏目，刻意不换版式）。"}},
        ensure_ascii=False, indent=2), encoding="utf-8")
    if new:
        title = W.get("title") or (W["t1"] + W["t2"])
        copy = [title]
        for group, page in zip(W["groups"], ep["pages"], strict=True):
            phrases = " · ".join(f"{vi} {zh}" for vi, _, zh in page)
            copy.append(f"【{group}】{phrases}")
        (proj / "artifacts/publish.json").write_text(json.dumps({
            "series_id": 2, "sub_series": "高频词", "slug": f"viet_high_freq_{slug}",
            "title": title, "publish_copy": "\n".join(copy),
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f'✓ {pid:28} {ep["word"]:8} 配图 {"有" if pdst.exists() else "无"}  {W["ink"]} / {W["accent"]}')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new", action="store_true", help="generate the new corpus-backed episodes")
    parser.add_argument("--validate-new", action="store_true", help="validate new episodes without writing projects")
    parser.add_argument("slugs", nargs="*")
    args = parser.parse_args()
    old = load_old()
    selected = EPISODES if args.new or args.validate_new else WORDS
    if unknown := set(args.slugs) - selected.keys():
        parser.error(f"unknown episode slug(s): {', '.join(sorted(unknown))}")
    if args.new or args.validate_new:
        entries = {entry["id"]: entry for entry in json.loads(CORPUS.read_text(encoding="utf-8"))}
        readings = {**NEW_READINGS, **LOANWORD_READINGS, **old_readings(old)}
        all_inks = [spec["ink"].casefold() for spec in (*WORDS.values(), *EPISODES.values())]
        assert len(set(all_inks)) == len(all_inks)
        prepared = {
            slug: prepare_new(spec, entries, readings) for slug, spec in EPISODES.items()
            if not args.slugs or slug in args.slugs
        }
        if args.validate_new:
            print(f"Validated {len(prepared)} episodes, {12 * len(prepared)} corpus rows.")
            return 0
        for slug, ep in prepared.items():
            spec = EPISODES[slug]
            t1, t2 = spec["cover"]
            build(slug, spec["no"], dict(spec, t1=t1, t2=t2, photo="Wikimedia Commons",
                                         photo_query=spec.get("photo")), ep, new=True)
        return 0
    for i, slug in enumerate(WORDS, 1):
        if args.slugs and slug not in args.slugs:
            continue
        build(slug, i, WORDS[slug], old[SLUG2EP[slug]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
