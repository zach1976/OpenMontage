#!/bin/zsh
# make.sh id… ：重建数据 → 渲染 → 检查。单路、低优先级，不抢别的会话
cd ${0:h}; OK=(); for i in $@; do python3 build.py $i > /tmp/tl_$i.log 2>&1 && OK+=$i || { echo "数据失败 $i"; tail -2 /tmp/tl_$i.log; }; rm -f /tmp/tl_$i.log; done
CONC=${CONC:-4} nice node render.mjs video $OK 2>&1 | grep -v Download; nice python3 qa.py $OK
