# ART-WORLD-14 candidate-connections-p0 (Claude, MAIN571 backup): measured contact / gap table between the two working decks (belt_mine/008 DeckSouth,
# /009 DeckNorth) and every other installed row of the site, from the ACTUAL triangles (as installed at MAIN570: the MAIN563 worksite meshes, every other row
# its frozen WORLD-04 / WORLD-02 geometry - MAIN568 changed UVs only). Exact triangle-triangle distance: 0 when a triangle edge pierces the other triangle,
# otherwise the minimum over the 6 vertex-triangle and 9 edge-edge distances, with both nearest points and the two triangles' vertices recorded. The AABB gap
# is listed beside it as a lead only. No mesh is made. Usage: python b4_gaps.py <m1 dir> <out dir>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-belt-environment-main571.json'); CT = jl(CONP)
for h in CT['sourcePackHashes']: assert sha(h['path']) == h['sha256'], h['path']
PROT = jl(os.path.join(CT['sourcePack'], 'protection.json'))
def load(M1):
    SCN = jl(os.path.join(CT['sourcePack'], 'existing-scene.json')); ROWS = {r['id']: r for r in SCN['pieces']}
    Z = np.load(os.path.join(M1, 'scene', 'scene.npz'), allow_pickle=True); SJ = jl(os.path.join(M1, 'scene', 'scene.json')); assert SJ['assembly']['sha256'] == SCN['source']['sha256']
    W11 = set(Z['a_inst'].tolist()); GEO = {}
    for iid in ROWS:
        GEO[iid] = Z['a_tris'][Z['a_inst'] == iid] if iid in W11 else Z['b_tris'][Z['b_inst'] == iid]; assert len(GEO[iid]), iid
    return SCN, ROWS, GEO
def pt_tri(P, T):
    """closest points on triangles T (n,3,3) to points P (n,3)"""
    a, b, c = T[:, 0], T[:, 1], T[:, 2]; ab, ac, ap = b - a, c - a, P - a; d1 = (ab * ap).sum(1); d2 = (ac * ap).sum(1)
    bp = P - b; d3 = (ab * bp).sum(1); d4 = (ac * bp).sum(1); cp = P - c; d5 = (ab * cp).sum(1); d6 = (ac * cp).sum(1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2; den = np.where(np.abs(va + vb + vc) < 1e-30, 1e-30, va + vb + vc); v = vb / den; w = vc / den
    out = a + ab * v[:, None] + ac * w[:, None]
    m = (vc <= 0) & (d1 >= 0) & (d3 <= 0); t = d1 / np.where(d1 - d3 == 0, 1e-30, d1 - d3); out[m] = (a + ab * t[:, None])[m]
    m = (vb <= 0) & (d2 >= 0) & (d6 <= 0); t = d2 / np.where(d2 - d6 == 0, 1e-30, d2 - d6); out[m] = (a + ac * t[:, None])[m]
    m = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0); t = (d4 - d3) / np.where((d4 - d3) + (d5 - d6) == 0, 1e-30, (d4 - d3) + (d5 - d6)); out[m] = (b + (c - b) * t[:, None])[m]
    m = (d1 <= 0) & (d2 <= 0); out[m] = a[m]; m = (d3 >= 0) & (d4 <= d3); out[m] = b[m]; m = (d6 >= 0) & (d5 <= d6); out[m] = c[m]
    return out
def seg_seg(p1, q1, p2, q2):
    d1 = q1 - p1; d2 = q2 - p2; r = p1 - p2; a = (d1 * d1).sum(1); e = (d2 * d2).sum(1); f = (d2 * r).sum(1); c = (d1 * r).sum(1); b = (d1 * d2).sum(1); den = a * e - b * b
    s = np.where(den > 1e-12, np.clip((b * f - c * e) / np.where(den > 1e-12, den, 1), 0, 1), 0.0); t = (b * s + f) / np.where(e > 1e-12, e, 1)
    s = np.where(t < 0, np.clip(-c / np.where(a > 1e-12, a, 1), 0, 1), np.where(t > 1, np.clip((b - c) / np.where(a > 1e-12, a, 1), 0, 1), s)); t = np.clip(t, 0, 1)
    return p1 + d1 * s[:, None], p2 + d2 * t[:, None]
def seg_hits_tri(p, q, T):
    a, b, c = T[:, 0], T[:, 1], T[:, 2]; d = q - p; e1 = b - a; e2 = c - a; h = np.cross(d, e2); det = (e1 * h).sum(1); ok = np.abs(det) > 1e-9; inv = 1 / np.where(ok, det, 1)
    s = p - a; u = (s * h).sum(1) * inv; qv = np.cross(s, e1); v = (d * qv).sum(1) * inv; t = (e2 * qv).sum(1) * inv
    return ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t <= 1), p + d * t[:, None]
