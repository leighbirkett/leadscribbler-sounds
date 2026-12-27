"""A held note that ends too soon, carried on (LeadScribbler record 0114). Many of the Iowa winds and brass sound for a second or two and are then silent, and
the loops first given to them lay in the silence: a long note died away.

python carry.py OUT_DIR trombone tuba        mends those instruments, each file whose loop is silent; every other file is left as it is
"""
import json, os, subprocess, sys
import numpy as np
SR = 44100
def carry(x, secs=9):
    """The part of a note that sounds, its end laid over an earlier place where the wave runs the same way, as often as it takes."""
    w = SR // 50; e = np.sqrt((x[:len(x) // w * w].reshape(-1, w) ** 2).mean(1)); top = np.median(np.sort(e)[-len(e) // 5:]); on = np.nonzero(e > top * .5)[0]; last = on[0]
    for i in on: last = i if i - last < 4 else last
    x = x[:(last - 2) * w]; b = len(x); X = int(.12 * SR); a = max(on[0] * w + int(.3 * SR), b - int(1.1 * SR)); ref = x[b - X:b]
    hi = min(max(a + 2, a + int(.08 * SR)), b - 2 * X)
    if hi <= a: return x
    best = max(range(a, hi), key=lambda i: float(np.dot(ref, x[i:i + X]) / (np.linalg.norm(x[i:i + X]) + 1e-6))); fade = np.linspace(0, 1, X); out = x[:b].copy()
    while len(out) < secs * SR: out[-X:] = out[-X:] * (1 - fade) + x[best:best + X] * fade; out = np.concatenate([out, x[best + X:b]])
    return out
if __name__ == '__main__':
    OUT, names = sys.argv[1], sys.argv[2:]; sys.argv = [sys.argv[0], '/nowhere', OUT]
    import add_band as A, build_sounds as B
    man = json.load(open(f'{OUT}/sounds.json')); rms = lambda y: float(np.sqrt((y ** 2).mean() + 1e-12))
    for k in names:
        I, n, bad = man['inst'][k], 0, []
        for r in I['s']:
            f = f'{OUT}/{k}/{r[0]}-{r[1]}-{r[2]}.mp3'; x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32).copy()
            if len(r) < 6 or rms(x[r[4]:r[5]]) > .18 * rms(x[int(.2 * SR):int(.7 * SR)]): continue
            on = B.onset_of(x, SR); y = carry(x, 6).astype(np.float32); lp = B.bake_loop(y, SR, on, 'sustain') or B.bake_loop(y, SR, on, 'sustain', short=True)
            if not lp: bad.append(r[1]); continue
            y, s, e = lp; B.encode(y.astype(np.float32), SR, f); r[3] = B.decoded_onset(f); r[4:] = [int(s), int(e)]; n += 1
        A.level(k, I, OUT); print(k, n, 'mended', 'could not:' if bad else '', *bad)
    json.dump(man, open(f'{OUT}/sounds.json', 'w'), separators=(',', ':'))
