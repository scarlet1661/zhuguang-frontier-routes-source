# TL26 vestibule, port side study (Claude): previews on top of the client capture.
#   fit:   python v4_comp.py fit  <client png> <sim of revision 2 png> <revision 2 pieces.npz> <inspection-plan.json> <curve json> <diagnostic png>
#          tone curve per channel from the linear simulation (the fitted light, direct light only) to the client frame, on interior pixels; reports how well the capture is reproduced
#   comp:  python v4_comp.py comp <client png> <sim R png> <sim variant png> <R pieces.npz> <variant pieces.npz> <inspection-plan.json> <curve json> <out png>
#          client frame everywhere; where the nearest surface changed: the simulation through the curve; where only the shading changed (shadows of the new parts): client * ratio
#   tone:  python v4_comp.py tone <sim png> <curve json> <out png>      a simulated frame through the curve (views with no client capture)
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
import w1_view as V
MODE = sys.argv[1]; W, H = 1280, 720
def lin(path): a = np.asarray(Image.open(path).convert('RGB'), float) / 255.0; return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
def buffers(npz, plan):
    S = K.Pieces(npz); sh = {s['name']: s for s in json.load(open(plan, encoding='utf-8'))['shots']}[os.environ.get('TL26_SHOT', 'r2-entry-locker')]; xf = {p: np.vstack([np.array(m, float).reshape(3, 4), [0, 0, 0, 1]]) for p, m in sh['transforms'].items()}
    T, O = S.tris(~np.isin(S.part, ['SM_TL26_Glass']), xf); ib, zb = V.raster(V.Cam(sh['eye'], sh['target'], sh['hfov'], W, H), T, O); return S, ib, zb
def apply(curve, L):
    out = np.zeros_like(L)
    for c in range(3): out[..., c] = np.interp(L[..., c], curve['x'][c], curve['y'][c])
    return out
if MODE == 'fit':
    photo = np.asarray(Image.open(sys.argv[2]).convert('RGB'), float); sim = lin(sys.argv[3]); S, ib, zb = buffers(sys.argv[4], sys.argv[5]); part = np.where(ib >= 0, S.part[np.maximum(ib, 0)], ''); inside = np.isin(part, ['SM_TL26_Interior_Crew', 'SM_TL26_DoorDuty', 'SM_TL26_DoorHelm', 'SM_TL26_HelmSeat'])
    curve = {'x': [], 'y': []}
    for c in range(3):                                                  # one curve for all three channels (pooled), so that it cannot tint anything
        x, y = sim[inside].ravel(), photo[inside].ravel(); o = np.argsort(x); x, y = x[o], y[o]; edges = np.unique(np.r_[0.0, np.geomspace(2e-4, max(x.max(), 1e-3), 48)]); xs, ys = [0.0], [float(np.median(y[x <= edges[1]])) if (x <= edges[1]).any() else 0.0]
        for a, b in zip(edges[1:], edges[2:]):
            m = (x > a) & (x <= b)
            if m.sum() >= 40: xs.append(float(np.median(x[m]))); ys.append(float(np.median(y[m])))
        ys = np.maximum.accumulate(ys).tolist(); curve['x'].append(xs + [1.0]); curve['y'].append(ys + [max(ys[-1], min(255.0, ys[-1] * 1.25))])
    if os.environ.get('TL26_CURVE') == 'power':                                                 # one smooth power law y = k x^g fitted to the bin medians (18..200 of 255) instead of the binned steps: no plateaus that turn a small tint into a colour cast
        bx, by = np.array(curve['x'][0][1:-1]), np.array(curve['y'][0][1:-1]); m = (by > 18) & (by < 200) & (bx > 0); g, lk = np.polyfit(np.log(bx[m]), np.log(by[m]), 1); xs = np.r_[0.0, np.geomspace(1e-5, 1.0, 120)]
        ys = np.minimum(255.0, np.exp(lk) * xs ** g); curve = {'x': [xs.tolist()] * 3, 'y': [ys.tolist()] * 3, 'power': {'k': float(np.exp(lk)), 'g': float(g)}}
    rep = apply(curve, sim); err = np.abs(rep - photo).mean(2); curve['fit'] = {'interiorPixels': int(inside.sum()), 'meanAbsError': round(float(err[inside].mean()), 2), 'medianAbsError': round(float(np.median(err[inside])), 2), 'within10': round(float((err[inside] <= 10).mean()), 3), 'within25': round(float((err[inside] <= 25).mean()), 3)}
    json.dump(curve, open(sys.argv[6], 'w', encoding='utf-8'), indent=1); d = np.where(inside[..., None], rep, photo * 0.35); Image.fromarray(np.clip(np.concatenate([photo, d], 1), 0, 255).astype(np.uint8)).resize((1280, 360), Image.LANCZOS).save(sys.argv[7]); print('V4_FIT', curve['fit'])
