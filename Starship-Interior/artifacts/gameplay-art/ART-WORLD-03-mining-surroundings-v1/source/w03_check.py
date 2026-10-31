# ART-WORLD-03 P0 (Claude): read-only checker of the staging-p0 package. Reads the package and the pinned 游戏 inputs, never writes
# inside the package; the JSON report goes to a path outside it. Exit 1 when any check fails.
# Usage: python <package>/source/w03_check.py <package dir> <游戏 root> <report json outside the package>
import sys, os, json, hashlib, re, math
import numpy as np
PKG, ROOT, REPORT = [os.path.abspath(a) for a in sys.argv[1:4]]
if os.path.commonpath([PKG, REPORT]) == PKG:
    raise SystemExit('the report must be written outside the package')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import w03_kit as K, w03_verify as VF, exact_hull as EH, fbx_raw as FR
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
M = json.load(open(os.path.join(PKG, 'manifest.json'), encoding='utf-8')); R = []


def chk(name, ok, detail):
    R.append({'check': name, 'ok': bool(ok), 'detail': detail}); print('%-28s %s %s' % (name, 'OK  ' if ok else 'FAIL', json.dumps(detail, ensure_ascii=False, default=str)[:240]), flush=True)


# 1 file hashes
lines = [l.split('  ', 1) for l in open(os.path.join(PKG, 'SHA256SUMS'), encoding='utf-8').read().splitlines() if l.strip()]
listed = {p: h for h, p in lines}; files = sorted(os.path.relpath(os.path.join(dp, fn), PKG).replace(os.sep, '/') for dp, _, fs in os.walk(PKG) for fn in fs)
files = [p for p in files if p != 'SHA256SUMS']; bad = [p for p in files if p not in listed or sha(os.path.join(PKG, p)) != listed[p]]
chk('sha256sums', not bad and set(listed) == set(files), {'files': len(files), 'mismatchOrUnlisted': bad[:5], 'missing': sorted(set(listed) - set(files))[:5]})
# 2 flags
fl = M['flags']; chk('flags', fl == {'prototypeOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, fl)
# 3 pinned inputs
pin = {k: (sha(os.path.join(ROOT, p)) == h == M['inputs'][k]['sha256'] and p == M['inputs'][k]['path']) for k, (p, h) in K.PINS.items()}
chk('pinnedInputs', all(pin.values()), pin)
# 4 reuse of the installed port
inst, plan, port = K.installed(ROOT); reuse = {r['name']: r for r in M['reuse']}; prob = []
for q in inst:
    r = reuse.get(q['name'])
    if not r or r['sourcePath'] != q['sourcePath'] or r['sha256'] != q['sha256'] or sha(os.path.join(ROOT, q['sourcePath'])) != q['sha256']:
        prob.append(q['name'])
    elif r['proposedState'] != ('replaced' if q['name'] in ('SM_AGP005B_VistaGround', 'SM_AGP005B_VistaRidges') else 'kept'):
        prob.append(q['name'] + ' state')
chk('reuseInstalled', not prob and len(reuse) == len(inst) == 9, {'pieces': len(inst), 'problems': prob})
# 5 FBX read-back (raw, float64) vs OBJ, slots, convention of the installed AGP005B pieces
gs = lambda p: {k: v[-1] for k, v in FR.props70(FR.find(FR.parse_fbx(p), 'GlobalSettings')[0]).items() if k in ('UpAxis', 'UpAxisSign', 'FrontAxis', 'FrontAxisSign', 'CoordAxis', 'CoordAxisSign', 'UnitScaleFactor')}
ref = gs(os.path.join(ROOT, next(q for q in inst if q['name'] == 'SM_AGP005B_Floor')['sourcePath'])); U = {}; prob = []
for pc in M['pieces']:
    fp = os.path.join(PKG, pc['fbx']); r = K.raw_mesh(fp); g = gs(fp); F = np.array(r['polys'])
    obj = open(os.path.join(PKG, pc['obj']), encoding='utf-8').read().splitlines(); OV = np.array([[float(x) for x in l.split()[1:4]] for l in obj if l.startswith('v ')])
    OF = np.array([[int(x) - 1 for x in l.split()[1:4]] for l in obj if l.startswith('f ')]); us = [l.split()[1] for l in obj if l.startswith('usemtl ')]
    tol = 1e-3 if pc['group'] == 'farTerrain' else 2e-4
    ok = (g == ref and abs(r['lcl']['Lcl Rotation'][2] - 180.0) < 1e-4 and F.ndim == 2 and F.shape[1] == 3 and np.array_equal(F, OF) and OV.shape == r['B'].shape
          and np.abs(OV - r['B']).max() <= tol and r['slots'] == pc['slots'] and len(F) == pc['triangles'] and set(us) <= set(pc['slots'])
          and {s: int((r['slot'] == k).sum()) for k, s in enumerate(r['slots'])} == pc['triangleSlots'])
    if not ok:
        prob.append(pc['unit'])
    U[pc['unit']] = {'rec': pc, 'V': r['B'], 'F': F, 'S': r['slot'], 'raw': r['raw']}
chk('fbxReadBack', not prob, {'pieces': len(U), 'convention': ref, 'problems': prob})
# 6 axis witnesses
prob = []
for pc in M['pieces']:
    raw = U[pc['unit']]['raw']
    for w in pc['axisWitnesses']:
        B, ue, rw = np.array(w['B']), np.array(w['UEcm']), raw[w['vertex']]
        if not (np.allclose(rw, w['rawFbx'], atol=1e-9) and np.allclose([B[1], -B[0], B[2]], rw, atol=1e-6) and np.allclose(ue, 100 * np.array([B[1], B[0], B[2]]), atol=1e-4)
                and np.allclose(ue, 100 * np.array([rw[0], -rw[1], rw[2]]), atol=1e-4)):
            prob.append((pc['unit'], w['vertex']))
chk('axisWitnesses', not prob, {'witnesses': sum(len(p['axisWitnesses']) for p in M['pieces']), 'problems': prob[:4]})
# 7 seams: watertight terrain, near/far border nodes present in both groups
ok, det = VF.watertight(U); SJ = json.load(open(os.path.join(PKG, 'data', 'seams.json'), encoding='utf-8'))
border = {tuple(np.float32(v).astype(np.float64)) for v in SJ['nearFarBorderNodesB']}
nearV = {tuple(v) for n, u in U.items() if u['rec']['group'] == 'nearTerrain' for v in u['V'].tolist()}
farV = {tuple(v) for n, u in U.items() if u['rec']['group'] == 'farTerrain' for v in u['V'].tolist()}
det.update(borderNodes=len(border), inNear=len(border & nearV), inFar=len(border & farV))
chk('seamsWatertight', ok and len(border) == SJ['nearFarBorderCount'] == len(border & nearV) == len(border & farV), det)
ok1, d1 = VF.upward(U); ok2, d2 = VF.ue_degenerate(U); chk('facesUpAndUeDegenerate', ok1 and ok2, {'downFaces': d1, 'ueDropped': d2})
# 8 preserved ground and paint
G = K.Ground(ROOT); ok, det = VF.preserved_flat(U, G); chk('preservedZonesAtGG', ok and det['nodes'] > 1000, det)
S = VF.Surface(U, cell=1.0); ok, det = VF.paint_above(U, S); chk('paintAboveTerrain', ok, det)
P = U['SM_W03_GroundPaint']; vg = K.raw_mesh(os.path.join(ROOT, next(q for q in inst if q['name'] == 'SM_AGP005B_VistaGround')['sourcePath'])); prob = []


def tri_area(T):
    return 0.5 * np.abs((T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 1, 1] - T[:, 0, 1]) * (T[:, 2, 0] - T[:, 0, 0]))


def poly_area(Q):
    return 0.5 * abs(sum(Q[i, 0] * Q[(i + 1) % len(Q), 1] - Q[(i + 1) % len(Q), 0] * Q[i, 1] for i in range(len(Q))))
pkey = [tuple(v) for v in P['raw'].tolist()]; DEV = {d['installedPolygonIndex']: d for d in M.get('groundPaintDeviations', [])}
toraw = lambda b: (float(b[1]), -float(b[0]), float(b[2]))
for k, poly in enumerate(vg['polys'][1:], 1):
    Q = {tuple(q) for q in vg['raw'][poly].tolist()}                 # raw float values, compared exactly (polygons may share corners)
    if k in DEV:                                                     # declared one-step float32 snap (manifest groundPaintDeviations)
        fr, to = toraw(DEV[k]['fromB']), toraw(DEV[k]['toB']); assert fr in Q and np.abs(np.subtract(fr, to)).max() < 1e-5, 'deviation not a one-step snap'
        Q = (Q - {fr}) | {to}
    if not Q <= set(pkey):
        prob.append((k, 'vertex not copied verbatim')); continue
    tris = [i for i, t in enumerate(P['F']) if all(pkey[j] in Q for j in t)]; sl = {P['rec']['slots'][P['S'][i]] for i in tris}
    if sl != {vg['slots'][vg['slot'][k]]} or abs(tri_area(P['V'][P['F'][tris]]).sum() - poly_area(vg['B'][poly])) > 1e-3:
        prob.append((k, sorted(sl)))
chk('paintVerbatimInstalledZones', not prob and len(DEV) <= 1, {'installedZonePolygons': len(vg['polys']) - 1, 'declaredSnaps': list(DEV), 'problems': prob})
# 9 protected volumes and the original apron
KO = K.keepouts(ROOT); ok, det = VF.keepout_hits(U, KO); chk('keepoutVolumes', ok, det)
inapron = sum(int(((np.abs(u['V'][:, 0]) < 61) & (np.abs(u['V'][:, 1]) < 71) & (u['V'][:, 2] > K.GG + 1e-6)).sum()) for u in U.values())
chk('apronNothingNew', inapron == 0, {'verticesAboveGroundInApron': inapron, 'note': 'pad, boarding reserve, door / stairs, cargo lift and handling area all lie in x +-61, y +-71'})
# 10 budgets and extents
tri = {g: sum(len(u['F']) for u in U.values() if u['rec']['group'] == g) for g in ('nearTerrain', 'farTerrain', 'paint', 'refs')}
ext = {n: float(np.abs(u['V'][:, :2]).max()) for n, u in U.items() if u['rec']['group'] in ('nearTerrain', 'farTerrain')}
okx = all(ext[n] <= (K.NEAR if U[n]['rec']['group'] == 'nearTerrain' else K.FAR) + 1e-3 for n in ext)
chk('budgetsAndExtents', tri['nearTerrain'] <= 60000 and tri['farTerrain'] <= 40000 and okx and tri == M['triangles'], {'triangles': tri, 'maxAbsXY': ext})
# 11 collision proposals
C = json.load(open(os.path.join(PKG, 'data', 'collision_proposals.json'), encoding='utf-8'))['proposals']; prob = []
ids = [c['id'] for c in C]
for c in C:
    if c['enabledByDefault'] is not False or not set(c['partIds']) <= set(U):
        prob.append((c['id'], 'flag / parts'))
    if c['shape'] == 'convex':
        v = EH.verify(np.array(c['pointsB']), c['hullFaces'])
        if not v['ok'] or c['hullVertexCount'] > 64:
            prob.append((c['id'], 'hull'))
        lo, hi = np.min(c['pointsB'], 0), np.max(c['pointsB'], 0)
    elif c['shape'] == 'box':
        lo, hi = np.array(c['centre']) - c['half'], np.array(c['centre']) + c['half']
    else:
        continue
    for k, (mn, mx) in KO.items():
        if (hi > mn).all() and (lo < mx).all():
            prob.append((c['id'], 'keepout ' + k))
chk('collisionProposals', not prob and len(set(ids)) == len(ids) and len(C) == M['collision']['proposals'], {'proposals': len(C), 'problems': prob[:5]})


# 12 coplanar overlaps: paint triangles at equal z, and paint / terrain horizontal faces vs kept installed horizontal faces
def clip(subject, clipper):
    out = subject
    for i in range(len(clipper)):
        a, b = clipper[i], clipper[(i + 1) % len(clipper)]; inp = out; out = []
        side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]; sp, sq = side(p), side(q)
            if sp >= 0:
                out.append(p)
            if (sp >= 0) != (sq >= 0):
                t = sp / (sp - sq); out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        if not out:
            return 0.0
    return poly_area(np.array(out)) if len(out) >= 3 else 0.0


