# ART-K01-01 shading repair (Claude, user request 2026-11-10): read-only CPU report on the candidate FBX set. numpy only. It does not import the builders
# (k12_fans / k12_roof / k12_build); it reads the candidate folder, k12_params.json beside this script, the frozen base files, the source batches and the
# frozen prep scope, and re-measures everything from the files. Usage: python k12_check.py <游戏 root> <candidate dir with fbx/, fbx-on-r2/, data/> [--no-write]
import sys, os, json, hashlib, time
import numpy as np
G, OUT = sys.argv[1:3]; NOW = '--no-write' in sys.argv; SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx, k6_fbxio as fx
T0 = time.time(); PR = json.load(open(os.path.join(SRC, 'k12_params.json'), encoding='utf-8')); HULL = PR['roof']['part']; RU = PR['fanRule']
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jl(p): return json.load(open(p, encoding='utf-8'))
def unit(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-30)
def angd(a, b): return np.degrees(np.arccos(np.clip((unit(a) * unit(b)).sum(-1), -1, 1)))
SD = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData'); MAN = jl(os.path.join(SD, 'import-manifest.json')); PM = {p['id']: p for p in MAN['parts']}; BL = jl(os.path.join(OUT, 'data', 'build-log.json'))
CHK = []
def chk(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail}); print('  %s %s | %s' % ('ok  ' if ok else 'FAIL', name, json.dumps(detail, ensure_ascii=False)[:330]), flush=True)
def geom(mm):
    assert (mm['sizes'] == 3).all(); st = mm['starts']; CI = st[:, None] + np.arange(3)[None, :]; P = mm['V'][mm['corners'][CI]].astype(np.float64); cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); AR = np.linalg.norm(cr, axis=1) / 2
    return CI, P, AR, cr / np.maximum(2 * AR, 1e-30)[:, None]
def topo(P, AR):
    nT = len(P); vid = np.unique(np.round(P.reshape(-1, 3) / 1e-5).astype(np.int64), axis=0, return_inverse=True)[1].reshape(nT, 3); f = np.repeat(np.arange(nT), 3); c = np.tile(np.arange(3), nT); k = (AR > 1e-10)[f]; f, c = f[k], c[k]
    a, b = vid[f, c], vid[f, (c + 1) % 3]; key = np.minimum(a, b).astype(np.int64) * (int(vid.max()) + 1) + np.maximum(a, b); o = np.argsort(key, kind='stable'); key, f, c = key[o], f[o], c[o]
    s = np.nonzero(np.r_[True, key[1:] != key[:-1]])[0]; two = s[np.diff(np.r_[s, len(key)]) == 2]; f1, c1, f2, c2 = f[two], c[two], f[two + 1], c[two + 1]; return f1, c1, f2, c2, vid[f1, c1] == vid[f2, (c2 + 1) % 3]
def split_of(CN, T):
    f1, c1, f2, c2, same = T; n2a = np.where(same[:, None], CN[f2, (c2 + 1) % 3], CN[f2, c2]); n2b = np.where(same[:, None], CN[f2, c2], CN[f2, (c2 + 1) % 3]); return np.maximum(angd(CN[f1, c1], n2a), angd(CN[f1, (c1 + 1) % 3], n2b))
def flat_measure(P, FN, T, split):
    f1, c1, f2, c2, same = T; fold = angd(FN[f1], FN[f2]); L = np.linalg.norm(P[f1, c1] - P[f1, (c1 + 1) % 3], axis=1); h = split > 2.0
    return {'hardFlatUnder3': {'edges': int((h & (fold < 3)).sum()), 'lengthM': round(float(L[h & (fold < 3)].sum()), 2)}, 'hard3to8': {'edges': int((h & (fold >= 3) & (fold < 8)).sum()), 'lengthM': round(float(L[h & (fold >= 3) & (fold < 8)].sum()), 2)}}
