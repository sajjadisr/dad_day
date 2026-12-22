#!/usr/bin/env python3
"""Build the site into docs/ (GitHub Pages folder): page, images at their certified settings, font subsets.
Videos in docs/assets are made by tools/encode_video.py and are left alone."""
import json, os, re
import rcssmin, rjsmin
from assets import ROOT, OPAQUE, base
from floor_images import encode, parse
import fonts

OUT = f'{ROOT}/docs'; A = f'{OUT}/assets'; os.makedirs(f'{A}/fonts', exist_ok=True)
for name, rec in json.load(open(f'{ROOT}/proof/images.json')).items():
    im = base(name); im = im.convert('RGB') if name in OPAQUE else im
    for slot in ('winner', 'winner_webp'):
        k, size, _ = rec[slot]; data = encode(im, parse(k))
        fmt = 'avif' if (k.startswith('avif') or k.startswith('prior|avif')) else 'webp'
        if slot == 'winner' and fmt == 'webp': continue        # nothing beat WebP: the second pass writes it
        if len(data) != size: print(f'note: {name}.{fmt} is {len(data)} B here, certified {size} B (different encoder version?)')
        open(f'{A}/{name}.{fmt}', 'wb').write(data)
fonts.build(f'{A}/fonts')
h = open(f'{ROOT}/src/index.html', encoding='utf-8').read()
h = re.sub(r'<style>(.*?)</style>', lambda m: '<style>' + rcssmin.cssmin(m[1]) + '</style>', h, flags=re.S)
h = re.sub(r'<script>(.*?)</script>', lambda m: '<script>' + rjsmin.jsmin(m[1]) + '</script>', h, flags=re.S)
open(f'{OUT}/index.html', 'w', encoding='utf-8').write(h)
open(f'{OUT}/.nojekyll', 'w').close()
print('built docs/:', sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(OUT) for f in fs if not f.endswith('.mp4')), 'B without video')
