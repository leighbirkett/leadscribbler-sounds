"""Concert harp (LeadScribbler record 0113).
Source, CC0 1.0: VSCO 2 Community Edition, Strings/Harp, Versilian Studios: https://github.com/sgossner/VSCO-2-CE
python harp.py VSCO_DIR OUT_DIR
"""
import json, glob, os, re, sys
import numpy as np
src, OUT = sys.argv[1:3]
import add_band as A, build_sounds as B
PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def named(f): m = re.search(r'_([A-G])(\d)_', f); return PC[m[1]] + 12 * (int(m[2]) + 1)
def heard(name, x, sr):
    a = x[int(.08 * sr):int(.08 * sr) + int(.5 * sr)].astype(np.float64); a = a * np.hanning(len(a)); n = 1 << 19; S = np.abs(np.fft.rfft(a, n)); hz = lambda m: 440 * 2 ** ((m - 69) / 12); best = None
    for o in (0, 12, -12):
        w = named(name) + o; ms = np.arange(w - .7, w + .7, .01); sc = [sum(S[int(round(hz(m) * k * n / sr))] / k for k in (1, 2, 3) if hz(m) * k < sr / 2) for m in ms]; j = int(np.argmax(sc))
        if best is None or sc[j] > best[0] * 1.6: best = (sc[j], float(ms[j]))
    return best[1]
if __name__ == '__main__':
    man = json.load(open(f'{OUT}/sounds.json')); S = [(0, f, *B.read_mono(f)) for f in sorted(glob.glob(f'{src}/Strings/Harp/*.wav'), key=named)]
    for _, f, x, sr in S: print(os.path.basename(f), named(f), round(heard(f, x, sr), 2), round(len(x) / sr, 1))
    os.makedirs(f'{OUT}/harp', exist_ok=True)
    I = dict(id=282, gm=46, name='Harp', kind='pluck', layers=['mf'], maxlen=6.0); man['inst']['harp'] = A.prepare('harp', I, S, OUT, heard); A.level('harp', man['inst']['harp'], OUT)
    json.dump(man, open(f'{OUT}/sounds.json', 'w'), separators=(',', ':'))
