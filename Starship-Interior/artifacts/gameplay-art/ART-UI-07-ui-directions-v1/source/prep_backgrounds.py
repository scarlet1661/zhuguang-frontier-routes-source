# ART-UI-07 (Claude): clean backgrounds for the UI direction sample from existing 1080p captures (no new renders). The old HUD panels are
# filled from their surroundings (normalised blur at quarter size, then grain matched to the neighbourhood); on cockpit shots the console
# screen is cleared to its own measured colour so each direction can draw its instrument content there. Writes JPEGs next to the sample.
# Usage: python prep_backgrounds.py <游戏 root> <out dir>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw
ROOT, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
EV = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'ShippingAcceptance')
A = os.path.join(EV, '20261101-175722-flight274-1080-586d9c05'); B = os.path.join(EV, '20261031-222706-flight275-1080-c552ab8b')
SCREEN = [(428, 802), (1498, 802), (1522, 1080), (385, 1080)]           # console screen inner edge, 1080p
# name: (capture, HUD rects to fill, console screen to clear, crop (x0, y0, x1, y1) scaled back to 1920 x 1080 or None)
# Where the old right-hand panel hides scenery that a fill cannot invent (the station, the hangar), the shot is cropped to 1500 x 844
# instead, so the frame edge cuts the scenery rather than a smear.
SHOTS = {
    'arrive-cockpit': (os.path.join(A, 'flight-29-04-on.png'), [(20, 20, 400, 100), (840, 24, 1080, 136), (1496, 0, 1920, 566), (20, 952, 290, 1056)], True, None),
    'arrive-external': (os.path.join(B, 'flight275-36-13.png'), [(20, 20, 400, 100), (772, 20, 1148, 88)], False, (0, 0, 1500, 844)),
    'dock-cockpit': (os.path.join(B, 'flight275-36-14.png'), [(20, 20, 400, 128), (762, 20, 1158, 100)], True, (0, 0, 1500, 844)),
    'dock-external': (os.path.join(B, 'flight275-36-15.png'), [(20, 984, 300, 1064)], False, (0, 236, 1500, 1080)),
}


def strut(orig, out, mask):
    """the cockpit's right window strut runs on behind the old panel: fit its visible run below the panel and carry it up the same line"""
    lum = orig @ np.array([.2126, .7152, .0722]); ys = np.arange(572, 690); xs = []
    for y in ys:
        row = lum[y, 1380:1720]; w = np.clip(row - 45, 0, None); xs.append(1380 + (w * np.arange(len(row))).sum() / max(w.sum(), 1e-6))
    a, b = np.polyfit(ys, xs, 1); half = float(np.mean([(lum[y, 1380:1720] > 45).sum() for y in ys[::10]])) / 2 + 3
    yy, xx = np.mgrid[0:572, 1380:1920]; cx = a * yy + b; dist = np.abs(xx - cx) * np.cos(np.arctan(a))
    band = dist <= half + 3; src_y = 572 + (yy - 572) % 118; src_x = np.clip(np.round(xx + a * (src_y - yy)).astype(int), 0, 1919)
    alpha = np.clip((half + 3 - dist) / 3, 0, 1)[..., None] * band[..., None] * mask[0:572, 1380:1920][..., None]
    out[0:572, 1380:1920] = out[0:572, 1380:1920] * (1 - alpha) + orig[src_y, src_x] * alpha
    return {'slope': round(float(a), 4), 'x0': round(float(b), 1), 'halfWidthPx': round(half, 1)}


def box(a, r):
    """box blur of radius r along both axes (cumulative sums, edge-clamped)"""
    for ax in (0, 1):
        p = np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(a.ndim)], mode='edge'); c = np.cumsum(p, axis=ax, dtype=np.float64)
        sl = lambda s, e: tuple(slice(s, e) if i == ax else slice(None) for i in range(a.ndim))
        a = (c[sl(2 * r + 1, None)] - c[sl(0, -2 * r - 1)]) / (2 * r + 1)
    return a


def gauss(a, r):
    for _ in range(3):
        a = box(a, max(1, r))
    return a


def inpaint(img, mask):
    h, w = mask.shape; s = 4; small = np.asarray(Image.fromarray(img.astype(np.uint8)).resize((w // s, h // s), Image.BILINEAR), np.float64)
    m = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).resize((w // s, h // s), Image.BILINEAR)) > 10; valid = (~m).astype(np.float64)
    fill = np.zeros_like(small); done = ~m
    for r in (2, 5, 10, 20, 40, 70, 110):
        num = gauss(small * valid[..., None], r); den = gauss(valid, r); est = num / np.maximum(den, 1e-6)[..., None]
        sel = ~done & (den > .08); fill[sel] = est[sel]; done |= sel
    fill[~done] = small[~done]; fill = gauss(np.where(m[..., None], fill, small), 2)
    big = np.asarray(Image.fromarray(np.clip(fill, 0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float64)
    ring = (gauss(mask.astype(np.float64), 6) > .02) & ~mask                    # neighbourhood grain, matched in amplitude
    grain = np.random.default_rng(7).normal(0, max(.6, float(np.std(img[ring] - gauss(img, 2)[ring])) if ring.any() else 1.0), img.shape)
    soft = gauss(mask.astype(np.float64), 3)[..., None]
    return img * (1 - soft) + (big + grain) * soft


report = {}
for name, (src, rects, cockpit, crop) in SHOTS.items():
    img = np.asarray(Image.open(src).convert('RGB'), np.float64); mask = np.zeros(img.shape[:2], bool)
    for x0, y0, x1, y1 in rects:
        mask[y0:y1, x0:x1] = True
    out = inpaint(img, mask); info = {'source': os.path.relpath(src, ROOT).replace(os.sep, '/'), 'filledRects': rects, 'crop': crop}
    if name == 'arrive-cockpit':
        info['strut'] = strut(img, out, mask)
    if cockpit:
        poly = Image.new('L', (1920, 1080)); ImageDraw.Draw(poly).polygon(SCREEN, fill=255); pm = np.asarray(poly) > 0
        sample = img[1040:1075, 1300:1460].reshape(-1, 3); col = np.median(sample, axis=0)
        out[pm] = col; info['screenColour'] = [int(c) for c in col]
    pic = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    if crop:
        pic = pic.crop(crop).resize((1920, 1080), Image.LANCZOS)
    pic.save(os.path.join(OUT, name + '.jpg'), quality=90, subsampling=0); report[name] = info
json.dump(report, open(os.path.join(OUT, 'backgrounds.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('PREP_BG', json.dumps({k: {f: v[f] for f in ('strut', 'screenColour', 'crop') if f in v} for k, v in report.items()}))