def ccw(T):
    return T if (T[1][0] - T[0][0]) * (T[2][1] - T[0][1]) - (T[1][1] - T[0][1]) * (T[2][0] - T[0][0]) > 0 else T[::-1]
flat = []
for n, u in U.items():
    T = u['V'][u['F']]; h = np.abs(T[:, :, 2] - T[:, :1, 2]).max(1) < 1e-9
    flat += [(n, T[i, 0, 2], [tuple(p[:2]) for p in ccw(T[i].tolist())]) for i in np.nonzero(h)[0] if n == 'SM_W03_GroundPaint' or abs(T[i, 0, 2] - K.GG) < 1e-9]
for q in inst:
    if q['name'] in ('SM_AGP005B_VistaGround', 'SM_AGP005B_VistaRidges'):
        continue
    r = K.raw_mesh(os.path.join(ROOT, q['sourcePath'])); piv = np.array(q['pivot_ue_cm']) / 100.0; V = r['B'] + np.array([piv[1], piv[0], piv[2]])
    for p in r['polys']:
        Z = V[p, 2]
        if np.abs(Z - Z[0]).max() < 1e-9:
            for k in range(1, len(p) - 1):
                flat.append((q['name'], Z[0], [tuple(x) for x in ccw(V[[p[0], p[k], p[k + 1]], :2].tolist())]))
