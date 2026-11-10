# ART-WORLD-05 candidate-service-p1 (Claude, MAIN432): build step, numpy only. Turns w09_parts.py into arrays (npz for the Blender step) and runs the
# geometry self-checks against the contract and the frozen neighbours. Reads frozen packages, writes only into <work dir>.
# Usage: python w09_build.py <游戏 root> <work dir>
import sys, os, json, hashlib, time
import numpy as np
G, WORK = sys.argv[1:3]; SRC = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True
R = 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-05-station-interior-v1/'; P0 = R + 'staging-p0'; CONP = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-05-service-detail-main432.json'
gp = lambda rel: os.path.join(G, rel.replace('/', os.sep)); sys.path.insert(0, SRC); sys.path.insert(1, gp(P0 + '/source'))
import w09_parts as PT, w05_fbx, w04_geom as GE
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8')); r3 = lambda a: [round(float(x), 3) for x in np.asarray(a).ravel()]
T0 = time.time(); CON = jl(gp(CONP)); ASM = jl(gp(P0 + '/data/assembly.json')); COL = jl(gp(P0 + '/data/collision-proposal.json'))
for d in ('npz', 'data'): os.makedirs(os.path.join(WORK, d), exist_ok=True)
walls = [(b['minUeCm'], b['maxUeCm']) for b in COL['boxes'] if b['piece'] == 'SM_W05_SupplyBooth']; assert len(walls) == 3
PARTS = {p.name: p for p in (PT.counter(), PT.backboard(), PT.booth(walls), PT.bench())}; CM = {m['piece']: m for m in CON['meshes']}; assert set(PARTS) == set(CM)
LOC = {}; LAB = {}; rep = {}; ok = True
for name, p in PARTS.items():
    V, F, S, UV, PI = p.arrays(); np.savez(os.path.join(WORK, 'npz', name + '.npz'), V=V, F=F, S=S, UV=UV); L = V[:, [1, 0, 2]][F]; LOC[name] = L; LAB[name] = [p.prims[k]['label'] for k in PI]; m = CM[name]; b = np.array(m['boundsPieceLocalUeCm'], float); got = np.array([L.reshape(-1, 3).min(0), L.reshape(-1, 3).max(0)])
    Rw = V[F]; vol = float(np.einsum('ij,ij->i', Rw[:, 0], np.cross(Rw[:, 1], Rw[:, 2])).sum() / 6)                       # outward winding in the raw frame gives a positive volume sum
    row = {'triangles': int(len(F)), 'trianglesMax': m['trianglesMax'], 'primitives': len(p.prims), 'slots': p.slots, 'boundsPieceLocalUeCm': [r3(got[0]), r3(got[1])], 'boundsMaxDiffCm': round(float(np.abs(got - b).max()), 6),
           'degenerateForUnreal': int(len(GE.ue_drops(L))), 'signedVolumeSumCm3': round(vol, 1), 'uvRange': [r3(UV.reshape(-1, 2).min(0)), r3(UV.reshape(-1, 2).max(0))]}
    row['passed'] = row['triangles'] <= m['trianglesMax'] and row['boundsMaxDiffCm'] <= 0.01 and p.slots == m['slots'] and row['degenerateForUnreal'] == 0 and vol > 0; ok &= row['passed']; rep[name] = row
    print('%-26s tris %4d / %4d | prims %3d | bounds diff %.4f | degenerate %d | %s' % (name, row['triangles'], m['trianglesMax'], len(p.prims), row['boundsMaxDiffCm'], row['degenerateForUnreal'], 'ok' if row['passed'] else 'FAIL'))
# ---- assembled scene: the four new pieces in place of the frozen ones, all other pieces read from the frozen FBX
tri, owner, lab = [], [], []
for e in ASM['instances']:
    L = LOC[e['piece']] if e['piece'] in LOC else w05_fbx.read(gp(P0 + '/' + e['fbx']))['localUe']; T = w05_fbx.place(L, e); tri.append(T); owner += ['%s@%s' % (e['piece'], e['id'][-3:])] * len(T); lab += LAB.get(e['piece'], ['frozen'] * len(T))
