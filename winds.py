"""Woodwinds that breathe: flute, oboe, clarinet and bassoon (LeadScribbler, 27 December 2026).

Source: VSCO 2 Community Edition (Versilian Studios, CC0 1.0). Each instrument is several recordings of the same player: held notes with
vibrato, held notes without, and tongued short notes, two takes of each where there are two. The breath and tongue before a note are
kept, a held note is not looped unless it outlasts its recording, and nothing is moved in time.

python winds.py VSCO_DIR OUT_DIR
"""
import glob, json, os, re, sys
from fractions import Fraction
import numpy as np
from scipy.signal import resample_poly
src, OUT = sys.argv[1], sys.argv[2]
import add_band as A, build_sounds as B

# name: gm, the held takes [(folder, when it is used)], the short notes
W = {'airflute': (73, 'Flute', [('Flute/susvib', 'long'), ('Flute/susNV', 'plain')], 'Flute/stac'),
     'airoboe': (68, 'Oboe', [('Oboe/Vib', 'long'), ('Oboe/Sus', 'plain')], 'Oboe/Stacc'),
     'airclarinet': (71, 'Clarinet', [('Clarinet/susLong', 'any')], 'Clarinet/stac'),
     'airbassoon': (70, 'Bassoon', [('Bassoon/vib', 'long'), ('Bassoon/sus', 'plain')], 'Bassoon/stac')}
# how long a note takes to swell in behind the tongue, in thousandths of a second: held notes, short ones (Leigh's choice by ear, 27 Dec 2026)
ROUND = {'airflute': (22, 14), 'airoboe': (10, 8), 'airclarinet': (22, 14), 'airbassoon': (22, 14)}
PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}

def speaks(x, sr):
    """The moment the note itself is there (16 dB under its body, looking back from half its height), in samples."""
    h = int(.005 * sr); e = np.sqrt(np.convolve(x ** 2, np.ones(2 * h) / (2 * h), 'same'))[::h]; k = int(np.argmax(e > .5 * e.max())); body = float(np.median(e[k:k + 80])); j = k
    while j > 0 and e[j] > body * 10 ** (-16 / 20): j -= 1
    return j * h

