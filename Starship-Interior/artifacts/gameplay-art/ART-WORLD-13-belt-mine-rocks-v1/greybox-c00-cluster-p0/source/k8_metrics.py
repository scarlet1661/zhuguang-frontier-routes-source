# ART-WORLD-13 greybox-c00-cluster-p0 (Claude): measurements for engineering re-verification and the native-size read.
#  per instance: transform offset (none: rows unchanged), triangles, volume removed, max / mean retreat of the new surface inside the installed
#   query (cut faces sampled on a grid; the query is the installed display shape: Placed <kind> for the shared rows, SM_C00Notch_Query for C00),
#   pixels in this frame where the query is now in front of what is drawn (invisible margin), cut-face pixels and contrast;
#  C00 notch: source triangles within 80 m of the notch kept verbatim; the four MAIN713 manual cases: clearance of every changed triangle from the
#   swept hull segments; route: minimum distance of each instance from the approach camera polyline before / after;
#  frame: pixels changed outside the cluster window, black pixels in the slab / wedge gap, rock-mask IoU with the selected placement.
# Usage: python k8_metrics.py <survey.json> <cut dir> <views dir> <before tag> <after tag> <placement png> <out json>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
SVJ, CUT, VW, TB, TA, PLC, OUTJ = sys.argv[1:8]
S = json.load(open(SVJ, encoding='utf-8')); E = np.array(S['camera']['eyeCm']) / 100.0
def ptri(P, T):
    """distance from points P (n,3) to triangles T (m,3,3): min over triangles (chunked)"""
    out = np.full(len(P), np.inf); A, B, C = T[:, 0], T[:, 1], T[:, 2]
    for s in range(0, len(P), 256):
        p = P[s:s + 256, None, :]; ab, ac, ap = B - A, C - A, p - A
        d1, d2 = (ab * ap).sum(-1), (ac * ap).sum(-1); bp = p - B; d3, d4 = (ab * bp).sum(-1), (ac * bp).sum(-1); cp = p - C; d5, d6 = (ab * cp).sum(-1), (ac * cp).sum(-1)
        va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
        den = np.where(np.abs(va + vb + vc) < 1e-18, 1e-18, va + vb + vc); v = vb / den; w = vc / den
        q = A + v[..., None] * ab + w[..., None] * ac                                    # interior projection
        cand = [q]
        for X, Y in ((A, B), (B, C), (C, A)):
            e = Y - X; t = np.clip(((p - X) * e).sum(-1) / np.maximum((e * e).sum(-1), 1e-18), 0, 1); cand.append(X + t[..., None] * e)
        inside = (va >= 0) & (vb >= 0) & (vc >= 0)
        dd = [np.where(inside, np.linalg.norm(p - cand[0], axis=-1), np.inf)] + [np.linalg.norm(p - c, axis=-1) for c in cand[1:]]
        out[s:s + 256] = np.min(np.stack(dd), axis=0).min(1)
    return out
