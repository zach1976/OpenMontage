#!/usr/bin/env python3
"""每条视频 × 所有平台的数据放到一起，再按系列汇总（2026-11-26 用户指令）。

输入
  1. videopublisher 生产库：videos + platform_posts（ssh 跑 php 导出，不用 tinker；--dump-dir 里已有就复用）
  2. 各平台实时数据：videopublisher/autopost/logs/stats/<th|vn>_<platform>.json
     （autopost/collect_stats.py 从创作者后台的列表接口只读抓下来的）

匹配：平台 ID 跟库里对不上，按标题匹配 —— 库里每条视频在各平台发出去的标题都存着
（platform_posts.title），加上 videos.title，归一化后做前缀比对。
系列：库里 videos.sub_series；老视频没填的，按标题规则推断（报表里标明）。

    python3 scripts/series_performance_report.py --dump-dir <dir> [--refresh-db]
输出：reports/series_performance_<date>.html + _videos.csv（每条一行）+ _series.csv
"""
import argparse
import csv
import html
import json
import os
import re
import statistics as st
import subprocess
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATS = Path.home() / "projects/videopublisher/autopost/logs/stats"
OUT = ROOT / "reports"
PLATFORMS = ["douyin", "xhs", "channels", "youtube", "tiktok"]
PNAME = {"douyin": "抖音", "xhs": "小红书", "channels": "视频号", "youtube": "YouTube", "tiktok": "TikTok"}
ACCT = {"th": ("泰语千词", 1), "vn": ("越南语千词", 2)}
METRICS = ["views", "likes", "comments", "shares", "favs"]

DUMP_PHP = r"""<?php
$__b='/srv/httpd/htdocs/videopublisher';require $__b.'/vendor/autoload.php';$__a=require $__b.'/bootstrap/app.php';$__a->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();
$rows = DB::table('platform_posts as p')->leftJoin('videos as v','v.id','=','p.video_id')
  ->select('p.id','p.platform','p.video_id','p.title as post_title','p.kind','v.series_id')->get();
file_put_contents('/tmp/vp_posts_r.json', json_encode($rows, JSON_UNESCAPED_UNICODE));
$v = DB::table('videos')->select('id','series_id','sub_series','stage','title','created_at')->get();
file_put_contents('/tmp/vp_videos_r.json', json_encode($v, JSON_UNESCAPED_UNICODE));
echo "ok\n";
"""


def env():
    e = {}
    for line in (Path.home() / "projects/.env").read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            e[k.strip()] = v.strip().strip('"')
    return e


def dump_db(d: Path):
    e = env()
    key, tgt = os.path.expanduser(e["SSH_KEY_FILE"]), f"{e['SSH_USER']}@{e['SSH_HOST']}"
    php = d / "dump_r.php"
    php.write_text(DUMP_PHP)
    subprocess.run(["scp", "-q", "-i", key, str(php), f"{tgt}:/tmp/vp_dump_r.php"], check=True)
    subprocess.run(["timeout", "180", "ssh", "-i", key, tgt,
                    "cd /srv/httpd/htdocs/videopublisher && timeout 150 php /tmp/vp_dump_r.php"])  # 不用 tinker：psysh 子进程会挂着空转（2026-12-04）
    subprocess.run(["scp", "-q", "-i", key, f"{tgt}:/tmp/vp_posts_r.json", f"{tgt}:/tmp/vp_videos_r.json", str(d)],
                   check=True)


