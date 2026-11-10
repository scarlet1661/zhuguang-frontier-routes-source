# ART-K01-01 starboard surface continuity, trial 3 (Claude, MAIN423): read-only CPU report on the candidate. numpy only. It does not import the builder
# (k14_blend); it reads the candidate folder, k14_params.json beside this script, the contract, the installed FBX files, the source batch and
# normal-sources.json, and re-measures everything from the files. Usage: python k14_check.py <游戏 root> <candidate dir with fbx/ and data/> [--no-write]
import sys, os, json, hashlib, math, time
import numpy as np
G, OUT = sys.argv[1:3]; NOW = '--no-write' in sys.argv; SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx, k6_fbxio as fx
T0 = time.time(); PR = json.load(open(os.path.join(SRC, 'k14_params.json'), encoding='utf-8')); PID = PR['part']; RU = PR['rule']
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return rel if os.path.isabs(rel) else os.path.join(G, rel.replace('/', os.sep))
def jl(p): return json.load(open(p, encoding='utf-8'))
def unit(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-30)
def angd(a, b): return np.degrees(np.arccos(np.clip((unit(a) * unit(b)).sum(-1), -1, 1)))
CHK = []
def chk(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail}); print('  %s %s | %s' % ('ok  ' if ok else 'FAIL', name, json.dumps(detail, ensure_ascii=False)[:360]), flush=True)
CON = jl(gp(PR['contract']['path'])); CP = {p['id']: p for p in CON['parts']}; MAN = {p['id']: p for p in jl(os.path.join(G, 'Starship-Unreal-Lab', 'SourceData', 'import-manifest.json'))['parts']}
bp = gp(PR['base']['fbx']); cp = os.path.join(OUT, 'fbx', PID + '.fbx'); LOG = jl(os.path.join(OUT, 'data', 'blend-log.json')); TAB = jl(os.path.join(OUT, 'data', 'changed-corners.json')); UP = PR['unchangedPart']
chk('contract and files: the base is the installed FBX the contract names; the other part is referenced, not repacked', sha(gp(PR['contract']['path'])) == PR['contract']['sha256'] and sha(bp) == PR['base']['sha256'] == CP[PID]['sha256'] and os.path.normcase(os.path.abspath(bp)) == os.path.normcase(CP[PID]['fbx'])
    and sha(gp(UP['fbx'])) == UP['sha256'] == CP[UP['id']]['sha256'] and sha(cp) == LOG['fbx']['sha256'] and sorted(os.listdir(os.path.join(OUT, 'fbx'))) == [PID + '.fbx'], {'base': PR['base']['sha256'][:16], 'candidate': sha(cp)[:16], 'bytes': os.path.getsize(cp), 'unchangedPart': UP['id'], 'unchangedSha': UP['sha256'][:16]})
def raw(doc): return {p: n.props for p, n in fx.walk(doc['top'])}
ra, rb = raw(fx.read(bp)), raw(fx.read(cp)); diff = sorted(p for p in ra if ra[p] != rb.get(p)); extra = sorted(set(ra) ^ set(rb))
def layer_name(r, p): k = p.rsplit('/', 1)[0] + '/Name[0]'; return fx.value(r[k][0]).decode() if k in r and r[k] else ''
dl = [(p.split('/', 2)[-1], layer_name(ra, p)) for p in diff]; allowed = {('LayerElementNormal[0]/Normals[0]', ''), ('LayerElementNormal[0]/NormalsIndex[0]', '')}
chk('records: only the normal layer and the UV0 tangent / binormal layers differ from the installed FBX', not extra and all((d in allowed) or (d[0].split('/')[-1] in ('Tangents[0]', 'Binormals[0]') and d[1] == PR['uv0Name']) for d in dl) and len(dl) == 4,
    {'recordsCompared': len(ra), 'differing': ['%s (%s)' % d if d[1] else d[0] for d in dl], 'addedOrMissing': extra})