def tri_dist(A, Bs):
    """distance from one triangle A (3,3) to many triangles Bs (n,3,3) -> d, point on A, point on B"""
    n = len(Bs); best = np.full(n, np.inf); pa = np.zeros((n, 3)); pb = np.zeros((n, 3))
    def take(x, y):
        dd = np.linalg.norm(x - y, axis=1); m = dd < best; best[m] = dd[m]; pa[m] = x[m]; pb[m] = y[m]
    for i in range(3): P = np.repeat(A[i][None], n, 0); take(P, pt_tri(P, Bs))
    At = np.repeat(A[None], n, 0)
    for i in range(3): Q = Bs[:, i]; take(pt_tri(Q, At), Q)
    for i in range(3):
        for j in range(3): x, y = seg_seg(np.repeat(A[i][None], n, 0), np.repeat(A[(i + 1) % 3][None], n, 0), Bs[:, j], Bs[:, (j + 1) % 3]); take(x, y)
    for i in range(3):                                                                                      # edges of A piercing B, edges of B piercing A
        h, X = seg_hits_tri(A[i], A[(i + 1) % 3], Bs); best[h] = 0; pa[h] = X[h]; pb[h] = X[h]
    for j in range(3):
        h, X = seg_hits_tri(Bs[:, j], Bs[:, (j + 1) % 3], At); best[h] = 0; pa[h] = X[h]; pb[h] = X[h]
    return best, pa, pb
def mesh_dist(TA, TB):
    out = None
    for i, A in enumerate(TA):
        d, pa, pb = tri_dist(A, TB); k = int(np.argmin(d))
        if out is None or d[k] < out[0]: out = (float(d[k]), i, k, pa[k], pb[k])
    return out
def aabb_gap(TA, TB):
    la, ha = TA.reshape(-1, 3).min(0), TA.reshape(-1, 3).max(0); lb, hb = TB.reshape(-1, 3).min(0), TB.reshape(-1, 3).max(0); return float(np.linalg.norm(np.maximum(0, np.maximum(lb - ha, la - hb))))
DECKS = {'belt_mine/008': 'DeckSouth', 'belt_mine/009': 'DeckNorth'}; MOTHER = {'belt_mine/005', 'belt_mine/006', 'belt_mine/007', 'belt_mine/004'}
def gaps_table(GEO, ROWS):
  table = {}
  for did, dn in DECKS.items():
    TA = GEO[did]; rows = []
    for iid, TB in GEO.items():
        if iid == did: continue
        d, ia, ib, pa, pb = mesh_dist(TA, TB); ag = aabb_gap(TA, TB)
        kind = 'pierces / overlaps (0)' if d == 0 else ('touching (<= 1 cm)' if d <= 1.0 else ('near (<= 5 m)' if d <= 500 else 'gap'))
        rows.append({'target': iid, 'asset': ROWS[iid]['asset'], 'role': 'mother rock / rock face' if iid in MOTHER else ('other deck' if iid in DECKS else 'structure / equipment'), 'gapCm': round(d, 2), 'aabbGapCm': round(ag, 2), 'kind': kind,
                     'deckPointUeCm': np.round(pa, 2).tolist(), 'targetPointUeCm': np.round(pb, 2).tolist(), 'deckTriangle': {'index': ia, 'verticesUeCm': np.round(TA[ia], 2).tolist()}, 'targetTriangle': {'index': ib, 'verticesUeCm': np.round(TB[ib], 2).tolist()}})
    rows.sort(key=lambda r: r['gapCm']); table[dn] = {'row': did, 'triangles': len(TA), 'boundsUeCm': [TA.reshape(-1, 3).min(0).round(2).tolist(), TA.reshape(-1, 3).max(0).round(2).tolist()], 'contacts': rows}
    print(dn, [(r['target'][-3:], r['gapCm'], r['kind'][:5]) for r in rows[:12]])
  return table
if __name__ == '__main__':
  M1, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True); SCN, ROWS, GEO = load(M1); table = gaps_table(GEO, ROWS)
  json.dump({'schema': 'b4-gaps/1', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'installedTable': SCN['source'], 'geometry': 'MAIN563 rows = released m1 meshes; every other row = frozen WORLD-04 / WORLD-02 triangles (MAIN568 is UV-only)',
           'method': 'exact triangle-triangle distance (6 vertex-triangle + 9 edge-edge + edge-piercing tests) over every triangle pair', 'decks': table}, open(os.path.join(OUT, 'gaps.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
