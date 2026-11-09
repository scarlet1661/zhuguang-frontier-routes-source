# ART-K01-01 starboard section (Claude, MAIN412): checks on the two built FBX against the read-only starboard source, the frozen port candidate
# and the verified port texture page (Python + numpy, no Blender). The shared checks are those of source-port/k2_check.py, applied per part:
# FBX convention and origin as the starboard source, slot names / order, no bounding-box growth, every vertex on or inside the starboard source
# surface, winding as the source, contact positions of the starboard source kept, unit normals, UE-dropped / micro faces, UV0 range, budgets.
# MAIN412 additions, for both parts:
#   - orientation: no more triangles with an inconsistently oriented edge neighbour than the starboard source; the winding test against the
#     nearest source face accepts a same-facing source face within 0.25 cm of the nearest one (thin shell rims carry both sides that close);
#   - normals: no corner takes its face normal where the starboard source shades otherwise (the E409-01 pattern); every corner at a designed
#     twist vertex of the starboard source keeps the source normal; corners against their face only at those twists;
#   shoulder - its front-lower corner stays the starboard shape (not the mirrored port one); corners the build marked as source
#              (data/normal-sources.json) equal the source explicit normal of a coplanar source face at that position, support-cut corners
#              follow the source interpolation; blends face their triangle; own 2K page: every UV0 island owns >= minPaddingPx; BC / ORM per-role
#              values equal the verified port page; no light, shadow or AO in BC;
#   cowl     - positions = the UE-frame mirror of the port candidate (contact vertices on the starboard source, <= snap limit), corners = the
#              mirrored port candidate corner by corner (normals, both UV layers) except the recorded re-oriented triangles / restored corners,
#              which equal the starboard source; material indices and roles = the port candidate; every slot difference against the starboard
#              source equals the port source slot at the mirrored place; padding of its islands on the reused port page reported.
# Usage: python k4_check.py <游戏 root> <source dir> <ART-K01-01 dir> <params json> <build dir>
import sys, os, json
import numpy as np
from PIL import Image
G, SRC, ART, PARAMS, BUILD = sys.argv[1:6]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
PR = json.load(open(PARAMS, encoding='utf-8')); SD = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData')
MAN = {p['id']: p for p in json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8'))['parts']}
(CID, MP), = PR['mirrored'].items(); PCID = MP['fromPart']; SHID = PR['parts'][0]; IDS = [SHID, CID]; GAP = PR['contactGapCm']; FL = np.array([1.0, -1.0, 1.0])
BATCH = os.path.join(SD, 'FBX', 'batch_013.fbx'); TOP = k1_fbx.parse_fbx(BATCH); SRCM = k1_fbx.batch_models(BATCH, wanted=set(IDS) | {PCID, 'part_02487'}, top=TOP); GS = k1_fbx.global_settings(TOP)
VIS = [q for q, p in MAN.items() if p.get('fbx') and p.get('slots')]
def box(q): return np.asarray(MAN[q]['boundsMin'], float), np.asarray(MAN[q]['boundsMax'], float)
near = {}
for pid in IDS:
    a0, a1 = box(pid); near[pid] = [q for q in VIS if q != pid and np.all(box(q)[0] <= a1 + GAP) and np.all(a0 <= box(q)[1] + GAP)]
NB = {}
for fb in sorted({MAN[q]['fbx'] for v in near.values() for q in v}):
    NB.update(k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={q for v in near.values() for q in v if MAN[q]['fbx'] == fb}))
def world(mm, q): return mm['V'] * 100.0 * FL + np.asarray(MAN[q]['origin'], float)
def tris_w(mm, q): return world(mm, q)[mm['corners'][k1_fbx.triangles(mm)]]
def seg_d(P, A, B):
    AB = B - A; t = np.clip(((P - A) * AB).sum(-1) / np.maximum((AB * AB).sum(-1), 1e-30), 0.0, 1.0); Q = A + t[..., None] * AB; return np.linalg.norm(P - Q, axis=-1), Q
