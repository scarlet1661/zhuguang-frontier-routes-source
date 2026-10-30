# ART-GP-006-ROBOT P1 (Claude): numpy mesh checks shared by the model iteration and r006p1_check.py (read only, float64).
#   micro_faces: native drop rule |(P1-P2)x(P0-P2)|^2 < 1e-8 in UE cm float32, and faces >= 0.01 mm^2
#   coplanar:    triangle pairs in one plane (any orientation, normals within 1e-9, planes within 1e-4 cm) overlapping > 1 mm^2,
#                bucketed by plane so the cost stays linear (the flight checker's all-pairs matrix does not scale to 24k triangles)
#   uv_problems: UVs inside [0, 1], every triangle inside its island rectangle, texels covered by two triangles (strict inside test)
import numpy as np


def tris(facelen, faceidx):
    T, o = [], 0
    for n in facelen:
        f = faceidx[o:o + n]; o += n
        T += [(f[0], f[i], f[i + 1]) for i in range(1, n - 1)]
    return np.array(T, dtype=np.int64)


def corner_tris(facelen):
    """loop indices of the fan triangles (to pick per-corner data such as UVs)"""
    T, o = [], 0
    for n in facelen:
        T += [(o, o + i, o + i + 1) for i in range(1, n - 1)]; o += n
    return np.array(T, dtype=np.int64)


def micro_faces(V, T):
    v32 = V.astype(np.float32).astype(np.float64)
    p0, p1, p2 = v32[T[:, 0]], v32[T[:, 1]], v32[T[:, 2]]
    c2 = (np.cross(p1 - p2, p0 - p2) ** 2).sum(1); a = np.sqrt(c2) / 2 * 100.0
    return {'dropRule': int((c2 < 1e-8).sum()), 'below0.01mm2': int((a < 0.01).sum()), 'minAreaMm2': round(float(a.min()), 5) if len(a) else None}


def _clip(s, c):
    for i in range(3):
        a, q = c[i], c[(i + 1) % 3]; inp, s = s, []
        if not inp:
            break
        side = lambda p: (q[0] - a[0]) * (p[1] - a[1]) - (q[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, r = inp[j], inp[(j + 1) % len(inp)]; sp, sr = side(p), side(r)
            if sr >= 0:
                if sp < 0:
                    t = sp / (sp - sr); s.append((p[0] + t * (r[0] - p[0]), p[1] + t * (r[1] - p[1])))
                s.append(r)
            elif sp >= 0:
                t = sp / (sp - sr); s.append((p[0] + t * (r[0] - p[0]), p[1] + t * (r[1] - p[1])))
    return s


def coplanar(V, T, min_mm2=1.0, tag=None):
    P = V[T]; N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); L = np.linalg.norm(N, axis=1); ok = L > 1e-12
    N[ok] /= L[ok, None]
    sgn = np.where(np.abs(N[:, 0]) > 1e-9, np.sign(N[:, 0]), np.where(np.abs(N[:, 1]) > 1e-9, np.sign(N[:, 1]), np.sign(N[:, 2])))
    Nc = N * sgn[:, None]; d = (Nc * P[:, 0]).sum(1)
    key = np.round(Nc, 4)
    order = np.lexsort((d, key[:, 2], key[:, 1], key[:, 0]))
    hits = []
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and (key[order[j + 1]] == key[order[i]]).all():
            j += 1
        grp = order[i:j + 1]
        if len(grp) > 1:
            dd = d[grp]; o2 = np.argsort(dd); grp = grp[o2]; dd = dd[o2]
            lo = P[grp].min(1); hi = P[grp].max(1)
            for a in range(len(grp)):
                b = a + 1
                while b < len(grp) and dd[b] - dd[a] < 1e-4:
                    ia, ib = grp[a], grp[b]
                    if ok[ia] and ok[ib] and abs(float(N[ia] @ N[ib])) > 1 - 1e-9 and np.all(lo[a] <= hi[b] + 1e-9) and np.all(lo[b] <= hi[a] + 1e-9):
                        n = N[ia]; u = np.cross(n, [1.0, 0, 0] if abs(n[0]) < 0.9 else [0, 1.0, 0]); u /= np.linalg.norm(u); w = np.cross(n, u)
                        A_, B_ = [[(float(p @ u), float(p @ w)) for p in P[k]] for k in (ia, ib)]
                        A_, B_ = [t if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 0 else [t[0], t[2], t[1]] for t in (A_, B_)]
                        s = _clip(list(A_), B_)
                        ar = (.5 * abs(sum(s[k][0] * s[k - 1][1] - s[k - 1][0] * s[k][1] for k in range(len(s)))) if len(s) > 2 else 0.0) * 100.0
                        if ar > min_mm2:
                            hits.append([int(ia), int(ib), round(ar, 3)] + ([tag[ia], tag[ib]] if tag is not None else []))
                    b += 1
        i = j + 1
    return hits


def uv_problems(UVt, isl_of_tri, rects, size=2048):
    """UVt: (n, 3, 2) Blender UVs per triangle; rects[island] = (x0, y0, w, h, rot) in px (Blender v up). Returns counts and a coverage map."""
    pr = {'outsideUnit': int(((UVt < -1e-9) | (UVt > 1 + 1e-9)).any(axis=(1, 2)).sum()), 'outsideIsland': 0, 'overlapTexels': 0}
    px = UVt * size; cov = np.zeros((size, size), np.uint8); bad = []
    for k in range(len(px)):
        x0, y0, w, h, _ = rects[isl_of_tri[k]]; q = px[k]
        if q[:, 0].min() < x0 - 1e-3 or q[:, 0].max() > x0 + w + 1e-3 or q[:, 1].min() < y0 - 1e-3 or q[:, 1].max() > y0 + h + 1e-3:
            pr['outsideIsland'] += 1; bad.append(k)
        xa, xb = int(max(np.floor(q[:, 0].min()), 0)), int(min(np.ceil(q[:, 0].max()), size)); ya, yb = int(max(np.floor(q[:, 1].min()), 0)), int(min(np.ceil(q[:, 1].max()), size))
        if xb <= xa or yb <= ya:
            continue
        X, Y = np.meshgrid(np.arange(xa, xb) + 0.5, np.arange(ya, yb) + 0.5)
        (ax, ay), (bx, by), (cx, cy) = q
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        l1 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den; l2 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den; l3 = 1 - l1 - l2
        inside = (l1 > 1e-7) & (l2 > 1e-7) & (l3 > 1e-7)
        cov[ya:yb, xa:xb] += inside.astype(np.uint8)
    pr['overlapTexels'] = int((cov > 1).sum()); pr['coveredTexels'] = int((cov > 0).sum())
    return pr, cov, bad