def quiet(x, sr, most=16.0):
    """The room's hiss taken down (never by more than `most` dB), judged by the quietest quarter second of the same recording: takes made at
    different strengths then sit on the same silence. The player's breath stands above it and stays."""
    from scipy.ndimage import uniform_filter
    from scipy.signal import istft, stft
    n = 2048; _, _, Z = stft(x, sr, nperseg=n, noverlap=n * 3 // 4); P = np.abs(Z) ** 2; w = max(4, int(.25 * sr / (n // 4))); e = np.convolve(P.sum(0), np.ones(w) / w, 'valid')
    ok = np.flatnonzero(e > 1e-12 * e.max()); k = int(ok[np.argmin(e[ok])]); hiss = P[:, k:k + w].mean(1, keepdims=True) * 2.5
    g = np.maximum(uniform_filter(np.clip(1 - hiss / (P + 1e-20), 0, 1), (3, 5)), 10 ** (-most / 20))
    return istft(Z * g, sr, nperseg=n, noverlap=n * 3 // 4)[1][:len(x)].astype(np.float32)

def cents(x, sr, mid):
    """How far a note is from its name, looking only near it (the file's name is right; a short, breathy note can fool a tuner)."""
    import librosa
    f0 = 440 * 2 ** ((mid - 69) / 12); n = max(int(4 * sr / f0), 1024); x = x[:int(1.4 * sr)]
    if len(x) < 2 * n: return 0
    f = librosa.yin(x, fmin=f0 / 1.12, fmax=f0 * 1.12, sr=sr, frame_length=2 * n); return 1200 * np.log2(float(np.median(f)) / f0)

def late_loop(x, sr, at):
    """A loop far into the note, so that only a note longer than some four seconds ever reaches it."""
    y = x.copy(); keep = at + int(2.2 * sr)
    got = B.bake_loop(y[keep:], sr, 0, 'sustain') if len(y) - keep > 2.6 * sr else None
    return (np.concatenate([y[:keep], got[0]]), got[1] + keep, got[2] + keep) if got else None

def cut(key, zone, f, layer, gain, rows, at, short):
    x, sr = B.read_mono(f); x = quiet(x, sr) * gain; pc, sharp, octave = re.search(r'_([A-G])(#?)(-?\d)_v', os.path.basename(f)).groups()
    mid = PC[pc] + (sharp == '#') + 12 * (int(octave) + 2); s = speaks(x, sr); c = cents(x[s + int((.02 if short else .1) * sr):], sr, mid)
    if 4 <= abs(c) <= 45: fr = Fraction(2 ** (c / 1200)).limit_denominator(2000); x = resample_poly(x, fr.numerator, fr.denominator).astype(np.float32); s = speaks(x, sr)
    a = max(0, s - int(.3 * sr)); x, s = x[a:].copy(), s - a; n = min(int(.004 * sr), max(1, s)); x[:n] *= np.linspace(0, 1, n, dtype=np.float32)
    pk = float(np.abs(x).max()); x = x * (.97 / pk) if pk > .97 else x; lp = None if short else late_loop(x, sr, s)
    if lp: x = lp[0]
    else:
        n = min(len(x), s + int((1.2 if short else 9) * sr)); x = x[:n].copy(); t = min(int(.08 * sr), n // 4); x[-t:] *= np.linspace(1, 0, t, dtype=np.float32)
    out = f'{OUT}/{key}/{zone}-{mid}-{layer}.mp3'; B.encode(x.astype(np.float32), sr, out); near = int(np.argmax(np.abs(x) > .03 * np.abs(x[:int(.5 * sr)]).max())) / sr * 1000
    first = B.decoded_onset(out); rows.append([zone, mid, layer, first] + ([round(lp[1] * 44100 / sr), round(lp[2] * 44100 / sr)] if lp else [])); at[f'{zone}-{mid}-{layer}'] = round(first - near + s / sr * 1000, 1)

def level(I, key):
    """Levelled as the rest of the collection is, but from where the note speaks, not from the breath before it."""
    was = {tuple(r[:3]): r[3] for r in I['s']}
    for r in I['s']: r[3] = I['at'][f'{r[0]}-{r[1]}-{r[2]}']
    zones = sorted({r[0] for r in I['s']}); fg, all_lg = {}, []
    for z in zones:
        J = {**I, 's': [r for r in I['s'] if r[0] == z], 'kind': 'pluck' if key.endswith('short') else 'sustain'}; A.level(key, J, OUT); fg |= J['fg']; all_lg.append(J['lg'])
    I['fg'], I['lg'] = fg, [round(float(np.nanmedian([g[l] for g in all_lg])), 1) for l in range(len(I['layers']))]
    for r in I['s']: r[3] = was[tuple(r[:3])]

man = json.load(open(f'{OUT}/sounds.json'))
for i, (key, (gm, name, held, short)) in enumerate(W.items()):
    for part, folders in ((key, held), (key + 'short', [(short, 'any')])):
        rows, at, takes = [], {}, []; z = 0
        for d, use in folders:
            F = sorted(glob.glob(f'{src}/Woodwinds/{d}/*.wav')); V = sorted({re.search(r'_v(\d)_', f)[1] for f in F}); peak = np.percentile([np.abs(B.read_mono(f)[0]).max() for f in F], 90)
            for take in sorted({(re.search(r'_(?:rr)?(\d)(?:_\w+)?\.wav$', f) or [0, '1'])[1] for f in F}):
                T = [f for f in F if (re.search(r'_(?:rr)?(\d)(?:_\w+)?\.wav$', f) or [0, '1'])[1] == take]
                if len({re.search(r'_([A-G]#?-?\d)_v', f)[1] for f in T}) < 6: continue       # a second take of a few notes only: not a set
                if part == 'airflute': T = [max((f for f in T if re.search(r'_([A-G]#?-?\d)_v', f)[1] == n), key=lambda f: re.search(r'_v(\d)_', f)[1]) for n in sorted({re.search(r'_([A-G]#?-?\d)_v', f)[1] for f in T})]   # one strength of flute: its soft and strong recordings have quite different air, and a tune should not flit between them
                for f in T:
                    v = re.search(r'_v(\d)_', f)[1]; cut(part, z, f, 0 if part == 'airflute' else {'1': 0, '2': 1, '3': 2, '4': 2}[v] if len(V) >= 3 else V.index(v), .8 / peak, rows, at, part.endswith('short'))
                takes.append({'z': z, 'use': use}); z += 1
        n = max(r[2] for r in rows) + 1
        I = dict(id=270 + 2 * i + part.endswith('short'), gm=gm, name=name + (', short notes' if part.endswith('short') else ''), kind='sustain', layers=[['mf'], ['p', 'f'], ['p', 'mf', 'f']][n - 1], s=sorted(rows), at=at, takes=takes, live=1, round=ROUND[key][part.endswith('short')])
        if part == key: I['short'] = {'under': .2, 'k': key + 'short'}
        level(I, part); man['inst'][part] = I; print(part, len(rows), 'files', takes, 'lead ms', np.percentile(list(at.values()), [10, 50, 90]).round(), 'loops', sum(len(r) > 4 for r in rows), 'notes', sorted({r[1] for r in rows}), flush=True)
json.dump(man, open(f'{OUT}/sounds.json', 'w'), separators=(',', ':'), allow_nan=False)
