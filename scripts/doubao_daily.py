#!/usr/bin/env python3
"""每天把豆包的免费视频额度用满：按优先级从队列取提示词 → 豆包出片 → 自动切镜头进镜头库。

用户 2026-11-27：「制订制作视频的定时计划，充分利用豆包产生真人视频的免费额度，另外需要建立可以重复利用的空镜头的库」。

队列：projects/_shared/broll/queue.json —— [{id, lang, people, tags, priority, prompt, status, note}]
      priority 越小越先；status = pending / done / failed（失败 2 次就不再试，留给人看）
出片：projects/_shared/dialogue_live/doubao_cdp.py（new → send → 等分镜表 → confirm → wait → save）
入库：scripts/broll_library.py add（切镜头、缩略图、更新 index.html）

停止条件：今日额度用完（rc 4）就收工；页面出现验证 / 异常（rc 5）立即停并写 ALERT 文件，等用户处理；
单次最多 MAX_PER_RUN 段。共享 Chrome 被占（rc 3）就等，最多等 90 分钟。

    python3 scripts/doubao_daily.py [--max N] [--dry-run]
launchd：~/Library/LaunchAgents/com.zach.doubao-daily.plist（每天 07:00）
日志：projects/_shared/broll/daily.log
"""
from __future__ import annotations

import datetime as dt
import json
import random
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LIB = REPO / "projects/_shared/broll"
QUEUE = LIB / "queue.json"
LOG = LIB / "daily.log"
ALERT = LIB / "ALERT.txt"
DC = REPO / "projects/_shared/dialogue_live/doubao_cdp.py"
MAX_PER_RUN = 8
LOCK_WAIT = 90 * 60


def log(msg: str):
    line = f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} {msg}"
    print(line, flush=True)
    with LOG.open("a") as f:
        f.write(line + "\n")


def dc(*args, timeout=1200) -> int:
    """跑一步 doubao_cdp；Chrome 被占（rc 3）就等，最多 LOCK_WAIT 秒。"""
    t0 = time.time()
    while True:
        r = subprocess.run([sys.executable, str(DC), *args], capture_output=True, text=True, timeout=timeout,
                           cwd=DC.parent)
        out = (r.stdout + r.stderr).strip().splitlines()
        if r.returncode == 3 and time.time() - t0 < LOCK_WAIT:
            time.sleep(90)
            continue
        if r.returncode != 0:
            log(f"  {args[0]} rc={r.returncode} {out[-1][:200] if out else ''}")
        return r.returncode


def main() -> int:
    mx = MAX_PER_RUN
    if "--max" in sys.argv:
        mx = int(sys.argv[sys.argv.index("--max") + 1])
    if ALERT.exists():
        log(f"有未处理的告警，今天不跑：{ALERT.read_text().strip()[:200]}")
        return 5
    q = json.loads(QUEUE.read_text())
    todo = sorted([i for i in q if i["status"] == "pending"], key=lambda i: (i.get("priority", 9), q.index(i)))
    log(f"== 开始：队列待出 {len(todo)} 段，本次最多 {mx} 段")
    if "--dry-run" in sys.argv:
        for i in todo[:mx]:
            log(f"  会出：{i['id']}（{i.get('note') or ','.join(i['tags'].split(',')[:3])}）")
        return 0
    made = 0
    for item in todo[:mx]:
        pf = LIB / "prompts" / f"{item['id']}.txt"
        pf.parent.mkdir(parents=True, exist_ok=True)
        pf.write_text(item["prompt"])
        out = LIB / "incoming" / f"{item['id']}.mp4"
        out.parent.mkdir(parents=True, exist_ok=True)
        log(f"→ {item['id']}")
        rc = dc("new")
        if rc == 0:
            rc = dc("send", str(pf))
        if rc == 0:
            time.sleep(45 + random.uniform(0, 15))  # 豆包先回一张分镜表
            rc = dc("confirm")
        if rc == 0:
            rc = dc("wait", "900")
        if rc == 0:
            rc = dc("save", str(out))
        if rc in (4, 7):
            log("今日免费额度用完，收工" if rc == 4 else "豆包没调起视频生成（多半额度已用完），收工")
            break
        if rc == 5:
            ALERT.write_text(f"{dt.datetime.now():%F %T} 豆包页面出现验证/异常提示（{item['id']}）。处理完删掉本文件，定时任务才会继续。\n")
            log("页面出现验证/异常，已停，写了 ALERT.txt 等用户处理")
            break
        if rc != 0 or not out.exists():
            item["fails"] = item.get("fails", 0) + 1
            item["status"] = "failed" if item["fails"] >= 2 else "pending"
            QUEUE.write_text(json.dumps(q, ensure_ascii=False, indent=1))
            continue
        r = subprocess.run([sys.executable, str(REPO / "scripts/broll_library.py"), "add", str(out), "--id", item["id"],
                            "--lang", item["lang"], "--people", item["people"], "--tags", item["tags"],
                            "--prompt", str(pf), "--note", item.get("note", ""), "--force"],
                           capture_output=True, text=True)
        log("  " + (r.stdout.strip() or r.stderr.strip()[-200:]))
        out.unlink(missing_ok=True)
        item["status"], item["done"] = "done", dt.date.today().isoformat()
        QUEUE.write_text(json.dumps(q, ensure_ascii=False, indent=1))
        made += 1
        time.sleep(random.uniform(20, 50))
    left = sum(1 for i in q if i["status"] == "pending")
    log(f"== 结束：本次出了 {made} 段，队列还剩 {left} 段")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
