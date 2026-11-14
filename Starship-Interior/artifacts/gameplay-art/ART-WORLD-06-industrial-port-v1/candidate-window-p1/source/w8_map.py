# ART-WORLD-06 candidate-window-p1 (Claude, MAIN496): UV0 of the open-window terminal on the frozen MAIN495 industrial atlas (no new texel).
# Every triangle of the open shell gets UV0 from the frozen industrial terminal, in this order:
#   A exact   - same three corners (and slot) as a triangle of the window-less terminal: its frozen UV0, corner for corner;
#   B inside  - lies in a face plane of the window-less terminal (within 2 cm along the normal) and inside that face: the face's own affine
#               UV map at the projected point, so the wall around the opening continues the frozen panels and seams exactly;
#   C donor   - new faces (opening reveals, frame boards, cut / hidden faces, split glass): placed 1:1 in centimetres (same texel density, no
#               stretch, nothing spanning the opening) inside a donor face of the same slot - structure: the terminal roof plating, dark: a
#               rib-free horizontal dark face - kept 45 cm away from the donor's edge trim. Glass keeps the shared MI_W04_GreyGlass (UV unused).
# A visible face that fits no donor is listed and the item stops (contract stop rule). Usage: python w8_map.py <work dir>
import sys, os, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w8_common as C
W = sys.argv[1]; os.makedirs(W, exist_ok=True)
assert C.sha(C.NEW) == C.NEW_SHA and C.sha(C.OLD) == C.OLD_SHA and C.sha(os.path.join(C.IND, 'SHA256SUMS.txt')) == C.IND_SUMS
N = C.load(C.NEW); O = C.load(C.OLD); I = C.load(C.IND_FBX); assert np.array_equal(O['V'], I['V']) and np.array_equal(O['corner'], I['corner']) and np.array_equal(O['slot'], I['slot'])
OU = I['uv'].reshape(-1, 3, 2); A = C.affine(O['P'], OU); on, od = C.plane(O['P']); OGRP = C.groups(O['P'], O['slot']); nn, nd = C.plane(N['P']); nt = len(N['P']); UV = np.zeros((nt, 3, 2)); how = [None] * nt; ref = [None] * nt
okey = {}
for j in range(len(O['P'])): okey.setdefault((int(O['slot'][j]), tuple(np.round(np.sort(O['P'][j], axis=0).ravel(), 2))), j)
for i in range(nt):
    k = (int(N['slot'][i]), tuple(np.round(np.sort(N['P'][i], axis=0).ravel(), 2)))
    if k in okey:
        j = okey[k]
        for a in range(3): UV[i, a] = OU[j][int(np.argmin(np.linalg.norm(O['P'][j] - N['P'][i][a], axis=1)))]
        how[i] = 'A exact'; ref[i] = int(j); continue
    cand = [j for j in range(len(O['P'])) if O['slot'][j] == N['slot'][i] and on[j] @ nn[i] > 0.9999 and abs(od[j] - nd[i]) <= 2.0]
    # one old face (coplanar connected group of the window-less terminal, = one UV island) must hold the centroid and all three corners;
    # its affine map is used for every corner (mixing neighbouring islands across a shared edge would tear the mapping)
    pts = [N['P'][i].mean(0)] + list(N['P'][i]); found = None
    for j in cand:
        qp = pts[0] - ((pts[0] - O['P'][j][0]) @ on[j]) * on[j]
        if not C.inside(O['P'][j], qp): continue
        grp = OGRP[j]; proj = [q - ((q - O['P'][j][0]) @ on[j]) * on[j] for q in pts]
        if all(any(C.inside(O['P'][k], q) for k in grp) for q in proj): found = (j, proj); break
    if found:
        j, proj = found
        for a in range(3): UV[i, a] = C.apply(A, j, proj[a + 1])
        how[i] = 'B inside (offset %.1f cm)' % abs(od[j] - nd[i]); ref[i] = int(j)# group the remaining triangles into planar connected faces (same slot)