def nearest(P, T, pad=3.0):
    """nearest distance, closest point and triangle of each point in P to the triangles T (all UE cm)"""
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
def dist_all(p, T):
    """distance of one point to every triangle of T"""
    A_, B_, C_ = T[:, 0], T[:, 1], T[:, 2]; AB, AC = B_ - A_, C_ - A_; d00, d01, d11 = (AB * AB).sum(-1), (AB * AC).sum(-1), (AC * AC).sum(-1)
    den = np.where(np.abs(d00 * d11 - d01 * d01) < 1e-18, 1e-18, d00 * d11 - d01 * d01); AP = p - A_; d20, d21 = (AP * AB).sum(-1), (AP * AC).sum(-1)
    v = np.clip((d11 * d20 - d01 * d21) / den, 0, 1); w = np.clip((d00 * d21 - d01 * d20) / den, 0, 1); s = v + w; v = np.where(s > 1, v / s, v); w = np.where(s > 1, w / s, w)
    return np.linalg.norm(A_ + v[:, None] * AB + w[:, None] * AC - p, axis=1)
def fnorm(T): n = -np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def ang(a, b):
    a = a / np.linalg.norm(a, axis=-1, keepdims=True); b = b / np.linalg.norm(b, axis=-1, keepdims=True); return np.degrees(np.arccos(np.clip((a * b).sum(-1), -1.0, 1.0)))
def inconsistent(mm, q):
    """triangles that share a directed edge with a neighbour (inconsistent orientation), by position"""
    W = np.round(world(mm, q), 3); P = [tuple(map(tuple, W[t])) for t in mm['corners'][k1_fbx.triangles(mm)]]; de = {}
    for f, tri in enumerate(P):
        for k in range(3): de.setdefault((tri[k], tri[(k + 1) % 3]), []).append(f)
    return sorted({f for f, tri in enumerate(P) for k in range(3) if len(de[(tri[k], tri[(k + 1) % 3])]) > 1})
