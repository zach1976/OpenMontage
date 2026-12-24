#!/bin/zsh
# 模拟器里真写一遍字母并打分，录屏。用法：record_writing.sh ko_kai[,kho_khai…] → projects/_shared/thai_letters/rec/<id>.mp4
set -u
IDS=$1; ALF=~/projects/AlphabetLearningFramework; LOCK=~/projects/sim_tools/simlock.py
OUT=~/projects/OpenMontage/projects/_shared/thai_letters/rec; mkdir -p $OUT; RAW=$OUT/_raw.mov
U=$(/usr/bin/python3 $LOCK acquire iphone --purpose "泰文字母手写录屏" --wait 900) || exit 2
trap '/usr/bin/python3 $LOCK release $U' EXIT
xcrun simctl status_bar $U override --time 9:41 --batteryState charged --batteryLevel 100 --cellularMode active --cellularBars 4 --wifiBars 3
cd $ALF/apps/_qa
xcrun simctl io $U recordVideo --codec h264 --force $RAW & REC=$!
flutter drive --driver=test_driver/integration_test.dart --target=integration_test/letter_writing_record_test.dart --dart-define=REC_LETTERS=$IDS --device-id=$U > $OUT/_drive.log 2>&1 & DR=$!
# 电脑忙时 app 会白屏卡在启动：6 分钟内没进测试就停掉自己这次，外层再重跑
for i in {1..72}; do sleep 5; kill -0 $DR 2>/dev/null || break; grep -q "Connected to Flutter application" $OUT/_drive.log && break; [ $i = 72 ] && { echo "启动卡住，停掉"; kill $DR; }; done
wait $DR; rc=$?
kill -INT $REC; wait $REC
# 收尾时发音被打断会报 just_audio 错，画面不受影响；够不够段由 cut_rec.py 按标记数判
[ $rc = 0 ] || echo "测试退出码 $rc，见 _drive.log"
python3 ~/projects/OpenMontage/scripts/thai_letters/cut_rec.py $RAW $IDS $OUT
