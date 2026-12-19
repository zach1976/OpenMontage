#!/usr/bin/env python3
"""泰语 / 越南语两个号：本月（12 月）与上月（11 月）播放量对比（2026-12-18 用户指令）。

只用两份只读快照（videopublisher/autopost/logs/stats/snap_<日期>/，collect_stats.py 抓的创作者后台列表）：
    A = 旧快照（默认 snap_2026-11-26），B = 新快照（默认 snap_2026-12-18）

    python3 scripts/views_month_compare.py [--old snap_2026-11-26] [--new snap_2026-12-18]
输出：reports/views_month_compare_<新快照日期>.html + .csv（每条作品一行）
"""
import argparse
import csv
import html
import json
import re
import statistics as st
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATS = Path.home() / "projects/videopublisher/autopost/logs/stats"
OUT = ROOT / "reports"
PLATS = ["douyin", "xiaohongshu", "channels", "youtube", "tiktok"]
PNAME = {"douyin": "抖音", "xiaohongshu": "小红书", "channels": "视频号", "youtube": "YouTube", "tiktok": "TikTok"}
ACCT = {"th": "泰语千词", "vn": "越南语千词"}
LANG_HINT = (r"泰|越|Thai|Viet|[฀-๿]|[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]")
LANG_START = datetime(2026, 3, 1).timestamp()  # 两个号 2026 年春天才转做语言学习


def ts(y, m, d):
    return datetime(y, m, d).timestamp()


def load(snap: Path, prof: str, pl: str):
    """→ (快照时间, {id: item})，只留已经发出去的语言学习作品。"""
    files = sorted(snap.glob(f"{prof}_{pl}*.json"))
    if not files:
        return None, None
    items, at = {}, None
    for f in files:
        j = json.loads(f.read_text())
        at_f = datetime.fromisoformat(j["at"]).timestamp()
        at = max(at or 0, at_f)
        upload_tab = f.stem.endswith("_upload")
        for it in j["items"]:
            c = it.get("created") or 0
            sch = it.get("scheduled") or 0
            sch = sch / 1000 if isinstance(sch, (int, float)) and sch > 1e11 else sch
            if not c or c > at_f or (isinstance(sch, (int, float)) and sch > at_f):
                continue  # 定时未发
            if pl == "youtube" and it.get("status") != "VIDEO_PRIVACY_PUBLIC":
                continue
            if pl == "xiaohongshu" and it.get("status") == 4:
                continue  # 定时
            if pl == "tiktok" and it.get("status") == 140:
                continue  # 定时
            lang = re.search(LANG_HINT, it.get("title") or "", re.I)
            if upload_tab and not lang:
                continue  # 泰语号 YouTube 长视频页：个人旧视频（张云雷/郭德纲/尿酸…）
            if c < LANG_START and not lang:
                continue  # 早期非语言内容
            items[it["id"]] = dict(it, views=it.get("views") or 0)
    return at, items


def clean(t):
    t = re.sub(r"#\S+", "", t or "").strip().split("\n")[0]
    return re.sub(r"\s+", " ", t)[:40] or "（无标题）"


def selling(t):
    return "带货" in (t or "") or "教材" in (t or "")


