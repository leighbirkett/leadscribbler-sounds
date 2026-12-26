"""Solo strings with vibrato: violin, viola, cello and double bass (LeadScribbler record 0106).

Source: TinySOL (Cella, Ghisi, Lostanlen, Levy, Fineberg, Maresz; Ircam, 1996 to 1999), CC BY 4.0, https://zenodo.org/records/3685367
Every other note of each string, as recorded wherever there is a choice, at pp, mf and ff; looped, trimmed and levelled as the rest of the collection is.

python strings.py TINYSOL_STRINGS_DIR OUT_DIR
"""
import json, os, re, sys
import numpy as np
src, OUT = sys.argv[1], sys.argv[2]
import add_band as A, build_sounds as B

SOLO = {'soloviolin': (240, 40, 'Solo violin', 'Violin', [55, 62, 69, 76]), 'soloviola': (241, 41, 'Solo viola', 'Viola', [48, 55, 62, 69]),
        'solocello': (242, 42, 'Solo cello', 'Violoncello', [36, 43, 50, 57]), 'solobass': (243, 43, 'Solo double bass, bowed', 'Contrabass', [28, 33, 38, 43])}
PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
man = json.load(open(f'{OUT}/sounds.json'))
for key, (id_, gm, name, folder, strings) in SOLO.items():
    I = dict(id=id_, gm=gm, name=name, kind='sustain', layers=['pp', 'mf', 'ff'], maxlen=4.6); got = {}
    for f in sorted(os.listdir(f'{src}/{folder}/ordinario')):
        m = re.match(r'\w+-ord-([A-G])(#?)(-?\d)-(pp|mf|ff)-(\d)c-(\w+)\.wav', f)
        if not m: continue
        got.setdefault((4 - int(m[5]), PC[m[1]] + (m[2] == '#') + 12 * (int(m[3]) + 1)), {})[['pp', 'mf', 'ff'].index(m[4])] = (f, 'R' in m[6])
    rows = []
    for z in range(4):
        notes = sorted(n for s, n in got if s == z); keep = []
        for n in notes:                                                        # a note as played, no more than a tone from the last
            real = not any(r for _, r in got[z, n].values())
            if not keep or n - keep[-1] >= 2 or n == notes[-1]: keep.append(n if real or n == notes[-1] or n + 1 not in notes else n + 1)
        keep = sorted(set(keep)); S = [(l, str(n), *B.read_mono(f'{src}/{folder}/ordinario/{f}')) for n in keep for l, (f, _) in got[z, n].items()]
        J = A.prepare(key, I, S, OUT, lambda name, x, sr: float(name), zone=z); rows += J['s']
    man['inst'][key] = J | {'strings': strings, 's': sorted(rows)}; A.level(key, man['inst'][key], OUT)
json.dump(man, open(f'{OUT}/sounds.json', 'w'), separators=(',', ':'))
