"""旁白核对：每段中文转写比拼音（只列对不上的），泰语字母名/单词转写列出来给人看。check.py a-b…"""
import sys, warnings; warnings.filterwarnings('ignore'); sys.path[:0] = [str(__import__('pathlib').Path(__file__).resolve().parents[1])]
import json, re, difflib, numpy as np, soundfile as sf, whisper, verify_pronunciation as VP
from pathlib import Path
from pypinyin import lazy_pinyin
m = VP.dmodel(); h = lambda s: re.sub(r'[^\u4e00-\u9fff]', '', s)
PJ = Path(__file__).resolve().parents[2]/'projects'
for key in sys.argv[1:]:
    print('==', key); P = PJ/key if key.startswith('thai-') else next(PJ.glob('thai-letter-pair-*-'+key.replace('_', '')))
    y, sr = sf.read(P/'assets/audio/mix.wav'); done = set()
    for r in json.loads((P/'composition/props.json').read_text())['rows']:
        if r['x'] in done: continue
        done.add(r['x']); a = y[int(max(0, r['s']-.1)*sr):int((r['e']+.1)*sr)]; a = np.interp(np.arange(0, len(a), sr/16000), np.arange(len(a)), a).astype(np.float32); zh = r['l'] == 'zh'
        g = whisper.decode(m, whisper.log_mel_spectrogram(whisper.pad_or_trim(a), n_mels=128).to(next(m.parameters()).device), whisper.DecodingOptions(language='zh' if zh else 'th', fp16=False, without_timestamps=True, prompt='以下是普通话的句子。' if zh else None)).text
        ok = lazy_pinyin(h(r['x'])) == lazy_pinyin(h(g)) if zh else re.sub(r'\s', '', g) == re.sub(r'\s', '', r['x']); print('✓' if ok else '?', r['x'], '' if ok else '→ '+g, flush=True)
