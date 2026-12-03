# TL26 three-group refinement study (Claude): where a standing player sees each target best, before any design.
# Targets (cumulative P0 boxes): wardrobe (Interior_Crew, rest cabin starboard), lab_desk (+ lab_desk_screen, Interior_Sample, against the lab aft wall), lab_stool (Interior_Sample,
# in front of analysis_bench). Sample points on every face of the target pieces (6 cm grid, lifted 0.05), seen at cos >= 0.2, first hit from the eye; glass and door leaves
# left out (doors open, glass transparent).
# Eyes: every 10 cm along the routes that pass the room (R3_rest_to_watch for the wardrobe, R1_analyst + R1_prep_operator inside the lab for desk / stool), eye z = eyeStanding,
# plus the existing author cameras in the same room (kept verbatim: eye, target, hfov). Route eyes look at the target centre, hfov 70, 16:9.
# Usage: python -B wd_cams.py <pieces.npz> <staging-p0 layout.json> <out json>
import sys, os, json
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
NPZ, P0L, OUT = sys.argv[1:4]; L0 = json.load(open(P0L, encoding='utf-8')); EYE = float(L0['eyeStanding'])
P = B.Pieces(NPZ); PART = P.part.astype(str); PCE = P.piece.astype(str)
keep = ~np.isin(PART, ['SM_TL26_Glass']) & ~np.char.startswith(PART, 'SM_TL26_Door'); T, own = P.tris(keep); PC = PCE[own]
def grid_face(f, step=6.0):
    Q = P.pts[P.off[f]:P.off[f + 1]]; nv = np.zeros(3)
    for i in range(len(Q)): nv += np.cross(Q[i], Q[(i + 1) % len(Q)])
    nv /= np.linalg.norm(nv); out = []
    for k in range(1, len(Q) - 1):
        a, b, c = Q[0], Q[k], Q[k + 1]; mm = max(2, int(max(np.linalg.norm(b - a), np.linalg.norm(c - a)) / step) + 1)
        for i in range(mm + 1):
            for j in range(mm + 1 - i):
                u, v = (i + 1 / 3) / (mm + 1), (j + 1 / 3) / (mm + 1)
                if u + v < 1: out.append(a + u * (b - a) + v * (c - a))
    return np.array(out), np.tile(nv, (len(out), 1))
def first_hits(e, Q, TT):
    e1 = TT[:, 1] - TT[:, 0]; e2 = TT[:, 2] - TT[:, 0]; D = Q - e; L = np.linalg.norm(D, axis=1); D = D / L[:, None]; out = np.full(len(Q), -1); tmin = np.full(len(Q), np.inf); tv = e - TT[:, 0]; qv = np.cross(tv, e1)
    for c in range(0, len(Q), 64):
        d = D[c:c + 64]; pv = np.cross(d[:, None, :], e2[None]); det = (e1[None] * pv).sum(2); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        u = (tv[None] * pv).sum(2) * inv; v = (d @ qv.T) * inv; t = (e2 * qv).sum(1)[None] * inv
        hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-4); tt = np.where(hit, t, np.inf); k = tt.argmin(1)
        out[c:c + 64] = np.where(np.isfinite(tt[np.arange(len(d)), k]), k, -1); tmin[c:c + 64] = tt[np.arange(len(d)), k]
    return out, tmin, L
TGTS = {'wardrobe': {'pieces': ['wardrobe'], 'room': ([-200, -470, -15], [175, -60, 300]), 'routes': ['R3_rest_to_watch'], 'xr': (-196, 167.5)},
        'lab_desk': {'pieces': ['lab_desk', 'lab_desk_screen'], 'room': ([-10, 110, -15], [400, 580, 360]), 'routes': ['R1_analyst', 'R1_prep_operator'], 'xr': (-5, 396)},
        'lab_stool': {'pieces': ['lab_stool'], 'room': ([-10, 110, -15], [400, 580, 360]), 'routes': ['R1_analyst', 'R1_prep_operator'], 'xr': (-5, 396)}}
EXIST = [('LAB_bench_wide (candidate-p1-lab-instruments)', [69, 459, 161], [360, 216, 108], 83), ('LAB_operator (candidate-p1-lab-instruments)', [286, 262, 162], [366, 262, 103], 76),
         ('B3_09_bench_standing (candidate-b3-g3-read-and-archive)', [300, 245, 162], [361, 245, 98], 76), ('M1_archive_turn (candidate-archive-cassette-faces-b)', [296, 196, 162], [270, 500, 118], 60),
         ('B2_03_pass_lab (candidate-b2-g1-sample-path)', [296, 215, 162], [392, 158, 98], 76), ('archive_near (candidate-archive-cassette-faces-b)', [265, 420, 162], [262, 500, 122], 70),
         ('r3_stand (candidate-rest-cabin-bunks-a)', [110, -270, 162], [-30, -400, 92], 83), ('wash full (candidate-rest-wash-cell-b)', [110, -270, 162], [-125, -140, 75], 70)]
