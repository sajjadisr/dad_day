#!/usr/bin/env python3
"""Font subsets. proof/fonts.json holds, per weight, the exact strings drawn plus the glyph ids and layout features that
survived one-at-a-time removal (HarfBuzz shaping of every word had to stay identical).
build.py only applies it; run `python3 tools/fonts.py` after changing any visible text to search again."""
import io, json, os
import uharfbuzz as hb
from fontTools import subset
from fontTools.ttLib import TTFont
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); CERT = f'{ROOT}/proof/fonts.json'

def make(w, text, gids, closure, feats, retain, flavor=None):
    o = subset.Options(); o.flavor = flavor; o.hinting = False; o.notdef_outline = False; o.name_IDs = []; o.layout_features = feats
    o.desubroutinize = True; o.drop_tables += ['FFTM', 'MATH', 'gasp']; o.layout_closure = closure; o.glyph_names = False
    o.legacy_cmap = False; o.symbol_cmap = False; o.retain_gids = retain; o.recalc_timestamp = False
    f = subset.load_font(f'{ROOT}/src/fonts/Sahel-{w}.woff', o); s = subset.Subsetter(o); s.populate(text=text, gids=sorted(gids)); s.subset(f)
    b = io.BytesIO(); subset.save_font(f, b, o); return b.getvalue()

def shape(data, text):
    font = hb.Font(hb.Face(data)); out = []
    for word in text.split():
        buf = hb.Buffer(); buf.add_str(word); buf.guess_segment_properties(); hb.shape(font, buf)
        out += [(g.codepoint, p.x_advance, p.y_advance, p.x_offset, p.y_offset) for g, p in zip(buf.glyph_infos, buf.glyph_positions)]
    return out

def full(w):
    f = TTFont(f'{ROOT}/src/fonts/Sahel-{w}.woff'); f.flavor = None; b = io.BytesIO(); f.save(b); return b.getvalue()

def search(w, text):
    ref = shape(full(w), text); base = make(w, text, [], True, ['*'], True); assert shape(base, text) == ref
    t = TTFont(io.BytesIO(base)); used = {g[0] for g in ref}
    G = {i for i, n in enumerate(t.getGlyphOrder()) if n in t['glyf'] and t['glyf'][n].numberOfContours != 0} | used
    def ok(g, feats):
        try: return shape(make(w, text, g, False, feats, True), text) == ref
        except Exception: return False
    changed = True
    while changed:
        changed = False
        for g in sorted(G - used):
            if ok(G - {g}, ['*']): G.remove(g); changed = True
    feats = sorted({r.FeatureTag for tb in ('GSUB', 'GPOS') if tb in t for r in t[tb].table.FeatureList.FeatureRecord})
    for tag in list(feats):
        c = [x for x in feats if x != tag]
        if ok(G, c): feats = c
    return {'gids': sorted(G), 'features': feats, 'text': text}

def build(out_dir):
    for w, c in json.load(open(CERT)).items():
        data = make(w, c['text'], c['gids'], False, c['features'], False, 'woff2')
        assert len(shape(make(w, c['text'], c['gids'], False, c['features'], True), c['text'])) == len(shape(full(w), c['text']))
        open(f'{out_dir}/Sahel-{w}.woff2', 'wb').write(data)

if __name__ == '__main__':
    old = json.load(open(CERT)); json.dump({w: search(w, c['text']) for w, c in old.items()}, open(CERT, 'w'), ensure_ascii=False, indent=1)
