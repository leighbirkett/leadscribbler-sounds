"""The drum kits, and the electric guitar, electric piano and vibraphone (LeadScribbler record 0105).

Sources, each a clone in the folder given:
  virtuosity_drums                 github.com/sfzinstruments/virtuosity_drums                 a jazz kit, with sticks        CC0 1.0
  karoryfer.swirly-drums           github.com/sfzinstruments/karoryfer.swirly-drums           a kit played with brushes      CC0 1.0
  karoryfer.gogodze-phu-vol-ii     github.com/sfzinstruments/karoryfer.gogodze-phu-vol-ii     a rock and pop kit             CC0 1.0
  karoryfer.black-and-green-guitars  the "black" guitar, clean                                                              CC0 1.0
  jlearman.jRhodes3d               github.com/sfzinstruments/jlearman.jRhodes3d               a 1977 electric piano          samples CC BY 4.0, Jeff Learman
  vcsl                             github.com/sgossner/VCSL                                   a vibraphone, soft mallets     CC0 1.0

A kit's files are <kit>/<drum>-<loudness>-<take>.mp3, a drum named by its General MIDI number (stir: the brushes going round). Two or three recordings of each loudness, so a
repeated stroke is never the same one twice. In sounds.json: "kits": { kit: { id, name, d: { drum: [[loudness, take, attack ms, gain dB], ...] } } }. The gains set
the balance of the kit (WANT, against the snare); the rock kit has no cymbals of its own and borrows the jazz kit's ride and crash.

python kits.py SOURCES_DIR OUT_DIR [--files]     (--files: only print the source files wanted, for a sparse clone)
"""
import json, os, re, subprocess, sys
import numpy as np
src, OUT = sys.argv[1], sys.argv[2]; ONLY = '--files' in sys.argv; sys.argv = ['build_sounds.py', src, OUT]

V = lambda d, name, vs, rr=True, more=(): [[[f'virtuosity_drums/Samples/{m}/{d}/{m}_{name}_vl{v}' + (f'_rr{t}' if rr else '') + '.flac' for m in ('oh', 'mid')] + [f'virtuosity_drums/Samples/{m}/{d}/{m}_{name}_vl{v}' + (f'_rr{t}' if rr else '') + '.flac' for m in more] for t in (1, 2, 3)] for v in vs]
VS = lambda d, name, groups: [[[f'virtuosity_drums/Samples/{m}/{d}/{m}_{name}_vl{v}.flac' for m in ('oh', 'mid')] for v in g] for g in groups]          # loudness by loudness, three neighbours as takes
S = lambda d, name, vs, tail='': [[[f'karoryfer.swirly-drums/Samples/{d}/{name}_vl{v}_rr{t}{x}.wav' for x in (tail if isinstance(tail, tuple) else (tail,))] for t in (1, 2, 3)] for v in vs]
G = lambda name, vs, near=(): [[[f'karoryfer.gogodze-phu-vol-ii/Samples/{m}/{name}_vl{v}_rr{t}.wav' for m in ('oh_mic', 'front_mic') + near] for t in (1, 2, 3)] for v in vs]
KITS = {
    'jazzkit': dict(id=230, name='Jazz kit, sticks', d={
        36: V('kick', 'kick_snoff', (1, 2, 4), more=('kickmic',)), 38: VS('snare', 'snare_center', ((4, 5, 6), (15, 16, 17), (30, 31, 32))), 37: VS('snare', 'snare_crossstick', ((4, 5, 6), (12, 13, 14))),
        42: V('hh', 'hh_closed', (1, 2, 4)), 44: V('hh', 'hh_pedal', (1, 3)), 46: V('hh', 'hh_open', (1, 2, 4)), 51: V('ride', 'ride_ride', (1, 2, 3)), 53: V('ride', 'ride_bell', (1, 3)), 49: V('crash', 'crash_crash', (1, 3)),
        41: VS('ltom', 'ltom_center', ((4, 5, 6), (13, 14, 15))), 48: VS('htom', 'htom_center', ((4, 5, 6), (13, 14, 15)))}),
    'brushkit': dict(id=231, name='Jazz kit, brushes', d={
        36: S('marching_kick', 'marching_kick', (3, 6, 10), ('_beater', '_reso')), 38: S('snare_main', 'snare_hit', (3, 6, 10), ('_top', '_btm')), 40: [[[f'karoryfer.swirly-drums/Samples/snare_stir/stir_dl{l}_rr{t}.wav'] for t in (1, 2, 3)] for l in (1, 2)],
        42: S('hat_closed', 'hh_closed', (3, 6, 10)), 44: S('hat_foot', 'hh_foot', (2, 6)), 46: S('hat_open', 'hh_open', (3, 9)), 51: S('ride', 'ride', (3, 7, 12)), 49: S('crash', 'crash', (4, 10)),
        41: S('tom_floor', 'tom_floor', (4, 10)), 48: S('tom_mhi', 'tom_mhi', (4, 9))}),
    'rockkit': dict(id=232, name='Rock and pop kit', d={
        36: G('ks', (2, 4, 6), ('kick_mic',)), 38: G('sc', (2, 4, 6), ('snare_mic',)), 37: G('ss', (2, 4), ('snare_mic',)), 42: G('hc', (1, 2, 4)), 44: G('hf', (1, 3)), 46: G('ho', (1, 3, 5)),
        41: G('tl', (2, 5)), 45: G('tm', (2, 5)), 48: G('th', (2, 5))}),
}
NOTES = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def tree(repo, rx):
    names = subprocess.run(['git', '-C', f'{src}/{repo}', 'ls-tree', '-r', '--name-only', 'HEAD'], capture_output=True, text=True).stdout.splitlines()
    return [(f'{repo}/{n}', m) for n in names for m in [re.search(rx, n)] if m]