def vol(V, F): return float(np.einsum('ij,ij->i', V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6)
def segdist(P, a, b):
    e = b - a; t = np.clip(((P - a) @ e) / (e @ e), 0, 1); return np.linalg.norm(P - (a + t[:, None] * e), axis=1)
G = np.array([(i / 10, j / 10) for i in range(11) for j in range(11 - i)])
bufB = np.load(os.path.join(VW, TB + '_buf.npz')); bufA = np.load(os.path.join(VW, TA + '_buf.npz')); names = json.loads(str(bufB['names']))
def down_owner(buf):
    o = buf['oid'].reshape(720, 2, 1280, 2); return o[:, 0, :, 0]
oB, oA = bufB['oid'], bufA['oid']; dB, dA = bufB['depth'], bufA['depth']; lA = bufA['lab']; gA = bufA['grey']
route = [np.array(v) / 100 for k, v in sorted(S['route'].items(), key=lambda kv: -kv[1][0])]   # approach-far -> approach-near -> berth
pas = S['passage']; hull = np.array(pas['hullHalfCm']) / 100; hdiag = float(np.linalg.norm(hull))
res = {'instances': {}, 'notch': {}, 'passage': {}, 'route': {}, 'frame': {}}
for iid in S['instances']:
    z = np.load(os.path.join(CUT, iid + '.npz')); V, F, L, W0, T0 = z['V'], z['F'], z['LAB'], z['W0'], z['T0']
    k = names.index(iid); cutT = V[F[L > 0]]
    smp = np.concatenate([t[0] + G[:, :1] * (t[1] - t[0]) + G[:, 1:] * (t[2] - t[0]) for t in cutT]) if len(cutT) else np.zeros((0, 3))
    ret = ptri(smp, W0[T0]) if len(smp) else np.zeros(1)
    vb, va = abs(vol(W0, T0)), abs(vol(V, F))
    # pixels (2x2 supersampled) where this instance was drawn before and the new picture shows something farther or sky: query in front = invisible margin
    inv = (oB == k) & ((oA != k) & ((dA < 0) | (dA > dB + 1.0)))
    # engineering fit.json terms (query = installed display shape here): display missing (open sky where the query still is) and query in front
    # of the drawn surface by > 1 m (own deeper surface or another, farther object)
    was = oB == k; miss = was & (dA < 0); prot = was & (dA >= 0) & (dA > dB + 1.0)
    protOwn = prot & (oA == k); protOther = prot & (oA != k)                 # own cut face drawn deeper / a farther rock now visible
    protM = float((dA[protOwn] - dB[protOwn]).max()) if protOwn.any() else 0.0
    cutpx = (oA == k) & (lA > 0); cuts = []
    for c in range(1, int(L.max()) + 1 if len(L) else 1):
        m = (oA == k) & (lA == c)
        if not m.any(): cuts.append(dict(cut=c, px=0)); continue
        ring = np.zeros_like(m)
        for dy in range(-6, 7, 2):
            for dx in range(-6, 7, 2): ring |= np.roll(np.roll(m, dy, 0), dx, 1)
        nb = ring & (oA == k) & (lA != c)
        cuts.append(dict(cut=c, px=round(int(m.sum()) / 4, 1), meanGrey=round(float(gA[m].mean()), 1), neighbourGrey=round(float(gA[nb].mean()), 1) if nb.any() else None,
                         contrast=round(float(abs(gA[m].mean() - gA[nb].mean())), 1) if nb.any() else None))
    rd = [min(float(np.min(segdist(V, a, b))) for a, b in zip(route[:-1], route[1:])), min(float(np.min(segdist(W0, a, b))) for a, b in zip(route[:-1], route[1:]))]
    res['instances'][iid] = dict(transformOffset='none (row location, axes and scale unchanged)', trianglesBefore=int(len(T0)), trianglesAfter=int(len(F)),
                                 volumeBeforeM3=round(vb), volumeAfterM3=round(va), removedShare=round(1 - va / vb, 3),
                                 maxRetreatInsideQueryM=round(float(ret.max()), 2), meanRetreatOnCutFacesM=round(float(ret.mean()), 2),
                                 visiblePxBefore=round(int((oB == k).sum()) / 4, 1), visiblePxAfter=round(int((oA == k).sum()) / 4, 1),
                                 invisibleMarginPxInFrame=round(int(inv.sum()) / 4, 1), missingDisplayPx=round(int(miss.sum()) / 4, 1),
                                 pixelsQueryProtrudesOver1m=dict(ownCutFaceDeeper=round(int(protOwn.sum()) / 4, 1), fartherRockNowVisible=round(int(protOther.sum()) / 4, 1)),
                                 maxQueryProtrudesOverOwnSurfaceInViewM=round(protM, 2), cutFaces=cuts, routeMinDistanceM={'after': round(rd[0], 1), 'before': round(rd[1], 1)})
    if iid == 'C00':
        # the published notch: its 82 break triangles (notch FBX triangles absent from the RockMain source) kept vertex for vertex, and the surface
        # around the notch's deepest point unchanged (grid samples of the old surface vs the new surface)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import k8_attr as KA
        row = S['instances']['C00']['row']; AX = np.array([row[q + 'AxisUe'] for q in 'xyz']); sm = KA.unpack(S['instances']['C00']['sourceFbx'])
        Ws = (np.array(row['locationUeCm']) + sm['vertices'][:, [1, 0, 2]] * row['scale'] @ AX) / 100
        key = lambda P: tuple(np.round(P, 4).ravel())
        def keys(Vv, Ff):
            out = set()
            for t in Ff:
                P = Vv[t]
                for Q in (P, P[[0, 2, 1]]): out.update({key(Q), key(Q[[1, 2, 0]]), key(Q[[2, 0, 1]])})   # any rotation, either winding
            return out
        srcset, have = keys(Ws, sm['indices']), keys(V, F)
        brk = [i for i in range(len(T0)) if key(W0[T0[i]]) not in srcset]
        deep = np.array([-1186.05, 691.13, 435.11]); Pn = np.concatenate([W0[t][0] + G[:, :1] * (W0[t][1] - W0[t][0]) + G[:, 1:] * (W0[t][2] - W0[t][0]) for t in T0])
        rr = np.linalg.norm(Pn - deep, axis=1); chg = {}
        for R in (40, 55, 60):
            m = rr < R; chg[str(R)] = round(float(ptri(Pn[m], V[F]).max()) * 1000, 3)
        cc = json.load(open(os.path.join(os.path.dirname(PLC), 'contact-constraints.json'), encoding='utf-8-sig'))['cases']
        firstContact = {c: all(key(np.array(t) / 100.0) in have for t in v['triangleVerticesSiteCm']) for c, v in cc.items() if v['triangleVerticesSiteCm']}
        res['notch'] = dict(breakTriangles=len(brk), breakTrianglesKeptVerbatim=sum(1 for i in brk if key(W0[T0[i]]) in have),
                            firstContactTrianglesKeptVerbatim=firstContact,
                            maxSurfaceChangeMmWithinRadiusM=chg, minDistanceOfCutFacesToNotchDeepestPointM=round(float(np.min(np.linalg.norm(smp - deep, axis=1))), 1),
                            deepestPointSiteM=deep.tolist())
    # passage: clearance of every new (cut) surface point from the four swept centre segments, minus the hull half diagonal
    for case, c in pas['cases'].items():
        a, b = np.array(c['a']) / 100, np.array(c['b']) / 100
        dmin = float(segdist(smp, a, b).min()) if len(smp) else float('inf')
        res['passage'].setdefault(case, {})[iid] = round(dmin - hdiag, 1)
# frame metrics at 1x (owner of the top-left subsample)
def lum(p): return np.asarray(Image.open(p).convert('RGB'), float) @ [0.2126, 0.7152, 0.0722]
pl = lum(PLC) > 14
win = np.zeros((720, 1280), bool); win[0:200, 240:480] = True
ob1, oa1 = oB[::2, ::2], oA[::2, ::2]
rb, ra = ob1 >= 0, oa1 >= 0
# the two see-through gaps of the selected layout in columns 290-315 (engineering gap-ownership.json): interior black runs of the placement,
# bounded by rock above and below within rows 40-170; first run = upper gap (slab / main rock), second = lower gap (main rock / wedge)
gaps = {'upper': np.zeros((720, 1280), bool), 'lower': np.zeros((720, 1280), bool)}
for x in range(290, 316):
    col = pl[40:170, x]; runs = []; y = 0
    while y < len(col):
        if not col[y]:
            s0 = y
            while y < len(col) and not col[y]: y += 1
            if s0 > 0 and y < len(col): runs.append((s0 + 40, y + 40))
        else: y += 1
    for name, r in zip(('upper', 'lower'), runs[:2]): gaps[name][r[0]:r[1], x] = True
def own(o, m):
    from collections import Counter
    c = Counter(names[i] if i >= 0 else 'sky' for i in o[m]); return dict(c.most_common())
res['gaps'] = {g: dict(placementPx=int(m.sum()), before=own(ob1, m), after=own(oa1, m)) for g, m in gaps.items()}
res['frame'] = dict(changedPxOutsideWindow=int(((ob1 != oa1) & ~win).sum()),
                    gapBlackPx={'box': [263, 85, 300, 117], 'before': int((~rb[85:117, 263:300]).sum()), 'after': int((~ra[85:117, 263:300]).sum()), 'of': 37 * 32},
                    rockIoUWithPlacementInWindow={'before': round(float((rb & pl & win).sum() / ((rb | pl) & win).sum()), 3), 'after': round(float((ra & pl & win).sum() / ((ra | pl) & win).sum()), 3)},
                    placementRockNotDrawnAfterPx=int((pl & ~ra & win).sum()), drawnNotInPlacementAfterPx=int((ra & ~pl & win).sum()))
json.dump(res, open(OUTJ, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for k, v in res['instances'].items(): print(k, {x: v[x] for x in ('removedShare', 'maxRetreatInsideQueryM', 'visiblePxBefore', 'visiblePxAfter', 'invisibleMarginPxInFrame', 'routeMinDistanceM')}, [(c['cut'], c['px'], c.get('meanGrey'), c.get('contrast')) for c in v['cutFaces']])
print('notch', res['notch']); print('passage', res['passage']); print('frame', res['frame'])
