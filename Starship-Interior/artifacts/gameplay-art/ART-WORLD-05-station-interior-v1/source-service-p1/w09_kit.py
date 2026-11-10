# ART-WORLD-05 candidate-service-p1 (Claude, MAIN432): small geometry kit, numpy only.
# Design coordinates are Unreal centimetres (piece-local, or site-local with a pivot). Every primitive is convex and closed; its triangles are wound so that
# they face outwards in the raw FBX frame (raw = (UE.y, UE.x, UE.z), the convention of the accepted station pieces).
# UV0, 400 cm per UV unit (the density the frozen pieces already have):
#   'fit'     per primitive. v runs along Z where Z lies in the face, otherwise along the shorter horizontal extent of the primitive; v starts 0.003 above
#             a course line of the panel sheet, so a part up to 97 cm high carries no horizontal panel seam. u starts at the primitive's low end, or at the
#             piece anchor for that axis, so the 2 m seams of long parts fall on the modelled joints.
#   'legacy'  the frozen 4 m box projection of staging-p0 (raw coordinates relative to the pivot); used for primitives that are kept as they were.
import numpy as np

BOXQ = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
V0 = 0.753


def prof(p0, p1, q0, q1, c=0.0, corners=('ll', 'hl', 'hh', 'lh')):
    """rectangle p0..p1 x q0..q1 as a cyclic polygon; the named corners (p low/high, q low/high) are cut by c"""
    out = []
    for key, (p, q), (dp, dq) in (('ll', (p0, q0), (1, 1)), ('hl', (p1, q0), (-1, 1)), ('hh', (p1, q1), (-1, -1)), ('lh', (p0, q1), (1, -1))):
        if c > 0 and key in corners:
            a, b = (p, q + dq * c), (p + dp * c, q)
            out += [a, b] if key in ('ll', 'hh') else [b, a]
        else: out.append((p, q))
    return out


class Part:
    def __init__(self, name, slots, pivot=(0, 0, 0), anchor=None):
        self.name, self.slots, self.pivot, self.anchor = name, list(slots), np.asarray(pivot, float), dict(anchor or {}); self.prims = []

    def convex(self, pts, polys, slot, uv='fit', label=''):
        V = np.asarray(pts, float); c = V.mean(0); F = []
        for poly in polys:
            for k in range(1, len(poly) - 1):
                a, b, d = poly[0], poly[k], poly[k + 1]; n = np.cross(V[b] - V[a], V[d] - V[a]); assert np.linalg.norm(n) > 1e-9, (self.name, label, 'flat triangle')
                if np.dot(n, V[[a, b, d]].mean(0) - c) > 0: b, d = d, b            # inwards in UE numbers = outwards after the x / y swap of the raw frame
                F.append((a, b, d))
        self.prims.append({'V': V, 'F': np.array(F, int), 'slot': self.slots.index(slot), 'uv': uv, 'label': label})

    def box(self, lo, hi, slot, uv='fit', label=''):
        lo, hi = np.asarray(lo, float), np.asarray(hi, float); assert (hi > lo).all(), (self.name, label, lo, hi)
        self.convex([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], BOXQ, slot, uv, label)

    def cbox(self, lo, hi, c, slot, label=''):
        """box with all twelve edges cut by c"""
        lo, hi = np.asarray(lo, float), np.asarray(hi, float); m, h = (lo + hi) / 2, (hi - lo) / 2; assert (h > c).all(), (self.name, label)
        sg = [(a, b, d) for a in (1, -1) for b in (1, -1) for d in (1, -1)]; idx = {}; pts = []
        for ax in range(3):
            for s in sg: idx[(ax, s)] = len(pts); pts.append([m[i] + s[i] * (h[i] if i == ax else h[i] - c) for i in range(3)])
        polys = []
        for ax in range(3):
            o = [i for i in range(3) if i != ax]
            for sa in (1, -1):
                ring = []
                for s1, s2 in ((1, 1), (1, -1), (-1, -1), (-1, 1)): s = [0, 0, 0]; s[ax] = sa; s[o[0]] = s1; s[o[1]] = s2; ring.append(idx[(ax, tuple(s))])
                polys.append(ring)
        for a in range(3):
            for b in range(a + 1, 3):
                t = 3 - a - b
                for sa in (1, -1):
                    for sb in (1, -1):
                        def k(ax, st): s = [0, 0, 0]; s[a] = sa; s[b] = sb; s[t] = st; return idx[(ax, tuple(s))]
                        polys.append([k(a, 1), k(a, -1), k(b, -1), k(b, 1)])
        for s in sg: polys.append([idx[(0, s)], idx[(1, s)], idx[(2, s)]])
        self.convex(pts, polys, slot, 'fit', label)

    def ext(self, profile, axis, a0, a1, slot, label=''):
        """convex profile (cyclic, in the two other axes in increasing axis order) pushed from a0 to a1 along `axis`"""
        o = [i for i in range(3) if i != axis]; n = len(profile); pts = []
        for t in (a0, a1):
            for p, q in profile: v = [0.0, 0.0, 0.0]; v[axis] = t; v[o[0]] = p; v[o[1]] = q; pts.append(v)
        self.convex(pts, [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [list(range(n)), list(range(n, 2 * n))], slot, 'fit', label)

    # ---- results
    def arrays(self):
        """raw FBX frame, centimetres relative to the pivot: V (n,3), F (m,3), slot index (m,), UV per corner (m,3,2), primitive index (m,)"""
        Vs, Fs, Ss, UVs, Ps = [], [], [], [], []; n = 0
        for k, pr in enumerate(self.prims):
            V, F = pr['V'], pr['F']; T = V[F]; raw = (V - self.pivot)[:, [1, 0, 2]]
            if pr['uv'] == 'legacy':
                R = raw[F]; nn = np.cross(R[:, 1] - R[:, 0], R[:, 2] - R[:, 0]); ax = np.abs(nn).argmax(1)
                uv = np.where((ax == 0)[:, None, None], R[:, :, [1, 2]], np.where((ax == 1)[:, None, None], R[:, :, [0, 2]], R[:, :, [0, 1]])) / 400.0
            else:
                lo, e = V.min(0), V.max(0) - V.min(0); nn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); d = np.abs(nn).argmax(1); uv = np.zeros((len(F), 3, 2))
                for i in range(len(F)):
                    ab = [j for j in range(3) if j != d[i]]; va = 2 if 2 in ab else (1 if e[0] >= e[1] else 0); ua = ab[0] if ab[1] == va else ab[1]
                    uv[i, :, 0] = (T[i, :, ua] - self.anchor.get(ua, lo[ua])) / 400.0; uv[i, :, 1] = V0 + (T[i, :, va] - lo[va]) / 400.0
            Vs.append(raw); Fs.append(F + n); Ss.append(np.full(len(F), pr['slot'])); UVs.append(uv); Ps.append(np.full(len(F), k)); n += len(V)
        return np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ss), np.concatenate(UVs), np.concatenate(Ps)

    def local_ue(self):
        V, F, S, UV, PI = self.arrays(); return V[:, [1, 0, 2]][F]                    # (m,3,3) piece-local UE cm
