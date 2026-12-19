#!/usr/bin/env python3
"""Generate 9:16 authentic Vietnamese presenter anchor portraits (V01-V05) via Jimeng Seedream 5.5
and build an interactive Chrome review page (character_review_viet_v01_05.html) per zachs_app_base.md §8.3."""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jimeng_gen_portraits as jp

REPO = Path(__file__).resolve().parent.parent

BATCHES = [
    (
        "6709E8CF204FB95956B59B45C6912426",
        "即梦 VN (zach)",
        [
            (
                "V01",
                "viet-1000-01-coffee-order",
                "去越南喝咖啡听懂这4句不社死",
                "24岁地道越南阳光女生（健康暖肤色+米白亚麻短袖衬衫）· 西贡绿植滴漏咖啡店",
                "竖屏 9:16 真实手机实拍半身肖像照，地道越南本土长相：一位24岁阳光亲切的越南西贡年轻女生，健康自然东南亚暖蜜肤色、清秀柔和双眼皮大眼、自然野生眉、温暖舒展笑容，乌黑自然直长发随性披肩，身穿清爽透气米白色亚麻短袖衬衫，坐在胡志明市街头绿植环绕的露天越南滴漏咖啡馆木桌前，桌上摆着一杯越南冰奶咖金属滴漏壶（背景法式黄墙骑楼与绿树柔和虚化），直视镜头自然微笑，人物居中、头顶上方留白充足，无韩系冷白皮磨皮滤镜、无任何文字水印。",
            ),
            (
                "V02",
                "viet-1000-02-grab-taxi",
                "去越南打车说错这4句小心被绕路",
                "27岁地道胡志明阳光帅哥（小麦肤色+浅军绿短袖衬衫）· 西贡骑楼街头摩托与出租车旁",
                "竖屏 9:16 真实手机实拍半身肖像照，地道越南本土长相：一位27岁随性阳光的越南本土年轻男生，自然健康东南亚小麦肤色、精神浓眉大眼、干净短黑发、爽朗亲切笑容，身穿清爽浅军绿色棉麻短袖衬衫，站在阳光明媚的胡志明市街头人行道旁（身后虚化的越南白色与绿色出租车、摩托车流及热带行道树），直视镜头自然微笑，人物居中、头顶上方留白充足，无美颜磨皮、无东亚网红滤镜、无任何文字水印。",
            ),
            (
                "V03",
                "viet-1000-03-bargain",
                "去越南市场砍价别只会说太贵",
                "23岁地道河内元气女大学生（清爽低马尾+浅蓝条纹棉T）· 河内老街热闹集市",
                "竖屏 9:16 真实手机实拍半身肖像照，地道越南本土长相：一位23岁灵动元气的越南年轻女大学生，自然健康暖肤色、明亮有神大眼、自然眉形、俏皮亲切微笑，乌黑长发扎成清爽低马尾、两侧自然碎发，身穿清爽浅蓝白细条纹纯棉短袖T恤、斜挎简约帆布包，站在河内老城区热闹传统市集摊位前（背景藤编手作与暖光柔和虚化），直视镜头微笑，人物居中、头顶上方留白充足，无韩系冷白滤镜、无任何文字水印。",
            ),
        ],
    ),
    (
        "CB57F817554B7D9FAAA9EE33D14A5A39",
        "即梦 TH (用户)",
        [
            (
                "V04",
                "viet-1000-04-yummy-pho",
                "越南人夸好吃从来不只说好吃",
                "26岁地道越南吃货暖男（清爽短黑发+深藏蓝Polo）· 西贡热气腾腾牛肉河粉老店",
                "竖屏 9:16 真实手机实拍半身肖像照，地道越南本土长相：一位26岁亲切爱笑的越南本土阳光暖男，自然健康小麦肤色、立体温和五官、灿烂满足笑容、干净利落短黑发，身穿深藏蓝色纯棉短袖Polo衫，坐在胡志明市地道越南河粉老店木桌前，面前摆着一碗热气腾腾配满九层塔与青柠的越南牛肉河粉（背景暖黄灯光柔和虚化），直视镜头自然微笑，人物居中、头顶上方留白充足，无美颜磨皮、无任何文字水印。",
            ),
            (
                "V05",
                "viet-1000-05-praise-cute",
                "越南人逛街说好可爱其实超心动",
                "22岁地道西贡甜美女生（微卷黑长发别小发夹+淡鹅黄针织短袖）· 胡志明文创市集",
                "竖屏 9:16 真实手机实拍半身肖像照，地道越南本土长相：一位22岁甜美灵动的越南西贡年轻女生，健康自然暖蜜肤色、柔和深邃双眼、甜美灿烂笑容，自然微卷乌黑长发耳侧别一枚简约小发夹，身穿清爽淡鹅黄色短袖棉质上衣，站在胡志明市傍晚暖灯串装饰的露天手作市集里（背景柔和虚化），直视镜头自然微笑，人物居中、头顶上方留白充足，无韩系冷白滤镜、无任何文字水印。",
            ),
        ],
    ),
]


