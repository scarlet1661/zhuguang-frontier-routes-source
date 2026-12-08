# ART-K01-01 (Claude, MAIN406 backup): same-package assembly mapping - the 4 cowl / aft-seal candidates with the frozen main 8 (Python + numpy, no Blender).
# Everything is read from the files:
#  1. seams: each backup part's vertex positions within 2.0 cm of each neighbouring part (UE cm, point to triangle), for the installed source assembly
#     and for the candidate assembly (main 8 = candidate-p0 FBX, backup = this build, all other parts = source FBX); per contact, how far the gap grew;
#     the main parts' positions against the backup surface the same way;
#  2. material reuse: every backup corner's UV0 inside one flat swatch of the frozen main texture set, textures = the candidate-p0 bytes;
#  3. rollback: the installed uasset bytes of all 12 parts still equal the source-index SHA;
#  4. FBX identity: SHA, triangles, one model per file, no LOD group, no collision model; each backup part compared with p0 by content.
# Usage: python k1_assembly.py <游戏 root> <source dir> <backup build dir> <main package dir> <p0 backup package dir> <package name> <out json>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
G, SRC, BK, MAINP, P0, NAME, OUT = sys.argv[1:8]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
GAP, TOUCH, GROW = 2.0, 0.1, 0.05                                                   # cm: contact band of build / check, touching, allowed gap growth
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p): return json.load(open(p, encoding='utf-8'))
LAB = os.path.join(G, 'Starship-Unreal-Lab')
SI = {p['id']: p for p in jl(os.path.join(LAB, 'Automation', 'Evidence', 'Exterior406', 'source-index.json'))['parts']}
MAN = {p['id']: p for p in jl(os.path.join(LAB, 'SourceData', 'import-manifest.json'))['parts']}
MAIN_IDS = sorted(k for k, v in SI.items() if v['phase'] == 'main'); BK_IDS = sorted(k for k, v in SI.items() if v['phase'] == 'backup')
assert len(MAIN_IDS) == 8 and len(BK_IDS) == 4, (MAIN_IDS, BK_IDS)
CJ = jl(os.path.join(BK, 'data', 'candidate.json')); BL = jl(os.path.join(BK, 'data', 'build-log.json'))
assert sorted(CJ['parts']) == BK_IDS and CJ['materials'] == {'K01Ext': {}}, 'unexpected backup candidate spec'
# ---------------------------------------------------------------- frozen main package: every file used here must equal its SHA256SUMS line
LISTED = {}
for line in open(os.path.join(MAINP, 'SHA256SUMS.txt'), encoding='utf-8'):
    if line.strip(): h, rel = line.rstrip('\n').split('  ', 1); LISTED[rel] = h
def main_file(rel):
    h = sha(os.path.join(MAINP, rel)); assert LISTED.get(rel) == h, ('main package file differs from its SHA256SUMS', rel); return h
PFX = '../' + os.path.basename(os.path.normpath(MAINP)) + '/'
assert CJ['swatchesFrom'] == PFX + 'data/candidate.json', CJ['swatchesFrom']
TEX = {}
for k, rel in sorted(CJ['textures'].items()):
    assert rel.startswith(PFX), rel; mrel = rel[len(PFX):]
    TEX[k] = {'path': rel, 'sha256': main_file(mrel), 'bytes': os.path.getsize(os.path.join(MAINP, mrel)), 'sameBytesAs': 'candidate-p0/' + mrel}
main_file('data/candidate.json'); main_file('data/materials.json')
SW = jl(os.path.join(MAINP, 'data', 'candidate.json'))['swatches']; MATS = jl(os.path.join(MAINP, 'data', 'materials.json'))
assert sorted(MATS['instances']) == ['MI_K01Ext'], MATS['instances']
IMG = {k: np.asarray(Image.open(os.path.join(MAINP, TEX[k]['sameBytesAs'].split('/', 1)[1])).convert('RGB')).astype(float) for k in ('bc', 'orm')}
SWATCH = {}
for role, s in SW.items():                                                          # the texels a swatch UV region samples (+1 px for bilinear)
    (cu, cv), (hu, hv) = s['uvCentre'], s['uvHalf']; S = IMG['bc'].shape[0]
    x0, x1 = int(np.floor((cu - hu) * S)) - 1, int(np.ceil((cu + hu) * S)) + 1; y0, y1 = int(np.floor((1 - cv - hv) * S)) - 1, int(np.ceil((1 - cv + hv) * S)) + 1
    b = IMG['bc'][y0:y1, x0:x1].reshape(-1, 3); o = IMG['orm'][y0:y1, x0:x1].reshape(-1, 3)
    SWATCH[role] = {'uvCentre': [cu, cv], 'uvHalf': [hu, hv], 'baseColorSrgb8': [int(round(v)) for v in b.mean(0)],
                    'ormAoRoughMetal8': [int(round(v)) for v in o.mean(0)], 'flatWithin8bit': int(max(np.ptp(b, 0).max(), np.ptp(o, 0).max()))}
