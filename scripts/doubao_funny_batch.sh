#!/bin/bash
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"  # 12-19：launchd 下找不到 ffmpeg，发音校验 rc=1
# 趣味泰语豆包批量续跑（2026-12-11 建；12-18 起跑 Ep25–29）。
# 依次跑每集 4 段；一个豆包 tab 额度用完（退出码 4）换另一个 tab；两个都用完就停，下次接着跑。全部出齐后什么也不做。
cd /Users/zhenyusong/projects/OpenMontage
PY=${PY:-python3}
# 12-12：0AA6 号发确认后不出片（超时 rc=9），把能用的 C1EA 放前面
TABS=(C1EAEA8E5002577BB080C09395D633D9 0AA697B937343B31A0D936B7539ECC90)
LOG=projects/_shared/flow_live/doubao_funny_batch.log
# 2026-12-18 用户：「所有的泰语发音和越南语的发音需要做校验」—— 每集出齐就跑发音校验（装了 whisper 的 python）。
# FAIL 的段：用原文提示词拍的自动挪到 assets/raw/_pron_fail/ 重拍一次（每段最多一次），其余进 pron_fail.json 等人看。
VPY=/opt/homebrew/anaconda3/bin/python3
JLOG=projects/_shared/flow_live/daily_jobs.log
pron_check() {
  $VPY scripts/verify_pronunciation.py "$1" --if-stale --requeue >> "projects/$1/pron_check.log" 2>&1
  local r=$?
  echo "  pron $1 rc=$r（0 全过 / 2 有 FAIL → projects/_shared/flow_live/pron_fail.json）" >> $JLOG
  echo "$1 pron rc=$r" >> $LOG
}
echo "=== $(date '+%F %T') start" >> $LOG
ti=0
# 2026-12-18：Ep18–21/24 已于 12-15 出齐，换成 Ep25–29（定妆照均为固定角色 anchor_cand_F）
# 2026-12-18 下午：用户批的三个 POV 小剧情接在 Ep29 后面（只追加，前面顺序不动）：
#   房东 5 段 → 没关系 01–05 各 2 段 → 越南爸妈 5 段（剧本 scripts/setup_stories_1218.py，审读页 projects/_review/stories_1218.html）
# 2026-12-19：用户批的「泰国人说这4句其实在……」Ep30–34 插在 Ep29 后面（其余顺序不动；剧本 scripts/setup_thai_mean_1219.py）
for pid in thai-1000-25-massage thai-1000-26-fruit thai-1000-27-money thai-1000-28-mood thai-1000-29-haircut \
           thai-1000-30-angry thai-1000-31-care thai-1000-32-complain thai-1000-33-hurry thai-1000-34-polite \
           thai-1000-story-landlord thai-1000-maipenrai-01 thai-1000-maipenrai-02 thai-1000-maipenrai-03 \
           thai-1000-maipenrai-04 thai-1000-maipenrai-05 viet-1000-story-bama; do
  need=$(python3 -c "import json;print(len(json.load(open('projects/$pid/doubao_clips.json'))['clips']))")
  n=$(ls projects/$pid/assets/raw/clip[0-9].mp4 2>/dev/null | wc -l | tr -d ' ')
  if [ "$n" -ge "$need" ]; then
    pron_check $pid   # 没变化就秒过；有 FAIL 被挪走的话下面接着补拍
    n=$(ls projects/$pid/assets/raw/clip[0-9].mp4 2>/dev/null | wc -l | tr -d ' ')
    [ "$n" -ge "$need" ] && continue
  fi
  [ -f projects/$pid/assets/raw/anchor.png ] || { echo "$pid 没有 anchor.png，跳过" >> $LOG; continue; }
  while :; do
    [ $ti -ge ${#TABS[@]} ] && { echo "两个豆包号额度都用完，停" >> $LOG; exit 0; }
    $PY -u scripts/doubao_run_funny.py $pid ${TABS[$ti]} >> projects/$pid/doubao_run.log 2>&1
    rc=$?
    echo "$pid tab$ti rc=$rc" >> $LOG
    # 4＝额度用完，9＝超时不出片（号卡住）：都换下一个号
    if [ $rc -eq 4 ] || [ $rc -eq 9 ]; then ti=$((ti+1)); continue; fi
    break
  done
  n=$(ls projects/$pid/assets/raw/clip[0-9].mp4 2>/dev/null | wc -l | tr -d ' ')
  [ "$n" -ge "$need" ] && pron_check $pid
done
echo "=== $(date '+%F %T') end" >> $LOG