checks = []; R = {'parts': {}}
def chk(name, ok, detail=None): checks.append({'name': name, 'ok': bool(ok), 'detail': detail}); return ok
CM = {}; total = 0
for pid in IDS:
    path = os.path.join(BUILD, 'fbx', pid + '.fbx'); top = k1_fbx.parse_fbx(path); cm = k1_fbx.batch_models(path, wanted={pid}, top=top)[pid]; sm = SRCM[pid]; CM[pid] = cm
    gs = k1_fbx.global_settings(top); r = {'tris': int((cm['sizes'] - 2).sum()), 'sourceTris': int((sm['sizes'] - 2).sum())}; total += r['tris']
    conv = all(gs.get(k) == GS.get(k) for k in ('UnitScaleFactor', 'UpAxis', 'UpAxisSign', 'FrontAxis', 'FrontAxisSign', 'CoordAxis', 'CoordAxisSign'))
    conv = conv and cm['lcl'].get('Lcl Rotation') == sm['lcl'].get('Lcl Rotation') and set(cm['UV']) == set(sm['UV']) and b'LayerElementTangent' in open(path, 'rb').read()
    chk('%s: FBX convention equals the starboard source (unit, axes, Lcl rotation, UV names, tangents)' % pid, conv)
    tz = lambda m: [round(float(x), 6) for x in (m['lcl'].get('Lcl Translation') or [0, 0, 0, 0, 0, 0, 0])[-3:]]
    chk('%s: origin / pivot as the starboard source (Lcl Translation %s; placed at the manifest origin %s)' % (pid, tz(cm), MAN[pid]['origin']), tz(cm) == tz(sm), {'candidate': tz(cm), 'source': tz(sm)})
    chk('%s: slots = starboard source names and order %s' % (pid, sm['slots']), cm['slots'] == sm['slots'], cm['slots'])
    Wc, Ws = world(cm, pid), world(sm, pid); Ts = tris_w(sm, pid); Ns = fnorm(Ts)
    gro = float(max((Ws.min(0) - Wc.min(0)).clip(min=0).max(), (Wc.max(0) - Ws.max(0)).clip(min=0).max()))
    chk('%s: no outward growth of the bounding box (<= 0.05 cm)' % pid, gro <= 0.05, round(gro, 4))
    d, q, t = nearest(Wc, Ts); sd = ((Wc - q) * Ns[t]).sum(1); out = int((sd > 0.05).sum()); r['maxOutsideCm'] = round(float(sd.max()), 4); r['maxDeviationCm'] = round(float(d.max()), 3)
    chk('%s: every vertex on or inside the starboard source surface (signed distance <= +0.05 cm)' % pid, out == 0, {'outside': out, 'max': r['maxOutsideCm']})
    Tc = tris_w(cm, pid); Cc = Tc.mean(1); Nc = fnorm(Tc); ac = np.linalg.norm(np.cross(Tc[:, 1] - Tc[:, 0], Tc[:, 2] - Tc[:, 0]), axis=1); keep = np.nonzero(ac > 1e-6)[0]
    _, _, tc = nearest(Cc[keep], Ts); rim, rev = [], []
    for i_, f in enumerate(keep):
        if Nc[f] @ Ns[tc[i_]] >= -0.5: continue
        dd = dist_all(Cc[f], Ts); close = np.nonzero(dd <= dd.min() + 0.25)[0]
        (rim if (Ns[close] @ Nc[f] > 0.5).any() else rev).append(int(f))
    r['winding'] = {'reversed': rev, 'thinRimBothSidesWithin0.25cm': rim}
    chk('%s: winding outward as the starboard source (no triangle facing against the source; %d thin-rim faces have a same-facing source face within 0.25 cm)' % (pid, len(rim)), not rev, r['winding'])
    ic, isrc = inconsistent(cm, pid), inconsistent(sm, pid); r['inconsistentOrientation'] = {'candidate': len(ic), 'source': len(isrc)}
    chk('%s: triangles with an inconsistently oriented edge neighbour not above the starboard source (%d vs %d)' % (pid, len(ic), len(isrc)), len(ic) <= len(isrc), r['inconsistentOrientation'])
    Ps = np.unique(np.round(Ws, 6), axis=0); cont = np.zeros(len(Ps), bool); r['contactsByNeighbour'] = {}
    for qid in near[pid]:
        dd, _, _ = nearest(Ps, tris_w(SRCM[qid] if qid in IDS else NB[qid], qid)); cont |= dd <= GAP      # the other starboard part by its source
        if (dd <= GAP).any(): r['contactsByNeighbour'][MAN[qid]['name']] = int((dd <= GAP).sum())
    Pc = np.unique(np.round(Wc, 6), axis=0)
    miss = int(sum(1 for p in Ps[cont] if np.abs(Pc - p).max(axis=1).min() > 1e-3)); r['contactPositions'] = int(cont.sum())
    chk('%s: contact positions of the starboard source kept (%d within %.1f cm of other parts)' % (pid, int(cont.sum()), GAP), miss == 0, {'missing': miss})
    nl = np.linalg.norm(cm['N'], axis=1); against = int(((cm['N'] * FL * np.repeat(Nc, 3, axis=0)).sum(1) < 0).sum())
    s_against = int(((sm['N'] * FL * np.repeat(Ns, 3, axis=0)).sum(1) < 0).sum()); r['cornersAgainstFace'] = {'candidate': against, 'source': s_against}
    chk('%s: normals unit (corners against their face %d, source %d: the normal audit below checks that each sits on a designed twist with the source normal)'
        % (pid, against, s_against), bool(np.all(np.abs(nl - 1) < 1e-3)))
    T32 = Tc.astype(np.float32); cr = np.cross(T32[:, 1] - T32[:, 2], T32[:, 0] - T32[:, 2]); a2 = (cr.astype(np.float64) ** 2).sum(1)
    Tsf = Ts.astype(np.float32); crs = np.cross(Tsf[:, 1] - Tsf[:, 2], Tsf[:, 0] - Tsf[:, 2]); a2s = (crs.astype(np.float64) ** 2).sum(1)
    drop, drops = int((a2 < 1e-8).sum()), int((a2s < 1e-8).sum()); micro, micros = int((np.sqrt(a2) / 2 < 1e-4).sum()), int((np.sqrt(a2s) / 2 < 1e-4).sum())
    r['ueDrops'] = {'candidate': drop, 'source': drops}; r['microFaces'] = {'candidate': micro, 'source': micros}
    chk('%s: no new UE-dropped or < 0.01 mm2 faces beyond the source' % pid, drop <= drops and micro <= micros, {'drops': [drop, drops], 'micro': [micro, micros]})
    uv = cm['UV']['UVMap']; r['uv0Range'] = [round(float(uv.min()), 4), round(float(uv.max()), 4)]
    chk('%s: UV0 inside 0..1 (atlas page), UV1 finite' % pid, uv.min() >= -1e-6 and uv.max() <= 1 + 1e-6 and np.isfinite(cm['UV']['SourceProjection']).all(), r['uv0Range'])
    chk('%s: triangles %d <= %d (MAIN412 part budget)' % (pid, r['tris'], PR['budgets'][pid]), r['tris'] <= PR['budgets'][pid])
    R['parts'][pid] = r
