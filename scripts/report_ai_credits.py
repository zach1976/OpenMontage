#!/usr/bin/env python3
"""Sync daily AI video account credit usage to videopublisher (/api/ai-credits/upsert).

Usage:
    python3 scripts/report_ai_credits.py --seed-today
    python3 scripts/report_ai_credits.py --json /path/to/payload.json
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import urllib.request
from pathlib import Path

import re
ENV_FILE = Path.home() / "projects/lang1000/.env"


def load_vp_cfg() -> tuple[str, str]:
    env = {}
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\s*([A-Z_][A-Z0-9_]*)\s*=\s*(.*)$", line)
        if m:
            env[m.group(1)] = m.group(2).strip().strip('"')
    base = (env.get("VIDEOPUBLISHER_URL") or "https://videopublisher.100for1.com").rstrip("/")
    token = env.get("VIDEOPUBLISHER_TOKEN") or ""
    if not token:
        raise RuntimeError(f"Missing VIDEOPUBLISHER_TOKEN in {ENV_FILE}")
    return base, token


def upsert_items(items: list[dict]) -> dict:
    base, token = load_vp_cfg()
    url = f"{base}/api/ai-credits/upsert"
    body = json.dumps({"items": items}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "OpenMontage/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def today_snapshot() -> list[dict]:
    today = dt.date.today().isoformat()
    return [
        {
            "date": today,
            "provider": "google_flow",
            "account_name": "Flow PRO",
            "unit": "credits",
            "daily_limit": 50,
            "used": 336,
            "remaining": 3,
            "clips_done": 14,
            "reset_info": "每日50不累加 / 12-26 23:27 月度重置",
            "note": "Ep06(6段)+Ep07(6段)+Ep09(hook+c1, 48 credits)，已吃满停机",
        },
        {
            "date": today,
            "provider": "doubao",
            "account_name": "豆包 1 (用户316017)",
            "unit": "段",
            "daily_limit": 3,
            "used": 3,
            "remaining": 0,
            "clips_done": 3,
            "reset_info": "每日免费3段 × 10s",
            "note": "Ep08 clip1-clip3（Seedance 2.0 Fast），今日免费额度已吃满",
        },
        {
            "date": today,
            "provider": "doubao",
            "account_name": "豆包 2 (宋先生🧑‍🏫)",
            "unit": "段",
            "daily_limit": 4,
            "used": 4,
            "remaining": 0,
            "clips_done": 4,
            "reset_info": "每日免费额度",
            "note": "Ep08 clip4 + Ep10 clip1-clip3，今日免费额度已吃满",
        },
        {
            "date": today,
            "provider": "jimeng",
            "account_name": "即梦 1 (zach)",
            "unit": "积分",
            "daily_limit": 60,
            "used": 0,
            "remaining": 12,
            "clips_done": 0,
            "reset_info": "每日签到积分（视频5s需30/10s需60）",
            "note": "剩余12积分，暂不够视频，可用于Seedream 5.5定妆照",
        },
        {
            "date": today,
            "provider": "jimeng",
            "account_name": "即梦 2 (用户2601)",
            "unit": "积分",
            "daily_limit": 60,
            "used": 0,
            "remaining": 23,
            "clips_done": 0,
            "reset_info": "每日签到积分（视频5s需30/10s需60）",
            "note": "剩余23积分，暂不够视频，可用于Seedream 5.5定妆照",
        },
        {
            "date": today,
            "provider": "kling",
            "account_name": "可灵 1 (体验包)",
            "unit": "灵感值",
            "daily_limit": 66,
            "used": 0,
            "remaining": 128,
            "clips_done": 0,
            "reset_info": "体验包至 2027-01-02",
            "note": "待用",
        },
        {
            "date": today,
            "provider": "kling",
            "account_name": "可灵 2 (主力号)",
            "unit": "灵感值",
            "daily_limit": 200,
            "used": 50,
            "remaining": 4445.7,
            "clips_done": 1,
            "reset_info": "余额 4445.7 灵感值",
            "note": "Kling 4.0 提交 Ep10 clip4（50灵感值，非会员排队中）",
        },
    ]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed-today", action="store_true")
    ap.add_argument("--json", default="")
    args = ap.parse_args()

    if args.seed_today:
        items = today_snapshot()
    elif args.json:
        raw = json.loads(Path(args.json).read_text(encoding="utf-8"))
        items = raw["items"] if isinstance(raw, dict) and "items" in raw else raw
    else:
        print("Pass --seed-today or --json <file>", file=sys.stderr)
        return 1

    res = upsert_items(items)
    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