groups = {}
for e in flat:
    groups.setdefault(round(float(e[1]), 6), []).append(e)
hits, pairs = [], 0
for zk, es in groups.items():                               # W03 paint vs anything, W03 terrain vs installed (terrain-terrain neighbours skipped)
    paint = [e for e in es if e[0] == 'SM_W03_GroundPaint']; terr = [e for e in es if e[0].startswith('SM_W03') and e[0] != 'SM_W03_GroundPaint']
    other = [e for e in es if not e[0].startswith('SM_W03')]
    cand = [(paint[i], paint[j]) for i in range(len(paint)) for j in range(i + 1, len(paint))] + [(p, e) for p in paint for e in terr + other]
    if terr and other:
        tb = np.array([[np.min(np.array(e[2]), 0), np.max(np.array(e[2]), 0)] for e in terr])
        for o in other:
            ob = np.array(o[2]); lo, hi = ob.min(0), ob.max(0)
            cand += [(terr[k], o) for k in np.nonzero((tb[:, 1] > lo).all(1) & (tb[:, 0] < hi).all(1))[0]]
    for ea, eb in cand:
        a, b = np.array(ea[2]), np.array(eb[2])
        if (a.max(0) <= b.min(0)).any() or (b.max(0) <= a.min(0)).any():
            continue
        pairs += 1; ar = clip(list(map(tuple, a)), list(map(tuple, b)))
        if ar > 1e-6:
            hits.append((ea[0], eb[0], zk, round(ar, 6)))
