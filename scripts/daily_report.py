#!/usr/bin/env python3
"""每天 22:00（launchd com.zach.daily-report-2200）：自动上报当天额度 + 发状态邮件。2026-12-12 用户同意。

当天已经有人手动上报过的平台（同 provider 已有记录）不覆盖；没有的按磁盘推算：
  - 豆包：今天新出的 assets/raw/clip*.mp4 段数 + 镜头库 daily.log 里今天出的段数
  - Flow：今天新出的 assets/flow_clips/*.mp4 段数，剩余积分现场读（读不到就留空）
  - 可灵：还没有自动跑的任务，记「未自动统计」（即梦 2026-12-18 起弃用）
然后调用 notify_credits_done.py 发信（按天去重）。

    python3 scripts/daily_report.py [--date YYYY-MM-DD] [--dry-run]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import notify_credits_done as notify  # noqa: E402
import report_ai_credits as report  # noqa: E402

FLOW_TABS = {"th": "E4B56D68ECC4B19FAD377035CCB35C55", "vn": "E4342A178DF2F8A8CCA0BE54D31EF597"}


def made_today(pattern: str, day: dt.date) -> list[Path]:
    out = []
    for p in (REPO / "projects").glob(pattern):
        if dt.date.fromtimestamp(p.stat().st_mtime) == day and p.stat().st_size > 200_000:
            out.append(p)
    return out


def broll_today(day: dt.date) -> int:
    log = REPO / "projects/_shared/broll/daily.log"
    n = 0
    if log.exists():
        for line in log.read_text(encoding="utf-8").splitlines():
            m = re.match(rf"{day.isoformat()} .*本次出了 (\d+) 段", line)
            if m:
                n += int(m.group(1))
    return n


def flow_remaining(acct: str) -> int | None:
    env = dict(os.environ, FLOW_PORT="9222", FLOW_TAB=FLOW_TABS[acct], FLOW_ACCOUNT=acct)
    try:
        r = subprocess.run([sys.executable, str(REPO / "projects/_shared/flow_live/flow_cdp.py"), "credits"],
                           capture_output=True, text=True, timeout=60, env=env)
        return int(json.loads(r.stdout.strip().splitlines()[-1])["credits"])
    except Exception:
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=dt.date.today().isoformat())
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    day = dt.date.fromisoformat(a.date)
    d = day.isoformat()
    have = {x.get("provider") for x in notify.fetch_today_credits(d)}
    items = []

    if "doubao" not in have:
        clips = made_today("*/assets/raw/clip*.mp4", day)
        eps = sorted({p.parts[-4] for p in clips})
        b = broll_today(day)
        items.append({"date": d, "provider": "doubao", "account_name": "豆包（两号合计）", "unit": "段",
                      "daily_limit": 10, "used": len(clips) + b, "remaining": 0, "clips_done": len(clips) + b,
                      "reset_info": "每日免费额度", "note": f"自动统计：{len(clips)} 段（{'、'.join(eps) or '无'}）+ 镜头库 {b} 段"})
    if "google_flow" not in have:
        fclips = made_today("*/assets/flow_clips/*.mp4", day)
        eps = sorted({p.parts[-4] for p in fclips})
        for acct in ("th", "vn"):
            rem = flow_remaining(acct)
            items.append({"date": d, "provider": "google_flow", "account_name": f"Flow {acct}", "unit": "credits",
                          "daily_limit": 50, "used": None if rem is None else max(0, 50 - rem),
                          "remaining": rem, "clips_done": 0, "reset_info": "每日50不累加",
                          "note": f"自动统计：两号今天共出 {len(fclips)} 段（{'、'.join(eps) or '无'}）"
                                  + ("；剩余积分没读到" if rem is None else "")})
    # 2026-12-18 用户：即梦放弃，出图一律走网页版 ChatGPT —— 不再上报即梦
    for prov, name in (("kling", "可灵主力号"),):
        if prov not in have:
            items.append({"date": d, "provider": prov, "account_name": name, "unit": "积分", "daily_limit": 0,
                          "used": 0, "remaining": None, "clips_done": 0, "reset_info": "",
                          "note": "未自动统计（还没有定时任务）"})

    print(json.dumps(items, ensure_ascii=False, indent=1))
    if a.dry_run:
        return 0
    if items:
        report.upsert_items(items)
    r = subprocess.run([sys.executable, str(REPO / "scripts/notify_credits_done.py"), "--date", d,
                        "--summary", "每日自动状态汇总（22:00 定时任务）：各平台额度消耗与当天出片、入库情况如下。"],
                       capture_output=True, text=True, timeout=180)
    print(r.stdout[-500:], r.stderr[-500:])
    return r.returncode


if __name__ == "__main__":
    raise SystemExit(main())