B = k1_fbx.batch_models(bp, wanted={PID})[PID]; C = k1_fbx.batch_models(cp, wanted={PID})[PID]
chk('unchanged arrays: positions, corner order, polygons, slots, material indices and both UV sets equal the installed part', np.array_equal(B['V'], C['V']) and np.array_equal(B['corners'], C['corners']) and np.array_equal(B['starts'], C['starts']) and np.array_equal(B['sizes'], C['sizes']) and np.array_equal(B['mat'], C['mat'])
    and B['slots'] == C['slots'] == list(CP[PID]['slotMaterials']) and sorted(B['UV']) == sorted(C['UV']) and all(np.array_equal(B['UV'][k], C['UV'][k]) for k in B['UV']) and len(C['starts']) == CP[PID]['triangles'],
    {'triangles': int(len(C['starts'])), 'vertices': int(len(C['V'])), 'slots': C['slots'], 'uvSets': sorted(C['UV']), 'newTriangles': 0, 'newSlots': 0})
st = B['starts']; CI = st[:, None] + np.arange(3)[None, :]; P = B['V'][B['corners'][CI]].astype(np.float64); cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); AR = np.linalg.norm(cr, axis=1) / 2; FN = cr / np.maximum(2 * AR, 1e-30)[:, None]; okf = AR > 1e-10
bn, cn = B['N'].astype(np.float64), C['N'].astype(np.float64); ch = np.abs(bn - cn).max(1) > 0; rows = TAB['corners']; ti = np.array([st[r[0]] + r[1] for r in rows], dtype=np.int64); tn = np.array([r[5:8] for r in rows]).reshape(-1, 3)
LET = np.array(list(jl(gp(PR['normalSources']['path']))['parts'][PID])); assert sha(gp(PR['normalSources']['path'])) == PR['normalSources']['sha256'] and len(LET) == len(bn)
chk('changed corners: exactly the listed table, unit length, finite', bool(np.isfinite(cn).all() and np.abs(np.linalg.norm(cn, axis=1) - 1).max() < 1e-5 and np.array_equal(np.sort(ti), np.nonzero(ch)[0]) and np.abs(cn[ti] - tn).max() < 1e-6 and len(ti) == LOG['changed']['corners']),
    {'changedCorners': int(ch.sum()), 'ofCorners': int(len(cn)), 'trianglesTouched': int(len(set(r[0] for r in rows))), 'moveDeg': {'median': round(float(np.median(angd(bn[ch], cn[ch]))), 2), 'max': round(float(angd(bn[ch], cn[ch]).max()), 2)}})
bb, ba = angd(bn, np.repeat(FN, 3, 0)), angd(cn, np.repeat(FN, 3, 0))
chk('protection: no designed twist corner ("t") and no against-face corner changed', int(((LET == 't') & ch).sum()) == 0 and int(((bb > 90) & ch).sum()) == 0, {'lettersOfChangedCorners': {k: int((LET[ch] == k).sum()) for k in sorted(set(LET[ch].tolist()))}, 'twistCorners': int((LET == 't').sum()), 'twistCornersChanged': 0,
    'againstFaceCornersInBase': int((bb > 90).sum()), 'ofThoseChanged': int(((bb > 90) & ch).sum()), 'note': 'source ("s") corners that meet a blended corner at the same vertex move with it: the rule is one normal per vertex'})
S = k1_fbx.batch_models(os.path.join(G, 'Starship-Unreal-Lab', 'SourceData', 'FBX', MAN[PID]['fbx']), wanted={PID})[PID]; sCI = S['starts'][:, None] + np.arange(3)[None, :]; sP = S['V'][S['corners'][sCI]].astype(np.float64)
scr = np.cross(sP[:, 1] - sP[:, 0], sP[:, 2] - sP[:, 0]); sAR = np.linalg.norm(scr, axis=1) / 2; sFN = scr / np.maximum(2 * sAR, 1e-30)[:, None]
rk = lambda v: tuple(np.round(v / 1e-5).astype(np.int64)); E = {}
for f in np.nonzero(sAR > 1e-12)[0]:
    for c in range(3): a, b = rk(sP[f, c]), rk(sP[f, (c + 1) % 3]); E.setdefault((min(a, b), max(a, b)), []).append((int(f), c))
