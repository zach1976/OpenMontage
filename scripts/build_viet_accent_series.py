#!/usr/bin/env python3
"""越南语千词 · 南北口音（series_id=2）—— 同一个高频词，北音和南音各念一遍。

**发音一律用 viet1000 app 里现成的录音，零费用、不调任何接口：**
  · 北音 = `<md5>_word.mp3`        （Google vi-VN-Neural2-A，app 默认音）
  · 南音 = `<md5>_word_south.mp3`  （FPT.AI lannhi，app 设置里的「Giọng Nam (Sài Gòn)」）
  文件名是 md5(词)[:12]，见 lang1000/scripts/generate_viet_southern_tts.py。
  两条都是 AI 合成音（见 CLAUDE.md 合规红线），旁白与文案不许写「真人」「原生」。

选词只取两条音频都在的词（app 词条或例句拆词）。2026-11-17 用 whisper-small 抽查：
gi/d→z·y、r、-n→ng、-nh→n 的差别在录音里听得出；**南音的 v 仍念 [v]**
（vui/vào/với 都没变 y），所以第一集只讲 d/gi，不讲 v —— 别把 v 加回来。

每集：封面（第一帧）→ 规则卡 → 6 个词（中文义 → 北 → 南 → 北 → 南 → 跟读空档）→ 收束 → 片尾。
版式每集手写（projects/_shared/accent/epNN.tsx），这里只排数据和时间轴。

    python3 scripts/build_viet_accent_series.py all            # 建项目 + 合成中文旁白 + 排时间轴
    python3 scripts/build_viet_accent_series.py 1 3 --render   # 只做某几集，并渲染
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
APP_AUDIO = Path.home() / "projects/lang1000/apps/viet1000/assets/audio"
SHARED = REPO / "projects/_shared"
ACC = SHARED / "accent"
VI_ICON = REPO / "projects/viet-1000-name-01-nguyen/composition/public/app/app_icon.png"
VI_FONTS = REPO / "projects/viet-1000-name-01-nguyen/composition/public/fonts"
BGM = REPO / "projects/viet-1000-hfx-01-o/composition/public/music/bgm.mp3"   # 已归一到 −13.8dB
FPS = 30
TRIM_AND_NORM = (
    "silenceremove=start_periods=1:start_silence=0.03:start_threshold=-45dB:detection=peak,"
    "areverse,silenceremove=start_periods=1:start_silence=0.06:start_threshold=-45dB:detection=peak,"
    "areverse,loudnorm=I=-16:TP=-1.5:LRA=11")
OUTRO = "越南语千词，北方音和南方音两套发音，设置里随时切换。"
APP_LINE = "越南语千词里北方音（河内）、南方音（西贡）两套发音都有，设置里随时切换。"
TAGS = "#越南语 #越南语学习 #越南语千词 #越南语发音 #越南南北口音 #越南生活"

# 词写法：方括号标出北南不同的那一段。spell=原拼写，n/s=北音/南音「听起来像」的拼法
EPS = [
    dict(no=1, slug="gi", title="越南语南北口音差在开头",
         t1="越南南北口音", t2="差在开头",
         hook="越南北方和南方，口音有什么不同？先听开头这个音。",
         rule="d 和 gi 开头的词，北方念 z，南方念 y。",
         recap="记住：北方 z，南方 y。",
         words=[("giờ", "时间", "[gi]ờ", "[z]ờ", "[y]ờ"),
                ("giúp", "帮忙", "[gi]úp", "[z]úp", "[y]úp"),
                ("dùng", "使用", "[d]ùng", "[z]ùng", "[y]ùng"),
                ("dạy", "教书", "[d]ạy", "[z]ạy", "[y]ạy"),
                ("giỏi", "厉害", "[gi]ỏi", "[z]ỏi", "[y]ỏi"),
                ("dưới", "下面", "[d]ưới", "[z]ưới", "[y]ưới")]),
    dict(no=2, slug="r", title="越南南方人说话会卷舌",
         t1="越南南方人", t2="说话卷舌",
         hook="越南南方人说话，会卷舌。北方人不卷。",
         rule="r 开头，北方念 z；tr 开头，北方念 ch。南方两个都卷舌。",
         recap="听到卷舌，多半是南方人。",
         words=[("rồi", "已经", "[r]ồi", "[z]ồi", "[r]ồi"),
                ("rất", "很", "[r]ất", "[z]ất", "[r]ất"),
                ("rau", "蔬菜", "[r]au", "[z]au", "[r]au"),
                ("trời", "天", "[tr]ời", "[ch]ời", "[tr]ời"),
                ("trong", "里面", "[tr]ong", "[ch]ong", "[tr]ong"),
                ("trên", "上面", "[tr]ên", "[ch]ên", "[tr]ên")]),
    dict(no=3, slug="tone", title="越南南方人少一个声调",
         t1="越南南方人", t2="少一个声调",
         hook="越南语有六个声调，南方人只用五个。",
         rule="带波浪号的字，到了南方，念成问号的音。",
         recap="北方六个声调，南方五个。",
         words=[("cũng", "也", "c[ũ]ng", "c[ũ]ng", "c[ủ]ng"),
                ("những", "一些", "nh[ữ]ng", "nh[ữ]ng", "nh[ử]ng"),
                ("nữa", "再", "n[ữ]a", "n[ữ]a", "n[ử]a"),
                ("vẫn", "仍然", "v[ẫ]n", "v[ẫ]n", "v[ẩ]n"),
                ("mỗi", "每", "m[ỗ]i", "m[ỗ]i", "m[ổ]i"),
                ("nghĩ", "想", "ngh[ĩ]", "ngh[ĩ]", "ngh[ỉ]")]),
    dict(no=4, slug="coda", title="越南南方口音词尾会变",
         t1="越南南方口音", t2="n变成ng",
         hook="同一个越南语词，到了南方，结尾就变了。",
         rule="n 结尾，南方念成 ng；t 结尾，南方念成 c。",
         recap="南方：n 变 ng，t 变 c。",
         words=[("bạn", "朋友", "bạ[n]", "bạ[n]", "bạ[ng]"),
                ("tiền", "钱", "tiề[n]", "tiề[n]", "tiề[ng]"),
                ("muốn", "想要", "muố[n]", "muố[n]", "muố[ng]"),
                ("một", "一个", "mộ[t]", "mộ[t]", "mộ[c]"),
                ("biết", "知道", "biế[t]", "biế[t]", "biế[c]"),
                ("tốt", "好", "tố[t]", "tố[t]", "tố[c]")]),
    dict(no=5, slug="nh", title="越南南方口音哥哥念成安",
         t1="越南南方口音", t2="anh念成an",
         hook="越南人叫哥哥，北方和南方，念法不一样。",
         rule="nh 结尾，南方念成 n；ch 结尾，南方念成 t。",
         recap="南方：nh 变 n，ch 变 t。",
         words=[("anh", "哥哥", "a[nh]", "a[nh]", "a[n]"),
                ("nhanh", "快", "nha[nh]", "nha[nh]", "nha[n]"),
                ("lạnh", "冷", "lạ[nh]", "lạ[nh]", "lạ[n]"),
                ("xanh", "蓝绿色", "xa[nh]", "xa[nh]", "xa[n]"),
                ("thích", "喜欢", "thí[ch]", "thí[ch]", "thứ[t]"),
                ("sách", "书", "sá[ch]", "sá[ch]", "sá[t]")]),
]
PALETTE = {1: ("#121418", "#F2B33D", "#4FD1C5"), 2: ("#0E1630", "#9DB7FF", "#FF7A59"),
           3: ("#0C1D18", "#7FE3B4", "#FF8FB1"), 4: ("#1D130B", "#E9C27A", "#E26D3D"),
           5: ("#F3EBDD", "#1D1A16", "#C8372D")}


def parts(s: str) -> list[str]:
    m = re.fullmatch(r"([^\[]*)\[([^\]]+)\](.*)", s)
    assert m, s
    return [m.group(1), m.group(2), m.group(3)]


def h12(t: str) -> str:
    return hashlib.md5(t.encode("utf-8")).hexdigest()[:12]


def probe(p: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                 "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout)


def pid_of(ep: dict) -> str:
    return f"viet-1000-accent-{ep['no']:02d}-{ep['slug']}"


def scaffold(ep: dict) -> Path:
    proj = REPO / "projects" / pid_of(ep)
    for d in ("artifacts", "assets/audio", "renders", "composition/public/audio",
              "composition/public/fonts", "composition/public/app", "composition/public/music"):
        (proj / d).mkdir(parents=True, exist_ok=True)
    shutil.copy2(VI_ICON, proj / "composition/public/app/app_icon.png")
    shutil.copy2(BGM, proj / "composition/public/music/bgm.mp3")
    for f in ("BeVietnamPro-Bold.ttf", "BeVietnamPro-SemiBold.ttf"):
        shutil.copy2(VI_FONTS / f, proj / "composition/public/fonts" / f)

    # 越南语发音：从 app 拷过来，修静音 + 响度归一，存成 synth_narration 认的 <id>_x.mp3
    for i, (vi, *_r) in enumerate(ep["words"], 1):
        for k, suf in (("vn", "_word.mp3"), ("vs", "_word_south.mp3")):
            src = APP_AUDIO / f"{h12(vi)}{suf}"
            assert src.exists(), f"app 里没有 {vi} 的{'北' if k == 'vn' else '南'}音：{src.name}"
            dst = proj / f"assets/audio/w{i}_{k}_x.mp3"
            if not dst.exists():
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af", TRIM_AND_NORM,
                                "-ar", "44100", "-b:a", "192k", str(dst)], check=True)

    units, sections = [], []
    def add(sid, lang, text, uid=None):
        units.append(dict(id=uid or f"{sid}_{lang}", section=sid, lang=lang, text=text))
    sections.append(dict(id="s00_hook", text=ep["hook"])); add("s00_hook", "zh", ep["hook"])
    sections.append(dict(id="s01_rule", text=ep["rule"])); add("s01_rule", "zh", ep["rule"])
    words = []
    for i, (vi, zh, sp, n, s) in enumerate(ep["words"], 1):
        sid = f"w{i}"
        sections.append(dict(id=sid, text=f"{zh} → {vi}（北）→ {vi}（南）×2 → 跟读"))
        add(sid, "zh", zh)
        units.append(dict(id=f"{sid}_vn", section=sid, lang="vn", text=vi))
        units.append(dict(id=f"{sid}_vs", section=sid, lang="vs", text=vi))
        words.append(dict(id=sid, vi=vi, zh=zh, spell=parts(sp), north=parts(n), south=parts(s)))
        assert "".join(parts(sp)) == vi, (vi, sp)          # 拼写段必须能还原原词
    sections.append(dict(id="s90_recap", text=ep["recap"])); add("s90_recap", "zh", ep["recap"])
    sections.append(dict(id="s99_outro", text=OUTRO)); add("s99_outro", "zh", OUTRO)

    script = {"version": "1.0", "project_id": pid_of(ep), "sections": sections, "metadata": {
        "series": "越南语千词 · 南北口音", "episode": ep["no"],
        "origin": "越南语发音全部取自 viet1000 app 现成录音：北音 Google vi-VN-Neural2-A（_word.mp3），"
                  "南音 FPT.AI lannhi（_word_south.mp3）。零新增费用。两者都是 AI 合成音。",
        "tts": {"engine": "edge",
                "voices": {"zh": "zh-CN-XiaoxiaoNeural",
                           "vn": "app-clip:google-vi-VN-Neural2-A", "vs": "app-clip:fpt-lannhi"}},
        "tts_units": units, "words": words,
        "poster": {"t1": ep["t1"], "t2": ep["t2"]},
    }}
    (proj / "artifacts/script.json").write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")
    (proj / "project.json").write_text(json.dumps({
        "version": "1.0", "project_id": pid_of(ep), "title": f"越南语千词 · 南北口音 {ep['no']:02d} {ep['title']}",
        "pipeline_type": "animated-explainer"}, ensure_ascii=False, indent=2), encoding="utf-8")
    (proj / "artifacts/edit_decisions.json").write_text(json.dumps({
        "version": "1.0", "project_id": pid_of(ep), "render_runtime": "remotion",
        "composition_mode": "atelier", "renderer_family": "bespoke",
        "bespoke": {"entry": str(proj / "composition/index.tsx"), "composition_id": "Accent",
                    "props_path": str(proj / "composition/props.json"),
                    "public_dir": str(proj / "composition/public"), "crf": 18,
                    "art_direction": f"版式见 projects/_shared/accent/ep{ep['no']:02d}.tsx"}},
        ensure_ascii=False, indent=2), encoding="utf-8")
    return proj


def timeline(ep: dict, proj: Path) -> dict:
    D = json.loads((proj / "artifacts/_audio_durations.json").read_text())
    S = json.loads((proj / "artifacts/script.json").read_text())["metadata"]
    speak = []
    def say(uid, at):
        speak.append([round(at, 3), round(at + D[uid], 3)])
        return dict(src=f"audio/{uid}_x.mp3", at=round(at, 3), dur=round(D[uid], 3))

    t = 0.0
    hook_a = say("s00_hook_zh", 0.35)
    hook = dict(start=0.0, dur=round(0.35 + D["s00_hook_zh"] + 0.75, 3), audio=hook_a)
    t = hook["dur"]
    rule_a = say("s01_rule_zh", t + 0.30)
    rule = dict(start=round(t, 3), dur=round(0.30 + D["s01_rule_zh"] + 0.85, 3), audio=rule_a)
    t += rule["dur"]
    cards = []
    for w in S["words"]:
        i = w["id"]
        c0 = t
        zh = say(f"{i}_zh", c0 + 0.30)
        n1 = say(f"{i}_vn", zh["at"] + zh["dur"] + 0.28)
        s1 = say(f"{i}_vs", n1["at"] + n1["dur"] + 0.38)
        n2 = say(f"{i}_vn", s1["at"] + s1["dur"] + 0.50)
        s2 = say(f"{i}_vs", n2["at"] + n2["dur"] + 0.38)
        fol = s2["at"] + s2["dur"] + 0.15
        gap = max(1.0, D[f"{i}_vs"] + 0.45)              # 跟读空档按词长走，不固定
        end = fol + gap + 0.12
        cards.append(dict(**w, start=round(c0, 3), dur=round(end - c0, 3),
                          zhA=zh, n1=n1, s1=s1, n2=n2, s2=s2,
                          follow=dict(at=round(fol, 3), dur=round(gap, 3))))
        t = end
    recap_a = say("s90_recap_zh", t + 0.30)
    recap = dict(start=round(t, 3), dur=round(0.30 + D["s90_recap_zh"] + 1.0, 3), audio=recap_a)
    t += recap["dur"]
    out_a = say("s99_outro_zh", t + 0.35)
    outro = dict(start=round(t, 3), dur=round(0.35 + D["s99_outro_zh"] + 1.1, 3), audio=out_a)
    t += outro["dur"]
    ink, north, south = PALETTE[ep["no"]]
    props = dict(width=1080, height=1920, fps=FPS, totalSeconds=round(t, 3), totalFrames=int(round(t * FPS)),
                 episode=ep["no"], brand="越南语千词 · 南北口音",
                 palette=dict(ink=ink, north=north, south=south),
                 poster=S["poster"], hook=hook, rule=rule, cards=cards, recap=recap, outro=outro,
                 bgm=dict(src="music/bgm.mp3", gain=0.07), speak=speak)
    (proj / "composition/props.json").write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    return props


def publish_json(ep: dict, proj: Path) -> None:
    body = " · ".join(f"{w[0]} {w[1]}" for w in ep["words"])
    pairs = " / ".join(f"{''.join(parts(w[3]))}→{''.join(parts(w[4]))}" for w in ep["words"])
    copy = (f"{ep['title']}\n{ep['rule']}\n{body}\n北音听起来像 → 南音听起来像：{pairs}\n"
            f"每个词北音南音各念两遍，跟着念一遍就分得清。\n{APP_LINE}\n\n{TAGS}")
    (proj / "artifacts/publish.json").write_text(json.dumps({
        "series_id": 2, "sub_series": "南北口音", "slug": f"viet_accent_{ep['no']:02d}_{ep['slug']}",
        "title": ep["title"], "publish_copy": copy, "wechat_copy": f"{ep['title']} {TAGS}",
        "idea_notes": "发音取自 viet1000 app：北音 Google Neural2-A，南音 FPT lannhi（均为 AI 合成）"},
        ensure_ascii=False, indent=2), encoding="utf-8")


def compose_files(ep: dict, proj: Path) -> None:
    comp = proj / "composition"
    shutil.copy2(ACC / "Chassis.tsx", comp / "Chassis.tsx")
    shutil.copy2(ACC / f"ep{ep['no']:02d}.tsx", comp / "Episode.tsx")
    shutil.copy2(ACC / "index.tsx", comp / "index.tsx")
    shutil.copy2(SHARED / "CjkFonts.tsx", comp / "CjkFonts.tsx")
    for f in json.loads((SHARED / "fonts/cjk_faces.json").read_text()):
        shutil.copy2(SHARED / "fonts" / f["file"], comp / "public/fonts" / f["file"])
    # 2026-12-18：吉祥物（Mascot.tsx + 姿势图 + props.mascot）
    subprocess.run([sys.executable, str(REPO / "scripts/add_mascot_accent.py"), proj.name], check=True)


def render(proj: Path) -> Path:
    sys.path.insert(0, str(REPO))
    from tools.video.video_compose import VideoCompose
    comp = proj / "composition"
    vers = [int(m.group(1)) for p in proj.glob("renders/*_v*.mp4") if (m := re.search(r"_v(\d+)\.mp4$", p.name))]
    out = proj / "renders" / f"{proj.name.replace('-', '_')}_v{max(vers, default=0) + 1}.mp4"
    entry = VideoCompose()._stage_atelier_project((comp / "index.tsx").resolve(), REPO / "remotion-composer")
    r = subprocess.run(["npx", "remotion", "render", str(entry), "Accent", str(out),
                        f"--props={(comp / 'props.json').resolve()}", f"--public-dir={(comp / 'public').resolve()}",
                        "--codec", "h264", "--crf", "19", "--pixel-format", "yuv420p", "--audio-codec", "aac",
                        "--concurrency", "4", "--timeout=120000"],
                       cwd=REPO / "remotion-composer", capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"渲染失败 {proj.name}\n{r.stderr[-1500:]}")
    return out


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    pick = EPS if not args or args == ["all"] else [e for e in EPS if str(e["no"]) in args]
    for ep in pick:
        proj = scaffold(ep)
        rc = subprocess.run([sys.executable, str(REPO / "scripts/synth_narration.py"), proj.name]).returncode
        if rc != 0:
            print(f"✗ {proj.name} 旁白没合成完（edge-tts 限流就隔一阵重跑，已完成的会跳过）")
            continue
        props = timeline(ep, proj)
        publish_json(ep, proj)
        compose_files(ep, proj)
        print(f"✓ {proj.name}  {props['totalSeconds']}s" + ("  ⚠ 超 60 秒" if props["totalSeconds"] > 60 else ""))
        if "--render" in sys.argv:
            print("  →", render(proj).name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