def raw(doc): return {p: n.props for p, n in fx.walk(doc['top'])}
NREC = ('LayerElementNormal[0]/Normals[0]', 'LayerElementNormal[0]/NormalsIndex[0]')
SCOPE = jl(gp(PR['roof']['scope']['path'])); assert sha(gp(PR['roof']['scope']['path'])) == PR['roof']['scope']['sha256']; ROOF = np.array([r[1] for r in SCOPE['blockFaces']['topAft']])
OFF = 1 << 20
def pack(ue): q = np.round(ue / 0.01).astype(np.int64) + OFF; return (q[:, 0] << 42) | (q[:, 1] << 21) | q[:, 2]
DATA = {}; tot = {'hardFlatBefore': 0.0, 'hardFlatAfter': 0.0, 'hard38Before': 0.0, 'hard38After': 0.0, 'changedCorners': 0}
for pid, spec in PR['parts'].items():
    print(pid, PM[pid]['name'], flush=True); bp = gp(spec['fbx']); cp = os.path.join(OUT, 'fbx', pid + '.fbx'); L = BL['parts'][pid]
    chk(pid + ' files: base is the frozen installed file, candidate is the logged one', sha(bp) == spec['sha256'] == L['base']['sha256'] and sha(cp) == L['candidate']['sha256'], {'base': spec['sha256'][:16], 'candidate': sha(cp)[:16], 'bytes': os.path.getsize(cp)})
    ra, rb = raw(fx.read(bp)), raw(fx.read(cp)); diff = sorted(p for p in ra if ra[p] != rb.get(p)); extra = sorted(set(ra) ^ set(rb))
    chk(pid + ' records: only the normal layer differs from the base', not extra and all(p.endswith(NREC) for p in diff) and len(diff) >= 1, {'recordsCompared': len(ra), 'differing': [p.split('/', 2)[-1] for p in diff], 'addedOrMissing': extra})
    B = k1_fbx.batch_models(bp)[pid]; C = k1_fbx.batch_models(cp)[pid]; CI, P, AR, FN = geom(B)
    chk(pid + ' decoded: positions, corner order, polygons, slots, material indices and both UV sets equal the base', np.array_equal(B['V'], C['V']) and np.array_equal(B['corners'], C['corners']) and np.array_equal(B['starts'], C['starts']) and np.array_equal(B['sizes'], C['sizes'])
        and np.array_equal(B['mat'], C['mat']) and B['slots'] == C['slots'] and sorted(B['UV']) == sorted(C['UV']) and all(np.array_equal(B['UV'][k], C['UV'][k]) for k in B['UV']), {'triangles': int(len(B['starts'])), 'slots': C['slots'], 'uvSets': sorted(C['UV'])})
    bn, cn = B['N'].astype(np.float64), C['N'].astype(np.float64); ch = np.abs(bn - cn).max(1) > 0; D = jl(os.path.join(OUT, 'data', 'normal-delta-%s.json' % pid)); dn = np.array([r[5:8] for r in D['corners']]).reshape(-1, 3); di = np.array([B['starts'][r[0]] + r[1] for r in D['corners']], dtype=np.int64)
    chk(pid + ' normals: unit length, finite, and the changed corners are exactly the table in data/normal-delta', bool(np.isfinite(cn).all() and np.abs(np.linalg.norm(cn, axis=1) - 1).max() < 1e-5 and np.array_equal(np.sort(di), np.nonzero(ch)[0]) and (len(di) == 0 or np.abs(cn[di] - dn).max() < 1e-6) and int(ch.sum()) == L['changedCorners']),
        {'changedCorners': int(ch.sum()), 'ofCorners': int(len(cn)), 'maxLengthError': float(np.abs(np.linalg.norm(cn, axis=1) - 1).max()), 'moveDeg': {'median': round(float(np.median(angd(bn[ch], cn[ch]))), 2), 'max': round(float(angd(bn[ch], cn[ch]).max()), 2)}})
    BN, CN = bn[CI], cn[CI]; T = topo(P, AR); sb, sa = split_of(BN, T), split_of(CN, T); fold = angd(FN[T[0]], FN[T[2]]); mb, ma = flat_measure(P, FN, T, sb), flat_measure(P, FN, T, sa)
    S = k1_fbx.batch_models(os.path.join(SD, 'FBX', PM[pid]['fbx']), wanted={pid})[pid]; sCI, sP, sAR, sFN = geom(S); sT = topo(sP, sAR); ms = flat_measure(sP, sFN, sT, split_of(S['N'].astype(np.float64)[sCI], sT))
    chk(pid + ' shading lines on flat or nearly flat surface: shorter than before', ma['hardFlatUnder3']['lengthM'] <= mb['hardFlatUnder3']['lengthM'] and ma['hard3to8']['lengthM'] <= mb['hard3to8']['lengthM'], {'what': 'edges whose two faces fold by less than 3 / 3 to 8 degrees but do not share their corner normals (more than 2 degrees apart at an end); length in m', 'sourcePart': ms, 'installed': mb, 'candidate': ma})
    worse = (fold < RU['flatDeg']) & (sa > np.maximum(sb, 2.0) + 0.01)
    chk(pid + ' no new shading line: no edge under %g degrees gains a normal split' % RU['flatDeg'], int(worse.sum()) == 0, {'edgesUnder8Deg': int((fold < RU['flatDeg']).sum()), 'gainedASplit': int(worse.sum())})
    bb, ba = angd(BN, FN[:, None, :]), angd(CN, FN[:, None, :]); chm = ch[CI]; okf = AR > 1e-10
    chk(pid + ' changed normals face their faces', float(ba[chm & okf[:, None]].max()) <= 60.0, {'maxAngleToOwnFaceDeg': round(float(ba[chm & okf[:, None]].max()), 1), 'limit': 60.0, 'againstFaceCornersInBase': int((bb > 90).sum()), 'ofThoseChanged': int(((bb > 90) & chm).sum())})
    WID = 2 * AR / np.maximum(np.maximum(np.maximum(np.linalg.norm(P[:, 1] - P[:, 0], axis=1), np.linalg.norm(P[:, 2] - P[:, 1], axis=1)), np.linalg.norm(P[:, 0] - P[:, 2], axis=1)), 1e-30) * 100
    inroof = np.zeros(len(P), bool); roofv = np.zeros(len(P), bool)
    if pid == HULL:                                                                 # faces that share a vertex with the roof block are moved by the roof step too
        inroof[ROOF] = True; vid = np.unique(np.round(P.reshape(-1, 3) / 1e-5).astype(np.int64), axis=0, return_inverse=True)[1].reshape(len(P), 3); rv = np.zeros(int(vid.max()) + 1, bool); rv[vid[ROOF].ravel()] = True; roofv = rv[vid].any(1)
    wide = (WID > RU['wideCm'])[:, None] & (bb < 2.0) & chm & ~roofv[:, None]; tilt = (ba - bb)[wide]
    chk(pid + ' wide flat faces stay flat (outside the rear roof step)', len(tilt) == 0 or float(tilt.max()) <= RU['wideTiltDeg'] + 0.01, {'what': 'corners of faces wider than %g cm that were within 2 degrees of their face normal and changed' % RU['wideCm'], 'corners': int(wide.sum()), 'maxNewTiltDeg': round(float(tilt.max()), 2) if len(tilt) else 0.0, 'limit': RU['wideTiltDeg']})
    if pid == HULL:
        GR = np.full(len(P), 'other', object)
        for k, v in SCOPE['blockFaces'].items(): GR[[r[1] for r in v]] = k
        for k, v in SCOPE['protectedSets'].items():
            if k != 'notProposed': GR[v['baseTriangles']] = k
        by = {}; tch = chm.any(1)
        for g in sorted(set(GR)): by[g] = {'triangles': int((GR == g).sum()), 'withAChangedCorner': int((tch & (GR == g)).sum())}
        m = lambda X, sel: round(float((X[sel].mean(1) * AR[sel]).sum() / AR[sel].sum()), 2); rsel = inroof & okf
        rs = np.array([r[0] for r in D['corners'] if r[9] in ('roof', 'both')], dtype=np.int64)
        chk(pid + ' rear roof step: every corner it moved is on a triangle that touches a roof-block vertex', len(rs) == L['changedByRoofStep'] > 0 and bool(roofv[rs].all()), {'roofTriangles': int(inroof.sum()), 'trianglesTouchingRoofVertices': int(roofv.sum()), 'changedCornersByRoofStep': L['changedByRoofStep'],
            'areaMeanAngleToOwnFaceDeg': {'before': m(bb, rsel), 'after': m(ba, rsel)}, 'changedTrianglesByPrepGroup': by})
    for k, a, b in (('hardFlatBefore', mb, 'hardFlatUnder3'), ('hardFlatAfter', ma, 'hardFlatUnder3'), ('hard38Before', mb, 'hard3to8'), ('hard38After', ma, 'hard3to8')): tot[k] += a[b]['lengthM']
    tot['changedCorners'] += int(ch.sum()); DATA[pid] = {'key': pack(P.reshape(-1, 3) * np.array([100.0, -100.0, 100.0]) + np.array(PM[pid]['origin'])), 'bn': BN.reshape(-1, 3), 'cn': CN.reshape(-1, 3), 'ch': chm.ravel()}
