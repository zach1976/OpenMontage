#!/bin/zsh
# 等录屏，到一批渲一批，直到全系列齐（ko_kai 已审过，不动）
cd ${0:h}; SH=../../projects/_shared/thai_letters/rec; L=($(python3 -c "from write_data import ORDER;print(*ORDER[1:])")); D=()
while pgrep -f "render.mjs video" >/dev/null; do sleep 5; done
while (( ${#L} )); do
  R=(); for i in $L; do [[ -f $SH/$i.json && -f $SH/$i.mp4 ]] && R+=$i; done
  if (( ${#R} )); then echo "== ${#R} 集: $R"; ./make.sh $R; L=(${L:|R}); elif ! pgrep -f record_all.sh >/dev/null; then echo "录屏已结束但缺: $L"; exit 1; else sleep 15; fi
done; echo 全部完成
