#!/bin/bash
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"  # 12-19：launchd 下找不到 ffmpeg，发音校验 rc=1
# 每天 06:30（launchd com.zach.daily-0630）：把豆包免费额度用掉。2026-12-12 用户同意，替代原 07:00 / 07:20 两个任务。
# 1) 趣味泰语 Ep25–29（doubao_funny_batch.sh，两号轮换，出齐后自动跳过）
# 2) 镜头库队列（doubao_daily.py，队列空就直接结束）
cd /Users/zhenyusong/projects/OpenMontage
export PY=/Users/zhenyusong/.venvs/launchd-jobs/bin/python
LOG=projects/_shared/flow_live/daily_jobs.log
echo "=== $(date '+%F %T') morning start" >> $LOG
/bin/bash scripts/doubao_funny_batch.sh
echo "  funny batch rc=$?" >> $LOG
$PY -u scripts/doubao_daily.py >> projects/_shared/broll/daily.log 2>&1
echo "  doubao_daily rc=$?" >> $LOG
echo "=== $(date '+%F %T') morning end" >> $LOG