chk('both parts: triangles %d <= %d (MAIN412)' % (total, PR['budgets']['total']), total <= PR['budgets']['total'])
# ---------------------------------------------------------------- normal audit against the starboard source (both parts)
def audit(pid, flags, tol):
    sm, cm = SRCM[pid], CM[pid]; Ws = world(sm, pid); Ts = tris_w(sm, pid); Ns = fnorm(Ts); Wc = world(cm, pid); Tc = tris_w(cm, pid); Nc = fnorm(Tc)
    SN = sm['N'] * FL; CN = cm['N'] * FL; UP, inv = np.unique(np.round(Ws, 5), axis=0, return_inverse=True); inv = inv.ravel(); at_ = {}; twist = set()
    for f in range(len(Ts)):
        for k in range(3):
            j = int(inv[sm['corners'][3 * f + k]]); at_.setdefault(j, []).append((f, k))
            if SN[3 * f + k] @ Ns[f] < 0: twist.add(j)
    cos1 = np.cos(np.radians(1.0)); vpos = []
    for p in Wc:
        dd = np.linalg.norm(UP - p, axis=1); j = int(dd.argmin()); vpos.append(j if dd[j] <= tol else -1)
    A = {'e409': [], 'srcVertex': [0, 0.0, 0], 'cut': [0, 0.0, 0, []], 'twistBad': 0, 'twistCorners': 0, 'blend': [0, 0], 'againstOffTwist': 0}
    for f in range(len(Tc)):
        cop = np.nonzero(Ns @ Nc[f] > cos1)[0]; pool = cop if len(cop) else np.arange(len(Ts))
        for k in range(3):
            i = 3 * f + k; flag = flags[i] if flags else 's'; n = CN[i]; j = vpos[cm['corners'][i]]
            if j >= 0:
                here = at_[j]; cand = [SN[3 * g + kk] for g, kk in here if Ns[g] @ Nc[f] > cos1] or [SN[3 * g + kk] for g, kk in here]; d_ = float(min(ang(e, n) for e in cand))
            else:
                _, _, tt = nearest(Tc[f, k][None, :], Ts[pool]); g = int(pool[int(tt[0])]); A_, B_, C_ = Ts[g]; v0, v1, v2 = B_ - A_, C_ - A_, Tc[f, k] - A_
                d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01
                b1 = (d11 * d20 - d01 * d21) / den; b2 = (d00 * d21 - d01 * d20) / den; d_ = float(ang((1 - b1 - b2) * SN[3 * g] + b1 * SN[3 * g + 1] + b2 * SN[3 * g + 2], n))
            if flags and flag in 'st':
                if j >= 0: A['srcVertex'][0] += 1; A['srcVertex'][1] = max(A['srcVertex'][1], d_); A['srcVertex'][2] += int(d_ > 0.05)
                else:
                    A['cut'][0] += 1; A['cut'][1] = max(A['cut'][1], d_); A['cut'][2] += int(d_ > 10.0)
                    if d_ > 1.0 and len(A['cut'][3]) < 12: A['cut'][3].append({'face': f, 'corner': k, 'devDeg': round(d_, 2), 'ueCm': [round(float(x), 1) for x in Tc[f, k]]})
            if j in twist: A['twistCorners'] += 1; A['twistBad'] += int(d_ > 0.05 or (bool(flags) and flag not in 'st'))
            if flag == 'b': A['blend'][0] += 1; A['blend'][1] += int(n @ Nc[f] < 0.1 or j in twist)
            if n @ Nc[f] < 0 and j not in twist: A['againstOffTwist'] += 1
            if float(ang(n, Nc[f])) < 0.01 and d_ > 1.0 and flag != 'p' and len(A['e409']) < 400:
                A['e409'].append({'face': f, 'corner': k, 'flag': flag, 'devDeg': round(d_, 2), 'sourceVertex': j >= 0, 'ueCm': [round(float(x), 1) for x in Tc[f, k]]})
    A['twistVertices'] = len(twist); return A
