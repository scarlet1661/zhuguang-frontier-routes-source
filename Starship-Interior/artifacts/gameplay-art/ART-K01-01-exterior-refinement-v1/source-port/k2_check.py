# ART-K01-01 port segment (Claude): checks on the built FBX against the read-only source (Python + numpy, no Blender).
# Per part: FBX convention as the source (unit scale, axes, Lcl rotation, UV layer names, tangents present), slots (source order, Hull_Main + the
# appended region slot), envelope (no candidate vertex more than 0.05 cm outside the source surface, signed by the nearest source face; no AABB
# growth), contacts (every source vertex position within 2 cm of another part still present), untouched faces (Hull_Main faces on the source slots
# compared with the source faces outside the region as order-free sets of corners: position, normal, UV0, UV1), normals (unit; corners against their
# face not above the source count), UE degenerate rule, UV0 range of the region faces, triangle budget.
# Usage: python k2_check.py <游戏 root> <source dir> <params json> <build dir>
import sys, os, json
import numpy as np
G, SRC, PARAMS, BUILD = sys.argv[1:5]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
PR = json.load(open(PARAMS, encoding='utf-8')); SD = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData')
MAN = {p['id']: p for p in json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8'))['parts']}
IDS = PR['parts']; GAP = PR['contactGapCm']; BATCH = os.path.join(SD, 'FBX', 'batch_013.fbx')
TOP = k1_fbx.parse_fbx(BATCH); SRCM = k1_fbx.batch_models(BATCH, wanted=set(IDS), top=TOP); GS = k1_fbx.global_settings(TOP)
VIS = [q for q, p in MAN.items() if p.get('fbx') and p.get('slots')]
def box(q): return np.asarray(MAN[q]['boundsMin'], float), np.asarray(MAN[q]['boundsMax'], float)
near = {}
for pid in IDS:
    a0, a1 = box(pid); near[pid] = [q for q in VIS if q != pid and np.all(box(q)[0] <= a1 + GAP) and np.all(a0 <= box(q)[1] + GAP)]
NB = {}
for fb in sorted({MAN[q]['fbx'] for v in near.values() for q in v}):
    NB.update(k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={q for v in near.values() for q in v if MAN[q]['fbx'] == fb}))
def world(mm, q): return mm['V'] * np.array([100.0, -100.0, 100.0]) + np.asarray(MAN[q]['origin'], float)
def tris_w(mm, q): return world(mm, q)[mm['corners'][k1_fbx.triangles(mm)]]
def seg_d(P, A, B):
    AB = B - A; t = np.clip(((P - A) * AB).sum(-1) / np.maximum((AB * AB).sum(-1), 1e-30), 0.0, 1.0); Q = A + t[..., None] * AB; return np.linalg.norm(P - Q, axis=-1), Q
def nearest(P, T, pad=3.0):
    """nearest distance and closest point of each point in P to the triangles T (all UE cm)"""
    out_d = np.full(len(P), np.inf); out_q = np.zeros_like(P); out_t = np.full(len(P), -1)
    for i in range(0, len(P), 24):
        p = P[i:i + 24]; lo, hi = p.min(0) - pad, p.max(0) + pad; k = np.nonzero(np.all(T.max(1) >= lo, axis=1) & np.all(T.min(1) <= hi, axis=1))[0]
        if len(k) == 0: continue
        A, B, C = T[k, 0], T[k, 1], T[k, 2]; AB, AC = B - A, C - A; N = np.cross(AB, AC); nn = np.linalg.norm(N, axis=-1)
        d00, d01, d11 = (AB * AB).sum(-1), (AB * AC).sum(-1), (AC * AC).sum(-1); den = d00 * d11 - d01 * d01; ok = (den > 1e-12) & (nn > 1e-9)
        pp = p[:, None, :]; AP = pp - A; d20, d21 = (AP * AB).sum(-1), (AP * AC).sum(-1)
        with np.errstate(divide='ignore', invalid='ignore'):
            v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den
        inside = ok & (v >= 0) & (w >= 0) & (v + w <= 1)
        Qp = A + v[..., None] * AB + w[..., None] * AC; dp = np.linalg.norm(pp - Qp, axis=-1)
        e1, q1 = seg_d(pp, A, B); e2, q2 = seg_d(pp, B, C); e3, q3 = seg_d(pp, C, A)
        de = np.minimum(np.minimum(e1, e2), e3); qe = np.where((e1 <= e2)[..., None] & (e1 <= e3)[..., None], q1, np.where((e2 <= e3)[..., None], q2, q3))
        d = np.where(inside, dp, de); q = np.where(inside[..., None], Qp, qe); j = d.argmin(1)
        out_d[i:i + 24] = d[np.arange(len(p)), j]; out_q[i:i + 24] = q[np.arange(len(p)), j]; out_t[i:i + 24] = k[j]
    return out_d, out_q, out_t
