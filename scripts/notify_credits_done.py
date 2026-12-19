#!/usr/bin/env python3
"""Send a daily email notification once all daily fixed AI video credits are consumed.

Automatically pulls:
  1. Today's AI credit usage from videopublisher (GET /api/ai-credits?date=YYYY-MM-DD)
  2. Videos rendered locally today (projects/*/renders/*.mp4) & partial clips generated today
  3. Videos pushed to videopublisher today (matched via GET /api/videos?series_id=1)

Reads Gmail SMTP credentials from ~/projects/housefinder/BackEnd/.env without printing secrets.
Deduplicates once per calendar day via projects/_shared/flow_live/.email_sent_YYYY-MM-DD
unless --force or --test is passed.

Usage:
    python3 scripts/notify_credits_done.py --test
    python3 scripts/notify_credits_done.py
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import smtplib
import sys
import urllib.request
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SMTP_ENV = Path.home() / "projects/housefinder/BackEnd/.env"
VP_ENV = Path.home() / "projects/lang1000/.env"
STATE_DIR = REPO / "projects/_shared/flow_live"
DASHBOARD_URL = "https://videopublisher.100for1.com/ai-credits"


def _parse_env(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    kv: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\s*([A-Z_][A-Z0-9_]*)\s*=\s*(.*)$", line)
        if m:
            kv[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return kv


def load_smtp_cfg() -> dict[str, str]:
    kv = _parse_env(SMTP_ENV)
    host = kv.get("MAIL_HOST", "")
    port = int(kv.get("MAIL_PORT", "587") or "587")
    user = kv.get("MAIL_USERNAME", "")
    pwd = kv.get("MAIL_PASSWORD", "")
    # 收件人只从 .env 读（APT_WATCH_TO，缺省发给 MAIL_USERNAME 自己），脚本里不写死地址
    to_addr = kv.get("APT_WATCH_TO") or user
    if not (host and user and pwd):
        raise RuntimeError(f"Incomplete SMTP credentials in {SMTP_ENV}")
    return {"host": host, "port": str(port), "user": user, "password": pwd, "to": to_addr}


def vp_get(path: str) -> dict:
    kv = _parse_env(VP_ENV)
    base = (kv.get("VIDEOPUBLISHER_URL") or "https://videopublisher.100for1.com").rstrip("/")
    token = kv.get("VIDEOPUBLISHER_TOKEN") or ""
    if not token:
        return {}
    req = urllib.request.Request(
        f"{base}{path}",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "User-Agent": "OpenMontage/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_today_credits(today: str) -> list[dict]:
    try:
        data = vp_get(f"/api/ai-credits?date={today}")
        return data.get("items") or []
    except Exception:
        return []


def collect_today_videos(today: str) -> tuple[list[dict], list[dict], list[dict]]:
    """Return (generated_today, pushed_today, partial_clips_today)."""
    vp_by_title: dict[str, dict] = {}
    for sid, sub in ((1, "趣味泰语"), (2, "趣味越南语")):
        try:
            vdata = vp_get(f"/api/videos?series_id={sid}")
            for v in vdata.get("videos") or []:
                if v.get("sub_series") == sub:
                    vp_by_title[v.get("title", "").strip()] = v
        except Exception:
            pass

    generated: list[dict] = []
    pushed: list[dict] = []
    partial_map: dict[str, list[str]] = {}
    projects_dir = REPO / "projects"

    for proj in sorted(projects_dir.iterdir()):
        if not proj.is_dir() or proj.name.startswith("_"):
            continue

        # Load title
        title = proj.name
        for meta_rel in ("artifacts/publish.json", "script_plan.json", "project.json"):
            mf = proj / meta_rel
            if mf.exists():
                try:
                    t = json.loads(mf.read_text(encoding="utf-8")).get("title")
                    if t:
                        title = t.strip()
                        break
                except Exception:
                    pass

        # Check renders modified today
        renders = sorted((proj / "renders").glob("*.mp4")) if (proj / "renders").exists() else []
        today_renders = [
            r for r in renders
            if dt.date.fromtimestamp(r.stat().st_mtime).isoformat() == today
        ]
        if today_renders:
            latest = max(today_renders, key=lambda p: p.stat().st_mtime)
            vp_match = vp_by_title.get(title)
            rec = {
                "project_id": proj.name,
                "title": title,
                "file": latest.name,
                "size_mb": round(latest.stat().st_size / (1024 * 1024), 1),
                "time": dt.datetime.fromtimestamp(latest.stat().st_mtime).strftime("%H:%M"),
                "video_id": vp_match["id"] if vp_match else None,
                "stage": vp_match.get("stage") if vp_match else "待审片",
                "url": f"https://videopublisher.100for1.com/videos/{vp_match['id']}" if vp_match else None,
            }
            generated.append(rec)
            if vp_match:
                pushed.append(rec)

        # Check raw / flow clips generated today for projects not yet rendered today
        if not today_renders:
            clips = []
            for sub in ("assets/raw", "assets/flow_clips"):
                cdir = proj / sub
                if cdir.exists():
                    clips.extend(
                        f.name for f in sorted(cdir.glob("*.mp4"))
                        if dt.date.fromtimestamp(f.stat().st_mtime).isoformat() == today
                    )
            if clips:
                partial_map[f"{title} ({proj.name})"] = clips

    partial = [{"label": k, "clips": v} for k, v in partial_map.items()]
    return generated, pushed, partial


def build_email_bodies(
    today: str,
    summary: str,
    accounts: list[dict],
    generated: list[dict],
    pushed: list[dict],
    partial: list[dict],
    is_test: bool = False,
) -> tuple[str, str, str]:
    prefix = "[测试] " if is_test else ""
    subject = f"{prefix}[OpenMontage] 今日 AI 额度消耗与视频产出汇总 ({today})"

    plain_lines = [f"日期：{today}", f"摘要：{summary}", ""]

    plain_lines.append("=== 1. 今日 AI 积分 / 额度使用情况 ===")
    if accounts:
        for a in accounts:
            plain_lines.append(
                f"- {a.get('account_name', '')}: 已用 {a.get('used', '?')}/{a.get('daily_limit', '?')} {a.get('unit', '')}，"
                f"剩余 {a.get('remaining', '?')} {a.get('unit', '')}（今日产出 {a.get('clips_done', 0)} 段）"
                + (f" | {a.get('note')}" if a.get("note") else "")
            )
    else:
        plain_lines.append("- （暂未读取到当日积分记录）")
    plain_lines.append("")

    plain_lines.append("=== 2. 今日已生成成片 ===")
    if generated:
        for v in generated:
            status = f"已入库 (#{v['video_id']} · {v['stage']})" if v["video_id"] else "待审片入库"
            plain_lines.append(f"- [{v['time']}] {v['title']} ({v['file']}, {v['size_mb']}MB) -> {status}")
    else:
        plain_lines.append("- 今日暂无新渲染成片")
    if partial:
        plain_lines.append("  （断点素材进度）")
        for p in partial:
            plain_lines.append(f"  · {p['label']}: 新增 {', '.join(p['clips'])}")
    plain_lines.append("")

    plain_lines.append("=== 3. 今日已入库 videopublisher ===")
    if pushed:
        for v in pushed:
            plain_lines.append(f"- #{v['video_id']} {v['title']} [{v['stage']}] -> {v['url']}")
    else:
        plain_lines.append("- 今日暂无新入库视频")
    plain_lines.append("")
    plain_lines.append(f"实时积分看板：{DASHBOARD_URL}")
    plain_text = "\n".join(plain_lines)

    # HTML tables
    acc_rows = ""
    for a in accounts:
        acc_rows += (
            "<tr>"
            f"<td style='padding:8px 10px;border-bottom:1px solid #e5e7eb;font-weight:600;white-space:nowrap;'>{html.escape(str(a.get('account_name', '')))}</td>"
            f"<td style='padding:8px 10px;border-bottom:1px solid #e5e7eb;white-space:nowrap;'>{html.escape(str(a.get('used', '?')))} / {html.escape(str(a.get('daily_limit', '?')))} {html.escape(str(a.get('unit', '')))}</td>"
            f"<td style='padding:8px 10px;border-bottom:1px solid #e5e7eb;white-space:nowrap;'>{html.escape(str(a.get('remaining', '?')))} {html.escape(str(a.get('unit', '')))}</td>"
            f"<td style='padding:8px 10px;border-bottom:1px solid #e5e7eb;white-space:nowrap;'>{html.escape(str(a.get('clips_done', 0)))} 段</td>"
            f"<td style='padding:8px 10px;border-bottom:1px solid #e5e7eb;color:#4b5563;'>{html.escape(str(a.get('note', '')))}</td>"
            "</tr>"
        )
    credits_html = (
        "<h3 style='margin:20px 0 8px;font-size:15px;color:#0f172a;'>1. 今日 AI 积分 / 额度使用情况</h3>"
        "<table style='width:100%;border-collapse:collapse;font-size:13px;'>"
        "<thead><tr style='background:#f3f4f6;text-align:left;'>"
        "<th style='padding:8px 10px;'>账号</th>"
        "<th style='padding:8px 10px;'>今日已用</th>"
        "<th style='padding:8px 10px;'>剩余</th>"
        "<th style='padding:8px 10px;'>产出</th>"
        "<th style='padding:8px 10px;'>备注</th>"
        "</tr></thead><tbody>"
        + (acc_rows or "<tr><td colspan='5' style='padding:10px;color:#6b7280;'>暂未读取到当日积分记录</td></tr>")
        + "</tbody></table>"
    )

    gen_items = ""
    for v in generated:
        badge = (
            f"<span style='display:inline-block;padding:2px 8px;border-radius:999px;background:#dcfce7;color:#166534;font-size:12px;font-weight:600;'>已入库 #{v['video_id']}</span>"
            if v["video_id"]
            else "<span style='display:inline-block;padding:2px 8px;border-radius:999px;background:#fef3c7;color:#92400e;font-size:12px;font-weight:600;'>待审片</span>"
        )
        gen_items += (
            f"<li style='margin:6px 0;'>"
            f"<strong>{html.escape(v['title'])}</strong> "
            f"<span style='color:#6b7280;font-size:12px;'>({html.escape(v['file'])} · {v['size_mb']}MB · {v['time']})</span> "
            f"{badge}</li>"
        )
    for p in partial:
        gen_items += (
            f"<li style='margin:6px 0;color:#4b5563;'>"
            f"[素材断点] {html.escape(p['label'])}：新增 <code>{html.escape(', '.join(p['clips']))}</code></li>"
        )
    generated_html = (
        "<h3 style='margin:20px 0 8px;font-size:15px;color:#0f172a;'>2. 今日生成视频与素材进度</h3>"
        + (f"<ul style='padding-left:20px;margin:0;font-size:14px;'>{gen_items}</ul>"
           if gen_items else "<p style='color:#6b7280;font-size:14px;'>今日暂无新生成成片。</p>")
    )

    pushed_items = ""
    for v in pushed:
        pushed_items += (
            f"<li style='margin:6px 0;'>"
            f"<a href='{v['url']}' style='color:#0f766e;font-weight:600;text-decoration:none;'>#{v['video_id']} {html.escape(v['title'])}</a> "
            f"<span style='color:#6b7280;font-size:12px;'>({html.escape(str(v['stage']))})</span></li>"
        )
    pushed_html = (
        "<h3 style='margin:20px 0 8px;font-size:15px;color:#0f172a;'>3. 今日已入库 videopublisher</h3>"
        + (f"<ul style='padding-left:20px;margin:0;font-size:14px;'>{pushed_items}</ul>"
           if pushed_items else "<p style='color:#6b7280;font-size:14px;'>今日暂无新入库视频。</p>")
    )

    html_body = f"""<!doctype html>
