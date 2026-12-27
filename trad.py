"""Tenor banjo and tin whistle (LeadScribbler record 0112).

Sources, both CC0 1.0:
  banjo    ganjo by itsclipping, a banjo body with guitar strings: https://github.com/sfzinstruments/ganjo
  whistle  Baroque soprano recorder, Versilian Community Sample Library: https://github.com/sgossner/VCSL. A recorder, not a whistle: the nearest free
           recording found. Free recordings of a real whistle were for non-commercial use only.

python trad.py GANJO_DIR VCSL_DIR OUT_DIR
"""
import json, glob, os, re, sys
import numpy as np
ganjo, vcsl, OUT = sys.argv[1:4]
import add_band as A, build_sounds as B
PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def named(f): m = re.search(r'([A-G])(#?)(\d)(?:_\w+)?\.wav$', f) or re.search(r'_([A-G])(#?)(\d)_', f); return PC[m[1]] + (m[2] == '#') + 12 * (int(m[3]) + 1)
def near(want):          # the pitch heard, close to the one the file is named for
    def f(name, x, sr):
        w = want(name); a = x[int(.05 * sr):int(.05 * sr) + int(.35 * sr)].astype(np.float64); a = a * np.hanning(len(a)); n = 1 << 19; S = np.abs(np.fft.rfft(a, n)); hz = lambda m: 440 * 2 ** ((m - 69) / 12)
        ms = np.arange(w - .7, w + .7, .01); score = [sum(S[int(round(hz(m) * k * n / sr))] / k for k in (1, 2, 3) if hz(m) * k < sr / 2) for m in ms]; return float(ms[int(np.argmax(score))])
    return f
man = json.load(open(f'{OUT}/sounds.json'))
first = {}
for f in sorted(glob.glob(f'{ganjo}/Common/*.wav'), key=lambda f: (-os.path.getsize(f), f)): first.setdefault(named(f) - 12, f)          # the longest take of each note; its names count C3 as the C two octaves below middle C
S = [(0, f, *B.read_mono(f)) for m, f in sorted(first.items())]
os.makedirs(f'{OUT}/banjo', exist_ok=True); os.makedirs(f'{OUT}/whistle', exist_ok=True)
I = dict(id=280, gm=105, name='Banjo', kind='pluck', layers=['mf'], maxlen=3.0); man['inst']['banjo'] = A.prepare('banjo', I, S, OUT, near(lambda f: named(f) - 12)); A.level('banjo', man['inst']['banjo'], OUT)
S = [(0, f, *B.read_mono(f)) for f in sorted(glob.glob(f'{vcsl}/Aerophones/Edge-blown Aerophones/Baroque Soprano Recorder/Sustain/*.wav'))]
I = dict(id=281, gm=72, name='Tin whistle (soprano recorder)', kind='sustain', layers=['mf'], maxlen=5.0); man['inst']['whistle'] = A.prepare('whistle', I, S, OUT, near(lambda f: named(f) + 12)); A.level('whistle', man['inst']['whistle'], OUT)
json.dump(man, open(f'{OUT}/sounds.json', 'w'), separators=(',', ':'))