# ---------------------------------------------------------------- geometry: source FBX for every part involved, candidates for the 12
def box(pid): return np.asarray(MAN[pid]['boundsMin'], float), np.asarray(MAN[pid]['boundsMax'], float)
VIS = sorted(pid for pid, p in MAN.items() if p.get('fbx') and p.get('slots'))
def neighbours(pid):
    a0, a1 = box(pid); return sorted(q for q in VIS if q != pid and np.all(box(q)[0] <= a1 + GAP) and np.all(a0 <= box(q)[1] + GAP))
NB = {pid: neighbours(pid) for pid in BK_IDS}
need = set(BK_IDS) | set(MAIN_IDS) | {q for v in NB.values() for q in v}
SRCM = {}
for fb in sorted({MAN[q]['fbx'] for q in need}):
    SRCM.update(k1_fbx.batch_models(os.path.join(LAB, 'SourceData', 'FBX', fb), wanted={q for q in need if MAN[q]['fbx'] == fb}))
assert need <= set(SRCM), sorted(need - set(SRCM))
CANDM = {pid: k1_fbx.batch_models(os.path.join(MAINP, 'fbx', pid + '.fbx'), wanted={pid})[pid] for pid in MAIN_IDS}
CANDM.update({pid: k1_fbx.batch_models(os.path.join(BK, CJ['parts'][pid]['fbx']), wanted={pid})[pid] for pid in BK_IDS})
for pid in MAIN_IDS: main_file('fbx/%s.fbx' % pid)
def geo(pid, state): return CANDM[pid] if (state == 'candidate' and pid in CANDM) else SRCM[pid]
def world(mm, pid): return mm['V'] * np.array([100.0, -100.0, 100.0]) + np.asarray(MAN[pid]['origin'], float)
def tri_world(mm, pid): return world(mm, pid)[mm['corners'][k1_fbx.triangles(mm)]]
def positions(pid, state): return np.unique(np.round(world(geo(pid, state), pid), 6), axis=0)
def seg_d(P, A, B):
    AB = B - A; t = np.clip(((P - A) * AB).sum(-1) / np.maximum((AB * AB).sum(-1), 1e-30), 0.0, 1.0)
    return np.linalg.norm(P - (A + t[..., None] * AB), axis=-1)
def min_dist(P, T):                                                                  # points (n,3) to triangles (m,3,3): nearest distance per point
    if len(P) == 0: return np.zeros(0)
    lo, hi = P.min(0) - GAP - 1.0, P.max(0) + GAP + 1.0; T = T[np.all(T.max(1) >= lo, axis=1) & np.all(T.min(1) <= hi, axis=1)]
    if len(T) == 0: return np.full(len(P), np.inf)
    A, B, C = T[:, 0], T[:, 1], T[:, 2]; AB, AC = B - A, C - A; N = np.cross(AB, AC); nn = np.linalg.norm(N, axis=-1)
    d00, d01, d11 = (AB * AB).sum(-1), (AB * AC).sum(-1), (AC * AC).sum(-1); den = d00 * d11 - d01 * d01; ok = (den > 1e-12) & (nn > 1e-9)
    out = np.empty(len(P))
    for i in range(0, len(P), 32):
        p = P[i:i + 32, None, :]; AP = p - A; d20, d21 = (AP * AB).sum(-1), (AP * AC).sum(-1)
        with np.errstate(divide='ignore', invalid='ignore'):
            v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den; pl = np.abs((AP * N).sum(-1)) / nn
        inside = ok & (v >= 0) & (w >= 0) & (v + w <= 1)
        e = np.minimum(np.minimum(seg_d(p, A, B), seg_d(p, B, C)), seg_d(p, C, A))
        out[i:i + 32] = np.where(inside, pl, e).min(axis=1)
    return out