<html><body style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;color:#111827;line-height:1.6;max-width:760px;margin:0 auto;padding:20px;">
  <h2 style="margin:0 0 8px;color:#0f172a;">{html.escape(subject)}</h2>
  <p style="margin:0 0 12px;color:#374151;font-size:14px;">{html.escape(summary)}</p>
  {credits_html}
  {generated_html}
  {pushed_html}
  <p style="margin-top:24px;">
    <a href="{DASHBOARD_URL}" style="display:inline-block;padding:10px 18px;background:#0f766e;color:#fff;text-decoration:none;border-radius:8px;font-weight:600;font-size:14px;">
      查看实时 AI 积分看板
    </a>
  </p>
  <p style="margin-top:24px;font-size:12px;color:#9ca3af;">由 OpenMontage 自动汇总并发送 · {today}</p>
</body></html>"""
    return subject, plain_text, html_body


def send_email(subject: str, plain_text: str, html_body: str, to_override: str | None = None) -> str:
    cfg = load_smtp_cfg()
    to_addr = to_override or cfg["to"]
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"OpenMontage <{cfg['user']}>"
    msg["To"] = to_addr
    msg.attach(MIMEText(plain_text, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP(cfg["host"], int(cfg["port"]), timeout=30) as srv:
        srv.ehlo()
        srv.starttls()
        srv.ehlo()
        srv.login(cfg["user"], cfg["password"])
        srv.sendmail(cfg["user"], [to_addr], msg.as_string())
    return to_addr


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=dt.date.today().isoformat(), help="Target date YYYY-MM-DD")
    ap.add_argument("--to", help="Override recipient email")
    ap.add_argument("--summary", default="今日固定免费/每日重置 AI 视频额度已全部消耗完毕，以下为各账号积分消耗明细及今日生成/入库视频汇总。")
    ap.add_argument("--accounts-json", help="Optional override JSON list of account usage dicts")
    ap.add_argument("--force", action="store_true", help="Send even if already sent today")
    ap.add_argument("--test", action="store_true", help="Send a test/preview email without writing daily lock file")
    args = ap.parse_args()

    today = args.date
    lock_file = STATE_DIR / f".email_sent_{today}"

    if not args.test and not args.force and lock_file.exists():
        print(f"SKIP: daily email already sent today ({lock_file})")
        return 0

    if args.accounts_json:
        accounts = json.loads(Path(args.accounts_json).read_text(encoding="utf-8"))
    else:
        accounts = fetch_today_credits(today)

    generated, pushed, partial = collect_today_videos(today)
    subject, plain_text, html_body = build_email_bodies(
        today=today,
        summary=args.summary,
        accounts=accounts,
        generated=generated,
        pushed=pushed,
        partial=partial,
        is_test=args.test,
    )
    to_addr = send_email(subject, plain_text, html_body, to_override=args.to)
    if not args.test:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        lock_file.write_text(dt.datetime.now().isoformat() + "\n", encoding="utf-8")
    print(f"SENT -> {to_addr} | {subject}")
    print(f"  accounts={len(accounts)} generated={len(generated)} pushed={len(pushed)} partial={len(partial)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