# ---------------------------------------------------------------- seams with other parts: a normal that agreed with a coincident corner of another part must still agree
print('seams', flush=True); SHARED = [0]; ALLK = np.unique(np.concatenate([d['key'] for d in DATA.values()])); ours = np.unique(np.concatenate([d['key'][d['ch']] for d in DATA.values()])); ENT = {}
byb = {}
for p in MAN['parts']:
    if p['id'] not in DATA: byb.setdefault(p['fbx'], []).append(p)
for fb, plist in sorted(byb.items()):
    models = k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={p['id'] for p in plist})
    for p in plist:
        mm = models.get(p['id'])
        if mm is None or mm['N'] is None or len(mm['N']) != len(mm['corners']): continue
        kq = pack(mm['V'][mm['corners']].astype(np.float64) * np.array([100.0, -100.0, 100.0]) + np.array(p['origin'])); hit = np.nonzero(np.isin(kq, ours))[0]; SHARED[0] += int(np.isin(ALLK, kq).sum())
        for i in hit: ENT.setdefault(int(kq[i]), []).append((p['id'], mm['N'][i].astype(np.float64), mm['N'][i].astype(np.float64)))
for pid, d in DATA.items():
    for i in np.nonzero(np.isin(d['key'], ours))[0]: ENT.setdefault(int(d['key'][i]), []).append((pid, d['bn'][i], d['cn'][i]))
