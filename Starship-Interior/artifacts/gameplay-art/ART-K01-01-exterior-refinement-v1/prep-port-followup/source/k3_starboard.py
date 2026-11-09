# ART-K01-01 follow-up prep (Claude, MAIN409 / MAIN410 backup): starboard material / UV reuse boundary for part_02488 and part_02479.
# Read only: SourceData/FBX/batch_013.fbx, SourceData/import-manifest.json, Exterior406/source-index.json and the frozen port candidates.
# For each pair (starboard, port) the port SOURCE part is mirrored across the ship centre plane (UE y -> -y) and matched to the starboard source
# triangle by triangle (vertex positions within 0.05 cm); reports slots, matched / unmatched faces with their places, mirrored corner normals,
# neighbouring parts within 2 cm by mirrored name, and what the port candidate's UV0 atlas and the K01Port BC / ORM would need to be reused.
# Usage: python k3_starboard.py <游戏 root> <source dir with k1_fbx> <ART-K01-01 dir> <out json>
import sys, os, json, hashlib
import numpy as np
G, SRC, ART, OUT = sys.argv[1:5]
sys.path.insert(0, SRC); import k1_fbx
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
SD = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData'); BATCH = os.path.join(SD, 'FBX', 'batch_013.fbx'); MANP = os.path.join(SD, 'import-manifest.json')
IDXP = os.path.join(G, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Exterior406', 'source-index.json')
MAN = {p['id']: p for p in json.load(open(MANP, encoding='utf-8'))['parts']}; SI = {p['id']: p for p in json.load(open(IDXP, encoding='utf-8'))['parts']}
PAIRS = [('part_02488', 'part_02487'), ('part_02479', 'part_02478')]; GAP = 2.0; TOL = 0.05
MM = k1_fbx.batch_models(BATCH, wanted={q for pr in PAIRS for q in pr})
def world(mm, q): return mm['V'] * np.array([100.0, -100.0, 100.0]) + np.asarray(MAN[q]['origin'], float)
def tris(mm, q):
    W = world(mm, q); out = []
    for f, (s, n) in enumerate(zip(mm['starts'], mm['sizes'])):
        P = W[mm['corners'][s:s + n]]; nr = -np.cross(P[1] - P[0], P[2] - P[0]); a = np.linalg.norm(nr); out.append((f, P, nr / a if a > 0 else nr, a / 2, mm['slots'][mm['mat'][f]], mm['N'][s:s + n]))
    return out
def box(q): return np.asarray(MAN[q]['boundsMin'], float), np.asarray(MAN[q]['boundsMax'], float)
VIS = [q for q, p in MAN.items() if p.get('fbx') and p.get('slots')]
def neighbours(q):
    a0, a1 = box(q); return sorted(r for r in VIS if r != q and np.all(box(r)[0] <= a1 + GAP) and np.all(a0 <= box(r)[1] + GAP))
def mirror_name(n): return n[:-2] + '_S' if n.endswith('_P') else (n[:-2] + '_P' if n.endswith('_S') else n)
R = {'task': 'MAIN409 / MAIN410 backup: starboard material / UV reuse boundary (preparation only; no starboard model, UV, material or texture made)',
     'sources': {'batch_013.fbx': sha(BATCH), 'import-manifest.json': sha(MANP), 'source-index.json': sha(IDXP),
                 'candidate-port-section-p0 SHA256SUMS': sha(os.path.join(ART, 'candidate-port-section-p0', 'SHA256SUMS.txt')),
                 'candidate-port-section-p0r1 SHA256SUMS': sha(os.path.join(ART, 'candidate-port-section-p0r1', 'SHA256SUMS.txt'))},
     'mirror': 'UE y -> -y across the ship centre plane (Hull_Main bounds y -361.996 .. 362.000); faces match when all three mirrored vertices lie within %.2f cm' % TOL, 'pairs': {}}
def mirror_box(q):
    a0, a1 = box(q); return np.array([a0[0], -a1[1], a0[2]]), np.array([a1[0], -a0[1], a1[2]])
for sid, pid in PAIRS:
    S, P = tris(MM[sid], sid), tris(MM[pid], pid)
    # compare in part-local space: starboard local vs mirrored port local (a whole-part offset of the origin is placement, not shape)
    oS, oP = np.asarray(MAN[sid]['origin'], float), np.asarray(MAN[pid]['origin'], float); shift = np.zeros(3)   # world mirror (part-local tried: worse)
    # surface symmetry independent of triangulation: vertex-to-surface distances both ways (world, mirrored port)
    def surf_d(Pts, T):
        out = np.empty(len(Pts))
        for i in range(0, len(Pts), 24):
            p = Pts[i:i + 24, None, :]; A_, B_, C_ = T[:, 0], T[:, 1], T[:, 2]; AB, AC = B_ - A_, C_ - A_; Nn = np.cross(AB, AC); nn = np.linalg.norm(Nn, axis=-1)
            d00, d01, d11 = (AB * AB).sum(-1), (AB * AC).sum(-1), (AC * AC).sum(-1); den = d00 * d11 - d01 * d01; ok = (den > 1e-12) & (nn > 1e-9)
            AP = p - A_; d20, d21 = (AP * AB).sum(-1), (AP * AC).sum(-1)
            with np.errstate(divide='ignore', invalid='ignore'): v_ = (d11 * d20 - d01 * d21) / den; w_ = (d00 * d21 - d01 * d20) / den; pl = np.abs((AP * Nn).sum(-1)) / nn
            def sd(a, b):
                ab = b - a; t = np.clip(((p - a) * ab).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-30), 0, 1); return np.linalg.norm(p - (a + t[..., None] * ab), axis=-1)
            e = np.minimum(np.minimum(sd(A_, B_), sd(B_, C_)), sd(C_, A_)); out[i:i + 24] = np.where(ok & (v_ >= 0) & (w_ >= 0) & (v_ + w_ <= 1), pl, e).min(1)
        return out
    TS = np.array([Q for f, Q, n, a, slot, N in S]); TPm = np.array([Q * np.array([1.0, -1.0, 1.0]) for f, Q, n, a, slot, N in P])
    VS = np.unique(np.round(TS.reshape(-1, 3), 4), axis=0); VPm = np.unique(np.round(TPm.reshape(-1, 3), 4), axis=0)
    dSP, dPS = surf_d(VS, TPm), surf_d(VPm, TS)
    def pct(x): return {'p50': round(float(np.percentile(x, 50)), 3), 'p95': round(float(np.percentile(x, 95)), 3), 'max': round(float(x.max()), 3),
                        'over1cm': int((x > 1.0).sum()), 'count': int(len(x))}
    surface = {'starboardVerticesToMirroredPort_cm': pct(dSP), 'mirroredPortVerticesToStarboard_cm': pct(dPS)}
    far = VS[dSP > 1.0]; surface['starboardOffMirrorByPlace_xz_cm'] = {}
    for c in far:
        k = '%d..%d / %d..%d' % (c[0] // 50 * 50, c[0] // 50 * 50 + 50, c[2] // 50 * 50, c[2] // 50 * 50 + 50); surface['starboardOffMirrorByPlace_xz_cm'][k] = surface['starboardOffMirrorByPlace_xz_cm'].get(k, 0) + 1
    print(sid, 'surface symmetry', surface['starboardVerticesToMirroredPort_cm'], surface['mirroredPortVerticesToStarboard_cm'])
    idx = {}
    for f, Q, n, a, slot, N in P:
        M = Q * np.array([1.0, -1.0, 1.0]) + shift; idx.setdefault(tuple(np.round(M.mean(0), 0)), []).append((f, M, None, slot, N))
    matched, slot_diff, nrm_dev, unm = 0, 0, [], []
    used = set(); slot_swaps = []
    for f, Q, n, a, slot, N in S:
        c = Q.mean(0); cand = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1): cand += idx.get((round(c[0]) + dx, round(c[1]) + dy, round(c[2]) + dz), [])
        hit = None
        for g, M, mn, mslot, MN in cand:
            if all(np.min(np.linalg.norm(M - q, axis=1)) <= TOL for q in Q): hit = (g, M, mslot, MN); break
        if hit is None: unm.append((f, c, a, slot)); continue
        matched += 1; used.add(hit[0]); slot_diff += int(hit[2] != slot)
        if hit[2] != slot: slot_swaps.append((f, c, a, '%s (S) vs %s (P)' % (slot, hit[2])))
        for k, q in enumerate(Q):                                                         # mirrored source corner normal vs starboard source corner normal
            j = int(np.argmin(np.linalg.norm(hit[1] - q, axis=1))); a_ = hit[3][j] * np.array([1.0, -1.0, 1.0]); b_ = N[k] * np.array([1.0, -1.0, 1.0])
            a_ = a_ * np.array([1.0, -1.0, 1.0]); nrm_dev.append(float(np.degrees(np.arccos(np.clip(a_ @ b_ / (np.linalg.norm(a_) * np.linalg.norm(b_)), -1, 1)))))
    port_unm = [(f, Q.mean(0) * np.array([1.0, -1.0, 1.0]), a, slot) for f, Q, n, a, slot, N in P if f not in used]
    def clusters(lst):
        out = {}
        for f, c, a, slot in lst:
            k = '%d..%d / %d..%d' % (c[0] // 50 * 50, c[0] // 50 * 50 + 50, c[2] // 50 * 50, c[2] // 50 * 50 + 50); e = out.setdefault(k, {'faces': 0, 'areaCm2': 0.0, 'slots': set()})
            e['faces'] += 1; e['areaCm2'] += float(a); e['slots'].add(slot)
        return {k: {'faces': v['faces'], 'areaCm2': round(v['areaCm2'], 1), 'slots': sorted(v['slots'])} for k, v in sorted(out.items())}
    nbS, nbP = neighbours(sid), neighbours(pid)
    def twin(q, pool):                                                                    # a neighbour's mirror twin: bounds mirrored within 2 cm
        m0, m1 = mirror_box(q)
        return next((r for r in pool if np.abs(box(r)[0] - m0).max() <= 2.0 and np.abs(box(r)[1] - m1).max() <= 2.0), None)
    nS = {MAN[q]['name'] for q in nbS if twin(q, nbP) is None and not (q in (pid,) or twin(q, [pid]))}
    nP = {MAN[q]['name'] for q in nbP if twin(q, nbS) is None and not (q in (sid,) or twin(q, [sid]))}
    R['pairs'][sid] = {
        'starboard': {'id': sid, 'name': MAN[sid]['name'], 'slots': MM[sid]['slots'], 'faces': len(S), 'triangles': int((MM[sid]['sizes'] - 2).sum()),
                      'nativeAsset': SI.get(sid, {}).get('nativeAsset'), 'origin': MAN[sid]['origin']},
        'portCounterpart': {'id': pid, 'name': MAN[pid]['name'], 'slots': MM[pid]['slots'], 'faces': len(P), 'origin': MAN[pid]['origin']},
        'slotsSameOrder': MM[sid]['slots'] == MM[pid]['slots'],
        'surfaceSymmetry': surface,
        'faceMatch': {'space': 'world, mirrored across UE y = 0 (the part-local variant matched no more faces)',
                      'matched': matched, 'starboardOnly': len(unm), 'portOnly': len(port_unm), 'slotDiffersOnMatched': slot_diff,
                      'slotDifferencesByPlace_xz_cm': {k: v for k, v in clusters([(f, c, a, s_) for f, c, a, s_ in slot_swaps]).items()},
                      'starboardOnlyByPlace_xz_cm': clusters(unm), 'portOnlyByPlace_xz_cm_mirrored': clusters(port_unm),
                      'mirroredCornerNormalDeviationDeg': {'median': round(float(np.median(nrm_dev)), 3) if nrm_dev else None, 'max': round(float(np.max(nrm_dev)), 3) if nrm_dev else None}},
        'originMirror': {'starboardOrigin': MAN[sid]['origin'], 'portOriginMirrored': [MAN[pid]['origin'][0], -MAN[pid]['origin'][1], MAN[pid]['origin'][2]],
                         'deltaCm': [round(float(a - b), 3) for a, b in zip(MAN[sid]['origin'], [MAN[pid]['origin'][0], -MAN[pid]['origin'][1], MAN[pid]['origin'][2]])]},
        'neighboursWithin2cm': {'starboardCount': len(nbS), 'portCount': len(nbP), 'rule': 'a neighbour counts as symmetric when a part with its mirrored bounds (within 2 cm) neighbours the other side',
                                'withoutMirrorTwinStarboard': sorted(nS), 'withoutMirrorTwinPort': sorted(nP)}}
    v = R['pairs'][sid]; print(sid, 'matched', matched, '/', len(S), 'starboard-only', len(unm), 'port-only', len(port_unm), 'slot diff', slot_diff,
                                'normal dev median/max', v['faceMatch']['mirroredCornerNormalDeviationDeg'], 'origin delta', v['originMirror']['deltaCm'])
    print('   slot differences by place', v['faceMatch']['slotDifferencesByPlace_xz_cm'])
    print('   starboard-only faces by place', v['faceMatch']['starboardOnlyByPlace_xz_cm'])
    print('   neighbours without a mirror twin: starboard', v['neighboursWithin2cm']['withoutMirrorTwinStarboard'], '| port', v['neighboursWithin2cm']['withoutMirrorTwinPort'])
json.dump(R, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
