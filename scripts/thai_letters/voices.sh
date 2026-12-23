#!/bin/zsh
# 串行合成全部旁白（edge-tts 限流，不并发）；失败的隔一会再补
cd ${0:h}; L=($(python3 -c "from write_data import ORDER; print(*ORDER[1:])"))
for r in 1 2 3; do F=(); for i in $L; do python3 build.py $i --voice || F+=$i; done; L=($F); (( ${#L} )) || break; sleep 30; done; echo "未完成: $L"
