"""FOR PRIVATE TESTING. Real uilleann pipes and a real tin whistle, to stand in until our own are recorded (LeadScribbler record 0116).
THESE MUST COME OUT BEFORE LEADSCRIBBLER IS SOLD: the whistle's licence allows no commercial use, and the pipes' is the GNU GPL, whose terms pass on to what they are built into.

  chanter, drones   WARBL SoundFont, Andrew Mowry, "assembled from public domain samples and those recorded by Andrew Mowry"; GNU GPL v3 with the rest of
                    github.com/amowry/WARBL2 (his answer there, issue 47, December 2026). The fuller file, from commit a9a0f3e
  whistle           Irish Tin Whistle in D (Preview), Harmonic Frontier Audio, CC BY-NC 4.0: huggingface.co/datasets/Harmonic-Frontier-Audio

python testpipes.py WARBL.sf2 WHISTLE_DIR OUT_DIR
"""
import json, os, re, shutil, sys
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
from sf2utils.sf2parse import Sf2File
SF2, WH, OUT = sys.argv[1:4]; sys.argv = [sys.argv[0], '/nowhere', OUT]
import add_band as A, build_sounds as B
from carry import carry
SR = 44100
man = json.load(open(f'{OUT}/sounds.json')); font = {}
for p in Sf2File(open(SF2, 'rb')).presets:
    if getattr(p, 'name', '') == 'Uilleann':
        for b in p.bags:
            for z in (b.instrument.bags if b.instrument else []):
                if z.sample: font[z.sample.name] = (np.frombuffer(z.sample.raw_sample_data, np.int16).astype(np.float32) / 32768, z.sample.start_loop, z.sample.end_loop)
def roll(name, secs=9):          # a note carried on round the loop its maker gave it
    x, a, b = font[name]; b = min(b, len(x)); out = [x[:b]]; n = b
    while n < secs * SR: out.append(x[a:b]); n += b - a
    return np.concatenate(out), (b - a) / SR
def alive(x, seed):          # a loop of one or two waves is dead still, as no reed is: it is given a slow drift of a few cents and half a decibel
    rng = np.random.default_rng(seed); t = np.arange(len(x)) / SR; walk = lambda hz: np.interp(t, np.arange(0, t[-1] + 2 / hz, 1 / hz), rng.normal(size=int((t[-1] + 2 / hz) * hz) + 1)[:len(np.arange(0, t[-1] + 2 / hz, 1 / hz))])
    cents = 2.2 * walk(3) + 1.2 * walk(9); at = np.cumsum(2 ** (cents / 1200)); at = np.clip(at - at[0], 0, len(x) - 1); return (np.interp(at, np.arange(len(x)), x) * 10 ** (.45 * walk(5) / 20)).astype(np.float32)
near = lambda name, x, sr: pitch_near(x, sr, float(name))
def pitch_near(x, sr, w):
    a = x[int(.03 * sr):int(.03 * sr) + int(.45 * sr)].astype(np.float64); a = a * np.hanning(len(a)); n = 1 << 19; S = np.abs(np.fft.rfft(a, n)); hz = lambda m: 440 * 2 ** ((m - 69) / 12); ms = np.arange(w - .7, w + .7, .01); return float(ms[int(np.argmax([sum(S[int(round(hz(m) * k * n / sr))] / k for k in (1, 2, 3, 4)) for m in ms]))])
S = []
for m, k in ((62, 1), (64, 2), (67, 4), (71, 6), (74, 8), (81, 12)):
    x, loop = roll(f'uilleann_{k}L'); x = alive(x, m) if loop < .05 else x; S.append((0, str(m), x, SR)); print('chanter', m, 'its loop %.3f s' % loop, 'heard %.2f' % near(str(m), x, SR))
for k in ('chanter', 'drones', 'whistle'): shutil.rmtree(f'{OUT}/{k}', ignore_errors=True); os.makedirs(f'{OUT}/{k}')
man['inst']['chanter'] = A.prepare('chanter', dict(id=290, gm=68, name='Uilleann chanter (for testing)', kind='sustain', layers=['mf'], maxlen=4.0), S, OUT, near); A.level('chanter', man['inst']['chanter'], OUT)
x, _ = roll('uilleann_dronesR', 12); d = [(m, resample_poly(x, int(round(1000 * 2 ** ((38 - m) / 12))), 1000).astype(np.float32)) for m in range(36, 48)]          # recorded in D; the other keynotes are the same drones moved
print('drones heard', pitch_near(x, SR, 38), pitch_near(x, SR, 50), pitch_near(x, SR, 62))
man['inst']['drones'] = A.prepare('drones', dict(id=291, gm=109, name='Uilleann drones (for testing)', kind='sustain', layers=['mf'], maxlen=4.0), [(0, str(m), y, SR) for m, y in d], OUT, lambda n, x, sr: float(n) + .12); A.level('drones', man['inst']['drones'], OUT)
S = []
def cut(f, times):
    y, sr = sf.read(f'{WH}/{f}', dtype='float32', always_2d=True); y = y.mean(1); y = resample_poly(y, 147, 320).astype(np.float32) if sr == 96000 else y
    for m, a, b in times: S.append((0, str(m), carry(y[int(a * SR):int(b * SR)], 5).astype(np.float32), SR))
low, up = [next(f for f in os.listdir(WH) if k in f) for k in ('_Scale_DMajor_Lower', '5NoteScale')]
cut(low, [(74, 1.28, 2.32), (76, 2.32, 3.22), (78, 3.24, 4.14), (79, 4.16, 5.06), (81, 5.08, 5.98), (83, 6.0, 6.94), (85, 6.96, 7.9), (86, 7.94, 8.86)]); cut(up, [(88, 2.24, 3.12), (90, 3.16, 4.04), (91, 4.08, 4.96)])
man['inst']['whistle'] = A.prepare('whistle', dict(id=281, gm=72, name='Tin whistle in D (for testing)', kind='sustain', layers=['mf'], maxlen=4.0), S, OUT, near); A.level('whistle', man['inst']['whistle'], OUT)
for k, by in (('chanter', 5), ('drones', 2), ('whistle', 3)):          # set in the mix: the chanter forward, the drones well under it
    I = man['inst'][k]; I['fg'] = {f: round(v + by, 1) for f, v in I['fg'].items()}; I['lg'] = [round(v + by, 1) for v in I['lg']]
json.dump(man, open(f'{OUT}/sounds.json', 'w'), separators=(',', ':')); print({k: [(r[1], len(r)) for r in man['inst'][k]['s']] for k in ('chanter', 'drones', 'whistle')})