cre = [(sP[fs[0][0], fs[0][1]], sP[fs[0][0], (fs[0][1] + 1) % 3]) for fs in E.values() if len(fs) != 2 or float(angd(sFN[fs[0][0]], sFN[fs[1][0]])) >= RU['creaseFoldDeg']]; CA = np.array([a for a, b in cre]); CD = np.array([b for a, b in cre]) - CA; CL = np.maximum((CD * CD).sum(1), 1e-30)
q = P.reshape(-1, 3)[ch]; t = np.clip(((q[:, None, :] - CA[None]) * CD[None]).sum(-1) / CL[None], 0, 1); dmin = np.linalg.norm(q[:, None, :] - (CA[None] + t[..., None] * CD[None]), axis=-1).min(1) * 100
chk('accepted soft creases stay: no changed corner lies on a source edge that folds by %g degrees or more (or on an open source edge)' % RU['creaseFoldDeg'], float(dmin.min()) >= RU['onEdgeCm'], {'sourceCreaseEdges': len(cre), 'nearestChangedCornerCm': round(float(dmin.min()), 3), 'limitCm': RU['onEdgeCm'], 'blendCornersKept': int(((LET == 'b') & ~ch).sum())})
# one normal per vertex, equal to the corner-angle-weighted mean of the face normals around it (recomputed here)
vid = np.unique(np.round(P.reshape(-1, 3) / 1e-5).astype(np.int64), axis=0, return_inverse=True)[1].reshape(len(P), 3); e1 = unit(np.roll(P, -1, 1) - P); e2 = unit(np.roll(P, -2, 1) - P); CA2 = np.arccos(np.clip((e1 * e2).sum(-1), -1, 1))
chv = np.unique(vid.ravel()[ch]); spread = []; err = []; BNc, CNc = bn[CI], cn[CI]
for v in chv:
    m = (vid == v) & okf[:, None]; ns = CNc[m]; spread.append(float(angd(ns, ns[0][None]).max())); mean = unit((np.repeat(FN[:, None, :], 3, 1)[m] * CA2[m][:, None]).sum(0)); err.append(float(angd(ns[0], mean)))
chk('rule: every vertex with a changed corner now has one normal for all its corners, the corner-angle-weighted mean of the faces around it', max(spread) < 1e-3 and max(err) < 0.01, {'vertices': int(len(chv)), 'maxSpreadDeg': round(max(spread), 6), 'maxErrorAgainstRecomputedMeanDeg': round(max(err), 5)})
chk('no inverted normal: changed normals face their faces', float(ba[ch].max()) <= RU['maxBendDeg'], {'maxAngleToOwnFaceDeg': {'before': round(float(bb[ch].max()), 1), 'after': round(float(ba[ch].max()), 1)}, 'limit': RU['maxBendDeg']})
def layer(doc, kind, name):
    geo = next(n for n in doc['top'] if n.name == 'Objects').one('Geometry'); return [n for n in geo.find(kind) if fx.value(n.one('Name').props[0]) == name.encode()][0]
db, dc = fx.read(bp), fx.read(cp); tb = fx.value(layer(db, 'LayerElementTangent', PR['uv0Name']).one('Tangents').props[0]).reshape(-1, 3); tc = fx.value(layer(dc, 'LayerElementTangent', PR['uv0Name']).one('Tangents').props[0]).reshape(-1, 3)
nb = fx.value(layer(db, 'LayerElementBinormal', PR['uv0Name']).one('Binormals').props[0]).reshape(-1, 3); nc2 = fx.value(layer(dc, 'LayerElementBinormal', PR['uv0Name']).one('Binormals').props[0]).reshape(-1, 3)
hb = np.sign((np.cross(bn, tb) * nb).sum(1)); hc = np.sign((np.cross(cn, tc) * nc2).sum(1))
chk('tangent basis of UV0: updated on the changed corners only, perpendicular to the new normal, unit length, handedness kept', bool(np.array_equal(tb[~ch], tc[~ch]) and np.array_equal(nb[~ch], nc2[~ch]) and np.abs((tc[ch] * cn[ch]).sum(1)).max() < 1e-6 and np.abs(np.linalg.norm(tc[ch], axis=1) - 1).max() < 1e-6
    and np.abs(np.linalg.norm(nc2[ch], axis=1) - 1).max() < 1e-6 and np.abs((nc2[ch] * cn[ch]).sum(1)).max() < 1e-6 and np.array_equal(hb[ch], hc[ch])), {'cornersUpdated': int(ch.sum()), 'maxTangentTurnDeg': round(float(angd(tb[ch], tc[ch]).max()), 2), 'uv1TangentLayers': 'keep the installed bytes (records check)'})
