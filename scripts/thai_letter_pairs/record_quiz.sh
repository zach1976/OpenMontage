#!/bin/zsh
# app 测验录屏（故意选错→重练答对）：record_quiz.sh a-b[,c-d…] → projects/_shared/thai_letters/quiz/<a-b>.mp4
set -u
IDS=$1; LOCK=~/projects/sim_tools/simlock.py; OUT=~/projects/OpenMontage/projects/_shared/thai_letters/quiz; mkdir -p $OUT; RAW=$OUT/_raw.mov
U=$(/usr/bin/python3 $LOCK acquire iphone --purpose "学泰语字母测验录屏" --wait 900) || exit 2
trap '/usr/bin/python3 $LOCK release $U' EXIT
xcrun simctl status_bar $U override --time 9:41 --batteryState charged --batteryLevel 100 --cellularMode active --cellularBars 4 --wifiBars 3
cd ~/projects/AlphabetLearningFramework/apps/_qa
xcrun simctl io $U recordVideo --codec h264 --force $RAW & REC=$!
flutter drive --driver=test_driver/integration_test.dart --target=integration_test/letter_pair_quiz_record_test.dart --dart-define=REC_PAIRS=$IDS --device-id=$U > $OUT/_drive.log 2>&1; echo "测试退出码 $?"
kill -INT $REC; wait $REC
python3 - $RAW $IDS $OUT <<'P'
import json, subprocess as sp, sys, numpy as np
raw, ids, out = sys.argv[1], sys.argv[2].split(','), sys.argv[3]
f = np.frombuffer(sp.run(['ffmpeg','-v','error','-i',raw,'-vf','fps=30,scale=8:8,format=rgb24','-f','rawvideo','-'],capture_output=True,check=True).stdout,np.uint8).reshape(-1,64,3).mean(1)
m = list((f[:,0]>180)&(f[:,1]<70)&(f[:,2]>180))+[False]; seg, s = [], None
for i, x in enumerate(m):
    if x and s is None: s = i
    if not x and s is not None: seg.append((s/30, i/30)); s = None
assert len(seg) == 2*len(ids), seg
for k, i in enumerate(ids):
    a, z = seg[2*k][1]+.05, seg[2*k+1][0]-.05
    sp.run(['ffmpeg','-v','error','-y','-i',raw,'-ss',f'{a:.3f}','-t',f'{z-a:.3f}','-an','-r','30','-vf','scale=886:-2','-c:v','libx264','-crf','16','-pix_fmt','yuv420p',f'{out}/{i}.mp4'],check=True)
    open(f'{out}/{i}.json','w').write(json.dumps(dict(dur=round(z-a,2)))); print(i, round(z-a,2), '秒')
P