def run_tab(tab_id: str, account_name: str, chars: list) -> list[dict]:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json", timeout=10).read())
    t = next(x for x in tabs if x["id"] == tab_id)
    cdp = jp.TabCDP(t["webSocketDebuggerUrl"])
    results = []
    try:
        cdp.call("Page.bringToFront")
        time.sleep(0.8)
        cdp.call("Page.navigate", {"url": "https://jimeng.jianying.com/ai-tool/generate/?type=image"})
        for _ in range(25):
            if cdp.ev("""[...document.querySelectorAll(".tiptap.ProseMirror")].some(e => e.offsetParent)"""):
                break
            time.sleep(1.0)
        time.sleep(2.0)

        # Ensure 9:16 ratio via real mouse clicks if needed
        ratio_btn = cdp.ev("""(() => {
          const b = [...document.querySelectorAll("button")].find(b => b.offsetParent && /1:1|16:9|3:4|9:16|自动|21:9/.test(b.innerText || ""));
          if (!b) return null;
          const r = b.getBoundingClientRect();
          return {txt: (b.innerText||"").trim(), x: r.left + r.width/2, y: r.top + r.height/2};
        })()""")
        if ratio_btn and "9:16" not in ratio_btn["txt"]:
            cdp.click_xy(ratio_btn["x"], ratio_btn["y"])
            time.sleep(1.0)
            opt = cdp.ev("""(() => {
              const e = [...document.querySelectorAll("*")].filter(e => e.offsetParent && e.children.length <= 1 && (e.innerText||"").trim() === "9:16").pop();
              if (!e) return null;
              const r = e.getBoundingClientRect();
              return {x: r.left + r.width/2, y: r.top + r.height/2};
            })()""")
            if opt:
                cdp.click_xy(opt["x"], opt["y"])
                time.sleep(0.8)
            cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
            cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
            time.sleep(0.6)

        for vid, pid, title, cast, prompt in chars:
            out = REPO / "projects" / pid / "assets/raw/anchor.png"
            out.parent.mkdir(parents=True, exist_ok=True)
            if out.exists() and out.stat().st_size > 30_000:
                print(f"→ [{account_name}] {vid} already exists ({out.stat().st_size//1024} KB), skip", flush=True)
                results.append({"id": vid, "pid": pid, "title": title, "cast": cast, "path": str(out)})
                continue

            known = set(jp.list_gen_imgs(cdp))
            print(f"\n=== [{account_name}] {vid} ({pid}) known={len(known)} ===", flush=True)
            ed_rect = cdp.ev("""(() => {
              const eds = [...document.querySelectorAll(".tiptap.ProseMirror")].filter(e => e.offsetParent);
              const ed = eds[eds.length - 1];
              if (!ed) return null;
              ed.focus();
              const sel = window.getSelection();
              const range = document.createRange();
              range.selectNodeContents(ed);
              sel.removeAllRanges(); sel.addRange(range);
              document.execCommand("delete");
              const r = ed.getBoundingClientRect();
              return {x: r.left + 30, y: r.top + 20};
            })()""")
            if not ed_rect:
                print("✗ No editor", flush=True)
                break
            cdp.click_xy(ed_rect["x"], ed_rect["y"])
            time.sleep(0.4)
            cdp.call("Input.insertText", {"text": prompt})
            time.sleep(1.5)

            btn_rect = cdp.ev("""(() => {
              const btns = [...document.querySelectorAll("button")].filter(b => {
                const r = b.getBoundingClientRect();
                return b.offsetParent && r.top > 500 && (/lv-btn-primary/.test(b.className || "") || /生成/.test(b.innerText || ""));
              });
              const b = btns[btns.length - 1];
              if (!b || b.disabled) return null;
              const r = b.getBoundingClientRect();
              return {x: r.left + r.width/2, y: r.top + r.height/2};
            })()""")
            if not btn_rect:
                print("✗ Submit button disabled or missing", flush=True)
                break
            cdp.click_xy(btn_rect["x"], btn_rect["y"])
            print("  submitted, waiting for Seedream image...", flush=True)

            end = time.time() + 140
            got = None
            while time.time() < end:
                time.sleep(6)
                tail = (cdp.ev("document.body.innerText") or "")[-500:]
                if re.search(r"积分不足|开通会员|余额不足", tail):
                    print("⏸ 积分不足，停机", flush=True)
                    break
                cur = [u for u in jp.list_gen_imgs(cdp) if u not in known]
                if cur:
                    got = cur[-1]
                    break
            if not got:
                print(f"  ✗ no image generated for {vid}", flush=True)
                continue

            # Convert / save cleanly as PNG via ffmpeg so format is guaranteed PNG
            tmp_dl = out.with_suffix(".dl")
            req = urllib.request.Request(got, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://jimeng.jianying.com/"})
            with urllib.request.urlopen(req, timeout=60) as r:
                tmp_dl.write_bytes(r.read())
            import subprocess
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp_dl), str(out)], check=True)
            tmp_dl.unlink(missing_ok=True)
            print(f"  ✓ saved {out} ({out.stat().st_size // 1024} KB)", flush=True)
            results.append({"id": vid, "pid": pid, "title": title, "cast": cast, "path": str(out)})
            time.sleep(3)
    finally:
        cdp.close()
    return results