RES = {}
for name, tg in TGTS.items():
    lo, hi = np.array(tg['room'], float), np.array(tg['room'][1], float); lo = np.array(tg['room'][0], float)
    m = np.all(T.max(1) >= lo, 1) & np.all(T.min(1) <= hi, 1); TT, pcT = T[m], PC[m]
    FF = np.flatnonzero(np.isin(PCE, tg['pieces'])); S = [grid_face(f) for f in FF]; Q0 = np.vstack([s[0] for s in S]); N = np.vstack([s[1] for s in S]); Q = Q0 + 0.05 * N
    ALLP = np.vstack([P.pts[P.off[f]:P.off[f + 1]] for f in FF]); C = (ALLP.min(0) + ALLP.max(0)) / 2
    def rate(e, tgt, hfov):
        f = np.array(tgt, float) - e; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f); th = np.tan(np.radians(hfov) / 2); tv = th * 9 / 16
        V = Q - e; zc = V @ f; Ln = np.linalg.norm(V, axis=1); cs = -(V * N).sum(1) / Ln
        with np.errstate(divide='ignore', invalid='ignore'): xc = (V @ r) / zc / th; yc = (V @ u) / zc / tv
        facing = (zc > 0) & (cs >= 0.2); inf = facing & (np.abs(xc) <= 1) & (np.abs(yc) <= 1); idx = np.flatnonzero(inf); vis = 0; occ = {}
        if len(idx):
            k, tm, L = first_hits(e, Q[idx], TT); okv = (k < 0) | (tm >= L - 0.1); vis = int(okv.sum())
            for kk in k[~okv]: occ[pcT[kk]] = occ.get(pcT[kk], 0) + 1
        a = {'facing': int(facing.sum()), 'inFrameFacing': int(inf.sum()), 'visible': vis, 'shareOfAll': round(vis / len(Q), 3), 'shareOfFacing': round(vis / max(1, facing.sum()), 3), 'occluders': dict(sorted(occ.items(), key=lambda z: -z[1])[:4])}
        V = ALLP - e; zc = V @ f
        if np.all(zc > 0):
            px = np.c_[640 + 640 * (V @ r) / zc / th, 360 - 360 * (V @ u) / zc / tv]; a['bboxPx'] = [round(float(v), 1) for v in (px[:, 0].min(), px[:, 1].min(), px[:, 0].max(), px[:, 1].max())]
            a['inFrame'] = bool(px[:, 0].min() >= 0 and px[:, 0].max() <= 1280 and px[:, 1].min() >= 0 and px[:, 1].max() <= 720)
        h = np.linalg.norm((C - e)[:2]); a['horizontalDistanceCm'] = round(float(h), 1); return a
    eyes = []
    for rn in tg['routes']:
        R = np.array([p[:2] for p in L0['routes'][rn]['points']], float)
        for a, b in zip(R, R[1:]):
            k = max(2, int(np.linalg.norm(b - a) / 10.0) + 1)
            for t in np.linspace(0, 1, k):
                p = a + (b - a) * t
                if tg['xr'][0] + 20 <= p[0] <= tg['xr'][1] - 2 and (p[1] > 110 if name != 'wardrobe' else True): eyes.append((rn, round(float(p[0]), 1), round(float(p[1]), 1)))
    seen = set(); eyes = [p for p in eyes if not (p[1:] in seen or seen.add(p[1:]))]
    out = []
    for rn, x, y in eyes:
        e = np.array([x, y, EYE]); a = {'route': rn, 'eye': [x, y, EYE], 'target': C.round(1).tolist(), 'hfov': 70.0}; a.update(rate(e, C, 70.0)); out.append(a)
    ex = []
    for nm, e, t, hf in EXIST:
        if lo[0] <= e[0] <= hi[0] and lo[1] <= e[1] <= hi[1]: a = {'camera': nm, 'eye': e, 'target': t, 'hfov': hf}; a.update(rate(np.array(e, float), t, hf)); ex.append(a)
    best = sorted(out, key=lambda a: -a['shareOfAll'])[:6]
    RES[name] = {'centre': C.round(1).tolist(), 'samples': len(Q), 'routeEyes': out, 'existing': ex}
    print('==', name, 'samples', len(Q), 'centre', C.round(1).tolist())
    for a in best: print('  route', a['route'], a['eye'][:2], a['shareOfAll'], a['shareOfFacing'], a.get('bboxPx'), a.get('inFrame'), a['horizontalDistanceCm'], a['occluders'])
    for a in ex: print('  exist', a['camera'], a['shareOfAll'], a['shareOfFacing'], a.get('bboxPx'), a.get('inFrame'), a['horizontalDistanceCm'], a['occluders'])
json.dump(RES, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
