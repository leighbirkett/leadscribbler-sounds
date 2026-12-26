"""The band's instruments (LeadScribbler record 0104): saxes, a lead trumpet, a vintage trombone and a choir. All CC0 1.0.

Sources, each cloned beside this folder or named by the folder given:
  lib_karoryfer.weresax   github.com/sfzinstruments/karoryfer.weresax    alto saxophone
  lib_karoryfer.bear-sax  github.com/sfzinstruments/karoryfer.bear-sax   baritone saxophone (a 1926 Conn)
  vcsl                    github.com/sgossner/VCSL                       tenor saxophone
  vsco                    github.com/sgossner/VSCO-2-CE                  trumpet, held and short; an old trombone
  choir/ahh.sf2           huggingface.co/datasets/NicolaDiSalvatore/florestan-ahh-choir-soundfont

Each note is named by the pitch heard (these libraries count octaves differently), brought into tune, then trimmed, looped
and saved by build_sounds.py's own steps, and levelled as levels.py does. Nothing already in the collection is touched.

python add_band.py SOURCES_DIR OUT_DIR
"""
import glob, json, os, re, sys
from fractions import Fraction
import numpy as np
from scipy.signal import resample_poly
src, OUT = sys.argv[1], sys.argv[2]; sys.argv = ['build_sounds.py', OUT]
import build_sounds as B

BAND = {
    'altosax': dict(id=217, gm=65, name='Alto saxophone', kind='sustain', layers=['soft', 'loud'], maxlen=4.6),
    'tenorsax': dict(id=220, gm=66, name='Tenor saxophone', kind='sustain', layers=['soft', 'loud'], maxlen=4.6),
    'barisax': dict(id=221, gm=67, name='Baritone saxophone', kind='sustain', layers=['soft', 'loud'], maxlen=4.6),
    'leadtrumpet': dict(id=222, gm=56, name='Lead trumpet', kind='sustain', layers=['soft', 'loud'], maxlen=4.6),
    'trumpetshort': dict(id=223, gm=56, name='Trumpet, short notes', kind='pluck', layers=['p', 'mf', 'f'], maxlen=1.2),
    'oldtrombone': dict(id=224, gm=57, name='Vintage trombone', kind='sustain', layers=['p', 'mp', 'mf', 'f'], maxlen=4.6),
    'choir': dict(id=225, gm=52, name='Choir, ah', kind='sustain', layers=['mf'], maxlen=4.6),
}


def files(key):
    """[(layer, path)]"""
    pick = lambda pat, rx, lay: [(lay[m.group(1)], p) for p in sorted(glob.glob(f'{src}/{pat}', recursive=True)) for m in [re.search(rx, os.path.basename(p))] if m and m.group(1) in lay]
    return {
        'altosax': lambda: pick('lib_karoryfer.weresax/Samples/alto/*_rr1_cnd.wav', r'_([pf])_rr1', {'p': 0, 'f': 1}),
        'tenorsax': lambda: pick('vcsl/**/Tenor Saxophone/Non-Vibrato/*_rr1.wav', r'_vl(\d)_', {'2': 0, '3': 1}),
        'barisax': lambda: pick('lib_karoryfer.bear-sax/Samples/*_looped_[pf].wav', r'_looped_([pf])', {'p': 0, 'f': 1}),
        'leadtrumpet': lambda: pick('vsco/Brass/Trumpet/sus/*_rr1.wav', r'_v(\d)_', {'1': 0, '3': 1}),
        'trumpetshort': lambda: pick('vsco/Brass/Trumpet/stac/*_rr1.wav', r'_v(\d)_', {'1': 0, '2': 1, '3': 2}),
        'oldtrombone': lambda: pick('vsco/Brass/OldTrombone/Sustain/*_1.wav', r'_v(\d)_', {'1': 0, '2': 1, '4': 2, '5': 3}),
    }[key]()


