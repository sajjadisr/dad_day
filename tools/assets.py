"""Turns the original artwork into the exact full-resolution (2x) pixels each image slot needs."""
import os, re
import numpy as np, cv2
from PIL import Image
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); SRC = f'{ROOT}/src'
NAMES = ['envelope-pocket', 'envelope-body', 'envelope-flap-front', 'envelope-flap-back', 'wax-seal-layer', 'coffee-cup', 'letter-peek', 'dad', 'paper-environment', 'poster']
OPAQUE = {'dad', 'paper-environment', 'poster'}

def repair_flap_back(im):
    """The artwork has a round bite (seal cutout) in the flap tip: extend the two edges to a clean apex, then inpaint."""
    a = np.asarray(im)[..., 3]; m = a > 8; H = m.shape[0]
    rows = [y for y in range(H) if m[y].any()]
    gap = next(y for y in rows if (np.diff(np.flatnonzero(m[y])) > 40).any())
    L = {y: np.flatnonzero(m[y]).min() for y in rows}; R = {y: np.flatnonzero(m[y]).max() for y in rows}
    ys = np.arange(gap - 90, gap - 10); fl = np.polyfit(ys, [L[y] for y in ys], 1); fr = np.polyfit(ys, [R[y] for y in ys], 1)
    full = m.copy()
    for y in range(gap, H):
        l, r = int(np.polyval(fl, y)), int(np.polyval(fr, y))
        if l >= r: break
        full[y, l:r] = True
    notch = (full & ~m).astype(np.uint8) * 255
    rgb = cv2.inpaint(np.asarray(im.convert('RGB')), notch, 7, cv2.INPAINT_TELEA)
    return Image.fromarray(np.dstack([rgb, np.where(full, 255, a).astype(np.uint8)]), 'RGBA')

def base(name):
    if name == 'poster':                       # frame 0.67 s of the video, extracted once (src/video/poster-frame.webp is lossless)
        return Image.open(f'{SRC}/video/poster-frame.webp').convert('RGB').resize((1024, 576), Image.LANCZOS)
    if name == 'dad':
        a = np.asarray(Image.open(f'{SRC}/dad-original.jpg').convert('RGB').crop((0, 40, 933, 1206))).astype(float) / 255
        a = np.clip(a * np.array([1.06, 1.0, 0.90]) * 0.96 + 0.03, 0, 1); h, w, _ = a.shape; yy, xx = np.mgrid[0:h, 0:w]
        d = np.sqrt(((xx - w / 2) / (w * .75)) ** 2 + ((yy - h * .42) / (h * .8)) ** 2); a = a * (1 - 0.28 * np.clip(d - 0.35, 0, 1)[..., None])
        return Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8')).resize((600, 750), Image.LANCZOS)
    if name == 'paper-environment': return Image.open(f'{SRC}/art/{name}.webp').convert('RGB')
    im = Image.open(f'{SRC}/art/{name}.webp').convert('RGBA')
    if name in ('coffee-cup', 'letter-peek'):
        w = 276 if name == 'coffee-cup' else 374
        return im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    if name == 'envelope-flap-back': im = repair_flap_back(im)
    x0, y0, x1, y1 = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    c = im.crop((max(x0 - 2, 0), max(y0 - 2, 0), min(x1 + 2, 1536), min(y1 + 2, 1024))); s = 390 * 2 / 1536
    return c.resize((max(1, round(c.width * s)), max(1, round(c.height * s))), Image.LANCZOS)