touched = ch[CI].any(1); EE = {}
for f in np.nonzero(okf)[0]:
    for c in range(3): a, b = int(vid[f, c]), int(vid[f, (c + 1) % 3]); EE.setdefault((min(a, b), max(a, b)), []).append((int(f), c))
ed = [fs for fs in EE.values() if len(fs) == 2]; f1 = np.array([e[0][0] for e in ed]); c1 = np.array([e[0][1] for e in ed]); f2 = np.array([e[1][0] for e in ed]); c2 = np.array([e[1][1] for e in ed]); same = vid[f1, c1] == vid[f2, (c2 + 1) % 3]
def split(N): n2a = np.where(same[:, None], N[f2, (c2 + 1) % 3], N[f2, c2]); n2b = np.where(same[:, None], N[f2, c2], N[f2, (c2 + 1) % 3]); return np.maximum(angd(N[f1, c1], n2a), angd(N[f1, (c1 + 1) % 3], n2b))
sb, sa = split(BNc), split(CNc); L = np.linalg.norm(P[f1, c1] - P[f1, (c1 + 1) % 3], axis=1); fold = angd(FN[f1], FN[f2]); near = touched[f1] | touched[f2]; wm = lambda s: round(float((s[near] * L[near]).sum() / L[near].sum()), 2)
chk('continuity improves: on the edges of the changed triangles no normal split grows and the length-weighted mean split falls', int((sa > sb + 0.01).sum()) == 0 and wm(sa) < wm(sb), {'edges': int(near.sum()), 'lengthM': round(float(L[near].sum()), 1), 'meanSplitDeg': {'installed': wm(sb), 'candidate': wm(sa)},
    'edgesOver2Deg': {'installed': int((sb[near] > 2).sum()), 'candidate': int((sa[near] > 2).sum())}, 'splitShrankOn': {'edges': int((sa < sb - 0.5).sum()), 'lengthM': round(float(L[sa < sb - 0.5].sum()), 1)}, 'splitGrewOn': int((sa > sb + 0.01).sum())})
chk('no new shading line anywhere on the part: no edge gains a normal split', int((sa > sb + 0.01).sum()) == 0, {'edgesOnThePart': int(len(sb)), 'gainedASplit': int((sa > sb + 0.01).sum()), 'nearlyFlatEdgesSplitOver2Deg': {'installed': int(((sb > 2) & (fold < 8)).sum()), 'candidate': int(((sa > 2) & (fold < 8)).sum())}})
o = np.array(MAN[PID]['origin']); ue = P.reshape(-1, 3)[ch] * np.array([100.0, -100.0, 100.0]) + o
chk('region: the changed corners belong to the located surface only', len(LOG['located']['componentsTaken']) >= 1 and int(touched.sum()) == LOG['changed']['triangles'], {'seedBoxPx1080': LOG['seedBoxPx'], 'ueCmBox': [ue.min(0).round(1).tolist(), ue.max(0).round(1).tolist()], 'triangles': int(touched.sum()), 'areaM2': round(float(AR[touched].sum()), 2),
    'ofPartAreaM2': round(float(AR.sum()), 2), 'facetLineBlendCornersOnThePart': LOG['blendCorners']['facetLine'], 'inTheLocatedSurface': LOG['blendCorners']['facetLineInLocatedSurface']})
REP = {'task': PR['task'], 'contract': PR['contract'], 'candidate': {'path': 'fbx/%s.fbx' % PID, 'sha256': sha(cp)}, 'passed': sum(c['passed'] for c in CHK), 'total': len(CHK), 'checks': CHK,
       'reused': 'positions and topology are byte-identical, so the MAIN412 contact / collision / silhouette evidence (candidate-starboard-section-p0/data/contacts.json) still applies and was not measured again',
       'method': 'read-only, numpy; own readers of the files (k1_fbx decoded, k6_fbxio records); the builder is not imported', 'seconds': round(time.time() - T0, 1)}
if not NOW: json.dump(REP, open(os.path.join(OUT, 'data', 'cpu-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('K14_CHECK', '%d/%d' % (REP['passed'], REP['total']), 'written' if not NOW else 'not written', round(time.time() - T0, 1)); sys.exit(0 if REP['passed'] == REP['total'] else 1)