def kept(P, Q, tol=1e-4):                                                            # how many of positions P exist in Q (within tol cm)
    return int(sum(1 for p in P if np.min(np.abs(Q - p).max(axis=1)) <= tol)) if len(P) and len(Q) else 0
def rnd(x): return None if not np.isfinite(x) else round(float(x), 3)
# ---------------------------------------------------------------- seams
SEAMS = {}
for pid in BK_IDS:
    Ps, Pc = positions(pid, 'source'), positions(pid, 'candidate'); anyc = np.zeros(len(Ps), bool); rows = {}; quiet = []
    for q in NB[pid]:
        Ts, Tc = tri_world(geo(q, 'source'), q), tri_world(geo(q, 'candidate'), q)
        ds, dc_own = min_dist(Ps, Ts), min_dist(Pc, Tc); cs = ds <= GAP
        if not cs.any() and not (dc_own <= GAP).any(): quiet.append(q); continue
        anyc |= cs; dsame = min_dist(Ps[cs], Tc)                                      # the same source contact positions against the assembled neighbour
        row = {'name': MAN[q]['name'], 'sourcePath': MAN[q]['sourcePath'],
               'assembledFrom': 'candidate-p0' if q in MAIN_IDS else (NAME if q in BK_IDS else 'installed source (unchanged)'),
               'positionsWithin2cm': {'source': int(cs.sum()), 'candidate': int((dc_own <= GAP).sum())},
               'touchingWithin0.1cm': {'source': int((ds <= TOUCH).sum()), 'candidate': int((dc_own <= TOUCH).sum())},
               'minGapCm': {'source': rnd(ds.min()), 'candidate': rnd(dc_own.min())},
               'maxGapGrowthCm': rnd((dsame - ds[cs]).max()) if cs.any() else None}
        if q in MAIN_IDS or q in BK_IDS:                                              # the other side of the seam: its positions against this part
            Qs, Qc = positions(q, 'source'), positions(q, 'candidate'); Ss, Sc = tri_world(geo(pid, 'source'), pid), tri_world(geo(pid, 'candidate'), pid)
            rs = min_dist(Qs, Ss); rc = min_dist(Qc, Sc); qs = rs <= GAP
            row['otherSide'] = {'positionsWithin2cm': {'source': int(qs.sum()), 'candidate': int((rc <= GAP).sum())},
                                'sourceContactsKeptInCandidate': kept(Qs[qs], Qc), 'maxGapGrowthCm': rnd((min_dist(Qs[qs], Sc) - rs[qs]).max()) if qs.any() else None}
        rows[q] = row
    SEAMS[pid] = {'contactPositions': {'source': int(anyc.sum()), 'keptExactlyInCandidate': kept(Ps[anyc], Pc)}, 'sealFaces': BL['swatchUse'][pid].get('seal', 0),
                  'neighbours': rows, 'boxesWithin2cmWithoutContact': quiet}
# ---------------------------------------------------------------- material reuse on the backup parts
def swatch_faces(mm):
    uv = mm['UV']['UVMap']; names = sorted(SW); role = np.full(len(uv), -1)
    for k, r in enumerate(names):
        (cu, cv), (hu, hv) = SW[r]['uvCentre'], SW[r]['uvHalf']
        role[(role < 0) & (np.abs(uv[:, 0] - cu) <= hu + 1e-6) & (np.abs(uv[:, 1] - cv) <= hv + 1e-6)] = k
    faces, mixed = {}, 0
    for s, n in zip(mm['starts'], mm['sizes']):
        rr = set(role[s:s + n].tolist())
        if len(rr) != 1 or -1 in rr: mixed += 1; continue
        nm = names[rr.pop()]; faces[nm] = faces.get(nm, 0) + 1
    return faces, mixed, int((role < 0).sum())
def tri_set(mm, uv=True):                                                            # order-free mesh content: slot + corners (position, normal, UVs)
    out = set()
    for f, (s, n) in enumerate(zip(mm['starts'], mm['sizes'])):
        c = [tuple(np.round(mm['V'][i], 9)) + tuple(np.round(mm['N'][s + k], 6)) + (tuple(v for nm in sorted(mm['UV']) for v in np.round(mm['UV'][nm][s + k], 7)) if uv else ())
             for k, i in enumerate(mm['corners'][s:s + n])]
        r = c.index(min(c)); out.add((int(mm['mat'][f]),) + tuple(c[r:] + c[:r]))
    return out