def choir():
    """The soundfont's notes, each played round its own loop to make a note long enough to loop well."""
    from sf2utils.sf2parse import Sf2File
    out = []
    with open(f'{src}/choir/ahh.sf2', 'rb') as h:
        for q in Sf2File(h).samples:
            if q.name == 'EOS' or not q.duration: continue
            y = np.frombuffer(q.raw_sample_data, np.int16).astype(np.float32) / 32768; a, b = q.start_loop, q.end_loop
            if b - a > 200: y = np.concatenate([y[:b]] + [y[a:b]] * max(0, 1 + (int(5 * q.sample_rate) - b) // (b - a)))
            out.append((0, q.name, y, q.sample_rate))
    return out


def heard(x, sr):
    import librosa
    f = librosa.yin(x[int(.15 * sr):int(1.4 * sr)], fmin=45, fmax=1400, sr=sr, frame_length=int(sr / 11025) * 1024)
    return 69 + 12 * np.log2(float(np.median(f)) / 440)


def prepare(key, I, S, OUT, pitch=None, zone=0):
    """One instrument's notes, [(layer, name, sound, rate)], tuned, trimmed, looped and saved: its rows in sounds.json."""
    loaded, seen = [], set()
    for l, name, x, sr in S:
        on = B.onset_of(x, sr); m = heard(x[on:], sr) if pitch is None else pitch(name, x[on:], sr); mid = int(round(m)); c = 100 * (m - mid)
        if (mid, l) in seen: continue
        seen.add((mid, l))
        if 3 <= abs(c) <= 45:
            fr = Fraction(2 ** (c / 1200)).limit_denominator(2000); x = resample_poly(x, fr.numerator, fr.denominator).astype(np.float32); on = B.onset_of(x, sr)
        a = max(0, on - int(.004 * sr)); loaded.append((mid, l, x[a:], sr, on - a))
    if not loaded: raise SystemExit(f'{key}: nothing found')
    top = len(I['layers']) - 1; gain = .63 / float(np.percentile([np.abs(x).max() for m, l, x, sr, on in loaded if l == top], 75)); rows = []
    for mid, l, x, sr, on in loaded:
        y = x * gain; pk = np.abs(y).max(); y = y * (.97 / pk) if pk > .97 else y; row = [zone, mid, l, 0]
        lp = (B.bake_loop(y, sr, on, 'sustain') or B.bake_loop(y, sr, on, 'sustain', short=True)) if I['kind'] == 'sustain' else None
        if lp: y, s, e = lp; row += [int(round(s * 44100 / sr)), int(round(e * 44100 / sr))]
        else:
            n = min(len(y), int(I['maxlen'] * sr)); y = y[:n].copy(); f = min(int(.25 * sr), n // 3); y[-f:] *= np.linspace(1, 0, f, dtype=np.float32)
        out = f'{OUT}/{key}/{zone}-{mid}-{l}.mp3'; B.encode(y.astype(np.float32), sr, out); row[3] = B.decoded_onset(out); rows.append(row)
    print(key, len(rows), 'files,', sum(len(r) > 4 for r in rows), 'looped, notes', min(r[1] for r in rows), 'to', max(r[1] for r in rows), 'layers', sorted({r[2] for r in rows}), round(sum(os.path.getsize(f'{OUT}/{key}/{f}') for f in os.listdir(f'{OUT}/{key}')) / 1e6, 1), 'MB', flush=True)
    return {k: I[k] for k in ('id', 'gm', 'name', 'kind', 'layers')} | {'s': sorted(rows)}


def level(key, I, OUT):
    """Levelled as levels.py does, this instrument only."""
    import pyloudnorm as pyln, subprocess
    meter = pyln.Meter(44100, block_size=.4); th = [0.0] + {1: [], 2: [.45], 3: [.42, .7], 4: [.3, .5, .7]}[len(I['layers'])] + [1.0]; I['fg'], I['lg'] = {}, []
    for l in range(len(I['layers'])):
        target = -32 + (8 * ((th[l] + th[l + 1]) / 2 - .6) if len(I['layers']) > 1 else 0); g = {}
        for r in (r for r in I['s'] if r[2] == l):
            raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{OUT}/{key}/{r[0]}-{r[1]}-{l}.mp3', '-f', 'f32le', '-ac', '1', '-ar', '44100', '-'], capture_output=True, check=True).stdout
            x = np.frombuffer(raw, np.float32).astype(np.float64); on = int((r[3] or 4) / 1000 * 44100); held = I['kind'] == 'sustain'; seg = x[on + int(.2 * 44100):on + int(1.2 * 44100)] if held else x[on:on + int(.6 * 44100)]
            if len(seg) < .42 * 44100: seg = np.pad(seg, (0, int(.45 * 44100) - len(seg)))
            v = meter.integrated_loudness(seg)
            if np.isfinite(v): g[f'{r[0]}-{r[1]}-{l}'] = target - v
        med = float(np.median(list(g.values()))); I['fg'] |= {f: round(max(med - 12, min(med + 12, x)), 1) for f, x in g.items()}; I['lg'].append(round(med, 1))
    print(key, 'layer gains', I['lg'])


if __name__ == '__main__':
    man = json.load(open(f'{OUT}/sounds.json'))
    for key, I in BAND.items():
        S = [(l, os.path.basename(n), y, sr) for l, n, y, sr in choir()] if key == 'choir' else [(l, os.path.basename(p), *B.read_mono(p)) for l, p in files(key)]
        man['inst'][key] = prepare(key, I, S, OUT); level(key, man['inst'][key], OUT)
    json.dump(man, open(f'{OUT}/sounds.json', 'w'), separators=(',', ':'))