for pid, flags, tol in ((SHID, json.load(open(os.path.join(BUILD, 'data', 'normal-sources.json'), encoding='utf-8'))['parts'][SHID], 1e-3), (CID, None, 0.05)):
    if flags: assert len(flags) == len(CM[pid]['N'])
    A = audit(pid, flags, tol); R['parts'][pid]['normalAudit'] = {'e409Corners': len(A['e409']), 'e409Examples': A['e409'][:12], 'twistVertices': A['twistVertices'],
                                                                  'twistCorners': A['twistCorners'], 'againstFaceOffTwist': A['againstOffTwist']}
    chk('%s: no corner replaced by its face normal where the starboard source shades otherwise (E409-01 pattern: %d corners)' % (pid, len(A['e409'])), not A['e409'], A['e409'][:12])
    chk('%s: all %d corners at the %d designed twist vertices of the starboard source keep the source normal; no corner against its face elsewhere (%d)'
        % (pid, A['twistCorners'], A['twistVertices'], A['againstOffTwist']), A['twistBad'] == 0 and A['againstOffTwist'] == 0, {'bad': A['twistBad'], 'againstOffTwist': A['againstOffTwist']})
    if flags:
        R['parts'][pid]['normalSources'] = {k: flags.count(k) for k in 'stbfpo'}
        R['parts'][pid]['sourceNormals'] = {'atSourceVertices': A['srcVertex'][0], 'maxDevDeg': round(A['srcVertex'][1], 4), 'onCutVertices': A['cut'][0],
                                            'maxCutDevDeg': round(A['cut'][1], 3), 'cutOver1degExamples': A['cut'][3]}
        chk('%s: %d source-marked corners at source vertices equal the source explicit normal (max %.4f deg); %d support-cut corners follow the source interpolation (max %.2f deg <= 10)'
            % (pid, A['srcVertex'][0], A['srcVertex'][1], A['cut'][0], A['cut'][1]), A['srcVertex'][2] == 0 and A['cut'][2] == 0, R['parts'][pid]['sourceNormals'])
        chk('%s: %d blended corners face their triangle (dot >= 0.1), none on a twist vertex' % (pid, A['blend'][0]), A['blend'][1] == 0, {'bad': A['blend'][1]})
# ---------------------------------------------------------------- shoulder: the starboard front-lower corner, not the mirrored port shape
Wc = world(CM[SHID], SHID); Ts = tris_w(SRCM[SHID], SHID); TPm = tris_w(SRCM['part_02487'], 'part_02487') * FL
zone = (Wc[:, 0] >= -200) & (Wc[:, 0] <= -150) & (Wc[:, 2] >= -50) & (Wc[:, 2] <= 50); dm, _, _ = nearest(Wc[zone], TPm, pad=25.0); ds_, _, _ = nearest(Wc[zone], Ts)
R['parts'][SHID]['frontLowerCorner'] = {'zoneUeCm': 'x -200..-150, z -50..50', 'vertices': int(zone.sum()), 'maxToMirroredPortSourceCm': round(float(dm.max()), 2), 'maxToStarboardSourceCm': round(float(ds_.max()), 4)}
chk('%s: front-lower corner keeps the starboard shape (%d vertices: up to %.2f cm from the mirrored port source, %.4f cm from the starboard source)'
    % (SHID, int(zone.sum()), float(dm.max()), float(ds_.max())), zone.any() and float(dm.max()) > 10.0 and float(ds_.max()) <= 0.05)
