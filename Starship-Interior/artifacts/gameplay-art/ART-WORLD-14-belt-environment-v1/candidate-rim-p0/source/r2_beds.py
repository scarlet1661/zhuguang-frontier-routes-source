# ART-WORLD-14 candidate-rim-p0 (Claude, MAIN619): stage 2 of r2_build.py, the rock beds.
# A bed block works on one strip of the grid (between profile c, the upper chain A, and profile c + 1, the lower chain B) over a range of stations
# of chain A. At every station inside the block one cross edge of the strip (the shortest at that station) gets new vertices:
# (the upper chain of a strip is A or B: parameter 'upper'; below, A is the upper one)
#   cap > 0:  C = A + across * cap                         the lower lip of the bed's cap; it lies ON the old cross edge
#   always:   U = A + across * (cap + undercut) - n * depth   the inner end of the undercut, set back INTO the rock by depth
# The depth is given per station ('depthsM'), so a line of undercut runs on without a break and steps deeper and shallower block by block; the
# height of the undercut is fixed ('undercutM', a soffit) or follows the depth ('undercutPerDepth', a sloping underside for upright faces).
# so the section of the strip becomes  A - (C) - U - B : cap face (old surface), overhanging underside, set-back break face that returns to the old
# lower chain. The first and the last station of a block have no new vertex: the block closes there with oblique end faces. Chains A and B stay.
# No face lies outside the old surface (r3_check.py measures it), nothing is added in front of the old rock.
import math, json
import numpy as np
NC, NS = 71, 100
def strip_walk(TRI, c):
    """triangles of the strip between profiles c and c + 1 and their cross edges"""
    NG = NC * NS; tris = {}; rung = {}
    for f, t in enumerate(TRI):
        if max(t) >= NG: continue
        pc = [v % NC for v in t]
        if set(pc) != {c, c + 1}: continue
        tris[f] = t
        for q in range(3):
            a, b = t[q], t[(q + 1) % 3]
            if a % NC != b % NC: rung.setdefault((a, b) if a % NC == c else (b, a), []).append(f)
    return tris, rung
def principal(V, tris, rung, c, sa):
    """the shortest cross edge at station sa of chain A"""
    va = (sa % NS) * NC + c; cand = [(float(np.linalg.norm(np.array(V[a]) - np.array(V[b]))), a, b) for (a, b) in rung if a == va]; assert cand, (c, sa); L, a, b = min(cand); return (a, b), L