def fbx_identity(path):
    raw = open(path, 'rb').read(); objs = k1_fbx.find(k1_fbx.parse_fbx(path), 'Objects')[0][2]
    models = [m[1][1].split(b'\x00')[0].decode() for m in k1_fbx.find(objs, 'Model')]
    return {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw), 'models': models, 'lodGroup': b'LodGroup' in raw,
            'collisionModels': [m for m in models if m.split('_')[0] in ('UCX', 'UBX', 'USP', 'UCP')]}
def roll(pid):
    na = SI[pid]['nativeAsset']; p = os.path.join(G, na['path'].replace('/', os.sep))
    return {'nativeAsset': na['path'], 'objectPath': SI[pid]['nativeObjectPath'], 'sha256': na['sha256'], 'bytes': na['bytes'],
            'installedBytesMatch': os.path.exists(p) and sha(p) == na['sha256']}
def ntris(mm): return int((mm['sizes'] - 2).sum())
PARTS = {}
for pid in MAIN_IDS:
    PARTS[pid] = {'name': MAN[pid]['name'], 'phase': 'main', 'package': 'candidate-p0', 'fbx': PFX + 'fbx/%s.fbx' % pid, 'sha256': LISTED['fbx/%s.fbx' % pid],
                  'triangles': {'source': SI[pid]['triangles'], 'candidate': ntris(CANDM[pid])}, 'slots': MATS['binding'][pid], 'rollback': roll(pid)}
for pid in BK_IDS:
    mm = CANDM[pid]; idn = fbx_identity(os.path.join(BK, CJ['parts'][pid]['fbx'])); faces, mixed, outside = swatch_faces(mm)
    p0p = os.path.join(P0, 'fbx', pid + '.fbx'); p0m = k1_fbx.batch_models(p0p, wanted={pid})[pid]
    by_slot = {}
    for slot in mm['slots']:                                                         # which swatches each source slot's faces sit on
        keep = [i for i, m in enumerate(mm['mat']) if mm['slots'][m] == slot]
        by_slot[slot] = swatch_faces({'starts': mm['starts'][keep], 'sizes': mm['sizes'][keep], 'UV': mm['UV']})[0]
    b = BL['parts'][pid]
    PARTS[pid] = {'name': MAN[pid]['name'], 'phase': 'backup', 'package': NAME, 'fbx': CJ['parts'][pid]['fbx'], 'sha256': idn['sha256'], 'bytes': idn['bytes'],
                  'triangles': {'source': SI[pid]['triangles'], 'candidate': ntris(mm)}, 'slots': {s: 'MI_K01Ext' for s in mm['slots']},
                  'swatchFacesBySlot': by_slot, 'swatchFaces': faces, 'swatchFacesMatchBuildLog': faces == BL['swatchUse'][pid],
                  'uv0CornersOutsideSwatches': outside, 'facesAcrossSwatches': mixed,
                  'fbxModels': idn['models'], 'lodGroup': idn['lodGroup'], 'collisionModels': idn['collisionModels'],
                  'geometry': {'widenedStripVertices': b['widen'].get('moved', 0), 'maxMoveCm': b['widen'].get('maxMoveCm', 0.0), 'chamferedEdges': b['chamfered'],
                               'chamferWidthCm': b['widthCm'], 'chamferSkipped': b['skipped']},
                  'p0': {'fbx': '../' + os.path.basename(os.path.normpath(P0)) + '/fbx/%s.fbx' % pid, 'sha256': sha(p0p), 'triangles': ntris(p0m),
                         'sameGeometryAndNormals': mm['slots'] == p0m['slots'] and tri_set(p0m, uv=False) == tri_set(mm, uv=False),
                         'sameUVs': mm['slots'] == p0m['slots'] and tri_set(p0m) == tri_set(mm)},
                  'source': {'fbx': SI[pid]['sourceFbx'], 'node': SI[pid]['fbxNode'], 'sourcePath': SI[pid]['sourcePath']}, 'rollback': roll(pid)}
