#!/usr/bin/env python3
"""Resumable Doubao Seedance 2.0 4x10s runner for approved Vietnamese single-presenter episodes (V01-V05).

- Strictly requires approved assets/raw/anchor.png and attaches it to ALL 4 clips (clip1..clip4).
- Automatically tries Doubao #2 (VN) then Doubao #1 (TH), deduplicates by MD5, and exits with code 4 on quota exhaustion.

Usage:
    python3 -u scripts/doubao_run_viet_single.py v01 [v02 ...]
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doubao_run_ep17 as db
import doubao_run_viet_3x10 as dv

REPO = Path(__file__).resolve().parent.parent

CONFIGS = {
    "v01": {
        "pid": "viet-1000-01-coffee-order",
        "voice": "女生",
        "char": (
            "严格延续参考图中完全相同的24岁地道越南西贡阳光女生（健康自然暖蜜肤色、清秀双眼皮大眼、自然乌黑披肩长发、"
            "米白色亚麻短袖衬衫），坐在同一家胡志明市法式黄墙绿植露天越南滴漏咖啡馆木桌前，桌上摆着金属滴漏冰奶咖。"
            "竖屏 9:16 真人出镜短视频，10秒，单镜头中景手持微动，自然日光实拍质感，严禁出现任何画面文字、字幕、水印、贴纸。"
        ),
        "hook": "她指了指桌上的越南滴漏冰奶咖，笑着对镜头说普通话：“去越南喝滴漏咖啡不会点单，小心甜到怀疑人生！”",
        "items": [
            ("一", "Cà phê sữa đá", "冰奶咖！去越南咖啡店必点的国民招牌。"),
            ("二", "Ít đường", "少糖！越南咖啡默认放超多炼乳，怕甜一定要提前加这句。"),
            ("三", "Ít đá", "少冰！越南正常冰几乎大半杯都是冰块，说这句口感更醇厚。"),
            ("四", "Mang về", "打包带走！赶时间逛街拍美照，店员直接帮你装杯打包。"),
        ],
        "outro": "这四句越南点咖啡神句学会了吗？点个收藏，去胡志明河内直接用！",
    },
    "v02": {
        "pid": "viet-1000-02-grab-taxi",
        "voice": "男生",
        "char": (
            "严格延续参考图中完全相同的27岁地道胡志明阳光男生（健康自然小麦肤色、干净短黑发、浅军绿色棉麻短袖衬衫），"
            "站在同一条阳光明媚的胡志明市绿荫骑楼街头人行道旁，身后白色与绿色越南出租车及摩托车流柔和虚化。"
            "竖屏 9:16 真人出镜短视频，10秒，单镜头中景手持微动，自然日光实拍质感，严禁出现任何画面文字、字幕、水印、贴纸。"
        ),
        "hook": "他笑着指了指身后的越南街头出租车，对镜头说普通话：“去越南打车不会指路，小心单行道直接被绕远路！”",
        "items": [
            ("一", "Đi thẳng", "一直往前开！过路口往前一指说这句，司机不敢随便乱绕。"),
            ("二", "Rẽ trái", "往左转！快到巷口提前说这句，精准拐弯不走冤枉路。"),
            ("三", "Cho xuống đây", "就停这儿下车！胡志明单行道超多，看到目的地提前喊停。"),
            ("四", "Khỏi thối", "不用找零了！付现金差一两千越南盾零头，大方说这句超地道。"),
        ],
        "outro": "这四句越南打车保命口语记住了吗？点个收藏，去越南上车直接用！",
    },
    "v03": {
        "pid": "viet-1000-03-bargain",
        "voice": "女生",
        "char": (
            "严格延续参考图中完全相同的23岁地道河内元气女大学生（健康自然暖肤色、清爽低马尾黑发、浅蓝白细条纹短袖T恤、斜挎卡其帆布包），"
            "站在同一个河内老街藤编竹篮手作市集摊位前，背景暖光柔和虚化。"
            "竖屏 9:16 真人出镜短视频，10秒，单镜头中景手持微动，自然实拍质感，严禁出现任何画面文字、字幕、水印、贴纸。"
        ),
        "hook": "她俏皮地指了指身后的藤编市集摊位，笑着说普通话：“去越南市场买伴手礼不会砍价，分分钟当游客买贵一倍！”",
        "items": [
            ("一", "Mắc quá", "太贵啦！听到报价笑着摇摇头说这句，老板就知道你是行家。"),
            ("二", "Bớt chút đi", "便宜一点嘛！语气亲切温柔一点，摊主阿姨立马松口降价。"),
            ("三", "Mua hai cái bớt không", "买两个能便宜吗？买手作草编包拼两件最好讲价。"),
            ("四", "Thôi cảm ơn nhé", "算啦谢谢哈！礼貌微笑转身欲走，老板大概率把你喊回来成交。"),
        ],
        "outro": "这四句越南砍价省钱神句学会了吗？点个收藏，去滨城市场河内老街直接用！",
    },
    "v04": {
        "pid": "viet-1000-04-yummy-pho",
        "voice": "男生",
        "char": (
            "严格延续参考图中完全相同的26岁地道越南阳光暖男（自然健康小麦肤色、清爽短黑发、深藏蓝色纯棉Polo衫），"
            "坐在同一家胡志明市木质越南牛肉河粉老店桌前，面前摆着热气腾腾配满九层塔与青柠的牛肉河粉。"
            "竖屏 9:16 真人出镜短视频，10秒，单镜头中景手持微动，自然实拍质感，严禁出现任何画面文字、字幕、水印、贴纸。"
        ),
        "hook": "他满足地指了指面前热气腾腾的越南牛肉河粉，笑着说普通话：“去越南吃河粉法棍，越南本地人夸好吃可不止一句好吃！”",
        "items": [
            ("一", "Ngon quá", "太好吃了！喝第一口热乎乎的河粉汤说这句，老板笑得合不拢嘴。"),
            ("二", "Đỉnh của chóp", "绝绝子天花板！遇到惊艳的街边老店，用这句一秒变本地潮人。"),
            ("三", "Nghiện luôn", "直接吃上瘾了！酥脆越南法棍配冰咖啡，好吃到停不下来就说它。"),
            ("四", "Ăn hoài không ngán", "怎么吃都不腻！越南菜清爽解腻，对店主阿姨说这句最走心。"),
        ],
        "outro": "这四句越南美食夸夸神句记住了吗？点个收藏，去越南探店吃粉直接用！",
    },
    "v05": {
        "pid": "viet-1000-05-praise-cute",
        "voice": "女生",
        "char": (
            "严格延续参考图中完全相同的22岁地道西贡甜美女生（健康暖蜜肤色、乌黑微卷长发耳侧别小发夹、淡鹅黄色短袖上衣），"
            "站在同一个胡志明市傍晚暖黄灯串装饰的露天手作市集里，背景柔和虚化。"
            "竖屏 9:16 真人出镜短视频，10秒，单镜头中景手持微动，自然实拍质感，严禁出现任何画面文字、字幕、水印、贴纸。"
        ),
        "hook": "她开心地对着镜头甜甜一笑说普通话：“跟越南女生逛街买买买，听懂这四句一秒拉近距离！”",
        "items": [
            ("一", "Dễ thương quá", "好可爱呀！逛文创市集看到精致小物件，越南女生开口就是这句。"),
            ("二", "Xinh xỉu", "美晕了！这是西贡年轻女生最爱用的流行词，夸人穿搭一秒开心到飞起。"),
            ("三", "Đẹp xuất sắc", "美到满分！试穿奥戴或小裙子特别合身时，用这句夸赞超有分量。"),
            ("四", "Chốt đơn luôn", "直接拿下买单！遇到心仪好物不纠结，潇洒对老板说这句立刻成交。"),
        ],
        "outro": "这四句越南逛街心动口语学会了吗？点个收藏，去胡志明逛街直接用！",
    },
}


def build_4_prompts(cfg: dict) -> list[tuple[str, str]]:
    v = cfg["voice"]
    ch = cfg["char"]
    it = cfg["items"]
    return [
        (
            "clip1",
            f"{ch}\n"
            f"台词与口型（全程自然清晰的{v}原声直出，无背景音乐，普通话标准清晰，越南语词发音地道准确，口型完全同步）：\n"
            f"0到3.4秒：{cfg['hook']}\n"
            f"3.4到10秒：竖起一根手指微笑说普通话：“第{it[0][0]}句，” 接着用清晰地道越南语说：“{it[0][1]}，” 停顿半秒用普通话解释：“{it[0][2]}”\n"
            "要求：全程单镜头不切镜，人物长相发型服装背景与参考图保持100%一致，无任何画面文字或字幕。",
        ),
        (
            "clip2",
            f"{ch}\n"
            f"台词与口型（全程自然清晰的{v}原声直出，无背景音乐，普通话标准清晰，越南语词发音地道准确，口型完全同步）：\n"
            f"0到10秒：竖起两根手指自然微笑说普通话：“第{it[1][0]}句，” 接着用清晰地道越南语说：“{it[1][1]}，” 停顿半秒用普通话解释：“{it[1][2]}”\n"
            "要求：全程单镜头不切镜，人物长相发型服装背景与参考图保持100%一致，无任何画面文字或字幕。",
        ),
        (
            "clip3",
            f"{ch}\n"
            f"台词与口型（全程自然清晰的{v}原声直出，无背景音乐，普通话标准清晰，越南语词发音地道准确，口型完全同步）：\n"
            f"0到10秒：竖起三根手指自然微笑说普通话：“第{it[2][0]}句，” 接着用清晰地道越南语说：“{it[2][1]}，” 停顿半秒用普通话解释：“{it[2][2]}”\n"
            "要求：全程单镜头不切镜，人物长相发型服装背景与参考图保持100%一致，无任何画面文字或字幕。",
        ),
        (
            "clip4",
            f"{ch}\n"
            f"台词与口型（全程自然清晰的{v}原声直出，无背景音乐，普通话标准清晰，越南语词发音地道准确，口型完全同步；结尾语速明快自然）：\n"
            f"0到6.2秒：竖起四根手指微笑说普通话：“第{it[3][0]}句，” 接着用清晰地道越南语说：“{it[3][1]}，” 停顿半秒用普通话解释：“{it[3][2]}”\n"
            f"6.2到10秒：笑着指向镜头说普通话：“{cfg['outro']}”\n"
            "要求：全程单镜头不切镜，人物长相发型服装背景与参考图保持100%一致，无任何画面文字或字幕。",
        ),
    ]


def attach_file(cdp: db.TabCDP, anchor: Path) -> bool:
    doc = cdp.call("DOM.getDocument", {"depth": -1})
    q = cdp.call("DOM.querySelectorAll", {"nodeId": doc["root"]["nodeId"], "selector": "input[type=file]"})
    for nid in reversed(q.get("nodeIds", [])):
        try:
            cdp.call("DOM.setFileInputFiles", {"nodeId": nid, "files": [str(anchor)]})
            time.sleep(2.5)
            db.dismiss_safety(cdp)
            print(f"  [anchor] attached {anchor.name} (nodeId={nid})", flush=True)
            return True
        except Exception:
            pass
    return False


def main() -> int:
    targets = [x.lower() for x in (sys.argv[1:] or ["v01"])]
    q_data = json.loads((REPO / "projects/_shared/viet_live/viet_single_queue.json").read_text(encoding="utf-8"))
    approved_map = {it["id"].lower(): it.get("character_approved", False) for it in q_data["queue"]}
    acc_idx = 0

    for key in targets:
        if not approved_map.get(key):
            raise SystemExit(f"⛔ 拒绝执行：{key.upper()} 尚未在 viet_single_queue.json 标记 character_approved=true！")
        cfg = CONFIGS[key]
        proj = REPO / "projects" / cfg["pid"]
        raw_dir = proj / "assets/raw"
        pr_dir = proj / "assets/prompts"
        anchor = raw_dir / "anchor.png"
        if not (anchor.exists() and anchor.stat().st_size > 20_000):
            raise SystemExit(f"Approved anchor.png missing: {anchor}")
        pr_dir.mkdir(parents=True, exist_ok=True)

        seen_md5s = {
            hashlib.md5(p.read_bytes()).hexdigest()
            for p in raw_dir.glob("clip*.mp4")
            if p.is_file() and p.stat().st_size > 200_000
        }

        for clip_name, prompt in build_4_prompts(cfg):
            (pr_dir / f"{clip_name}.txt").write_text(prompt, encoding="utf-8")
            out = raw_dir / f"{clip_name}.mp4"
            if out.exists() and out.stat().st_size > 200_000:
                print(f"→ [{key}] {clip_name} already exists, skip", flush=True)
                continue

            while acc_idx < len(dv.ACCOUNTS):
                tab_id, acc_label = dv.ACCOUNTS[acc_idx]
                print(f"\n>>> Trying {acc_label} ({tab_id}) for {key}/{clip_name} <<<", flush=True)
                cdp = db.connect(tab_id)
                try:
                    dv.start_video_10s_916(cdp)
                    if not attach_file(cdp, anchor):
                        raise RuntimeError("Failed to attach anchor.png")
                    rc = dv.run_one_clip_on_tab(cdp, key, clip_name, prompt, out, seen_md5s)
                finally:
                    cdp.close()

                if rc == 0:
                    time.sleep(4)
                    break
                elif rc == 4:
                    acc_idx += 1
                    continue
                else:
                    return rc

            if acc_idx >= len(dv.ACCOUNTS) and not (out.exists() and out.stat().st_size > 200_000):
                print("\n⏸ 两个豆包账号今日免费视频额度已耗尽，优雅停机！", flush=True)
                return 4

    print("\n🎉 Requested Vietnamese single-presenter raw clips complete!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