elif MODE == 'comp':
    photo = np.asarray(Image.open(sys.argv[2]).convert('RGB'), float); simR, simV = lin(sys.argv[3]), lin(sys.argv[4]); SR, ibR, zbR = buffers(sys.argv[5], sys.argv[7]); SV, ibV, zbV = buffers(sys.argv[6], sys.argv[7]); curve = json.load(open(sys.argv[8], encoding='utf-8'))
    tR, tV = apply(curve, simR), apply(curve, simV); geo = np.abs(zbV - zbR) > 1e-7 * np.maximum(zbV, zbR) + 1e-9
    g = np.asarray(Image.fromarray((geo * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)), float) / 255.0                  # one pixel wider, so that the anti-aliased edge of a new part comes from the simulation too
    lR, lV = tR @ [0.2126, 0.7152, 0.0722], tV @ [0.2126, 0.7152, 0.0722]; shade = (np.abs(lV - lR) > 5.0) & (g < 0.5); shade = np.asarray(Image.fromarray((shade * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(3)), float) > 127
    ratio = np.clip((tV + 2.0) / (tR + 2.0), 0.0, 3.0); out = photo.copy(); out[shade] = (photo * ratio)[shade]; out = out * (1 - g[..., None]) + tV * g[..., None]
    FILL = [f for f in os.environ.get('TL26_FILL', '').split(',') if f]                     # revealed pixels of surfaces the fitted light does not explain (ground seen through a window, sunlit reveals): copied from the nearest unchanged capture pixel of the same surface, searching up, then sideways
    if FILL:
        key = lambda Sx, i: 'none' if i < 0 else str(Sx.part[i]).replace('SM_TL26_', '') + '/' + str(Sx.piece[i]); kV = np.vectorize(lambda i: key(SV, i))(ibV); kR = np.vectorize(lambda i: key(SR, i))(ibR)
        cls = np.array([[any(k_ == f or (f.endswith('*') and k_.startswith(f[:-1])) for f in FILL) for k_ in row] for row in kV]); dil = lambda m, k: np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(k)), bool)
        want = dil(geo & cls, 7) & cls & ~(geo & ~cls)                                            # the revealed pixels and the 3 px rim of capture pixels round them (they still carry the anti-aliased edge of what was removed)
        src = ~dil(geo, 11); nf = nm = 0                                                          # sources at least 5 px from any changed pixel
        for y, x in zip(*np.nonzero(want)):
            for d in range(1, 240):
                yy = y - d
                if yy < 0: break
                if src[yy, x] and kR[yy, x] == kV[y, x]: out[y, x] = photo[yy, x]; nf += 1; break
            else:
                y0, y1, x0, x1 = max(0, y - 40), min(H, y + 41), max(0, x - 60), min(W, x + 61); m = src[y0:y1, x0:x1] & (kR[y0:y1, x0:x1] == kV[y, x])
                if m.any(): out[y, x] = photo[y0:y1, x0:x1][m].mean(0); nm += 1                     # no source straight above: the mean of the same surface nearby (flat, no streaks)
        print('V4_FILL', int(want.sum()), 'pixels to fill,', nf, 'copied from straight above,', nm, 'from the local mean')
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(sys.argv[9]); print('V4_COMP', os.path.basename(sys.argv[9]), 'new-surface px', int(geo.sum()), 'shading-only px', int(shade.sum()))
else:
    curve = json.load(open(sys.argv[3], encoding='utf-8')); Image.fromarray(np.clip(apply(curve, lin(sys.argv[2])), 0, 255).astype(np.uint8)).save(sys.argv[4]); print('V4_TONE', os.path.basename(sys.argv[4]))