# ---------------------------------------------------------------- UV padding (islands = triangles joined by shared UV edges)
def islands(uvs):
    par = list(range(len(uvs))); own = {}
    def root(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for t in range(len(uvs)):
        for k in range(3):
            e = tuple(sorted((tuple(np.round(uvs[t, k], 6)), tuple(np.round(uvs[t, (k + 1) % 3], 6)))))
            if e in own: par[root(t)] = root(own[e])
            else: own[e] = t
    return np.array([root(t) for t in range(len(uvs))])
def raster_ids(uvs, ids, S):
    M = np.full((S, S), -1, np.int64); px = uvs[..., 0] * S - 0.5; py = (1.0 - uvs[..., 1]) * S - 0.5
    for t in range(len(uvs)):
        x0, x1 = max(int(np.floor(px[t].min())), 0), min(int(np.ceil(px[t].max())), S - 1); y0, y1 = max(int(np.floor(py[t].min())), 0), min(int(np.ceil(py[t].max())), S - 1)
        if x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); X = X.ravel(); Y = Y.ravel(); (ax, ay), (bx, by), (cx, cy) = zip(px[t], py[t])
        dd = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(dd) < 1e-12: continue
        l1 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / dd; l2 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / dd; m = (l1 >= -1e-6) & (l2 >= -1e-6) & (1 - l1 - l2 >= -1e-6)
        M[Y[m], X[m]] = ids[t]
    return M
def padding(M, focus=None, cap=24):
    """grow every island one texel ring at a time (8-neighbour, all islands together); an island's padding = the last ring it grew alone"""
    lab = M.copy(); meet = {}; H, W_ = lab.shape
    for ring in range(1, cap + 1):
        new = lab.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy == 0 and dx == 0: continue
                src = np.full_like(lab, -1); src[max(-dy, 0):H + min(-dy, 0), max(-dx, 0):W_ + min(-dx, 0)] = lab[max(dy, 0):H + min(dy, 0), max(dx, 0):W_ + min(dx, 0)]
                clash = (src >= 0) & (new >= 0) & (src != new)
                if clash.any():
                    for a, b in set(zip(src[clash].tolist(), new[clash].tolist())):
                        for x in (a, b): meet.setdefault(x, ring - 1)
                take = (new < 0) & (src >= 0); new[take] = src[take]
        lab = new
    ids = set(np.unique(M[M >= 0]).tolist()) if focus is None else set(focus)
    pads = [meet.get(i, cap) for i in ids]; return min(pads or [cap]), sum(1 for p in pads if p < PR['atlas']['minPaddingPx'])
cm = CM[SHID]; S2 = PR['atlas']['size']; uvs = cm['UV']['UVMap'][k1_fbx.triangles(cm)]; isl = islands(uvs); M = raster_ids(uvs, isl, S2)
pad, short = padding(M); R['parts'][SHID]['uvPadding'] = {'islands': int(len(set(isl.tolist()))), 'minPaddingPx': int(pad), 'islandsBelowMin': int(short), 'pageCoverage': round(float((M >= 0).mean()), 4)}
chk('%s: own %d px page, every UV0 island owns >= %d px of padding (min %d px over %d islands)' % (SHID, S2, PR['atlas']['minPaddingPx'], pad, len(set(isl.tolist()))),
    short == 0, R['parts'][SHID]['uvPadding'])
# ---------------------------------------------------------------- shoulder textures: format, per-role values = the verified port page, no light in BC
BCI = Image.open(os.path.join(BUILD, 'textures', PR['material']['bc'])); ORI = Image.open(os.path.join(BUILD, 'textures', PR['material']['orm']))
chk('%s / %s: %d x %d RGB 8-bit PNG (BC sRGB, ORM linear R=AO G=roughness B=metallic)' % (PR['material']['bc'], PR['material']['orm'], S2, S2),
    BCI.size == ORI.size == (S2, S2) and BCI.mode == ORI.mode == 'RGB')