chk('coplanarOverlaps', not hits, {'horizontalFacesCompared': len(flat), 'pairsTested': pairs, 'overlapsOver1mm2': hits[:5]})
# 13 keyframes, boards, diagnostics
kf = M['keyframes']; pv = sorted(os.listdir(os.path.join(PKG, 'previews'))); dg = sorted(os.listdir(os.path.join(PKG, 'diagnostic')))
okk = (len(kf) == 4 and sorted((k['group'], k['view'].split()[0]) for k in kf) == [('A_approach', 'first-person'), ('A_approach', 'third-person'), ('B_landing', 'first-person'), ('B_landing', 'third-person')]
       and pv == sorted(k['board'].split('/')[-1] for k in kf) and all(k['synthetic'] for k in kf) and all('诊断' in d['label'] for d in M['diagnostics'])
       and dg == sorted(d['board'].split('/')[-1] for d in M['diagnostics']))
chk('keyframesAndDiagnostics', okk, {'keyframeBoards': pv, 'diagnosticBoards': dg})
# 14 README order, relative source paths
rd = open(os.path.join(PKG, 'README.md'), encoding='utf-8').read(); heads = re.findall(r'^## (.+)$', rd, re.M)
abs_hits = []; ABS = re.compile(r'(?<![A-Za-z])[A-Za-z]:[\\/]+(?!Windows[\\/]+Fonts)[^\s"\']{3,}|' + '/' + 'Us' + r'ers/[^\s"\']+')
for dp, _, fs in os.walk(PKG):
    for fn in fs:
        if fn.endswith(('.py', '.json', '.md')):
            t = open(os.path.join(dp, fn), encoding='utf-8').read()
            for m in ABS.finditer(t):
                abs_hits.append((os.path.relpath(os.path.join(dp, fn), PKG), m.group(0)[:60]))
chk('readmeAndRelativePaths', len(heads) >= 2 and heads[0].startswith('0 边界') and heads[1].startswith('1 具体改进建议') and not abs_hits
    and os.path.isfile(os.path.join(PKG, 'source', 'W03_P0.blend')), {'firstSections': heads[:3], 'absolutePaths': abs_hits[:5]})
ok = all(r['ok'] for r in R)
json.dump({'package': os.path.basename(PKG), 'ok': ok, 'checks': R}, open(REPORT, 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=str)
print('W03_CHECK', 'OK' if ok else 'FAILED', '%d/%d' % (sum(r['ok'] for r in R), len(R)), flush=True)
sys.exit(0 if ok else 1)