def tuned():
    lay = {'p': 0, 'mf': 1, 'f': 2}
    return {
        'electricguitar': dict(id=233, gm=27, name='Electric guitar, clean', kind='pluck', layers=['p', 'mf', 'f'], maxlen=5., f=[(lay[m[1]], n) for n, m in tree('karoryfer.black-and-green-guitars', r'black/ord/twang_[a-g]b?\d_(p|mf|f)_rr1\.wav$')]),
        'epiano': dict(id=234, gm=4, name='Electric piano', kind='pluck', layers=['p', 'mp', 'mf', 'f'], maxlen=6., f=[({'1': 0, '2': 1, '4': 2, '5': 3}[m[1]], n) for n, m in tree('jlearman.jRhodes3d', r'jRhodes3d-mono/A_\d+__\w+_([1245])\.flac$')]),
        'vibes': dict(id=235, gm=11, name='Vibraphone, soft mallets', kind='pluck', layers=['p', 'mf'], maxlen=6., f=[(int(m[1]) - 1, n) for n, m in tree('vcsl', r'Vibes_soft_\w+_v([12])_rr\d_Main\.wav$')]),
    }


if ONLY:
    want = {f for K in KITS.values() for drum in K['d'].values() for lay in drum for take in lay for f in take} | {n for I in tuned().values() for _, n in I['f']}
    print('\n'.join(sorted(want))); raise SystemExit
from add_band import heard, level, prepare                                    # (it reads the same two folders)
import build_sounds as B, pyloudnorm as pyln


def stroke(paths):
    """One take: its microphones added together as they were recorded."""
    X = [B.read_mono(f'{src}/{p}') for p in paths if os.path.exists(f'{src}/{p}')]
    if not X: return None
    n = min(len(x) for x, _ in X); return sum(x[:n] for x, _ in X) / len(X), X[0][1]