TL = json.load(open(os.path.join(BUILD, 'data', 'textures-log.json'), encoding='utf-8'))['perRole']
P0 = os.path.join(ART, 'candidate-port-section-p0'); PB = np.asarray(Image.open(os.path.join(P0, 'textures', 'T_K01Port_BC.png')).convert('RGB')); PO = np.asarray(Image.open(os.path.join(P0, 'textures', 'T_K01Port_ORM.png')).convert('RGB'))
PS = k1_fbx.batch_models(os.path.join(ART, 'candidate-port-section-p0r1', 'fbx', 'part_02487.fbx'), wanted={'part_02487'})['part_02487']
PRL = json.load(open(os.path.join(P0, 'data', 'roles.json'), encoding='utf-8'))['part_02487']; names = sorted(set(PRL))
RM = raster_ids(PS['UV']['UVMap'][k1_fbx.triangles(PS)], np.array([names.index(x) for x in PRL]), PB.shape[0]); cmp_ = {}; worst = 0
for role, st in TL.items():
    if role not in names: continue
    m = RM == names.index(role)
    port = {'bcMedianSrgb8': [int(np.median(PB[..., c][m])) for c in range(3)], 'roughMedian8': int(np.median(PO[..., 1][m])), 'metalMedian8': int(np.median(PO[..., 2][m]))}
    dd_ = max([abs(a - b) for a, b in zip(port['bcMedianSrgb8'], st['bcMedianSrgb8'])] + [abs(port['roughMedian8'] - st['roughMedian8']), abs(port['metalMedian8'] - st['metalMedian8'])])
    cmp_[role] = {'starboard': {k: st[k] for k in ('bcMedianSrgb8', 'roughMedian8', 'metalMedian8')}, 'portPage': port, 'maxDiff8bit': dd_}; worst = max(worst, dd_)
