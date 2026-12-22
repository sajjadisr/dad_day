#!/usr/bin/env python3
"""Smallest file per image slot with SSIMULACRA2 >= 70 against the full-resolution source.
Certificate (proof/images.json): every candidate encoded, its size, and the score of EVERY candidate smaller than the winner.
No monotonicity is assumed. Resumable:  BUDGET=250 python3 tools/floor_images.py   (rerun until it prints ALL DONE)
`--verify` re-encodes winners and re-scores every smaller candidate from scratch."""
import io, os, sys, json, time, tempfile
from PIL import Image
from ssimulacra2 import compute_ssimulacra2
from assets import ROOT, NAMES, OPAQUE, base
CERT = f'{ROOT}/proof/images.json'; BAR = 70.0; BG = (233, 217, 191); T_END = time.time() + float(os.environ.get('BUDGET', '1e9'))
TMP = tempfile.mkdtemp()

def comp(im): return Image.alpha_composite(Image.new('RGBA', im.size, BG + (255,)), im.convert('RGBA')).convert('RGB')
def clean(im):                                   # zero the colour of fully transparent pixels: invisible, compresses better
    out = Image.new('RGBA', im.size, (0, 0, 0, 0)); out.paste(im, (0, 0), im.getchannel('A').point(lambda v: 255 if v else 0)); return out
def key(c): return '|'.join(map(str, c))
def encode(im, c):
    if c[0] == 'prior': return open(f'{ROOT}/src/prior/{c[2]}.{c[1]}', 'rb').read()   # the file shipped before this search
    fmt, q = c[0], c[1]; b = io.BytesIO()
    if fmt == 'webp': im.save(b, 'WEBP', quality=q, alpha_quality=c[2], method=6)
    else: (clean(im) if c[4] else im).save(b, 'AVIF', quality=q, speed=c[2], subsampling=c[3])
    return b.getvalue()

class Slot:
    def __init__(s, name, rec):
        s.name, s.r = name, rec; im = base(name); s.im = im.convert('RGB') if name in OPAQUE else im
        s.ref = f'{TMP}/{name}.png'; comp(s.im).save(s.ref); s.r.setdefault('size_px', s.im.size); s.r.setdefault('cand', {})
    def tick(s):
        if time.time() > T_END: raise TimeoutError
    def size(s, c):
        k = key(c)
        if k not in s.r['cand']:
            s.tick(); s.r['cand'][k] = [len(encode(s.im, c))]
        return s.r['cand'][k][0]
    def score(s, c):
        s.size(c); v = s.r['cand'][key(c)]
        if len(v) == 1:
            s.tick(); p = f'{TMP}/c.png'; comp(Image.open(io.BytesIO(encode(s.im, c)))).save(p); v.append(round(float(compute_ssimulacra2(s.ref, p)), 3))
        return v[1]
    def threshold(s, make):                      # bisection only to FIND the neighbourhood; the certificate does not rely on it
        lo, hi, best = 0, 100, 100
        while lo <= hi:
            q = (lo + hi) // 2
            if s.score(make(q)) >= BAR: best, hi = q, q - 1
            else: lo = q + 1
        return best

def parse(k):
    p = k.split('|')
    if p[0] == 'prior': return tuple(p)
    return (p[0], int(p[1]), int(p[2])) if p[0] == 'webp' else (p[0], int(p[1]), int(p[2]), p[3], int(p[4]))

# q of the previous round's AVIF winners: searched too, so no slot can come out worse than before
SEEDS = {'envelope-pocket': 12, 'envelope-body': 54, 'envelope-flap-front': 59, 'envelope-flap-back': 50, 'wax-seal-layer': 58, 'coffee-cup': 45, 'letter-peek': 14, 'dad': 50}
def run(s):
    opaque = s.name in OPAQUE; W = lambda q, a=100: ('webp', q, a)
    for ext in ('webp', 'avif'):
        if os.path.exists(f'{ROOT}/src/prior/{s.name}.{ext}'): s.size(('prior', ext, s.name))
    q0 = s.threshold(W)
    for a in ([100] if opaque else [100, 80, 60, 40, 20, 0]):
        for q in range(max(0, q0 - 8), min(100, q0 + 12) + 1): s.size(W(q, a))
    variants = [(sub, cl) for sub in ('4:2:0', '4:4:4') for cl in ([0] if opaque else [0, 1])]
    best = []
    for sub, cl in variants:
        A = lambda q: ('avif', q, 4, sub, cl); q1 = s.threshold(A)
        for q in range(max(0, q1 - 8), min(100, q1 + 8) + 1): s.size(A(q))
        best.append((s.size(A(q1)), q1, sub, cl))
    best.sort()
    for i, (_, q1, sub, cl) in enumerate(best[:2]):
        for speed, span in ((2, 4), (0, 3)):
            if speed == 0 and i: continue
            for q in range(max(0, q1 - span), min(100, q1 + span) + 1): s.size(('avif', q, speed, sub, cl))
    if s.name in SEEDS:
        for q in range(SEEDS[s.name] - 3, SEEDS[s.name] + 4): s.size(('avif', q, 0, '4:2:0', 0))
    # certification: walk every candidate from smallest up until one passes
    for fam in ('webp', None):
        for k in sorted((k for k in s.r['cand'] if fam is None or k.startswith(fam) or k.startswith('prior|' + fam)), key=lambda k: (s.r['cand'][k][0], k)):
            if s.score(parse(k)) >= BAR:
                s.r['winner_webp' if fam else 'winner'] = [k] + s.r['cand'][k]; break

def main():
    R = json.load(open(CERT)) if os.path.exists(CERT) else {}
    if '--verify' in sys.argv:
        bad = 0
        for n, rec in R.items():
            s = Slot(n, {'cand': {}}); wk, wsize, wscore = rec['winner']
            smaller = [k for k, v in rec['cand'].items() if v[0] < wsize]
            fails = sum(s.score(parse(k)) < BAR and s.size(parse(k)) == rec['cand'][k][0] for k in smaller)
            ok = s.size(parse(wk)) == wsize and s.score(parse(wk)) >= BAR and fails == len(smaller); bad += not ok
            print(f'{n}: winner {wk} {wsize} B; {fails}/{len(smaller)} smaller candidates fail ->', 'OK' if ok else 'MISMATCH', flush=True)
        sys.exit(1 if bad else 0)
    try:
        for n in NAMES:
            if R.get(n, {}).get('done'): continue
            rec = R.setdefault(n, {}); run(Slot(n, rec)); rec['done'] = True
            print(n, rec['winner'], '| webp', rec['winner_webp'], '| candidates', len(rec['cand']), flush=True)
            json.dump(R, open(CERT, 'w'), separators=(',', ':'))
        print('ALL DONE')
    except TimeoutError:
        print('time box reached; rerun. done:', [n for n in R if R[n].get('done')])
    finally:
        json.dump(R, open(CERT, 'w'), separators=(',', ':'))
if __name__ == '__main__': main()
