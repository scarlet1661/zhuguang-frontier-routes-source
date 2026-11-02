# ART-FLIGHT-02 (Claude, MAIN282): checks the rebuilt "current" view against the MAIN275 1080p Shipping stills at the same plan time.
#   stars    bright local maxima in the window of the still and of the render (glass glow removed), matched nearest-neighbour: share of
#            still stars found within 2 px and the median offset - tests time mapping, attitude reconstruction and camera model together
#   quantum  36-08 (exit, PhaseProgress from the track): window luminance of the rebuilt FLIGHT-01 effect vs the still, ring by ring
#   board    still | rebuild side by side for the two clip plates
# Usage: python fm_validate.py <source dir> <游戏 root> <work dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import fm_layers as L
K = L.Kit(SRC, ROOT, WORK); TR = json.load(open(os.path.join(WORK, 'data', 'track.json'), encoding='utf-8'))
BD = os.path.join(ROOT, *K.P['baseline']['dir'].split('/')); OUT = os.path.join(WORK, 'validate'); os.makedirs(OUT, exist_ok=True)
FONT = 'C:/Windows/Fonts/msyh.ttc'


def peaks(lumi, mask, thr):
    p = np.pad(lumi, 1); c = p[1:-1, 1:-1]; nb = np.stack([p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx])
    m = (c >= nb.max(0)) & (c > thr) & (mask > 0.99); ys, xs = np.nonzero(m); return np.c_[xs, ys].astype(float)


rep = {}; tiles = []
for sid in ('36-08', '36-11'):
    st = TR['stills'][sid]; cam = st['camera']; f, u = np.array(cam['forward']), np.array(cam['up']); r = np.cross(f, u); eye = np.array(cam['eye'])
    stars = K.stars(f, r, u); b, binfo = K.bodies_layer(eye, f, r, u); sky = stars + b; fxl = np.zeros_like(sky)
    ph, p = st['phase'], st['progress']
    if ph == 'exit':
        cv = {'ring': 0., 'motes': 0., 'sheath': (1 - p) ** 2, 'streaks': 1 - p}; fxl = L.fx_layer(K, cv, streak_clock=p * 4.0 + 100., sheath_clock=p * 4.0 + 100.)
    sky = sky + fxl; out = K.composite(sky, sid)
    still = L.lin(np.asarray(Image.open(os.path.join(BD, 'flight275-%s.png' % sid)).convert('RGB').resize((K.W, K.H), Image.LANCZOS), dtype=np.float64) / 255.0)
    a = (still - K.glass) @ L.LUM; bb = (out - K.glass) @ L.LUM
    thr_s = np.percentile(a[K.mask > 0.99], 99.7); ps = peaks(a, K.mask, max(thr_s, 0.004)); pr = peaks(bb, K.mask, max(np.percentile(bb[K.mask > 0.99], 99.7), 0.004))
    if len(ps) and len(pr):
        d = np.linalg.norm(ps[:, None, :] - pr[None, :, :], axis=-1); j = d.argmin(1); near = d[np.arange(len(ps)), j]; ok = near <= 2.0
        off = (pr[j[ok]] - ps[ok]) if ok.any() else np.zeros((0, 2))
        rep[sid] = {'planS': st['planS'], 'phase': ph, 'stillPeaks': int(len(ps)), 'renderPeaks': int(len(pr)), 'matchedWithin2px': round(float(ok.mean()), 3),
                    'medianOffsetPx': np.round(np.median(off, 0), 2).tolist() if len(off) else None, 'bodies': binfo,
                    'windowMeanLinear': {'still': round(float(still[K.mask > 0.99].mean()), 5), 'rebuild': round(float(out[K.mask > 0.99].mean()), 5),
                                         'glass': round(float(K.glass[K.mask > 0.99].mean()), 5), 'stars': round(float(stars[K.mask > 0.99].mean()), 5),
                                         'quantumFx': round(float(fxl[K.mask > 0.99].mean()), 5)},
                    'note': 'MAIN275 stills show the legacy 650 SpacePresentation points (before the MAIN279 inertial star map): star positions are not comparable'}
        if ph == 'exit' and fxl[K.mask > 0.99].mean() > 0:
            rep[sid]['suggestedFxGain'] = round(float((still[K.mask > 0.99].mean() - K.glass[K.mask > 0.99].mean()) / fxl[K.mask > 0.99].mean() * K.P['exposure']['fxGain']), 3)
    print('FM_VALIDATE', sid, json.dumps(rep.get(sid), ensure_ascii=False), flush=True)
    tiles.append((sid, L.to_srgb(still), L.to_srgb(out)))
fnt = ImageFont.truetype(FONT, 18); board = Image.new('RGB', (K.W * 2 + 30, (K.H + 40) * len(tiles) + 10), (14, 16, 18)); d = ImageDraw.Draw(board)
for i, (sid, a, b) in enumerate(tiles):
    y = 10 + i * (K.H + 40); d.text((10, y), '%s 实机 Shipping 静帧（1080p 缩至 960）' % sid, font=fnt, fill=(220, 220, 220)); d.text((K.W + 20, y), '%s 重建（同一计划时刻 %.2f s，现有表现）' % (sid, TR['stills'][sid]['planS']), font=fnt, fill=(220, 220, 220))
    board.paste(Image.fromarray((a * 255 + .5).astype(np.uint8)), (10, y + 28)); board.paste(Image.fromarray((b * 255 + .5).astype(np.uint8)), (K.W + 20, y + 28))
board.save(os.path.join(OUT, 'baseline-vs-rebuild.png')); json.dump(rep, open(os.path.join(OUT, 'validate.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
