#!/bin/zsh
# 分批录屏（每批 11 个，串行），已有 json 的跳过。用法 record_all.sh id1 id2 …
cd ${0:h}; R=../../projects/_shared/thai_letters/rec; T=(); for i in $@; do [ -f $R/$i.json ] || T+=$i; done
while (( ${#T} )); do B=(${T[1,11]}); T=(${T[12,-1]}); echo "== $B"; ./record_writing.sh ${(j:,:)B} 2>&1 | grep -v VMService | tail -14; done
