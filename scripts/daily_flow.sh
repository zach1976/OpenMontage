#!/bin/bash
# 每天 16:30（launchd com.zach.flow-1630）：Flow 两个号刷新后把额度用掉。2026-12-12 用户同意。
# 按 EPS 顺序拍；先 th 号，额度不足（rc=4）换 vn 号接着拍同一集；两号都不足就停。已出的段自动跳过。
cd /Users/zhenyusong/projects/OpenMontage
# 2026-12-23：launchd 的 PATH 没有 Homebrew，发音校验里的 whisper 找不到 ffmpeg 直接崩（V06 rc=1）
export PATH="/opt/homebrew/bin:$PATH"
PY=/Users/zhenyusong/.venvs/launchd-jobs/bin/python
LOG=projects/_shared/flow_live/daily_jobs.log
# 2026-12-18 用户：「所有的泰语发音和越南语的发音需要做校验」—— 6 段出齐就跑发音校验（装了 whisper 的 python）。
# FAIL 的段自动挪到 assets/flow_clips/_pron_fail/ 重拍一次（每段最多一次），其余进 pron_fail.json 等人看。
VPY=/opt/homebrew/anaconda3/bin/python3
pron_check() {
  $VPY scripts/verify_pronunciation.py "$1" --if-stale --requeue >> "projects/$1/pron_check.log" 2>&1
  echo "  pron $1 rc=$?（0 全过 / 2 有 FAIL → projects/_shared/flow_live/pron_fail.json）" >> $LOG
}
nflow() { ls projects/$1/assets/flow_clips/{hook,c1,c2,c3,c4,outro}.mp4 2>/dev/null | wc -l | tr -d ' '; }
# 2026-12-18：V04/V05 已拍完（12-16/17 两天空转），换成 V06–V10
# 2026-12-18 下午：情绪真人版 V11–V15 接在 V06–V10 后面（只追加，不改前面顺序）
EPS=(v06 v07 v08 v09 v10 v11 v12 v13 v14 v15)
ACCTS=(th vn)
PORTS=(9222 9224)  # 2026-12-24：vn 号改用越南语 Chrome（用户同意）；标签 ID 由 flow_tab.py 现找，不再写死
echo "=== $(date '+%F %T') flow start" >> $LOG
ai=0
for ep in "${EPS[@]}"; do
  # 2026-12-11 起只用固定角色：定妆照没换成固定角色（anchor_cand_F_*）的集不拍
  # pid 直接从 flow_run_viet_single.py 的 FLOW_SPECS 取，免得两处对不上
  pid=$($PY -c "import sys;sys.path.insert(0,'scripts');import flow_run_viet_single as f;print(f.FLOW_SPECS['$ep']['pid'])" 2>/dev/null)
  [ -n "$pid" ] || { echo "  $ep 在 FLOW_SPECS 里找不到，跳过" >> $LOG; continue; }
  grep -q "anchor_cand_F" projects/$pid/assets/raw/anchor_source.txt 2>/dev/null || { echo "  $ep 定妆照还不是固定角色，跳过" >> $LOG; continue; }
  # 2026-12-16：6 段都齐的集直接跳过（12-15 就是对已拍完的 v04 去读积分、读失败，两个号都白白报错）
  if [ "$(nflow $pid)" -ge 6 ]; then
    pron_check $pid   # 没变化就秒过；有 FAIL 被挪走的话下面接着补拍
    [ "$(nflow $pid)" -ge 6 ] && { echo "  $ep 6 段已齐，跳过" >> $LOG; continue; }
  fi
  while :; do
    [ $ai -ge ${#ACCTS[@]} ] && { echo "  两个 Flow 号都停了（额度用完或出错，见上面 rc）" >> $LOG; echo "=== $(date '+%F %T') flow end" >> $LOG; exit 0; }
    TAB=$($PY scripts/flow_tab.py ${ACCTS[$ai]} 2>> projects/_shared/flow_live/flow_daily_$ep.log)
    FLOW_PORT=${PORTS[$ai]} FLOW_TAB=$TAB FLOW_ACCOUNT=${ACCTS[$ai]} $PY -u scripts/flow_run_viet_single.py $ep >> projects/_shared/flow_live/flow_daily_$ep.log 2>&1
    rc=$?
    echo "  $ep ${ACCTS[$ai]} rc=$rc" >> $LOG
    if [ $rc -eq 4 ]; then ai=$((ai+1)); continue; fi
    # 2026-12-13：出错不再整轮停下（那次 th 号存片失败，vn 号 50 分整天没用）→ 换下一个号接着拍
    if [ $rc -ne 0 ]; then echo "  $ep ${ACCTS[$ai]} 出错 rc=$rc，换下一个号" >> $LOG; ai=$((ai+1)); continue; fi
    break
  done
  [ "$(nflow $pid)" -ge 6 ] && pron_check $pid
done
echo "=== $(date '+%F %T') flow end" >> $LOG