T = np.concatenate(tri); own = np.array(owner, object); cop = GE.coplanar_pairs(T / 100.0, owner=owner); new = np.array([o.split('@')[0] in LOC for o in owner])
print('assembly  triangles %d | coplanar overlaps over 1 mm2: %d' % (len(T), len(cop)))
for h in cop[:30]: print('   coplanar', h[0], '|', lab[h[2]], '|', h[1], '|', lab[h[3]], '|', h[4])
# ---- kept faces
C = LOC['SM_W05_Counter']; n = -np.cross(C[:, 1] - C[:, 0], C[:, 2] - C[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]          # UE numbers are a mirror of the raw frame: the outward normal is the negated cross product
def plane(axis, value, sign):
    k = (np.abs(C[:, :, axis] - value).max(1) < 1e-6) & (n[:, axis] * sign > 0.999); P = C[k].reshape(-1, 3); return {'triangles': int(k.sum()), 'min': r3(P.min(0)) if k.any() else None, 'max': r3(P.max(0)) if k.any() else None}
front, top = plane(1, -47.0, -1), plane(2, 105.0, 1)
keep = {'counterCustomerFaceYminus47': front, 'counterTopZ105': top, 'counterTopSlabZ': 104.4,
        'counterPassed': front['triangles'] > 0 and front['min'][0] == -310 and front['max'][0] == 310 and top['triangles'] > 0 and top['min'][0] == -310 and top['max'][0] == 310 and top['min'][1] <= -45.5}
AP = {'minUeCm': [1022.0, 10300.0, -62.0], 'maxUeCm': [1050.0, 10700.0, 83.0]}; booth_site = T[own == [o for o in owner if o.startswith('SM_W05_SupplyBooth')][0]]
hits = GE.tri_box_hits(booth_site, np.array(AP['minUeCm']) + 0.01, np.array(AP['maxUeCm']) - 0.01); keep['supplyOpening'] = {'clearBoxUeCm': AP, 'what': 'opening prism above the frozen sill trim and under the head trim, from the hall wall 28 cm into the booth', 'boothTrianglesInside': int(hits.sum())}
keep['boothNotARoom'] = 'table from X 1038 to the storage wall at X 1110.5, wall to wall in Y: no floor area a capsule of radius 30 cm could stand on is left inside the booth'
ok &= keep['counterPassed'] and keep['supplyOpening']['boothTrianglesInside'] == 0 and len(cop) == 0
# ---- joints to unchanged neighbours (signed: negative = runs into the neighbour)
site = lambda nm: [T[own == o] for o in sorted(set(owner)) if o.startswith(nm)]
joints = {'counterIntoFloorCm': round(float(-165 - site('SM_W05_Counter')[0].reshape(-1, 3)[:, 2].min()), 3), 'benchIntoFloorCm': round(float(-165 - site('SM_W05_Bench')[0].reshape(-1, 3)[:, 2].min()), 3),
          'backboardIntoCounterWallCm': round(float(site('SM_W05_CounterBackboard')[0].reshape(-1, 3)[:, 1].max() - 11200), 3), 'counterGapBetweenTheTwoModulesCm': round(float(site('SM_W05_Counter')[1].reshape(-1, 3)[:, 0].min() - site('SM_W05_Counter')[0].reshape(-1, 3)[:, 0].max()), 3),
          'boothTableUnderSillTrimTopCm': round(-62 - (-63.4), 3), 'note': 'the same sinks as staging-p0 for floor and wall; the counter gap is unchanged'}
json.dump({'contract': {'path': CONP, 'sha256': sha(gp(CONP))}, 'pieces': rep, 'assemblyTriangles': int(len(T)), 'newTriangles': int(new.sum()), 'coplanarOverlaps': len(cop), 'coplanarList': [str(h) for h in cop[:20]], 'kept': keep, 'joints': joints,
           'primitives': {k: [{'label': pr['label'], 'slot': p.slots[pr['slot']], 'triangles': int(len(pr['F'])), 'uv': pr['uv']} for pr in p.prims] for k, p in PARTS.items()}, 'passed': bool(ok), 'seconds': round(time.time() - T0, 1)},
          open(os.path.join(WORK, 'data', 'build.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('kept', json.dumps(keep, ensure_ascii=False)[:600]); print('joints', joints); print('W09_BUILD', 'OK' if ok else 'FAILED', round(time.time() - T0, 1)); sys.exit(0 if ok else 1)
