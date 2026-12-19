#!/usr/bin/env python3
"""给一份高频词 HF.tsx 接上吉祥物（2026-12-18 用户指令：每集加 app 吉祥物，多姿势 + 动画）。

    python3 scripts/add_mascot_hf.py projects/<pid>/composition/HF.tsx [...]

越南语批的 HF.tsx 是生成器从老模板拷来再改密排的，不跟 _shared/HF.tsx 同步，所以按锚点插：
组件本体取 projects/_shared/mascot/HFMascot.snippet.tsx（从 _shared/HF.tsx 截出来的同一段）。
已经有 <Mascot 的文件跳过。姿势与宽高比由 hf_build.py 写进 props.mascot。
"""
import re, sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SNIP = (REPO / "projects/_shared/mascot/HFMascot.snippet.tsx").read_text(encoding="utf-8")

HOOK = '\n      <Mascot pose="wave" cx={540} bottom={1880} h={660} fps={fps} enterAt={-1} sway={2.4} />'
PAGE = '''
      <Mascot pose={echoOn ? "speak" : (["point", "listen", "thumbs"][(p.index - 1) % 3])}
              cx={p.index % 2 ? 880 : 200} bottom={1880} h={470} fps={fps} enterAt={4}
              flip={!(p.index % 2) && !echoOn}
              swapAt={echoOn ? Math.round((p.echoAt - 0.15 - p.start) * fps) : -1} />'''
OUTRO = '\n      <Mascot pose={POSES.includes("wai") ? "wai" : "chao"} cx={540} bottom={1800} h={620} fps={fps} enterAt={6} sway={0.8} />'


def patch(path: Path) -> str:
    s = path.read_text(encoding="utf-8")
    if "<Mascot" in s:
        return "已有，跳过"
    def one(pat, repl, flags=0):
        nonlocal s
        s2, n = re.subn(pat, repl, s, count=1, flags=flags)
        assert n == 1, f"{path}: 找不到锚点 {pat}"
        s = s2
    one(r"Sequence, interpolate, staticFile,", "Sequence, interpolate, spring, staticFile,")
    one(r"photo\?: string;", "photo?: string; mascot?: Record<string, number>;")
    s = s.replace("const Hook: React.FC", SNIP + "const Hook: React.FC", 1)
    one(r"(\{w\.zh\}\n      </div>)(\n      \{h\.audio\.map)", lambda m: m.group(1) + HOOK + m.group(2))
    one(r"(跟着念一遍\n      </div>)", lambda m: m.group(1) + PAGE)
    one(r"(在(?:泰国|越南)生活，够用了\n      </div>)", lambda m: m.group(1) + OUTRO)
    one(r"(INK = palette\.ink; INK_2 = palette\.ink2;)", r"\1 POSES = Object.keys(mascot ?? {}); POSE_AR = mascot ?? {};")
    one(r"(export const HF: React\.FC<Props> = \(\{ word, palette, photo,)", r"\1 mascot,")
    path.write_text(s, encoding="utf-8")
    return "已接上"


if __name__ == "__main__":
    for a in sys.argv[1:]:
        print(a, patch(Path(a)))