R['parts'][SHID]['textureVsPortPage'] = cmp_
chk('%s: per-role BC / roughness / metalness medians equal the verified port page at the port shoulder texels (max difference %d / 255)' % (SHID, worst), bool(cmp_) and worst <= 2, cmp_)
spread = max(b - a for st in TL.values() for a, b in st['bcP5P95Srgb8'])
chk('%s: BC carries no light, shadow or AO (per-role p5..p95 spread %d / 255 <= 6; AO only in ORM.R)' % (PR['material']['bc'], spread), spread <= 6, {r_: st['bcP5P95Srgb8'] for r_, st in TL.items()})
# ---------------------------------------------------------------- cowl: the port candidate mirrored, the starboard source where the two sources disagree
PC = k1_fbx.batch_models(os.path.join(ART, MP['from'].replace('/', os.sep)), wanted={PCID})[PCID]; cc = CM[CID]
oP, oS = np.asarray(MAN[PCID]['origin'], float), np.asarray(MAN[CID]['origin'], float); cY = float(MP['mirrorPlaneUeY'])
Pue = PC['V'] * 100.0 * FL + oP; Pue[:, 1] = 2 * cY - Pue[:, 1]; Vexp = (Pue - oS) * FL / 100.0
CMJ = json.load(open(os.path.join(BUILD, 'data', 'cowl-mirror.json'), encoding='utf-8')); snapped = sorted({s['candidateVertex'] for s in CMJ['contacts']['snappedList']})
flip = {r_['face'] for r_ in CMJ['reoriented']}; rest = {(r_['face'], r_['corner']) for r_ in CMJ['restoredCorners']}
order = np.concatenate([[s, s + 1, s + 2] if (s // 3) in flip else [s, s + 2, s + 1] for s in PC['starts']])
dv = np.abs(cc['V'] - Vexp).max(axis=1) * 100.0; others = np.setdiff1d(np.arange(len(dv)), snapped)
same = len(cc['V']) == len(PC['V']) and np.array_equal(cc['corners'], PC['corners'][order]) and np.array_equal(cc['starts'], PC['starts']) and np.array_equal(cc['mat'], PC['mat'])
mo, ms = float(dv[others].max()), (float(dv[snapped].max()) if snapped else 0.0)
chk('%s: vertices = the UE-frame mirror of %s (max %.1e cm), %d contact vertices on the starboard source (moved <= %.4f cm); corners reversed except %d re-oriented triangle(s) %s, polygon order and material indices kept'
    % (CID, PCID, mo, len(snapped), ms, len(flip), sorted(flip)), same and mo <= 1e-4 and ms <= MP['contactSnapMaxCm'])
Nexp = (PC['N'] * FL * FL * FL)[order]; dn = ang(cc['N'], Nexp); keepc = np.array([i for i in range(len(dn)) if (i // 3, i % 3) not in rest], int)
chk('%s: every corner except the %d restored ones = the mirrored port candidate normal (max %.4f deg)' % (CID, len(rest), float(dn[keepc].max())), float(dn[keepc].max()) <= 0.01)
why = {}
for r_ in CMJ['restoredCorners']: why[r_['why']] = why.get(r_['why'], 0) + 1
R['parts'][CID]['restoredCorners'] = why; R['parts'][CID]['reoriented'] = CMJ['reoriented']
du = max(float(np.abs(cc['UV'][k] - PC['UV'][k][order]).max()) for k in PC['UV'])
chk('%s: both UV layers = the port candidate, corner by corner (max |dUV| %.1e): the K01Port BC / ORM texels are reused unchanged' % (CID, du), du <= 1e-6)
RJ = json.load(open(os.path.join(BUILD, 'data', 'roles.json'), encoding='utf-8')); PRJ = json.load(open(os.path.join(P0, 'data', 'roles.json'), encoding='utf-8'))[PCID]
chk('%s: per-face roles = the port candidate roles (%d faces)' % (CID, len(PRJ)), RJ.get(CID) == PRJ)
SCJ = json.load(open(os.path.join(BUILD, 'data', 'slot-correspondence.json'), encoding='utf-8'))['faces']; dif = [r_ for r_ in SCJ if r_['slot'] != r_['starboardSourceSlot']]
notport = [r_['face'] for r_ in dif if r_['slot'] != r_['portSourceSlot']]; Wcc = world(cc, CID); places = {}
for r_ in dif:
    c = Wcc[cc['corners'][3 * r_['face']:3 * r_['face'] + 3]].mean(0); k = 'x %d..%d' % (c[0] // 50 * 50, c[0] // 50 * 50 + 50); places[k] = places.get(k, 0) + 1
R['parts'][CID]['slotDifferences'] = {'candidateFaces': len(dif), 'starboardSourceFaces': len({r_['starboardSourceFace'] for r_ in dif}), 'byPlace': places, 'notThePortSourceSlot': notport}
chk('%s: %d faces carry the port slot where the starboard source has the other one (on %d source faces; %s), each equal to the port source slot at the mirrored place'
    % (CID, len(dif), len({r_['starboardSourceFace'] for r_ in dif}), ', '.join('%s: %d' % kv for kv in sorted(places.items()))), not notport, {'notThePortSourceSlot': notport[:20]})
pages = []                                                                                 # the cowl islands on the reused port page (frozen, reported only)
for q, fbx in (('part_02484', 'candidate-port-section-p0/fbx/part_02484.fbx'), ('part_02487', 'candidate-port-section-p0r1/fbx/part_02487.fbx'), (PCID, MP['from'])):
    mq = k1_fbx.batch_models(os.path.join(ART, fbx.replace('/', os.sep)), wanted={q})[q]; tq = k1_fbx.triangles(mq)
    if q == 'part_02484': tq = tq[mq['mat'] == len(mq['slots']) - 1]
    pages.append(mq['UV']['UVMap'][tq])
allu = np.concatenate(pages); ids = islands(allu); off = len(pages[0]) + len(pages[1]); cow = set(ids[off:off + len(pages[2])].tolist())
cpad, cshort = padding(raster_ids(allu, ids, PB.shape[0]), focus=cow)
R['parts'][CID]['uvPaddingOnPortPage'] = {'islands': len(cow), 'minPaddingPx': int(cpad), 'islandsBelowMin': int(cshort), 'note': 'the reused frozen port page: reported, not rearranged (MAIN412)'}
R['checks'] = checks; R['passed'] = all(c['ok'] for c in checks); R['triangles'] = total
json.dump(R, open(os.path.join(BUILD, 'data', 'checks.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for c in checks: print('PASS' if c['ok'] else 'FAIL', c['name'], '' if c['ok'] else json.dumps(c['detail'], ensure_ascii=False)[:600])
print('K4_CHECK_DONE passed', R['passed'], 'checks', len(checks), 'triangles', total, 'cowl padding on the port page', R['parts'][CID]['uvPaddingOnPortPage'])
