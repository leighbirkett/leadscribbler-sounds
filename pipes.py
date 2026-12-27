"""A stand-in for the uilleann pipes, and drones to go under it (LeadScribbler record 0114). FOR NOW: no recording of the pipes that is free to use has been found.

Sources, both already in this collection: the University of Iowa's oboe and bassoon (free to use for any project, without restrictions). An oboe is the
nearest of them to a chanter: a double reed on a bore that widens. What it lacks is the pipes' edge, so
  1. each note is driven a little, which grows the upper harmonics a chanter has, in tune with the note
  2. each harmonic is brought to one curve, so the whole chanter has one tone. The curve was drawn by hand after the average balance of harmonics of a
     recorded set of pipes; nothing of that recording is in these sounds
  3. the reed speaks at once, as it does with the bag already full
The drones are three bassoon notes an octave apart, treated the same way.

python pipes.py OUT_DIR
"""
import json, os, re, subprocess, sys
import numpy as np
OUT = sys.argv[1]; sys.argv = [sys.argv[0], '/nowhere', OUT]
import add_band as A, build_sounds as B
SR = 44100
CHANTER = [-3, 0, -6, -10, -9, -13, -15, -17, -18, -20, -23, -25, -27, -29, -31, -33]          # dB, the first harmonic to the sixteenth
DRONE = [-6, 0, -2, -4, -5, -8, -9, -11, -13, -14, -16, -18, -19, -21, -23, -25]
man = json.load(open(f'{OUT}/sounds.json'))
def load(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32).copy()
def rolled(k, m, secs=9):          # a note carried on round the loop it already has, so it is as long as a drone needs
    f = loudest(k, m); l = int(f[-5]); row = next(r for r in man['inst'][k]['s'] if r[1] == m and r[2] == l); x = load(f)
    if len(row) < 6: return x
    a, b = row[4], min(row[5], len(x)); return np.concatenate([x[:b]] + [x[a:b]] * (1 + int(secs * SR - b) // max(1, b - a) if secs * SR > b else 0))
def loudest(k, m): fs = sorted(f for f in os.listdir(f'{OUT}/{k}') if re.match(rf'0-{m}-\d\.mp3$', f)); return f'{OUT}/{k}/{fs[-1]}' if fs else None
def harmonics(x, f0):
    a = x[int(.35 * SR):int(1.35 * SR)]; a = a * np.hanning(len(a)); n = 1 << 18; S = np.abs(np.fft.rfft(a, n)); k = np.arange(1, 17); return np.array([S[int(f0 * h * 2 ** (-.35 / 12) * n / SR):int(f0 * h * 2 ** (.35 / 12) * n / SR) + 2].max() if f0 * h < SR * .45 else 0 for h in k])
def voiced(x, m, curve, drive):
    f0 = 440 * 2 ** ((m - 69) / 12); x = x / (np.abs(x[int(.3 * SR):int(1.3 * SR)]).max() + 1e-9)
    up = np.interp(np.arange(len(x) * 4) / 4, np.arange(len(x)), x); d = np.tanh(drive * (up + .25)) - np.tanh(drive * .25); X = np.fft.rfft(d); X[int(len(X) * .23):] = 0; d = np.fft.irfft(X, len(d))[::4]
    H = 20 * np.log10(harmonics(d, f0) + 1e-9); want = np.array(curve, float); fs = f0 * np.arange(1, 17); ok = fs < 15000; g = want - H; g = g - np.median(g[ok][:6]); g = np.clip(g, -24, 16)
    X = np.fft.rfft(d); f = np.fft.rfftfreq(len(d), 1 / SR); G = np.interp(f, fs[ok], g[ok]); G[f < f0 * .7] = -40; top = f > min(fs[ok][-1], 14000); G[top] = g[ok][-1] - 24 * np.log2(f[top] / fs[ok][-1] + 1e-9).clip(0)          # nothing below the note, and the top falls away
    y = np.fft.irfft(X * 10 ** (G / 20), len(d)); on = B.onset_of(y.astype(np.float32), SR)
    # level: a bag gives one strength. The slow rise and fall of the player's breath is taken out
    e = np.sqrt(np.convolve(y ** 2, np.ones(4410) / 4410, 'same')) + 1e-6; mid = np.median(e[on + 4410:on + 6 * 4410]); y = y * np.clip(mid / e, .4, 3) ; s = on + int(.012 * SR); y = y[s:]; r = int(.007 * SR); y[:r] *= np.sin(np.linspace(0, np.pi / 2, r)) ** 2; return (y * .6 / np.abs(y[:SR]).max()).astype(np.float32)
for k in ('chanter', 'drones'): os.makedirs(f'{OUT}/{k}', exist_ok=True)
S = [(0, str(m), voiced(rolled('oboe', m), m, CHANTER, 1.6), SR) for m in range(60, 89) for f in [loudest('oboe', m)] if f]
man['inst']['chanter'] = A.prepare('chanter', dict(id=290, gm=68, name='Uilleann chanter (a stand-in, from an oboe)', kind='sustain', layers=['mf'], maxlen=4.0), S, OUT, lambda name, x, sr: float(name)); A.level('chanter', man['inst']['chanter'], OUT)
def under(m):
    ys = [(voiced(rolled('bassoon', m + 12 * i), m + 12 * i, DRONE, 1.8), v) for i, v in ((0, 1), (1, .8), (2, .5))]; n = min(len(y) for y, _ in ys); return sum(y[:n] * v for y, v in ys)
S = [(0, str(m), under(m), SR) for m in range(36, 48) if all(loudest('bassoon', m + 12 * i) for i in range(3))]
man['inst']['drones'] = A.prepare('drones', dict(id=291, gm=109, name='Pipe drones (a stand-in, from a bassoon)', kind='sustain', layers=['mf'], maxlen=4.0), S, OUT, lambda name, x, sr: float(name)); A.level('drones', man['inst']['drones'], OUT)
json.dump(man, open(f'{OUT}/sounds.json', 'w'), separators=(',', ':')); print({k: [r[1] for r in man['inst'][k]['s']] for k in ('chanter', 'drones')})