# ---------------------------------------------------------------- summary
mt = {k: sum(PARTS[p]['triangles'][k] for p in MAIN_IDS) for k in ('source', 'candidate')}; bt = {k: sum(PARTS[p]['triangles'][k] for p in BK_IDS) for k in ('source', 'candidate')}
growth = [r['maxGapGrowthCm'] for s in SEAMS.values() for r in s['neighbours'].values() if r['maxGapGrowthCm'] is not None]
growth += [r['otherSide']['maxGapGrowthCm'] for s in SEAMS.values() for r in s['neighbours'].values() if 'otherSide' in r and r['otherSide']['maxGapGrowthCm'] is not None]
CHECKS = {'mainPackageFilesMatchSums': True,
          'everyBackupCornerOnAMainSwatch': all(PARTS[p]['uv0CornersOutsideSwatches'] == 0 and PARTS[p]['facesAcrossSwatches'] == 0 for p in BK_IDS),
          'swatchFacesMatchBuildLog': all(PARTS[p]['swatchFacesMatchBuildLog'] for p in BK_IDS),
          'usedSwatchesFlat': all(SWATCH[r]['flatWithin8bit'] <= 2 for p in BK_IDS for r in PARTS[p]['swatchFaces']),
          'backupContactPositionsKept': all(s['contactPositions']['keptExactlyInCandidate'] == s['contactPositions']['source'] for s in SEAMS.values()),
          'mainSideContactsKept': all(r['otherSide']['sourceContactsKeptInCandidate'] == r['otherSide']['positionsWithin2cm']['source']
                                      for s in SEAMS.values() for r in s['neighbours'].values() if 'otherSide' in r),
          'noSeamGapGrowthOver0.05cm': max(growth) <= GROW if growth else True,
          'oneModelPerFbxNoLodNoCollision': all(PARTS[p]['fbxModels'] == [p] and not PARTS[p]['lodGroup'] and not PARTS[p]['collisionModels'] for p in BK_IDS),
          'installedRollbackBytesMatch': all(PARTS[p]['rollback']['installedBytesMatch'] for p in PARTS),
          'triangleBudgets': mt['candidate'] <= 18000 and bt['candidate'] <= 3500}
R = {'id': 'ART-K01-01 MAIN406 same-package assembly: main 8 (candidate-p0) + backup 4 (%s)' % NAME, 'author': 'Claude',
     'rule': 'each candidate FBX replaces the static mesh of the part with the same id at the same origin; MI_K01Ext (parent M_K01Exterior) on every slot '
             'of the 12 parts; the two textures, the parent material and the instance come from candidate-p0 and are not duplicated; shared M_Industrial, '
             'colliders, LOD settings and every other part stay as installed; rollback = keep the installed uasset bytes listed per part',
     'requires': {'path': PFX.rstrip('/'), 'sha256sums': sha(os.path.join(MAINP, 'SHA256SUMS.txt'))},
     'fallback': {'geometryUnchanged': {'path': '../' + os.path.basename(os.path.normpath(P0)), 'sha256sums': sha(os.path.join(P0, 'SHA256SUMS.txt')),
                                        'note': 'same material and swatches, cowls with the source geometry'},
                  'installed': 'keep the uasset bytes under parts.*.rollback'},
     'material': {'instance': 'MI_K01Ext', 'parent': 'M_K01Exterior', 'spec': PFX + 'data/materials.json', 'textures': TEX, 'newTextures': False,
                  'swatches': SWATCH, 'swatchesFrom': CJ['swatchesFrom']},
     'triangles': {'main': mt, 'backup': bt, 'total': {k: mt[k] + bt[k] for k in mt}, 'max': {'main': 18000, 'backup': 3500}},
     'notIncluded': ['new models', 'new textures', 'LOD', 'collision', 'nozzles', 'plumes', 'breach armour', 'turret', 'mechanisms', 'interior'],
     'checks': CHECKS, 'passed': all(CHECKS.values()), 'parts': PARTS, 'seams': SEAMS,
     'thresholdsCm': {'contact': GAP, 'touching': TOUCH, 'allowedGapGrowth': GROW}}
json.dump(R, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('K1_ASSEMBLY', OUT, 'passed', R['passed'], json.dumps(CHECKS))
for pid, s in SEAMS.items():
    print(pid, 'contacts', s['contactPositions'], 'seal faces', s['sealFaces'])
    for q, r in s['neighbours'].items(): print('   ', q, r['name'], r['assembledFrom'], r['positionsWithin2cm'], 'growth', r['maxGapGrowthCm'], r.get('otherSide', ''))
for pid in BK_IDS: print(pid, PARTS[pid]['swatchFacesBySlot'], 'p0 same geometry', PARTS[pid]['p0']['sameGeometryAndNormals'], 'same UVs', PARTS[pid]['p0']['sameUVs'])