seam = {'changedCornersAtAPositionSharedWithAnotherPart': 0, 'agreedWithAnotherPartBefore': 0, 'stillAgree': 0, 'broken': 0, 'brokenExamples': []}
for pid, d in DATA.items():
    for i in np.nonzero(d['ch'])[0]:
        oth = [e for e in ENT.get(int(d['key'][i]), []) if e[0] != pid]
        if not oth: continue
        seam['changedCornersAtAPositionSharedWithAnotherPart'] += 1; was = [e for e in oth if float(angd(d['bn'][i], e[1])) <= 1.0]
        if not was: continue
        seam['agreedWithAnotherPartBefore'] += 1
        if any(float(angd(d['cn'][i], e[2])) <= 1.0 for e in was): seam['stillAgree'] += 1
        else:
            seam['broken'] += 1
            if len(seam['brokenExamples']) < 8: seam['brokenExamples'].append({'part': pid, 'corner': int(i), 'other': was[0][0], 'nowDeg': round(float(angd(d['cn'][i], was[0][2])), 2)})
chk('seams: a changed normal that agreed (within 1 degree) with a coincident corner of another part still agrees', seam['broken'] == 0, dict(seam, positionsOfTheFivePartsSharedWithAnyOtherPart=SHARED[0], note='the exterior parts are separate shells that hardly share vertices, so this check has little to bite on', what='positions coincide after rounding to 0.01 cm in ship space; all 1,496 manifest parts read; the five candidate parts are compared with each other in their candidate state'))
# ---------------------------------------------------------------- the R2 variant of Hull_Main
r2b = gp(PR['onR2']['fbx']); r2c = os.path.join(OUT, 'fbx-on-r2', HULL + '.fbx'); ra, rb, rc = raw(fx.read(r2b)), raw(fx.read(r2c)), raw(fx.read(os.path.join(OUT, 'fbx', HULL + '.fbx'))); diff = sorted(p for p in ra if ra[p] != rb.get(p))
chk('fbx-on-r2: the pending R2 FBX with the same normal layer and nothing else', sha(r2b) == PR['onR2']['sha256'] and sha(r2c) == BL['onR2']['candidate']['sha256'] and not (set(ra) ^ set(rb)) and all(p.endswith(NREC) for p in diff) and len(diff) == 2 and all(rb[p] == rc[p] for p in diff),
    {'r2Base': PR['onR2']['sha256'][:16], 'candidate': sha(r2c)[:16], 'recordsCompared': len(ra), 'differing': [p.split('/', 2)[-1] for p in diff], 'normalRecordsEqualFbxHullMain': all(rb[p] == rc[p] for p in diff)})
tot = {k: round(v, 2) if isinstance(v, float) else v for k, v in tot.items()}
REP = {'task': PR['task'], 'candidate': {p: BL['parts'][p]['candidate']['sha256'] for p in PR['parts']}, 'onR2': BL['onR2']['candidate']['sha256'], 'totals': tot, 'passed': sum(c['passed'] for c in CHK), 'total': len(CHK), 'checks': CHK,
       'method': 'read-only, numpy; own readers of the files (k1_fbx decoded, k6_fbxio records); the builders are not imported', 'seconds': round(time.time() - T0, 1)}
if not NOW: json.dump(REP, open(os.path.join(OUT, 'data', 'cpu-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('K12_CHECK', '%d/%d' % (REP['passed'], REP['total']), json.dumps(tot), 'written' if not NOW else 'not written', round(time.time() - T0, 1))
sys.exit(0 if REP['passed'] == REP['total'] else 1)