def tri_table(mm, Wm, sel):
    """triangles keyed by their corner positions (0.01 cm grid, order-free) -> slot, {position: (normal, uv0, uv1)}"""
    out = {}
    for f in sel:
        s, n = mm['starts'][f], mm['sizes'][f]; c = {}
        for k in range(n):
            c[tuple(np.round(Wm[mm['corners'][s + k]], 2))] = (mm['N'][s + k], mm['UV']['UVMap'][s + k], mm['UV']['SourceProjection'][s + k])
        out[tuple(sorted(c))] = (mm['slots'][mm['mat'][f]], c)
    return out
def same_faces(A, B):
    """float32 (Blender) against float64 (source): positions 0.01 cm grid, normals 1e-4, UVs 1e-5"""
    only_a, only_b = set(A) - set(B), set(B) - set(A); diff = 0
    for k in set(A) & set(B):
        sa, ca = A[k]; sb, cb = B[k]
        if sa != sb or any(np.abs(ca[p][0] - cb[p][0]).max() > 1e-4 or np.abs(ca[p][1] - cb[p][1]).max() > 1e-5 or np.abs(ca[p][2] - cb[p][2]).max() > 1e-5 for p in ca): diff += 1
    return {'onlyCandidate': len(only_a), 'onlySource': len(only_b), 'attributeDiffers': diff}