rest = [i for i in range(nt) if how[i] is None]; par = {i: i for i in rest}
def root(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
for a in rest:
    for b in rest:
        if a < b and N['slot'][a] == N['slot'][b] and nn[a] @ nn[b] > 0.9999 and abs(nd[a] - nd[b]) < 0.01 and len({tuple(v) for v in np.round(N['P'][a], 2)} & {tuple(v) for v in np.round(N['P'][b], 2)}) >= 2: par[root(a)] = root(b)
groups = {}
for i in rest: groups.setdefault(root(i), []).append(i)
# donor faces: old coplanar groups of the industrial terminal, horizontal (+Z, roof plating / plain dark), largest per slot
def ogroups(slot, horizontal=True):
    """donor faces of the window-less industrial terminal: coplanar groups of one slot, axis-aligned, largest first, with their two in-plane axes"""
    seen = set(); G = []
    for j in range(len(O['P'])):
        if O['slot'][j] != slot or OGRP[j][0] in seen: continue
        nax = int(np.argmax(np.abs(on[j])))
        if abs(on[j][nax]) < 0.999 or (horizontal and not (nax == 2 and on[j][2] > 0)): continue
        js = OGRP[j]; seen.add(js[0]); P = O['P'][js].reshape(-1, 3); dax = [k for k in range(3) if k != nax]; ext = P.max(0) - P.min(0)
        G.append((float(ext[dax[0]] * ext[dax[1]]), nax, float(P[0][nax]), js, P.min(0), P.max(0), dax))
    return sorted(G, key=lambda g: -g[0])
DONOR = {0: ogroups(0), 1: ogroups(1), 2: ogroups(2, False)}; MARGIN = {0: 45.0, 1: 45.0, 2: 0.5}; FAIL = []; PLACED = {}; SCALE = {0: 1.0, 1: 1.0, 2: 0.125}     # glass: shared MI_W04_GreyGlass reads no texture -> hidden-face density
for g, tris in groups.items():
    slot = int(N['slot'][tris[0]]); n0 = nn[tris[0]]; ax = [k for k in range(3) if abs(n0[k]) < 0.5]; P = N['P'][tris].reshape(-1, 3); lo, hi = P.min(0), P.max(0); sc = SCALE[slot]; mg = MARGIN[slot]
    w = [(hi[ax[0]] - lo[ax[0]]) * sc, (hi[ax[1]] - lo[ax[1]]) * sc]; done = False
    for area, nax, d, js, dlo, dhi, dax in DONOR[slot]:
        for swap in (False, True):
            ww = w[::-1] if swap else w
            if dlo[dax[0]] + mg + ww[0] > dhi[dax[0]] - mg or dlo[dax[1]] + mg + ww[1] > dhi[dax[1]] - mg: continue
            x0, y0 = dlo[dax[0]] + mg, dlo[dax[1]] + mg
            def mp(p, swap=swap, x0=x0, y0=y0, sc=sc, nax=nax, d=d, dax=dax):
                q = np.zeros(3); q[nax] = d; q[dax[0]] = x0 + sc * (p[ax[1]] - lo[ax[1]] if swap else p[ax[0]] - lo[ax[0]]); q[dax[1]] = y0 + sc * (p[ax[0]] - lo[ax[0]] if swap else p[ax[1]] - lo[ax[1]]); return q
            corners = [mp(p) for i in tris for p in N['P'][i]]; hits = []
            for q in corners:
                h = next((j for j in js if C.inside(O['P'][j], q, 0.05)), None)
                if h is None: break
                hits.append(h)
            if len(hits) != len(corners): continue
            k = 0
            for i in tris:
                for a in range(3): UV[i, a] = C.apply(A, hits[k], corners[k]); k += 1
                how[i] = 'C donor'; ref[i] = int(js[0])
            PLACED[int(g)] = {'triangles': [int(t) for t in tris], 'slot': C.SLOTS[slot], 'sizeCm': [round(float(x / sc), 1) for x in w], 'normalRaw': np.round(n0, 3).tolist(), 'donorFace': int(js[0]), 'donorAxisNormal': 'xyz'[nax], 'scale': sc,
                              'donorRectRaw': [round(float(x0), 1), round(float(y0), 1), round(float(x0 + ww[0]), 1), round(float(y0 + ww[1]), 1)], 'swapped': swap}
            done = True; break
        if done: break
    if not done: FAIL.append({'triangles': [int(t) for t in tris], 'slot': C.SLOTS[slot], 'sizeCm': [round(float(x / sc), 1) for x in w]})
cm = lambda i: float(np.sqrt((np.linalg.norm(np.cross(N['P'][i][1] - N['P'][i][0], N['P'][i][2] - N['P'][i][0])) / 2) / max(abs(np.cross(UV[i][1] - UV[i][0], UV[i][2] - UV[i][0])) / 2 * 2048 * 2048, 1e-12)))
dens = {m: [round(min(cm(i) for i in range(nt) if how[i] and how[i].startswith(m)), 3), round(max(cm(i) for i in range(nt) if how[i] and how[i].startswith(m)), 3)] for m in ('A', 'B', 'C')}
np.save(os.path.join(W, 'uv0_window.npy'), UV.reshape(-1, 2))
REP = {'triangles': nt, 'byMethod': {m: sum(1 for h in how if h and h.startswith(m)) for m in ('A', 'B', 'C')}, 'unmapped': FAIL, 'cmPerTexel': dens, 'donorMarginCm': MARGIN, 'donorPlacements': PLACED,
       'perTriangle': [{'tri': i, 'slot': C.SLOTS[int(N['slot'][i])], 'method': how[i], 'oldTriangle': ref[i]} for i in range(nt)], 'uvRange': [UV.reshape(-1, 2).min(0).tolist(), UV.reshape(-1, 2).max(0).tolist()]}
C.jd(REP, os.path.join(W, 'map-report.json')); print('W8_MAP', REP['byMethod'], 'unmapped', len(FAIL), 'cm/texel', dens)