def walk(TRI, tris, rung, r0, r1):
    """triangles from cross edge r0 to cross edge r1 in the direction of rising stations; returns [(triangle, cross edge after it)]"""
    out = []; cur = r0; guard = 0
    while cur != r1:
        nxt = None
        for f in rung[cur]:
            w = [v for v in tris[f] if v not in cur][0]; a, b = cur
            if w % NC == a % NC and (w // NC - a // NC) % NS == 1: nxt = (f, (w, b))
            if w % NC == b % NC and (w // NC - b // NC) % NS == 1: nxt = (f, (a, w))
        assert nxt, ('walk stuck', cur); out.append(nxt); cur = nxt[1]; guard += 1; assert guard < 400
    return out
def ray_first(T0, o, d):
    e1 = T0[:, 1] - T0[:, 0]; e2 = T0[:, 2] - T0[:, 0]; p = np.cross(d, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0); tv = o - T0[:, 0]; u = (tv * p).sum(1) * inv; q = np.cross(tv, e1); v = (q @ d) * inv; t = (e2 * q).sum(1) * inv
    m = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6); return np.sort(t[m])
def jit(seed, k, amp):
    x = math.sin(seed * 12.9898 + k * 78.233) * 43758.5453; return 1.0 + amp * (2.0 * (x - math.floor(x)) - 1.0)
def table(R, TRI, VS, profiles, cam, project, SUN, trace):
    V = np.array(VS); fdep, fsh = trace['fdep'], trace['fsh']; RECT = {'left': [533, 130, 623, 177], 'right': [750, 113, 891, 186]}; P = V[np.array(TRI)]; fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ar = np.linalg.norm(fn, axis=1) / 2; fn = fn / np.linalg.norm(fn, axis=1)[:, None]
    sg = np.sign(np.einsum('ij,ij->i', fn[:len(R.FN)], R.FN)); sg = np.concatenate([sg, np.ones(len(fn) - len(sg))]); ref = np.sign(np.median(sg[np.abs(sg) > 0])); fn = fn * ref
    for c in profiles:
        tris, rung = strip_walk(TRI, c); print('strip', c, '(chain A = profile %d above/first, chain B = profile %d)' % (c, c + 1))
        for sa in range(NS):
            (a, b), L = principal(V, tris, rung, c, sa); PA, PB = V[a], V[b]; qa, _ = project(cam, PA); qb, _ = project(cam, PB); mid = (qa + qb) / 2
            if not any(x0 - 4 <= mid[0] <= x1 + 4 and y0 - 4 <= mid[1] <= y1 + 4 for x0, y0, x1, y1 in RECT.values()): continue
            fs = rung[(a, b)]; n = (fn[fs] * ar[fs][:, None]).sum(0); n /= np.linalg.norm(n); e = (PB - PA) / L; vw = cam['eye'] - (PA + PB) / 2; dist = np.linalg.norm(vw); vw /= dist; x, y = int(mid[0]), int(mid[1]); vis = abs(fdep[y, x] - dist) < 8
            print('  A%3d B%3d len %5.1f  A px (%4.0f,%4.0f) B px (%4.0f,%4.0f) %s %s n(%+.2f %+.2f %+.2f) sun %+.2f view %+.2f across.z %+.2f' % (sa, (b // NC), L, *qa, *qb, 'VIS' if vis else '---', 'shadow' if fsh[y, x] else 'lit   ', *n, n @ SUN, n @ vw, e[2]))
def apply(B, R, STRIPS, TRI, VS, MAT, SMO, KIND, NEWT):
    T0 = np.array(VS)[np.array(TRI)]                            # the solid of stage 1 (re-joined), before any bed: every undercut vertex must lie inside it
    rep = {'method': 'see the head of r2_beds.py', 'insideTest': 'every undercut vertex lies inside the re-joined solid (ray parity) with rock behind it', 'blocks': [], 'vertices': []}; nt0 = len(TRI); used = set()
    for bi, blk in enumerate(B['blocks']):
        c = blk['profile']; sa0, sa1 = blk['fromA'], blk['toA']; n_st = (sa1 - sa0) % NS; assert n_st >= 2, blk; V = np.array(VS); tris, rung = strip_walk(TRI, c)
        pr = [principal(V, tris, rung, c, sa0 + i) for i in range(n_st + 1)]; segs = [walk(TRI, tris, rung, pr[i][0], pr[i + 1][0]) for i in range(n_st)]
        P = V[np.array(TRI)]; fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ar = np.linalg.norm(fn, axis=1) / 2; fn = fn / np.linalg.norm(fn, axis=1)[:, None]; f0 = segs[0][0][0]
        # outward: the old triangles keep the sign of the source mesh; a re-joined triangle is wound like its strip
        sref = np.sign(np.cross(R.P[0, 1] - R.P[0, 0], R.P[0, 2] - R.P[0, 0]) @ R.FN[0]); fn = fn * sref
        rows = []; cap = blk.get('capM', 0.0); deps = blk['depthsM']; assert len(deps) == n_st - 1, (blk, n_st); seed = blk.get('seed', 7 * bi + 3)
        for i in range(n_st + 1):
            (a, b), L = pr[i]
            if i in (0, n_st): rows.append([a, b]); continue
            up = blk.get('upper', 'A'); PA, PB = (V[a], V[b]) if up == 'A' else (V[b], V[a]); e = (PB - PA) / L; fs = [f for f, _ in segs[i - 1][-2:]] + [f for f, _ in segs[i][:2]]; n = (fn[fs] * ar[fs][:, None]).sum(0); n /= np.linalg.norm(n); k = 1.0 if n_st > 2 else 1.0
            d_ = deps[i - 1] * jit(seed + 2, i, 0.08); t_ = cap * jit(seed, i, 0.18); u_ = (blk['undercutPerDepth'] * d_ if 'undercutPerDepth' in blk else blk['undercutM']) * jit(seed + 1, i, 0.10); sc = min(1.0, 0.62 * L / (t_ + u_)); t_ *= sc; u_ *= sc
            Up = PA + e * (t_ + u_) - n * d_; hits = ray_first(T0, PA + e * (t_ + u_) - n * 0.02, -n); behind = float(hits[0]) if len(hits) else 1e9; assert behind > d_ + blk.get('rockBehindAtLeastM', 12.0), ('thin rock', blk, i, behind)
            assert len(ray_first(T0, Up, np.array([0.3713, 0.5571, 0.7428]))) % 2 == 1, ('U outside the re-joined rock', blk, i)
            mid = []
            if cap > 0: VS.append(tuple(PA + e * t_)); mid.append(len(VS) - 1); rep['vertices'].append({'id': len(VS) - 1, 'block': bi, 'kind': 'capLip', 'onOldCrossEdge': [int(a), int(b)]})
            VS.append(tuple(Up)); mid.append(len(VS) - 1); rep['vertices'].append({'id': len(VS) - 1, 'block': bi, 'kind': 'undercut', 'capM': round(t_, 2), 'undercutM': round(u_, 2), 'depthM': round(d_, 2), 'rockBehindM': round(behind, 1)}); rows.append([a] + (mid if up == 'A' else mid[::-1]) + [b])
        newf = 0; oldf = 0
        for i in range(n_st):
            Lc, Rc = rows[i], rows[i + 1]; old = [f for f, _ in segs[i]]; assert not (set(old) & used); used |= set(old); bottom = [Lc[-1]] + [r[1] for _, r in segs[i] if r[1] != Lc[-1]]; bottom = [v for k_, v in enumerate(bottom) if k_ == 0 or v != bottom[k_ - 1]]; assert bottom[-1] == Rc[-1] and Rc[0] != Lc[0], (blk, i)
            faces = []
            if len(Lc) == 2 and len(Rc) > 2:                    # block start: the lower chain is a cone from the set-back vertex U; the old cross edge closes the end
                ap = Lc[0]; Ur = Rc[-2]; up = Rc[-2:0:-1] + [Rc[0]]
                faces = [(Ur, bottom[k_], bottom[k_ + 1]) for k_ in range(len(bottom) - 1)] + [(ap, bottom[0], Ur)] + [(ap, up[k_], up[k_ + 1]) for k_ in range(len(up) - 1)]
            elif len(Lc) > 2 and len(Rc) == 2:                  # block end: the same, mirrored
                ap = Rc[0]; Ul = Lc[-2]; up = Lc[:-1]
                faces = [(ap, up[k_], up[k_ + 1]) for k_ in range(len(up) - 1)] + [(Ul, bottom[k_], bottom[k_ + 1]) for k_ in range(len(bottom) - 1)] + [(Ul, bottom[-1], ap)]
            else:
                for r in range(len(Lc) - 2): faces += [(Lc[r], Lc[r + 1], Rc[r + 1]), (Lc[r], Rc[r + 1], Rc[r])]
                Ul, Ur = Lc[-2], Rc[-2]; faces += [(Ul, bottom[k_], bottom[k_ + 1]) for k_ in range(len(bottom) - 1)] + [(Ul, bottom[-1], Ur)]
            # loop orientation runs A_i -> down -> along B -> up -> A_i+1 (-> A_i); the old triangles tell whether that is the stored winding
            de = {(TRI[f][q], TRI[f][(q + 1) % 3]) for f in old for q in range(3)}; keep = (Rc[0], Lc[0]) in de; assert keep or (Lc[0], Rc[0]) in de
            if not keep: faces = [(t[0], t[2], t[1]) for t in faces]
            assert len(faces) >= len(old)
            for k_, t in enumerate(faces):
                t = tuple(int(v) for v in t)
                if k_ < len(old): TRI[old[k_]] = t; KIND[old[k_]] = 'bed'; NEWT.pop(old[k_], None)
                else: TRI.append(t); MAT.append(MAT[old[0]]); SMO.append(SMO[old[0]]); KIND[len(TRI) - 1] = 'bed'
            newf += len(faces); oldf += len(old)
        rep['blocks'].append({**blk, 'index': bi, 'stationsOfChainA': [int(sa0 % NS), int(sa1 % NS)], 'oldTrianglesReplaced': oldf, 'trianglesNow': newf})
    rep['trianglesAppended'] = len(TRI) - nt0; rep['verticesAdded'] = len(rep['vertices']); return rep