checks = []; R = {'parts': {}}
def chk(name, ok, detail=None): checks.append({'name': name, 'ok': bool(ok), 'detail': detail}); return ok
total = 0
for pid in IDS:
    path = os.path.join(BUILD, 'fbx', pid + '.fbx'); top = k1_fbx.parse_fbx(path); cm = k1_fbx.batch_models(path, wanted={pid}, top=top)[pid]; sm = SRCM[pid]
    gs = k1_fbx.global_settings(top); r = {'tris': int((cm['sizes'] - 2).sum()), 'sourceTris': int((sm['sizes'] - 2).sum())}; total += r['tris']
    conv = all(gs.get(k) == GS.get(k) for k in ('UnitScaleFactor', 'UpAxis', 'UpAxisSign', 'FrontAxis', 'FrontAxisSign', 'CoordAxis', 'CoordAxisSign'))
    conv = conv and cm['lcl'].get('Lcl Rotation') == sm['lcl'].get('Lcl Rotation') and set(cm['UV']) == set(sm['UV']) and b'LayerElementTangent' in open(path, 'rb').read()
    chk('%s: FBX convention equals the source (unit, axes, Lcl rotation, UV names, tangents)' % pid, conv)
    tz = lambda m: [round(float(x), 6) for x in (m['lcl'].get('Lcl Translation') or [0, 0, 0, 0, 0, 0, 0])[-3:]]
    chk('%s: origin / pivot as the source (Lcl Translation %s)' % (pid, tz(cm)), tz(cm) == tz(sm), {'candidate': tz(cm), 'source': tz(sm)})
    want = sm['slots'] + ([PR['newSlot']] if pid in PR.get('appendSlot', []) else [])
    chk('%s: slots = source order%s' % (pid, ' + appended region slot' if pid in PR.get('appendSlot', []) else ''), cm['slots'] == want, cm['slots'])
    Wc, Ws = world(cm, pid), world(sm, pid); Ts = tris_w(sm, pid)
    gro = float(max((Wc.min(0) - Ws.min(0)).clip(max=0).__neg__().max(), (Wc.max(0) - Ws.max(0)).clip(min=0).max()))
    chk('%s: no outward growth of the bounding box (<= 0.05 cm)' % pid, gro <= 0.05, round(gro, 4))
    d, q, t = nearest(Wc, Ts); Ns = -np.cross(Ts[:, 1] - Ts[:, 0], Ts[:, 2] - Ts[:, 0]); Ns /= np.maximum(np.linalg.norm(Ns, axis=1, keepdims=True), 1e-12)
    sd = ((Wc - q) * Ns[t]).sum(1); out = int((sd > 0.05).sum()); r['maxOutsideCm'] = round(float(sd.max()), 4); r['maxDeviationCm'] = round(float(d.max()), 3)
    chk('%s: every vertex on or inside the source surface (signed distance <= +0.05 cm)' % pid, out == 0, {'outside': out, 'max': r['maxOutsideCm']})
    Tc = tris_w(cm, pid); Cc = Tc.mean(1); Nc = -np.cross(Tc[:, 1] - Tc[:, 0], Tc[:, 2] - Tc[:, 0]); ac = np.linalg.norm(Nc, axis=1); keep = ac > 1e-6
    _, _, tc = nearest(Cc[keep], Ts); wind = ((Nc[keep] / ac[keep, None]) * Ns[tc]).sum(1); rev = int((wind < -0.5).sum())
    r['windingAgainstSource'] = rev                                                    # step faces stand across the plate (dot ~ 0): only a clear reversal counts
    chk('%s: winding outward as the source (no triangle facing against its nearest source face)' % pid, rev == 0, {'reversed': rev})
    Ps = np.unique(np.round(Ws, 6), axis=0); cont = np.zeros(len(Ps), bool)
    for qid in near[pid]:
        if qid in IDS: continue
        dd, _, _ = nearest(Ps, tris_w(NB[qid], qid)); cont |= dd <= GAP
    Pc = np.unique(np.round(Wc, 6), axis=0)                                              # float32 in Blender: a kept position is within 1e-3 cm
    miss = int(sum(1 for p in Ps[cont] if np.abs(Pc - p).max(axis=1).min() > 1e-3)); r['contactPositions'] = int(cont.sum())
    chk('%s: contact positions kept (%d within %.1f cm of other parts)' % (pid, int(cont.sum()), GAP), miss == 0, {'missing': miss})
    if pid in PR.get('appendSlot', []):
        ns = len(sm['slots']); csel = [f for f in range(len(cm['starts'])) if cm['mat'][f] < ns]
        rp = PR['region'][pid]; ssel = []
        for f in range(len(sm['starts'])):
            s, n = sm['starts'][f], sm['sizes'][f]; P = Ws[sm['corners'][s:s + n]]; c = -np.cross(P[1] - P[0], P[2] - P[0]); a = np.linalg.norm(c)
            nu = c / a if a > 0 else c; cu = P.mean(0); slot = sm['slots'][sm['mat'][f]]
            inr = (cu[1] < rp.get('yMaxCm', 1e9)) and (nu[1] < rp.get('nyMax', 2.0)) and (slot not in rp.get('excludeSlots', []))
            if not inr: ssel.append(f)
        A, B = tri_table(cm, Wc, csel), tri_table(sm, Ws, ssel); u = same_faces(A, B)
        r['untouched'] = dict(source=len(ssel), candidate=len(csel), **u)
        chk('%s: faces outside the region identical to the source (positions, normals, UV0, UV1, slot)' % pid,
            len(csel) == len(ssel) and not any(u.values()), r['untouched'])
    nl = np.linalg.norm(cm['N'], axis=1); fN = []
    for f in range(len(cm['starts'])):
        s = cm['starts'][f]; P = Wc[cm['corners'][s:s + 3]]; c = -np.cross(P[1] - P[0], P[2] - P[0]); fN.append(c / max(np.linalg.norm(c), 1e-12))
    fN = np.repeat(np.asarray(fN), 3, axis=0); Nue = cm['N'] * np.array([1.0, -1.0, 1.0]); against = int(((Nue * fN).sum(1) < 0).sum())
    sN = []
    for f in range(len(sm['starts'])):
        s = sm['starts'][f]; P = Ws[sm['corners'][s:s + 3]]; c = -np.cross(P[1] - P[0], P[2] - P[0]); sN.append(c / max(np.linalg.norm(c), 1e-12))
    sN = np.repeat(np.asarray(sN), 3, axis=0); s_against = int(((sm['N'] * np.array([1.0, -1.0, 1.0]) * sN).sum(1) < 0).sum())
    r['cornersAgainstFace'] = {'candidate': against, 'source': s_against}
    chk('%s: normals unit; corners against their face not above the source (%d vs %d)' % (pid, against, s_against), bool(np.all(np.abs(nl - 1) < 1e-3)) and against <= s_against)
    T = tris_w(cm, pid).astype(np.float32); cr = np.cross(T[:, 1] - T[:, 2], T[:, 0] - T[:, 2]); a2 = (cr.astype(np.float64) ** 2).sum(1)
    Tsf = Ts.astype(np.float32); crs = np.cross(Tsf[:, 1] - Tsf[:, 2], Tsf[:, 0] - Tsf[:, 2]); a2s = (crs.astype(np.float64) ** 2).sum(1)
    drop, drops = int((a2 < 1e-8).sum()), int((a2s < 1e-8).sum()); micro, micros = int((np.sqrt(a2) / 2 < 1e-4).sum()), int((np.sqrt(a2s) / 2 < 1e-4).sum())
    r['ueDrops'] = {'candidate': drop, 'source': drops}; r['microFaces'] = {'candidate': micro, 'source': micros}
    chk('%s: no new UE-dropped or < 0.01 mm2 faces beyond the source' % pid, drop <= drops and micro <= micros, {'drops': [drop, drops], 'micro': [micro, micros]})
    reg = [f for f in range(len(cm['starts'])) if (pid not in PR.get('appendSlot', [])) or cm['mat'][f] == len(cm['slots']) - 1]
    uv = np.concatenate([cm['UV']['UVMap'][cm['starts'][f]:cm['starts'][f] + 3] for f in reg]); r['uv0Range'] = [round(float(uv.min()), 4), round(float(uv.max()), 4)]
    chk('%s: region UV0 inside 0..1 (atlas), UV1 finite' % pid, uv.min() >= -1e-6 and uv.max() <= 1 + 1e-6 and np.isfinite(cm['UV']['SourceProjection']).all(), r['uv0Range'])
    R['parts'][pid] = r
chk('triangle budget (%d <= %d)' % (total, PR['triangleBudget']), total <= PR['triangleBudget'])
R['checks'] = checks; R['passed'] = all(c['ok'] for c in checks); R['triangles'] = total
json.dump(R, open(os.path.join(BUILD, 'data', 'checks.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for c in checks: print('PASS' if c['ok'] else 'FAIL', c['name'], '' if c['ok'] else c['detail'])
print('K2_CHECK_DONE passed', R['passed'], 'triangles', total)