def norm(s: str) -> str:
    s = re.sub(r"#\S+", "", s or "")
    s = re.sub(r"[\W_]+", "", s).lower()
    for n in range(min(len(s) // 2, 40), 3, -1):  # 抖音「标题 + 正文」：正文开头重复一遍标题 → 去掉一份
        if s[n:2 * n] == s[:n]:
            return s[n:]
    return s


# ---- 系列：库里的子系列名合并同义项；没填的按标题推断
SUB_ALIAS = {"泰国美食": "美食", "越南美食": "美食", "搞笑泰语": "搞笑/趣味", "趣味泰语": "搞笑/趣味",
             "趣味越南语": "搞笑/趣味", "越南称呼": "怎么称呼", "泰国小名": "名字/小名", "越南名字": "名字/小名",
             "情侣泰语": "情侣", "情侣越南语": "情侣", "泰国人生小语": "人生小语", "越南人生小语": "人生小语",
             "泰语神曲": "神曲", "越南语神曲": "神曲", "辅音": "泰语字母"}
RULES = [
    (r"字母|Day ?\d|第\d+天|^day\d", "泰语字母"),
    (r"搞笑|绕晕|像在骂|像骂|脏话|满口|五个ma|三个调", "搞笑/趣味"),
    (r"🪷|放下|平静|烦恼|撑不下去|说声谢谢|硬扛|永远|无常|知足|重新开始", "禅意一句"),
    (r"做对了几道", "听力测验"),
    (r"看表|时间|面额|大数", "数数"),
    (r"听力|测一测|猜中|听得出|听得懂吗", "听力测验"),
    (r"神曲|OST|主题曲|泰剧|泰语歌|庙会最上头|的歌|播放量最高|情歌", "神曲"),
    (r"英文名", "泰国人的英文名"),
    (r"小名|乳名|起名|名字|同名|姓阮", "名字/小名"),
    (r"称呼|叫人|部门经理|ông", "怎么称呼"),
    (r"竟然这样说|谚语|成语", "泰语谚语"),
    (r"(.+) ?/ ?(.+)怎么说|一对词|这对词|这一对|2个词|贵和便宜|远和近|和闲", "反义词"),
    (r"越南(年轻)?人.*12句|挂嘴边", "经典口头禅"),
    (r"谐音「|「很」|ปิด|อยู่|这个泰语词|1个词|一个词|就靠这|这1个|这个字|一个字|高频|12种|这一个动词|这词|个词搞定", "高频词"),
    (r"标志|开车|禁停|学校区|租车上山", "交通标志"),
    (r"牌|招牌|罚\d+铢", "招牌识字"),
    (r"救|保命|报警|防盗|药店|看病|就医|ATM|事故|丢了|吃坏|疹子|电梯|危险|吞卡|胎|求助", "紧急应急"),
    (r"\d+个数|序数|量词|0到100|数字|几点|时间|月份|日期|几楼|数数|今年明年", "数数"),
    (r"必吃|美食|招牌菜|河粉|甜品|水果|吃素|小吃", "美食"),
    (r"句|这样说|先听|必会|够用|搞定|怎么说", "场景短句"),
]
LANG_HINT = r"泰|越|Thai|Viet|[฀-๿]|[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]"


def infer_sub(title: str, first: str = "") -> str:
    # 两个号 2026 年春天才转做语言学习；之前的是读书 / 郭有才 / 刀郎之类
    if first and first < "2026-03" and not re.search(LANG_HINT, title, re.I):
        return "早期非语言内容"
    return next((s for r, s in RULES if re.search(r, title)), "其他/杂项")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump-dir", required=True)
    ap.add_argument("--refresh-db", action="store_true")
    a = ap.parse_args()
    d = Path(a.dump_dir)
    d.mkdir(parents=True, exist_ok=True)
    if a.refresh_db or not (d / "vp_videos_r.json").exists():
        dump_db(d)
    videos = {v["id"]: v for v in json.loads((d / "vp_videos_r.json").read_text())}
    posts = json.loads((d / "vp_posts_r.json").read_text())

    # 每个账号：标题指纹 → video_id
    keys = {1: defaultdict(set), 2: defaultdict(set)}
    for v in videos.values():
        if v["series_id"] in keys and len(norm(v["title"])) >= 5:
            keys[v["series_id"]][norm(v["title"])].add(v["id"])
    for p in posts:
        sid = (videos.get(p["video_id"]) or {}).get("series_id")
        if sid in keys and len(norm(p["post_title"])) >= 5:
            keys[sid][norm(p["post_title"])[:40]].add(p["video_id"])
    klist = {sid: sorted(k.items(), key=lambda kv: -len(kv[0])) for sid, k in keys.items()}

    def match(sid, title):
        t = norm(title)
        if len(t) < 5:
            return None
        for k, ids in klist[sid]:
            n = min(len(k), len(t), 24)
            if n >= 6 and t[:n] == k[:n] and len(ids) == 1:
                return next(iter(ids))
        return None

    # 平台数据 → 每条视频一行
    rows = {}   # key → row
    loaded = {}
    pending = []
    for prof, (acct, sid) in ACCT.items():
        for pl in PLATFORMS:
            files = sorted(STATS.glob(f"{prof}_{pl}*.json")) + (sorted(STATS.glob(f"{prof}_xiaohongshu*.json")) if pl == "xhs" else [])
            items = {}
            at = None
            for f in files:
                j = json.loads(f.read_text())
                at = j.get("at")
                for it in j["items"]:
                    items[it["id"]] = it
            loaded[(prof, pl)] = (len(items), at)
            for it in items.values():
                if pl == "youtube" and it.get("status") not in (None, "VIDEO_PRIVACY_PUBLIC"):
                    continue  # 定时 / 私有 / 草稿：还没发出去
                sch = it.get("scheduled") or 0
                sch = sch / 1000 if isinstance(sch, (int, float)) and sch > 1e11 else sch
                if isinstance(sch, (int, float)) and sch > datetime.now().timestamp():
                    continue  # 定时未发
                if (it.get("created") or 0) > datetime.now().timestamp():
                    continue
                pending.append((prof, acct, sid, pl, it))

    # 跨平台聚类：同一条视频在各平台的标题互为前缀（短标题 ≥6 字）、同一平台不重复、首发相差 ≤60 天
    def compat(a, b):
        # 只比开头 12 字：抖音标题会把「标题 + 正文」连写，正文开头又重复一遍标题
        k = min(len(a), len(b), 12)
        if k < 4 or a[:k] != b[:k]:
            return 0
        na, nb = a[k:k + 1], b[k:k + 1]
        if a[k - 1].isdigit() and na != nb and (na.isdigit() or nb.isdigit()):
            return 0  # Day3 ≠ Day30
        n = k
        while n < min(len(a), len(b), 40) and a[n] == b[n]:
            n += 1
        return n

    clusters = defaultdict(list)
    for prof, acct, sid, pl, it in sorted(pending, key=lambda x: x[4].get("created") or 0):
        n, t = norm(it["title"]), it.get("created") or 0
        best, score = None, (0, 0)
        for c in clusters[prof]:
            if pl in c["plat"] or abs(c["t"] - t) > 60 * 86400:
                continue
            m = max((compat(n, k) for k in c["keys"]), default=0)
            if m and (m, -abs(c["t"] - t)) > score:
                best, score = c, (m, -abs(c["t"] - t))
        if best is None:
            best = {"acct": acct, "sid": sid, "keys": [], "plat": {}, "t": t, "titles": []}
            clusters[prof].append(best)
        best["keys"].append(n)
        best["titles"].append(it["title"])
        best["plat"][pl] = it
    # 同一平台重发（同标题、不同时间）：并进那条视频，同平台指标相加
    for prof, L in clusters.items():
        for c in [c for c in L if len(c["plat"]) == 1]:
            (pl, it), = c["plat"].items()
            n = norm(it["title"])
            host = max((d for d in L if d is not c and not d.get("dead") and pl in d["plat"]
                        and max(compat(n, k) for k in d["keys"]) >= 12),
                       key=lambda d: max(compat(n, k) for k in d["keys"]), default=None)
            if host:
                cur = dict(host["plat"][pl])
                for m in METRICS:
                    cur[m] = (cur.get(m) or 0) + (it.get(m) or 0)
                cur["reposts"] = cur.get("reposts", 1) + 1
                host["plat"][pl] = cur
                c["dead"] = True
        clusters[prof] = [c for c in L if not c.get("dead")]
    # 平台作品 ID → video_id（小红书 / TikTok / YouTube 库里存了可比的 ID；抖音、视频号存的是哈希和标题，只能靠标题）
    idmap = {}
    idf = d / "vp_posts_ids.json"
    if idf.exists():
        for p in json.loads(idf.read_text()):
            if not p.get("video_id"):
                continue
            ext, link = p.get("external_id") or "", p.get("link") or ""
            pid = {"xhs": lambda: ext,
                   "tiktok": lambda: (re.search(r"/video/(\d+)", ext) or [None, None])[1],
                   "youtube": lambda: (re.search(r"/vi/([\w-]{11})/", ext) or re.search(r"/video/([\w-]{11})", link)
                                       or [None, None])[1]}.get(p["platform"], lambda: None)()
            if pid:
                idmap[(p["platform"], pid)] = p["video_id"]
    by_id = 0
    for prof, L in clusters.items():
        for c in L:
            ids = Counter(v for v in (idmap.get((pl, it["id"])) for pl, it in c["plat"].items())
                          if v and (videos.get(v) or {}).get("series_id") == c["sid"])
            vid = ids.most_common(1)[0][0] if ids else None
            by_id += bool(vid)
            vid = vid or next((v for v in (match(c["sid"], t) for t in sorted(c["titles"], key=len)) if v), None)
            key = ("v", vid) if vid else ("c", id(c))
            r = rows.get(key)
            if r is None:
                rows[key] = r = {"acct": c["acct"], "video_id": vid, "plat": {},
                                 "title": videos[vid]["title"] if vid else
                                 re.sub(r"\s+", " ", min(c["titles"], key=len).strip().split("\n")[0])[:60]}
            for pl, it in c["plat"].items():
                if pl not in r["plat"]:
                    r["plat"][pl] = it
                    continue
                # 同一视频在同一平台发过两次（重发）：两条都是真实播放 → 相加。
                # 以前「取播放高的」会把另一条整个丢掉，小红书因此少算了 3.7 万播放（2026-11-27 用户发现）
                cur = dict(r["plat"][pl])
                for m in METRICS:
                    if cur.get(m) is not None or it.get(m) is not None:
                        cur[m] = (cur.get(m) or 0) + (it.get(m) or 0)
                cur["created"] = min(x for x in (cur.get("created"), it.get("created")) if x) if (cur.get("created") or it.get("created")) else None
                cur["reposts"] = cur.get("reposts", 1) + it.get("reposts", 1)
                r["plat"][pl] = cur
    for r in rows.values():
        r["title"] = re.sub(r"\s+", " ", (r["title"] or "").strip().split("\n")[0])[:60]
        v = videos.get(r["video_id"]) or {}
        if v.get("sub_series"):
            r["sub"], r["src"] = SUB_ALIAS.get(v["sub_series"], v["sub_series"]), "库"
        else:
            cs = [x.get("created") for x in r["plat"].values() if x.get("created")]
            r["sub"], r["src"] = infer_sub(r["title"], datetime.fromtimestamp(min(cs)).date().isoformat() if cs else ""), "规则"
        cs = [x.get("created") for x in r["plat"].values() if x.get("created")]
        r["first"] = datetime.fromtimestamp(min(cs)).date().isoformat() if cs else ""
        for m in METRICS:
            r[m] = sum((x.get(m) or 0) for x in r["plat"].values())
        r["n_plat"] = sum(1 for x in r["plat"].values() if x.get("views") is not None)

    today = date.today().isoformat()
    OUT.mkdir(exist_ok=True)
    allrows = sorted(rows.values(), key=lambda r: (r["acct"], -r["views"]))
    with open(OUT / f"series_performance_{today}_videos.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["账号", "系列", "系列来源", "video_id", "标题", "首发日期", "平台数", "总播放", "总点赞", "总评论",
                    "总分享", "总收藏"] + [f"{PNAME[p]}播放" for p in PLATFORMS] + [f"{PNAME[p]}点赞" for p in PLATFORMS])
        for r in allrows:
            w.writerow([r["acct"], r["sub"], r["src"], r["video_id"] or "", r["title"], r["first"], r["n_plat"],
                        r["views"], r["likes"], r["comments"], r["shares"], r["favs"]]
                       + [(r["plat"].get(p) or {}).get("views", "") for p in PLATFORMS]
                       + [(r["plat"].get(p) or {}).get("likes", "") for p in PLATFORMS])

    # 系列汇总
    def agg(acct):
        g = defaultdict(list)
        for r in rows.values():
            if r["acct"] == acct and r["sub"] != "早期非语言内容":
                g[r["sub"]].append(r)
        out = []
        for k, L in g.items():
            vs = [r["views"] for r in L]
            eng = sum(r["likes"] + r["comments"] + r["shares"] + r["favs"] for r in L)
            pmed = {p: st.median([r["plat"][p]["views"] for r in L if p in r["plat"] and r["plat"][p].get("views") is not None] or [0])
                    for p in PLATFORMS}
            out.append({"sub": k, "n": len(L), "sum": sum(vs), "avg": sum(vs) / len(vs), "med": st.median(vs),
                        "eng": eng / max(sum(vs), 1), "pmed": pmed, "top": max(L, key=lambda r: r["views"]),
                        "rule": sum(r["src"] == "规则" for r in L)})
        return sorted([x for x in out if x["n"] >= 5], key=lambda x: -x["med"]), \
            sorted([x for x in out if x["n"] < 5], key=lambda x: -x["med"])

    with open(OUT / f"series_performance_{today}_series.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["账号", "系列", "条数", "总播放", "每条平均", "每条中位数", "互动率"] + [f"{PNAME[p]}中位数" for p in PLATFORMS]
                   + ["最高那条", "最高播放"])
        for acct, _ in ACCT.values():
            big, small = agg(acct)
            for x in big + small:
                w.writerow([acct, x["sub"], x["n"], x["sum"], round(x["avg"]), x["med"], f"{x['eng']:.1%}"]
                           + [x["pmed"][p] for p in PLATFORMS] + [x["top"]["title"], x["top"]["views"]])

    e = html.escape

    def fmt(n):
        return f"{n/10000:.1f}万" if n >= 10000 else f"{n:,.0f}"

    def series_table(L, mx, rank=True):
        h = ("<table><tr><th>#</th><th>系列</th><th>条数</th><th>每条中位数</th><th class=bar></th><th>每条平均</th><th>总播放</th>"
             "<th>互动率</th>" + "".join(f"<th>{PNAME[p]}<br>中位数</th>" for p in PLATFORMS) + "<th>最高那条</th></tr>")
        for i, x in enumerate(L, 1):
            tag = " <span class=t>标题推断</span>" if x["rule"] > x["n"] / 2 else ""
            h += (f"<tr><td>{i if rank else '–'}</td><td><b>{e(x['sub'])}</b>{tag}</td><td>{x['n']}</td>"
                  f"<td class=num><b>{fmt(x['med'])}</b></td><td class=bar><div style='width:{max(2, int(200 * x['med'] / mx))}px'></div></td>"
                  f"<td class=num>{fmt(x['avg'])}</td><td class=num>{fmt(x['sum'])}</td><td class=num>{x['eng']:.1%}</td>"
                  + "".join(f"<td class=num>{fmt(x['pmed'][p])}</td>" for p in PLATFORMS)
                  + f"<td class=tt>{fmt(x['top']['views'])} · {e(x['top']['title'][:26])}</td></tr>")
        return h + "</table>"

    def video_table(acct, k=40):
        L = [r for r in allrows if r["acct"] == acct and r["sub"] != "早期非语言内容"][:k]
        h = ("<table><tr><th>#</th><th>标题</th><th>系列</th><th>首发</th><th>合计</th>"
             + "".join(f"<th>{PNAME[p]}</th>" for p in PLATFORMS) + "<th>赞</th><th>评</th><th>转</th><th>藏</th></tr>")
        for i, r in enumerate(L, 1):
            h += (f"<tr><td>{i}</td><td class=tt>{e(r['title'][:34])}</td><td>{e(r['sub'])}</td><td>{r['first']}</td>"
                  f"<td class=num><b>{fmt(r['views'])}</b></td>"
                  + "".join(f"<td class=num>{fmt(r['plat'][p]['views']) if p in r['plat'] and r['plat'][p].get('views') is not None else '—'}</td>" for p in PLATFORMS)
                  + "".join(f"<td class=num>{fmt(r[m])}</td>" for m in ["likes", "comments", "shares", "favs"]) + "</tr>")
        return h + "</table>"

    sec, summary = "", []
    for acct, _ in ACCT.values():
        big, small = agg(acct)
        L = [r for r in rows.values() if r["acct"] == acct and r["sub"] != "早期非语言内容"]
        if not L:
            continue
        mx = max(x["med"] for x in big + small)
        ptot = {p: sum((r["plat"].get(p) or {}).get("views") or 0 for r in L) for p in PLATFORMS}
        sec += (f"<h2>{acct}</h2><p class=sub>{len(L)} 条学习类视频，全平台合计播放 <b>{fmt(sum(r['views'] for r in L))}</b>（"
                + " · ".join(f"{PNAME[p]} {fmt(v)}" for p, v in ptot.items()) + "）</p>"
                f"<h3>系列排名（≥5 条，按每条视频全平台合计播放的中位数）</h3>{series_table(big, mx)}"
                f"<h3>不足 5 条的系列（不排名）</h3>{series_table(small, mx, False)}"
                f"<h3>单条 Top 40（全平台合计）</h3>{video_table(acct)}")
        if big:
            summary.append(f"<b>{acct}</b>：表现最好的是「{e(big[0]['sub'])}」（{big[0]['n']} 条，每条中位数 {fmt(big[0]['med'])}），"
                           f"其后是 " + "、".join(f"{e(x['sub'])} {fmt(x['med'])}" for x in big[1:4])
                           + f"；垫底的是 " + "、".join(f"{e(x['sub'])} {fmt(x['med'])}" for x in big[-3:]) + "。")
    cov = "".join(f"<tr><td>{ACCT[pf][0]}</td><td>{PNAME[pl]}</td><td class=num>{n}</td><td>{at or '没抓到'}</td></tr>"
                  for (pf, pl), (n, at) in loaded.items())
    matched = sum(1 for r in rows.values() if r["video_id"])
    print(f"按作品 ID 对上 video_id 的组：{by_id}")
    old = [r for r in rows.values() if r["sub"] == "早期非语言内容"]
    H = f"""<!doctype html><html lang=zh><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>系列表现报表</title>
<style>:root{{--bg:#fbfaf7;--fg:#1f1d1a;--mut:#6b665e;--line:#e4e0d8;--acc:#c2621d}}@media(prefers-color-scheme:dark){{:root{{--bg:#181715;--fg:#ece8e1;--mut:#9b958b;--line:#34312c;--acc:#e8893f}}}}
body{{background:var(--bg);color:var(--fg);font:14px/1.55 -apple-system,"PingFang SC",sans-serif;max-width:1280px;margin:0 auto;padding:24px 16px}}
h2{{margin-top:44px;border-top:1px solid var(--line);padding-top:20px}}.sub{{color:var(--mut)}}
table{{border-collapse:collapse;width:100%;font-size:13px;display:block;overflow-x:auto}}th,td{{padding:5px 7px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}}th{{color:var(--mut);font-weight:500;vertical-align:bottom}}
.num{{text-align:right;font-variant-numeric:tabular-nums}}.bar div{{height:10px;background:var(--acc);border-radius:2px}}.t{{font-size:11px;color:var(--mut);border:1px solid var(--line);border-radius:3px;padding:0 4px}}
.tt{{white-space:normal;min-width:200px}}.box{{background:color-mix(in srgb,var(--acc) 8%,transparent);border-left:3px solid var(--acc);padding:10px 14px;margin:16px 0}}</style>
<h1>按系列的视频表现报表 · 全平台</h1>
<p class=sub>生成 {datetime.now():%Y-%m-%d %H:%M} · 数据直接读自各平台创作者后台 · 每条视频把五个平台的数据加在一起，再按系列汇总</p>
<div class=box>{'<br>'.join(summary)}</div>{sec}
<h2>数据覆盖</h2><table><tr><th>账号</th><th>平台</th><th>抓到条数</th><th>抓取时间</th></tr>{cov}</table>
<p>按标题对上库里视频的 {matched} 条；没对上的 {len(rows) - matched} 条仍计入（系列按标题推断）。
早期非语言内容 {len(old)} 条（2024 年的读书 / 郭有才 / 刀郎等），合计 {fmt(sum(r['views'] for r in old))} 播放，不参与排名。</p>
<h2>口径</h2><ul><li>每条视频的「合计播放」= 各平台播放相加；系列排名用合计的<b>中位数</b>，避免被单条爆款拉偏。</li>
<li>互动率 =（点赞+评论+分享+收藏）÷ 播放。YouTube 没有分享/收藏数。</li>
<li>只算已发出的：定时未发、私有、草稿不计。同一平台重发过的取播放高的那条。</li>
<li>没有按发布天数校正：早发的视频积累时间长。</li><li>「标题推断」= 该系列过半条目库里没填子系列，按标题关键词归类。</li></ul>
<p class=sub>明细：series_performance_{today}_videos.csv（每条一行）· series_performance_{today}_series.csv</p></html>"""
    (OUT / f"series_performance_{today}.html").write_text(H)
    print(OUT / f"series_performance_{today}.html", len(rows), "rows,", matched, "matched")


if __name__ == "__main__":
    main()
