"""中文旁白逐集转写，拼音和文案对不上的地方列出来（同音字不算错）。check_voice.py <0|1> 分两半"""
import sys, warnings; warnings.filterwarnings('ignore'); sys.path[:0] = ['..', '.']
import json, difflib, re, numpy as np, soundfile as sf, whisper, verify_pronunciation as VP
from pathlib import Path
from pypinyin import lazy_pinyin, Style
from write_data import ORDER
PJ = Path(__file__).resolve().parents[2]/'projects'; m = VP.dmodel(); h = lambda s: re.sub(r'[^\u4e00-\u9fff]', '', s)
opt = whisper.DecodingOptions(language='zh', fp16=False, without_timestamps=True, prompt='以下是普通话的句子。')
for c in ORDER[1+int(sys.argv[1])::2]:
    P = PJ/f"thai-letter-write-{ORDER.index(c)+1:02d}-{c.replace('_','-')}"; mix, sr = sf.read(P/'assets/voice/mix.wav') if (P/'assets/voice/mix.wav').exists() else sf.read(next(P.rglob('mix.wav')))
    R = [r for r in json.loads((P/'composition/props.json').read_text())['rows'] if r['l'] == 'zh' and r['sc'] not in ('outro', 'recall', 'app')]
    seg = []; T = ''
    for r in R: seg += [mix[int(r['s']*sr):int(r['e']*sr)], np.zeros(sr//4)]; T += h(r['x'])
    a = np.interp(np.arange(0, sum(map(len, seg)), sr/16000), np.arange(sum(map(len, seg))), np.concatenate(seg)).astype(np.float32); G = ''
    for k in range(0, len(a), 16000*28): G += whisper.decode(m, whisper.log_mel_spectrogram(whisper.pad_or_trim(a[k:k+16000*28]), n_mels=128).to(next(m.parameters()).device), opt).text
    G = h(G); x, y = lazy_pinyin(T), lazy_pinyin(G); D = [f"{T[i:j]}→{G[k:l]}" for o, i, j, k, l in difflib.SequenceMatcher(None, x, y, False).get_opcodes() if o != 'equal']
    print('✓' if not D else '?', c, ' '.join(D), flush=True)