def summ(vals):
    return {"n": len(vals), "sum": sum(vals), "avg": (sum(vals) / len(vals)) if vals else 0,
            "med": st.median(vals) if vals else 0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", default="snap_2026-11-26")
    ap.add_argument("--new", default="snap_2026-12-18")
    a = ap.parse_args()
    A, B = STATS / a.old, STATS / a.new
    tag = a.new.replace("snap_", "")
    NOV, DEC, END = ts(2026, 11, 1), ts(2026, 12, 1), ts(2026, 12, 19)
    # 同龄：都在「发布后 8–17 天」时量 —— 11-09～11-18 发的看 11-26 快照，12-01～12-10 发的看 12-18 快照
    EQ_NOV, EQ_DEC = (ts(2026, 11, 9), ts(2026, 11, 19)), (ts(2026, 12, 1), ts(2026, 12, 11))

    res = {}
    rows = []
    for prof in ACCT:
        for pl in PLATS:
            atA, ia = load(A, prof, pl)
            atB, ib = load(B, prof, pl)
            r = {"ok": ib is not None, "okA": ia is not None, "atA": atA, "atB": atB}
            res[(prof, pl)] = r
            if ib is None:
                continue
            ia = ia or {}
            nov = [i["views"] for i in ib.values() if NOV <= i["created"] < DEC]
            dec = [i["views"] for i in ib.values() if DEC <= i["created"] < END]
            r["nov"], r["dec"] = summ(nov), summ(dec)
            r["eq_nov"] = summ([i["views"] for i in ia.values() if EQ_NOV[0] <= i["created"] < EQ_NOV[1]])
            r["eq_dec"] = summ([i["views"] for i in ib.values() if EQ_DEC[0] <= i["created"] < EQ_DEC[1]])
            r["cumA"] = sum(i["views"] for i in ia.values())
            r["cumB"] = sum(i["views"] for i in ib.values())
            both = [k for k in ib if k in ia]
            r["gain_old"] = sum(max(ib[k]["views"] - ia[k]["views"], 0) for k in both)
            r["gain_new"] = sum(ib[k]["views"] for k in ib if k not in ia)
            r["n_new"] = sum(1 for k in ib if k not in ia)
            r["gone"] = [k for k in ia if k not in ib]
            r["gone_views"] = sum(ia[k]["views"] for k in r["gone"])
            for k, it in ib.items():
                va = ia[k]["views"] if k in ia else None
                rows.append({"acct": ACCT[prof], "prof": prof, "pl": pl, "id": k, "title": clean(it["title"]),
                             "full": it["title"], "date": datetime.fromtimestamp(it["created"]).date().isoformat(),
                             "created": it["created"], "views_old": va, "views_new": it["views"],
                             "gain": it["views"] - (va or 0), "likes": it.get("likes"),
                             "sell": selling(it["title"])})

    OUT.mkdir(exist_ok=True)
    with open(OUT / f"views_month_compare_{tag}.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["账号", "平台", "作品ID", "标题", "发布日期", "发布月", "11-26播放", f"{tag[5:]}播放",
                    "22天增量", "点赞", "带货"])
        for x in sorted(rows, key=lambda x: (x["prof"], x["pl"], -x["created"])):
            w.writerow([x["acct"], PNAME[x["pl"]], x["id"], x["title"], x["date"], x["date"][:7],
                        "" if x["views_old"] is None else x["views_old"], x["views_new"], x["gain"],
                        x["likes"] if x["likes"] is not None else "", "是" if x["sell"] else ""])

    # ---------- HTML
    E = html.escape

    def fmt(n):
        return f"{n:,.0f}"

    def pct(a, b):
        if not a:
            return '<span class="mute">—</span>'
        p = (b - a) / a * 100
        return f'<span class="{"up" if p >= 0 else "down"}">{p:+.0f}%</span>'

    def total(prof, key):
        rs = [res[(prof, p)] for p in PLATS if res[(prof, p)]["ok"]]
        vals = []
        return rs

    parts = []
    for prof, acct in ACCT.items():
        ok = [p for p in PLATS if res[(prof, p)]["ok"]]
        # A 按发布月
        tA = []
        sums = {"nov": [0, 0], "dec": [0, 0], "eq_nov": [0, 0], "eq_dec": [0, 0]}
        for p in ok:
            r = res[(prof, p)]
            for k in sums:
                sums[k][0] += r[k]["n"]
                sums[k][1] += r[k]["sum"]
            tA.append(f"<tr><td>{PNAME[p]}</td>"
                      f"<td>{r['nov']['n']}</td><td>{fmt(r['nov']['sum'])}</td><td>{fmt(r['nov']['avg'])}</td><td>{fmt(r['nov']['med'])}</td>"
                      f"<td>{r['dec']['n']}</td><td>{fmt(r['dec']['sum'])}</td><td>{fmt(r['dec']['avg'])}</td><td>{fmt(r['dec']['med'])}</td>"
                      f"<td class=sep>{fmt(r['eq_nov']['avg'])} <span class=mute>({r['eq_nov']['n']}条)</span></td>"
                      f"<td>{fmt(r['eq_dec']['avg'])} <span class=mute>({r['eq_dec']['n']}条)</span></td>"
                      f"<td>{pct(r['eq_nov']['avg'], r['eq_dec']['avg'])}</td></tr>")
        av = lambda k: sums[k][1] / sums[k][0] if sums[k][0] else 0
        tA.append(f"<tr class=tot><td>合计</td><td>{sums['nov'][0]}</td><td>{fmt(sums['nov'][1])}</td><td>{fmt(av('nov'))}</td><td></td>"
                  f"<td>{sums['dec'][0]}</td><td>{fmt(sums['dec'][1])}</td><td>{fmt(av('dec'))}</td><td></td>"
                  f"<td class=sep>{fmt(av('eq_nov'))}</td><td>{fmt(av('eq_dec'))}</td><td>{pct(av('eq_nov'), av('eq_dec'))}</td></tr>")
        # B 期间增量
        tB = []
        cA = cB = gO = gN = 0
        bars = []
        for p in ok:
            r = res[(prof, p)]
            g = r["cumB"] - r["cumA"]
            cA += r["cumA"]; cB += r["cumB"]; gO += r["gain_old"]; gN += r["gain_new"]
            bars.append((PNAME[p], r["cumA"], r["cumB"]))
            gone = f"<br><span class=mute>旧快照有、新快照没有 {len(r['gone'])} 条（{fmt(r['gone_views'])} 播放）</span>" if r["gone"] else ""
            tB.append(f"<tr><td>{PNAME[p]}</td><td>{fmt(r['cumA'])}</td><td>{fmt(r['cumB'])}</td>"
                      f"<td><b>{fmt(r['gain_old'] + r['gain_new'])}</b></td><td>{fmt(r['gain_old'])}</td>"
                      f"<td>{fmt(r['gain_new'])} <span class=mute>({r['n_new']}条)</span></td><td>{pct(r['cumA'], r['cumB'])}{gone}</td></tr>")
        tB.append(f"<tr class=tot><td>合计</td><td>{fmt(cA)}</td><td>{fmt(cB)}</td><td><b>{fmt(gO + gN)}</b></td>"
                  f"<td>{fmt(gO)}</td><td>{fmt(gN)}</td><td>{pct(cA, cB)}</td></tr>")
        # 条形图：每个平台 11 月发布 vs 12 月发布 的平均播放（同龄）
        mx = max([max(res[(prof, p)]["eq_nov"]["avg"], res[(prof, p)]["eq_dec"]["avg"]) for p in ok] + [1])
        chart = []
        for p in ok:
            r = res[(prof, p)]
            a1, a2 = r["eq_nov"]["avg"], r["eq_dec"]["avg"]
            chart.append(f"<div class=crow><div class=clab>{PNAME[p]}</div><div class=cbars>"
                         f"<div class='bar nov' style='width:{a1 / mx * 100:.1f}%'></div><span class=bv>{fmt(a1)}</span><br>"
                         f"<div class='bar dec' style='width:{a2 / mx * 100:.1f}%'></div><span class=bv>{fmt(a2)}</span></div></div>")
        # Top 10（12 月发布）
        dec_rows = sorted([x for x in rows if x["prof"] == prof and DEC <= x["created"] < END], key=lambda x: -x["views_new"])[:10]
        top = "".join(f"<tr><td>{i + 1}</td><td>{E(x['title'])}{' <span class=tag>带货</span>' if x['sell'] else ''}</td>"
                      f"<td>{PNAME[x['pl']]}</td><td>{x['date'][5:]}</td><td>{fmt(x['views_new'])}</td></tr>"
                      for i, x in enumerate(dec_rows))
        miss = [PNAME[p] for p in PLATS if not res[(prof, p)]["ok"]]
        sec = (f"<h2>{acct}</h2>"
               + (f"<p class=warn>本次未抓到：{'、'.join(miss)}（不计入合计）</p>" if miss else "")
               + "<h3>一、按发布月：11 月发的 vs 12 月发的</h3>"
               "<p class=note>「截至今天」列是 12-18 快照里的累计播放；11 月的片子多跑了一个月，总量天然占优。"
               "公平比较看右边<b>同龄</b>三列：都量「发布后 8–17 天」时的播放 —— 11-09～11-18 发的用 11-26 快照，"
               "12-01～12-10 发的用 12-18 快照。</p>"
               "<table><tr><th rowspan=2>平台</th><th colspan=4>11 月发布（截至今天）</th><th colspan=4>12 月 1–18 日发布（截至今天）</th>"
               "<th colspan=3 class=sep>同龄对比：每条平均播放（发布后 8–17 天）</th></tr>"
               "<tr><th>条数</th><th>总播放</th><th>平均</th><th>中位数</th><th>条数</th><th>总播放</th><th>平均</th><th>中位数</th>"
               "<th class=sep>11 月</th><th>12 月</th><th>变化</th></tr>" + "".join(tA) + "</table>"
               "<div class=chart><div class=legend><span class='sw nov'></span>11-09～11-18 发布（量于 11-26）"
               "<span class='sw dec'></span>12-01～12-10 发布（量于 12-18）· 每条平均播放</div>" + "".join(chart) + "</div>"
               "<h3>二、这 22 天里新增的播放（11-26 → 12-18）</h3>"
               "<p class=note>只有两份快照（11-26 晚、12-18 晚），没有 11-01 / 12-01 那天的数，所以这里不是严格的「11 月 vs 12 月」，"
               "而是「截至 11-26 的累计」和「11-26 之后 22 天新增」。新增 = 老作品涨的 + 11-26 之后新发作品的全部播放。</p>"
               "<table><tr><th>平台</th><th>截至 11-26 累计</th><th>截至 12-18 累计</th><th>22 天新增</th>"
               "<th>其中老作品涨的</th><th>其中新发作品</th><th>累计增幅</th></tr>" + "".join(tB) + "</table>"
               "<h3>三、12 月发布播放 Top 10（单平台单条）</h3>"
               "<table><tr><th>#</th><th>标题</th><th>平台</th><th>发布</th><th>播放</th></tr>" + top + "</table>")
        if prof == "vn" and res[("vn", "channels")]["ok"]:
            ch = [x for x in rows if x["prof"] == "vn" and x["pl"] == "channels" and x["created"] >= NOV]
            sell = sorted([x for x in ch if x["sell"]], key=lambda x: -x["created"])
            for lab, lo, hi in (("11 月", NOV, DEC), ("12 月", DEC, END)):
                pass
            def grp(L, lo, hi):
                v = [x["views_new"] for x in L if lo <= x["created"] < hi]
                return summ(v)
            other = [x for x in ch if not x["sell"]]
            srow = "".join(f"<tr><td>{x['date'][5:]}</td><td>{E(x['title'])}</td><td>{'' if x['views_old'] is None else fmt(x['views_old'])}</td>"
                           f"<td>{fmt(x['views_new'])}</td><td>{fmt(x['gain'])}</td></tr>" for x in sell)
            cmp_ = ""
            for lab, lo, hi in (("11 月发布", NOV, DEC), ("12 月 1–18 日发布", DEC, END)):
                s1, s2 = grp(sell, lo, hi), grp(other, lo, hi)
                cmp_ += (f"<tr><td>{lab}</td><td>{s1['n']}</td><td>{fmt(s1['sum'])}</td><td>{fmt(s1['avg'])}</td><td>{fmt(s1['med'])}</td>"
                         f"<td>{s2['n']}</td><td>{fmt(s2['avg'])}</td><td>{fmt(s2['med'])}</td></tr>")
            sec += ("<h3>四、越南语视频号带货片（标题带 #带货 / 教材）</h3>"
                    "<p class=note>视频号是带货挂车的平台。下面把带货片和同期普通片的平均播放放在一起看（截至今天）。</p>"
                    "<table><tr><th rowspan=2>发布月</th><th colspan=4>带货片</th><th colspan=3>同期普通片</th></tr>"
                    "<tr><th>条数</th><th>总播放</th><th>平均</th><th>中位数</th><th>条数</th><th>平均</th><th>中位数</th></tr>"
                    + cmp_ + "</table>"
                    "<table><tr><th>发布</th><th>标题</th><th>11-26 播放</th><th>12-18 播放</th><th>22 天增量</th></tr>" + srow + "</table>")
        parts.append(sec)

    stamp = {k: datetime.fromtimestamp(v).strftime("%m-%d %H:%M") for k, v in
             (("A", max((r["atA"] or 0) for r in res.values())), ("B", max((r["atB"] or 0) for r in res.values())))}
    doc = f"""<!doctype html><html lang=zh-CN><head><meta charset=utf-8><title>播放量月度对比 {tag}</title>
<style>
body{{font:14px/1.6 -apple-system,"PingFang SC",sans-serif;color:#1d2433;background:#f6f7f9;margin:0;padding:28px 40px;max-width:1240px}}
h1{{font-size:22px;margin:0 0 4px}} h2{{font-size:19px;margin:34px 0 6px;padding-top:14px;border-top:2px solid #d9dde5}}
h3{{font-size:15px;margin:22px 0 6px}}
table{{border-collapse:collapse;background:#fff;margin:6px 0 10px;font-variant-numeric:tabular-nums}}
th,td{{border:1px solid #e1e4ea;padding:5px 10px;text-align:right}} th{{background:#eef1f5;font-weight:600;text-align:center}}
td:first-child,td:nth-child(2):not(:only-child){{text-align:left}} tr.tot td{{font-weight:600;background:#f3f5f8}}
.sep{{border-left:2px solid #9aa4b5}} .mute{{color:#5c6474;font-size:12px}} .up{{color:#0a7d3c;font-weight:600}} .down{{color:#c0392b;font-weight:600}}
.note{{color:#4b5566;font-size:13px;max-width:1000px;margin:2px 0 6px}} .warn{{color:#b45309;font-weight:600}}
.tag{{background:#fde7c7;color:#92400e;border-radius:3px;padding:0 5px;font-size:12px}}
.chart{{background:#fff;border:1px solid #e1e4ea;padding:10px 14px;max-width:760px}} .crow{{display:flex;margin:6px 0}}
.clab{{width:70px;font-size:13px}} .cbars{{flex:1}} .bar{{display:inline-block;height:11px;border-radius:2px;vertical-align:middle;min-width:1px}}
.bar.nov,.sw.nov{{background:#9aa4b5}} .bar.dec,.sw.dec{{background:#2f6fde}} .bv{{font-size:12px;margin-left:6px;color:#4b5566}}
.sw{{display:inline-block;width:12px;height:10px;margin:0 4px 0 14px;border-radius:2px}} .legend{{font-size:12px;color:#4b5566;margin-bottom:4px}}
</style></head><body>
<h1>泰语千词 / 越南语千词 · 播放量：12 月 vs 11 月</h1>
<div class=mute>数据：各平台创作者后台作品列表，只读抓取。旧快照 {stamp['A']}，新快照 {stamp['B']}。
只算已发布的语言学习作品（去掉定时未发、私密/不公开、泰语号 YouTube 长视频页里的个人旧视频）。
同一条视频在 5 个平台各算一条。每条明细见同名 CSV。</div>
{''.join(parts)}
</body></html>"""
    (OUT / f"views_month_compare_{tag}.html").write_text(doc)
    print(OUT / f"views_month_compare_{tag}.html")
    for (prof, pl), r in res.items():
        if r["ok"]:
            print(prof, pl, "nov", r["nov"]["n"], r["nov"]["sum"], "dec", r["dec"]["n"], r["dec"]["sum"],
                  "eq", round(r["eq_nov"]["avg"]), round(r["eq_dec"]["avg"]), "cum", r["cumA"], r["cumB"],
                  "gain", r["gain_old"], r["gain_new"], "gone", len(r["gone"]))
        else:
            print(prof, pl, "MISSING")


if __name__ == "__main__":
    main()