def build_interactive_review_html(items: list[dict]) -> Path:
    items_json = json.dumps(items, ensure_ascii=False)
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>《越南语千词 · 趣味越南语》首批单人集 V01–V05 定妆照审定</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif; background: #0e131a; color: #f1f5f9; margin: 0; padding: 28px 32px 80px; }}
  .top {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 16px; margin-bottom: 20px; padding-bottom: 18px; border-bottom: 1px solid rgba(255,255,255,0.1); }}
  h1 {{ font-size: 24px; margin: 0 0 6px; color: #fde68a; }}
  .sub {{ font-size: 14px; color: #94a3b8; margin: 0; }}
  .actions {{ display: flex; gap: 12px; align-items: center; }}
  button {{ cursor: pointer; border: none; border-radius: 10px; font-weight: 700; font-size: 14px; padding: 11px 20px; transition: transform 0.12s ease, opacity 0.12s ease; }}
  button:active {{ transform: scale(0.97); }}
  .btn-all {{ background: #1e293b; color: #e2e8f0; border: 1px solid rgba(255,255,255,0.16); }}
  .btn-copy {{ background: linear-gradient(135deg, #d97706, #f59e0b); color: #111827; font-size: 15px; padding: 12px 24px; box-shadow: 0 8px 24px rgba(245,158,11,0.3); }}
  .btn-copy.copied {{ background: linear-gradient(135deg, #059669, #10b981); color: #ffffff; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 20px; }}
  .card {{ background: #161e2b; border: 2px solid rgba(255,255,255,0.09); border-radius: 16px; padding: 14px; display: flex; flex-direction: column; gap: 10px; transition: border-color 0.15s ease; }}
  .card.checked {{ border-color: #10b981; background: #132226; }}
  .head {{ display: flex; align-items: center; gap: 8px; }}
  .badge {{ background: #9e2b25; color: #fde68a; border: 1px solid #c9a24b; font-weight: 700; font-size: 12px; padding: 2px 9px; border-radius: 6px; }}
  .title {{ font-weight: 700; font-size: 15px; color: #f8fafc; }}
  .cast {{ font-size: 12.5px; color: #94a3b8; line-height: 1.45; }}
  img {{ width: 100%; aspect-ratio: 9/16; object-fit: cover; border-radius: 10px; background: #090d12; display: block; }}
  .chk-row {{ display: flex; align-items: center; gap: 10px; padding: 8px 10px; border-radius: 9px; background: rgba(255,255,255,0.04); cursor: pointer; user-select: none; font-weight: 600; font-size: 14px; }}
  .chk-row input {{ width: 18px; height: 18px; accent-color: #10b981; cursor: pointer; }}
  input[type="text"], textarea {{ width: 100%; background: #0c1118; border: 1px solid rgba(255,255,255,0.14); border-radius: 8px; color: #f1f5f9; padding: 8px 10px; font-size: 13px; font-family: inherit; }}
  .overall {{ margin-top: 26px; background: #161e2b; border: 1px solid rgba(255,255,255,0.1); border-radius: 14px; padding: 18px; }}
  .overall label {{ display: block; font-weight: 700; margin-bottom: 8px; font-size: 14px; color: #fde68a; }}
  .foot {{ font-size: 11px; color: #64748b; word-break: break-all; }}
</style>
</head>
<body>
  <div class="top">
    <div>
      <h1>《越南语千词 · 趣味越南语》单人集 V01–V05 定妆照审定</h1>
      <p class="sub">勾选项将锁定为该集 <code>anchor.png</code> 用于生成双语实拍视频；不满意的可不勾并在下方填写修改意见（如换发型/换衣服/换场景），点右上「复制结果」贴回终端即可。（街采 VS1–VS5 与电影混剪 VM1–VM5 免审已同步排入队列）</p>
    </div>
    <div class="actions">
      <button class="btn-all" id="btnAll" type="button">全部勾选通过</button>
      <button class="btn-copy" id="btnCopy" type="button">复制结果</button>
    </div>
  </div>

  <div class="grid" id="grid"></div>

  <div class="overall">
    <label for="globalNote">总留言 / 其他补充说明（可选）：</label>
    <textarea id="globalNote" rows="3" placeholder="例如：先跑街采 VS1 和电影 VM1，单人集通过的排进明日额度..."></textarea>
  </div>

<script>
const ITEMS = {items_json};
const KEY = "viet_live_v01_05_review_v1";
let state = {{ checked: {{}}, notes: {{}}, globalNote: "" }};
try {{
  const saved = JSON.parse(localStorage.getItem(KEY) || "null");
  if (saved) state = Object.assign(state, saved);
}} catch (e) {{}}

function save() {{
  localStorage.setItem(KEY, JSON.stringify(state));
}}

function render() {{
  const grid = document.getElementById("grid");
  grid.innerHTML = "";
  ITEMS.forEach(it => {{
    const isChecked = !!state.checked[it.id];
    const card = document.createElement("div");
    card.className = "card" + (isChecked ? " checked" : "");
    card.innerHTML = `
      <div class="head"><span class="badge">${{it.id}}</span><span class="title">${{it.title}}</span></div>
      <div class="cast">${{it.cast}}</div>
      <img src="file://${{it.path}}" alt="${{it.id}}" />
      <label class="chk-row">
        <input type="checkbox" data-id="${{it.id}}" ${{isChecked ? "checked" : ""}} />
        <span>通过定妆照（锁定为 anchor.png）</span>
      </label>
      <input type="text" data-note="${{it.id}}" placeholder="单集备注（不通过请写明调整方向，留空即可）" value="${{(state.notes[it.id] || "").replace(/"/g, "&quot;")}}" />
      <div class="foot">${{it.path}}</div>
    `;
    grid.appendChild(card);
  }});

  grid.querySelectorAll("input[type=checkbox]").forEach(cb => {{
    cb.addEventListener("change", e => {{
      const id = e.target.getAttribute("data-id");
      state.checked[id] = e.target.checked;
      save();
      e.target.closest(".card").classList.toggle("checked", e.target.checked);
    }});
  }});

  grid.querySelectorAll("input[data-note]").forEach(inp => {{
    inp.addEventListener("input", e => {{
      const id = e.target.getAttribute("data-note");
      state.notes[id] = e.target.value;
      save();
    }});
  }});
}}

const gNote = document.getElementById("globalNote");
gNote.value = state.globalNote || "";
gNote.addEventListener("input", e => {{
  state.globalNote = e.target.value;
  save();
}});

document.getElementById("btnAll").addEventListener("click", () => {{
  ITEMS.forEach(it => {{ state.checked[it.id] = true; }});
  save();
  render();
}});

document.getElementById("btnCopy").addEventListener("click", async () => {{
  const lines = ["【越南语千词 · 单人集 V01–V05 定妆照审定结果】"];
  ITEMS.forEach(it => {{
    const ok = state.checked[it.id] ? "✅ 通过" : "⏸ 待调整/未勾";
    const note = (state.notes[it.id] || "").trim();
    lines.push(`- ${{it.id}}《${{it.title}}》（${{it.pid}}）：${{ok}}${{note ? " ｜ 备注：" + note : ""}}`);
  }});
  if ((state.globalNote || "").trim()) {{
    lines.push("总留言：" + state.globalNote.trim());
  }}
  const text = lines.join("\\n");
  try {{
    await navigator.clipboard.writeText(text);
  }} catch (e) {{
    const ta = document.createElement("textarea");
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    ta.remove();
  }}
  const btn = document.getElementById("btnCopy");
  btn.textContent = "已复制";
  btn.classList.add("copied");
}});

render();
</script>
</body>
</html>
"""
    out = REPO / "projects/_shared/viet_live/character_review_viet_v01_05.html"
    out.write_text(html, encoding="utf-8")
    return out


def main() -> int:
    all_res = []
    for tab_id, acc_name, chars in BATCHES:
        all_res.extend(run_tab(tab_id, acc_name, chars))
    page = build_interactive_review_html(all_res)
    print("REVIEW_PAGE:", page, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
