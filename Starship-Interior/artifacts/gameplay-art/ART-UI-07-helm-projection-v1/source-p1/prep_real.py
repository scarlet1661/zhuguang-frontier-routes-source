# ART-UI-07-HELM-PROJECTION P1 (Claude, MAIN303): backdrops from the real client frames of the two native flights (Helm303/r2
# paired-frames.json: full client at 720p and 1080p, the same instants as the native readings). Each source is checked against the
# SHA256 the evidence lists; the installed overlays (tabs, top-right commands, the chase readout plate) are filled from their
# surroundings and the cockpit console is cleared to its own colour, as in P0, so the sample draws its instrument and plate there.
# Usage: python prep_real.py <游戏 root> <out dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image, ImageDraw
ROOT, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab')
PAIRED = json.load(open(os.path.join(LAB, 'Automation', 'Evidence', 'Helm303', 'r2', 'paired-frames.json'), encoding='utf-8'))
SCREEN = [(428, 802), (1498, 802), (1522, 1080), (385, 1080)]           # console screen inner edge at 1080p (same seat camera as 29-04)
REGIONS = {'seat': [(0, 0, 516, 92), (1404, 0, 1920, 140)], 'chase': [(0, 0, 516, 92), (1280, 0, 1920, 140), (560, 905, 1360, 1050)]}
KEEP = {'yaw': ('offset', ['off_axis', 'corrected', 'resumed']), 'overspeed': ('overspeed', ['brake_advised', 'brake_edge', 'slowing', 'resumed'])}


def box(a, r):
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
    """the P0 fill (prep_views.py): normalised blur at quarter size from the unmasked surroundings, then grain matched to the neighbourhood"""
    h, w = mask.shape; s = 4; small = np.asarray(Image.fromarray(img.astype(np.uint8)).resize((w // s, h // s), Image.BILINEAR), np.float64)
    m = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).resize((w // s, h // s), Image.BILINEAR)) > 10; valid = (~m).astype(np.float64)
    fill = np.zeros_like(small); done = ~m
    for r in (2, 5, 10, 20, 40, 70, 110):
        num = gauss(small * valid[..., None], r); den = gauss(valid, r); est = num / np.maximum(den, 1e-6)[..., None]
        sel = ~done & (den > .08); fill[sel] = est[sel]; done |= sel
    fill[~done] = small[~done]; fill = gauss(np.where(m[..., None], fill, small), 2)
    big = np.asarray(Image.fromarray(np.clip(fill, 0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float64)
    ring = (gauss(mask.astype(np.float64), 6) > .02) & ~mask
    grain = np.random.default_rng(7).normal(0, max(.6, float(np.std(img[ring] - gauss(img, 2)[ring])) if ring.any() else 1.0), img.shape)
    soft = gauss(mask.astype(np.float64), 3)[..., None]
    return img * (1 - soft) + (big + grain) * soft


report = {}
for name, cap in PAIRED['captures'].items():
    kind, res = ('yaw' if name.startswith('yaw') else 'overspeed'), int(name[-4:] if name.endswith('1080') else name[-3:])
    case, events = KEEP[kind]; k = res / 1080
    for im in cap['images']:
        if im['event'] not in events:
            continue
        rel = '%s/%s' % (cap['output'], im['file']); src = os.path.join(LAB, *rel.split('/')); raw = open(src, 'rb').read()
        assert hashlib.sha256(raw).hexdigest() == im['sha256'], 'source differs from paired-frames.json: ' + rel
        img = np.asarray(Image.open(src).convert('RGB'), np.float64); h, w = img.shape[:2]; assert (w, h) == ((1920, 1080) if res == 1080 else (1280, 720))
        mask = np.zeros((h, w), bool); rects = [tuple(round(v * k) for v in r) for r in REGIONS[im['view']]]
        for x0, y0, x1, y1 in rects:
            mask[y0:y1, x0:x1] = True
        out = inpaint(img, mask); info = {'source': 'Starship-Unreal-Lab/' + rel, 'sourceSha256': im['sha256'], 'size': [w, h], 'filledRects': rects,
                                          'case': case, 'event': im['event'], 'view': im['view'], 'travelCaption': im['travelCaption']}
        if im['view'] == 'seat':
            poly = Image.new('L', (w, h)); ImageDraw.Draw(poly).polygon([(round(x * k), round(y * k)) for x, y in SCREEN], fill=255); pm = np.asarray(poly) > 0
            col = np.median(img[round(1040 * k):round(1070 * k), round(1300 * k):round(1460 * k)].reshape(-1, 3), axis=0); out[pm] = col
            info['screenPolygon'] = [[round(x * k), round(y * k)] for x, y in SCREEN]; info['screenColour'] = [int(c) for c in col]
        name_out = 'real-%s-%s-%s-%d.jpg' % (case, im['event'], im['view'], res)
        Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(os.path.join(OUT, name_out), quality=86, subsampling=0)
        report[name_out] = info
json.dump(report, open(os.path.join(OUT, 'real.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('PREP_REAL', len(report), 'frames')
