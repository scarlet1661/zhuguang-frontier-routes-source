# ART-FLIGHT-02 (Claude, MAIN282): the cockpit, glass and HUD layer of the samples, taken from the MAIN275 1080p Shipping stills
# (read only). The camera is fixed in the cockpit, so everything that does not change between stills is cockpit structure or HUD:
#   window   pixels whose value differs strongly between stills (space, quantum tunnel, both hangars) above the cockpit sill, minus the
#            HUD panel rectangles, closed and hole-filled; feathered 1 px at the sample resolution
#   glass    the per-pixel minimum of the in-space cockpit stills inside the window = the static glass glow without stars or tunnel
#   plates   per still: the still itself outside the window (struts, dash, HUD as shown in that still)
# Composite: out = window * (sky + glass) + (1 - window) * plate, in linear light. HUD numbers stay as in the still they come from.
# Usage: python fm_overlay.py <source dir> <游戏 root> <work dir>
import sys, os, json
import numpy as np
from PIL import Image, ImageFilter
SRC, ROOT, WORK = sys.argv[1:4]
PRM = json.load(open(os.path.join(SRC, 'fm_params.json'), encoding='utf-8')); BD = os.path.join(ROOT, *PRM['baseline']['dir'].split('/'))
OUT = os.path.join(WORK, 'overlay'); os.makedirs(OUT, exist_ok=True)
W, H = PRM['camera']['width'], PRM['camera']['height']
SPACE = ['35-04', '35-07', '35-09', '36-00', '36-02', '36-05', '36-06', '36-08', '36-11', '36-12']
HANGAR = ['35-00', '35-02', '36-14']
HUD_RECTS = [(28, 28, 396, 96), (1504, 28, 1892, 560), (28, 960, 292, 1052)]      # 1920 x 1080 px: label, side panel, keys (the plates carry no notice bar)
SILL_Y = 770


def load(sid):
    return np.asarray(Image.open(os.path.join(BD, 'flight275-%s.png' % sid)).convert('RGB'), dtype=np.float64) / 255.0


def lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


S = {k: load(k) for k in SPACE + HANGAR}
lum = {k: v @ np.array([0.2126, 0.7152, 0.0722]) for k, v in S.items()}
smin = np.min(np.stack([lum[k] for k in SPACE]), 0); smax = np.max(np.stack([lum[k] for k in SPACE]), 0)
hang = np.max(np.stack([np.abs(lum[k] - smin) for k in HANGAR]), 0)
yy, xx = np.mgrid[0:1080, 0:1920]
# the sill / dash rim: per column the first bright static row below y 600 (struts and rims stay bright in every space still)
rim = smin > 0.40; bound = np.full(1920, SILL_Y)
for x in range(1920):
    r = np.nonzero(rim[600:SILL_Y + 1, x])[0]
    if len(r):
        bound[x] = 600 + r[0]
bound = np.array([int(np.median(bound[max(0, x - 120):x + 121])) for x in range(1920)])   # the glass glow peak is not rim: a rolling median keeps the rim steps
cand = (smin < 0.34) & (yy < bound[None, :])                                             # dark in every space still, above the rim
for x0, y0, x1, y1 in HUD_RECTS:
    cand[y0:y1, x0:x1] = False
img = Image.fromarray((cand * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))   # open: drop specks
img = img.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))                                            # close: pinholes
win_full = (np.asarray(img) > 127) & (yy < bound[None, :])
for x0, y0, x1, y1 in HUD_RECTS:
    win_full[y0:y1, x0:x1] = False
glass_full = np.min(np.stack([lin(S[k]) for k in SPACE]), 0) * win_full[..., None]
mask = np.asarray(Image.fromarray((win_full * 255).astype(np.uint8)).resize((W, H), Image.BOX).filter(ImageFilter.GaussianBlur(0.6)), dtype=np.float64) / 255.0
np.save(os.path.join(OUT, 'window_mask.npy'), mask.astype(np.float32))
glass = np.stack([np.asarray(Image.fromarray((glass_full[..., c] * 65535).astype(np.uint16)).resize((W, H), Image.BOX), dtype=np.float64) / 65535.0 for c in range(3)], -1)
np.save(os.path.join(OUT, 'glass_linear.npy'), glass.astype(np.float32))
plates = sorted({v for c in PRM['clips'].values() for v in c['overlay'].values()})
for sid in plates:
    pl = np.asarray(Image.fromarray((S[sid] * 255 + 0.5).astype(np.uint8)).resize((W, H), Image.LANCZOS), dtype=np.float64) / 255.0
    np.save(os.path.join(OUT, 'plate_%s_linear.npy' % sid), lin(pl).astype(np.float32))
Image.fromarray((mask * 255).astype(np.uint8)).save(os.path.join(OUT, 'window_mask.png'))
Image.fromarray((np.clip(glass * 4, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(os.path.join(OUT, 'glass_x4.png'))
json.dump({'space': SPACE, 'hangar': HANGAR, 'hudRects1080': HUD_RECTS, 'sillY1080': SILL_Y, 'windowFraction': float(win_full.mean()), 'plates': plates,
           'glassMeanLinear': float(glass[mask > 0.5].mean())}, open(os.path.join(OUT, 'overlay.json'), 'w', encoding='utf-8'), indent=1)
print('FM_OVERLAY window %.3f of the frame, glass mean %.4f, plates %s' % (win_full.mean(), glass[mask > 0.5].mean(), plates), flush=True)