man = json.load(open(f'{OUT}/sounds.json')); man.setdefault('kits', {}); WANT = {k: dict(zip((36, 38, 37, 40, 42, 44, 46, 51, 53, 49, 41, 45, 48), v)) for k, v in dict(jazzkit=(-4, 0, -5, 0, -7, -9, -4, -5, -3, 0, -1, -1, -1), brushkit=(-4, 0, -5, -7, -7, -9, -5, -5, -3, -1, -1, -1, -1), rockkit=(0, 0, -5, 0, -7, -12, -4, -5, -3, 0, -1, -1, -1)).items()}
LONG = {49: 3.2, 51: 2.4, 53: 2.4, 46: 1.6, 40: 1.6}
for key, K in KITS.items():
    made = {}
    for drum, lays in K['d'].items():
        got = [[t for t in map(stroke, lay) if t] for lay in lays]; got = [g for g in got if g]
        if not got: raise SystemExit(f'{key} {drum}: nothing found')
        got.sort(key=lambda g: np.median([np.abs(x).max() for x, _ in g])); made[drum] = got                     # softest first, whatever the library calls it
    ref = float(np.median([np.abs(x).max() for x, _ in made[38][-1]])); scale = .5 / ref; d = {}; most = max(np.abs(x).max() for g in made.values() for lay in g for x, _ in lay); scale = min(scale, .97 / most)
    for drum, got in made.items():
        named_as = 'stir' if drum == 40 else str(drum)                          # the brushes' circling stroke has no General MIDI number of its own
        for l, lay in enumerate(got):
            for t, (x, sr) in enumerate(lay):
                y = x * scale; pk = np.abs(y).max(); on = int(np.argmax(np.abs(y) > .06 * pk)) if drum != 40 else 0; a = max(0, on - int(.003 * sr)); y = y[a:a + int(LONG.get(drum, 1.) * sr)].copy()
                tail = 10 * np.log10(np.convolve(y ** 2, np.ones(int(.03 * sr)) / int(.03 * sr), 'same') + 1e-12); keep = np.flatnonzero(tail > tail.max() - 52); y = y[:int(keep[-1]) + 1]; f = max(8, min(int(.12 * sr), len(y) // 3)); y[-f:] *= np.linspace(1, 0, f, dtype=np.float32)
                out = f'{OUT}/{key}/{named_as}-{l}-{t}.mp3'; B.encode(y.astype(np.float32), sr, out); d.setdefault(named_as, []).append([l, t, B.decoded_onset(out)])
    raw = lambda f: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'f32le', '-ac', '1', '-ar', '44100', '-'], capture_output=True, check=True).stdout, np.float32).astype(np.float64)
    # each stroke's own gain: the drum's loudest strokes take their place against the snare (WANT), and its softer ones keep six tenths of their
    # natural distance, so a soft stroke is soft and still heard
    meter = pyln.Meter(44100, block_size=.4); heard_at = {k: [meter.integrated_loudness(np.pad(raw(f'{OUT}/{key}/{k}-{r[0]}-{r[1]}.mp3'), (0, 44100))[:int(.6 * 44100)]) for r in R] for k, R in d.items()}
    for k, R in d.items():
        full = max(r[0] for r in R); mean = {l: float(np.mean([v if np.isfinite(v) else -70 for r, v in zip(R, heard_at[k]) if r[0] == l])) for l in range(full + 1)}
        for r in R: r.append(round(-26 + WANT[key][40 if k == 'stir' else int(k)] - .6 * min(24, mean[full] - mean[r[0]]) - mean[r[0]], 1))
    man['kits'][key] = dict(id=K['id'], name=K['name'], d=d)
    print(key, sum(map(len, d.values())), 'strokes', {k: 1 + max(r[0] for r in v) for k, v in d.items()}, round(sum(os.path.getsize(f'{OUT}/{key}/{f}') for f in os.listdir(f'{OUT}/{key}')) / 1e6, 1), 'MB', flush=True)


def named(name, x, sr):
    m = re.search(r'A_(\d{3})__', name)
    if m: return float(m[1])                                                    # the electric piano's files give the note
    m = re.search(r'_([a-gA-G])(b?)(\d)_', name); pc = (NOTES[m[1].upper()] - (m[2] == 'b')) % 12; h = heard(x, sr); near = round((h - pc) / 12) * 12 + pc
    return h if abs(h - near) < .6 else float(near)


for key, I in tuned().items():
    man['inst'][key] = prepare(key, I, [(l, os.path.basename(p), *B.read_mono(f'{src}/{p}')) for l, p in I['f']], OUT, named); level(key, man['inst'][key], OUT)
json.dump(man, open(f'{OUT}/sounds.json', 'w'), separators=(',', ':'))
