# ART-GP-010-P1-A (Claude, MAIN248 / MAIN249): P1 data files from k01p1_design.py, the Blender build report, the frozen P0 package, prep-p1
# and the MAIN248 contract - material binding table, part / LOD map, G1 / G2 interface mapping with a socket oracle, pending-unlock list,
# hazard decal candidates, P1 assembly and the collision reference (the MAIN249-accepted staging-p0-collision-fix proposal re-checked
# against the chamfered LOD0 barrel_rest). numpy only; exits 1 when the rest is no longer covered within 0.50 cm.
# Usage: python k01p1_data.py <source dir> <游戏 root> <work dir> <accepted collision package dir>
import sys, os, json, hashlib, math
import numpy as np
SRC, ROOT, WORK, CFX = sys.argv[1:5]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k01d_design as D, k01p1_design as P, k01d_hull as H
KIT = os.path.dirname(os.path.normpath(SRC)); GA = 'Starship-Interior/artifacts/gameplay-art/ART-GP-010-K01-defense-grey-v1/'
P0D = os.path.join(KIT, 'staging-p0'); PREP = os.path.join(KIT, 'prep-p1')
CONTRACT = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-010-K01-defense-P1-main248.json'
RECEIPT = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-010-K01-defense-main248-review.json'
RECEIPT249 = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-010-K01-defense-collision-main249-review.json'
COLREL = GA + 'staging-p0-collision-fix'
IMPM = 'Starship-Unreal-Lab/SourceData/import-manifest.json'
UE = np.array([1.0, -1.0, 1.0])


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def ref(rel):
    return {'path': rel, 'sha256': sha(os.path.join(ROOT, rel))}


def dump(name, obj):
    json.dump(obj, open(os.path.join(WORK, 'data', name), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


C = json.load(open(os.path.join(ROOT, CONTRACT), encoding='utf-8'))
BR = json.load(open(os.path.join(WORK, 'data', 'build-report-p1.json'), encoding='utf-8'))
PM = json.load(open(os.path.join(PREP, 'parts-materials.json'), encoding='utf-8'))
PEND = json.load(open(os.path.join(PREP, 'pending.json'), encoding='utf-8'))
A0 = json.load(open(os.path.join(P0D, 'data', 'assembly.json'), encoding='utf-8'))
P.SITES(os.path.join(P0D, 'data', 'sites.json'))
LOD = {k: P.lod_parts(k) for k in P.LODS}
HELDBY = {p['shell']: p['heldBy'] for p in PM['parts']}
SRCS = {'contract': ref(CONTRACT), 'receipt': ref(RECEIPT), 'collisionReceipt': ref(RECEIPT249), 'importManifest': ref(IMPM),
        'p0Sums': ref(GA + 'staging-p0/SHA256SUMS.txt'), 'collisionSums': ref(COLREL + '/SHA256SUMS.txt'),
        'prepP1': {f: ref(GA + 'prep-p1/' + f) for f in ('interfaces.json', 'parts-materials.json', 'pending.json', 'README.md')}}
# ---------------------------------------------------------------- material binding
shells_by_slot = {s: [] for s in P.SLOTS}
for k in P.LODS:
    for pid in P.PIDS:
        for sh in LOD[k][pid]:
            for r in set(P.face_roles(sh)):
                if sh.name not in shells_by_slot[r]:
                    shells_by_slot[r].append(sh.name)
MEANING = {'armour': 'painted armour faces (drum, arms, cradle)', 'structure': 'adapter / brackets / rest: structural dark finish',
           'machined': 'race, trunnions, barrels: machined metal', 'recess': 'seals, rubber rest pad, cable opening, candidate bore shading (P0 dark faces)'}
slots = []
for s in P.SLOTS:
    cs = C['materialDecision']['slots'][s]; mid = cs['asset'].rsplit('_', 1)[-1]
    slots.append({'slot': s, 'k01Name': cs['existingName'], 'asset': cs['asset'], 'sourceHash': cs['sourceHash'],
                  'sourceFile': 'Starship-Unreal-Lab/Content' + cs['asset'][len('/Game'):] + '.uasset',
                  'importId': 'mat_%s' % mid, 'meaning': MEANING[s], 'shells': shells_by_slot[s], 'cpuSample': BR['slotsCpuSample'][s]})
per_part = {pid: {'LOD%d' % k: BR['parts'][pid]['LOD%d' % k]['slots'] for k in P.LODS} for pid in P.PIDS}
union = {key: sorted({x for pid in ('base_' + key, 'yaw', 'arm', 'carrier', 'barrels') for k in P.LODS for x in per_part[pid]['LOD%d' % k]}, key=P.SLOTS.index)
         for key in ('T1', 'T2')}
dump('material-binding.json', {
    'schema': 'k01def-p1-material-binding/1', 'status': 'candidate: bind by slot name to the existing K-01 MIs; engine binding and lighting not verified (GPU pending)',
    'decision': C['materialDecision']['decision'], 'sources': SRCS, 'slots': slots,
    'hazard': dict(C['materialDecision']['hazard'], designFile='data/hazard-decals.json', exported=False, slot=False),
    'perPart': per_part, 'perAssembledTurret': {k: {'slots': v, 'count': len(v), 'max': C['G4']['opaqueMaterialSlotsMax']} for k, v in union.items()},
    'rules': C['materialDecision']['restrictions'] + ['FBX material names are the slot names; slot order per FBX follows armour / structure / machined / recess for the slots it uses',
                                                      'no new texture set; UV0 keeps the P0 box UVs in metres; whether M_Industrial reads UV0 or world position is for the engine check'],
    'cpuSampleNote': 'CPU renders use the flat import-manifest colour / metallic / roughness of each K-01 material (no broad / stain / variation layers): aesthetic candidates only'})
# ---------------------------------------------------------------- parts / LOD map
p0parts = {p['partId']: p for p in A0['parts']}
parts = []
for pid in P.PIDS:
    base = pid.split('_')[0]; p0 = p0parts[base]
    sh = []
    for s in LOD[0][pid]:
        sh.append({'shell': s.name, 'role': P.ROLE[s.name], 'secondary': sorted(set(P.face_roles(s)) - {P.ROLE[s.name]}), 'held': s.name in P.HELD,
                   'heldBy': HELDBY.get(s.name, []), 'lod': {'LOD%d' % k: P.lod_status(s.name, k) for k in P.LODS}})
    parts.append({'part': pid, 'partId': base, 'site': pid.split('_')[1] if '_' in pid else None, 'parent': p0['parent'], 'pivot': p0['pivot'],
                  'translationCm': p0['translationCm'], 'files': {'LOD%d' % k: 'fbx/SM_K01Def_%s_LOD%d.fbx' % (pid, k) for k in P.LODS},
                  'p0Fbx': GA + 'staging-p0/fbx/SM_K01Def_%s.fbx' % pid, 'triangles': {'LOD%d' % k: BR['parts'][pid]['LOD%d' % k]['triangles'] for k in P.LODS},
                  'slots': per_part[pid], 'shells': sh})
tot = {key: {'LOD%d' % k: BR['totals']['LOD%d' % k][key] for k in P.LODS} for key in ('T1', 'T2')}
dump('parts-lod.json', {
    'schema': 'k01def-p1-parts-lod/1', 'status': 'production chain and stable references; NOT final art: the 12 held shells reuse their P0 geometry in all three LODs',
    'lodCount': 3, 'limits': C['G4']['totalTrianglesPerAssembledTurret'], 'totalsPerAssembledTurret': tot,
    'lodSwitch': 'screen-size thresholds are Codex\'s (native): ' + C['G4']['pivots'],
    'notFinal': {'heldShells': list(P.HELD), 'reason': 'held until D5 / D7 / cable / actuator / feed / calibre / arc conclusions (data/pending-unlock.json)',
                 'lod1EqualsLod2': 'yes for every part: no reduction of held shells is allowed; LOD1 / LOD2 differ from LOD0 only by the barrel_rest box'},
    'freeShell': {'barrel_rest': {'LOD0': 'edge chamfer %.1f cm on 4 top + 4 vertical edges, inside the P0 box (bounding box, pivot, hull intent unchanged)' % P.CHAMFER,
                                  'LOD1': 'P0 box', 'LOD2': 'P0 box'}},
    'parts': parts, 'sockets': BR['sockets'], 'sources': SRCS})
# ---------------------------------------------------------------- G1 / G2 interface mapping with a socket / muzzle oracle
def muzzle_ue(key, j):
    W = D.world(j); R, t = W['barrels']; o = np.array(P.SITES()['%s' % key]['originUeCm'])
    out = {}
    for name, p in D.muzzles().items():
        pb = R @ p + t; d = R @ np.array([1.0, 0, 0])
        out[name] = {'positionCm': [round(float(v), 4) for v in (o + pb * UE)], 'directionUE': [round(float(v), 6) for v in d * UE]}
    return out


oracle = []
for key in ('T2', 'T1'):
    for S, aim in ((0.0, (0.0, 0.0)), (0.0, (30.0, 15.0)), (0.0, (-120.0, 60.0)), (0.62, (30.0, 15.0)), (1.0, (0.0, 0.0))):
        j = D.stow_joints(S, aim)
        oracle.append({'site': key, 'stowS': S, 'heldAim': list(aim), 'joints': {'yawDeg': round(j['yaw'], 6), 'armDeg': round(j['arm'], 6),
                                                                                   'carrierPitchDeg': round(j['pitch'], 6)}, 'muzzles': muzzle_ue(key, j)})
G1 = C['G1']; G2 = C['G2']
dump('interfaces-p1.json', {
    'schema': 'k01def-p1-interfaces/1', 'status': 'planned: art-side mapping only; no backend, no event, nothing enabled', 'enabled': False,
    'G1': {'status': G1['status'], 'namespace': G1['namespace'], 'fields': sorted(G1['fields']),
           'bind': {'stowS': 'k01d_design.stow_joints(S, latched aim) single-S piecewise mapping of P0 (S <= 0.3 re-centre, S > 0.3 arm folds, carrierPitch = -arm)',
                    'yawDeg': 'part yaw, parent base, FRotator yaw about +Z (UE), P0 JOINT_yaw', 'armDeg': 'part arm, parent yaw, FRotator pitch (+X toward +Z), [0, 90]',
                    'carrierPitchDeg': 'part carrier, parent arm, FRotator pitch, [-90, 75]; not the world muzzle elevation (elevation = arm + carrierPitch)',
                    'site': 'selects SM_K01Def_base_T1 or _T2; T2 = preferred candidate (G3), not an approved installation',
                    'phase / available / epoch / holdReason': 'presentation gates only: held / unavailable / unknown freeze the pose and short effects; no art-side progress'},
           'sign': G1['sign'], 'holds': G1['holds'], 'refresh': G1['refresh']},
    'G2': {'status': G2['status'], 'kind': G2['kind'], 'enabled': False, 'payload': sorted(G2['payload']),
           'muzzleSockets': {name: {'mesh': 'SM_K01Def_barrels (LOD0 file)', 'socket': 'SOCKET_%s' % name, 'muzzleId': name, **BR['sockets'][name]} for name in ('muzzle_l', 'muzzle_r')},
           'socketRule': G2['socket'], 'delivery': G2['delivery']},
    'oracle': {'what': 'muzzle world UE position / direction from the full parent chain (site origin -> base -> yaw -> arm -> carrier -> barrels); for checking the '
                       'engine socket transform, not a firing rule', 'cases': oracle},
    'sources': SRCS})
# ---------------------------------------------------------------- pending unlock list
ED = C['engineeringDecisions']; items = []
for it in PEND['items']:
    items.append({'id': it['id'], 'what': it['what'], 'affects': it['affects'], 'contractDecision': ED.get(it['id']), 'p0Evidence': it['p0Evidence'],
                  'p1State': 'P0 geometry kept in LOD0 / LOD1 / LOD2; material roles only' if it['id'] != 'D5' else 'no thermal shielding / finish change; site choice stays candidate',
                  'unlockOwner': 'Codex (engineering conclusion), then Claude refines only the listed shells'})
covered = sorted({a for it in items for a in it['affects']} & set(P.HELD))
dump('pending-unlock.json', {'schema': 'k01def-p1-pending-unlock/1', 'rule': PEND['rule'], 'heldShells': list(P.HELD), 'heldShellsCovered': covered,
                             'contractHeldShells': C['heldShells'], 'items': items,
                             'alsoPending': {'G5': C['G5']['remaining'], 'gpu': 'Unreal lighting of the four MIs on these meshes', 'decalMaterial': 'Codex: SafetyOrange decal adaptation',
                                             'collisionT1': 'T1 collision (43 shapes) is comparison only and not within the 24-shape budget (MAIN249); T2 22 passes'}})
# ---------------------------------------------------------------- hazard decal candidates
dec = []
for d in P.DECALS:
    off = np.array(D.OFFSET['yaw'])
    dec.append(dict(d, centreYawUe=[round(float(v), 4) + 0.0 for v in np.array(d['centreB']) * UE], normalYawUe=[float(v) + 0.0 for v in np.array(d['normalB']) * UE],
                    centreBaseUe=[round(float(v), 4) + 0.0 for v in (np.array(d['centreB']) + off) * UE], pattern='45 deg stripes SafetyOrange / HullGraphite, 10 cm period',
                    projectionDepthCm=1.0))
dump('hazard-decals.json', {'schema': 'k01def-p1-hazard-decals/1', 'status': 'design only: not exported, no geometry, no slot; Codex adapts the decal material',
                            'policy': C['materialDecision']['hazard']['policy'], 'asset': C['materialDecision']['hazard']['existingAsset'],
                            'frame': 'yaw part frame (pivot on the yaw axis, 9.5 cm over the mounting plane); UE = B x (1, -1, 1)', 'decals': dec})
# ---------------------------------------------------------------- P1 assembly (P0 transforms unchanged) + LOD files / slots / sockets
A1 = json.loads(json.dumps(A0)); A1['schema'] = 'k01def-assembly/1+p1'; A1['id'] = 'ART-GP-010-P1-A'
A1['status'] = 'P1-A production chain (MAIN248): P0 transforms, joints and pivots unchanged; LOD files, slots and sockets added; not engine-verified, not installed'
A1['primarySite'] = 'T2'; A1['comparisonSite'] = 'T1'
for p in A1['parts']:
    pid = p['partId']
    if pid == 'base':
        p['lodFbx'] = {key: ['fbx/SM_K01Def_base_%s_LOD%d.fbx' % (key, k) for k in P.LODS] for key in ('T1', 'T2')}
        p['slots'] = {key: per_part['base_' + key]['LOD0'] for key in ('T1', 'T2')}
    else:
        p['lodFbx'] = ['fbx/SM_K01Def_%s_LOD%d.fbx' % (pid, k) for k in P.LODS]; p['slots'] = per_part[pid]['LOD0']
    p.pop('fbx', None)
    if pid == 'barrels':
        p['sockets'] = {('SOCKET_' + n): v for n, v in BR['sockets'].items()}
dump('assembly-p1.json', A1)
# ---------------------------------------------------------------- collision reference: accepted proposal vs the chamfered LOD0 rest
COLP = os.path.join(CFX, 'data', 'collision-proposal.json')
col = json.load(open(COLP, encoding='utf-8')); rest = [s for s in col['shapes'] if s['id'] == 'barrel_rest'][0]
V = P.shape_vertices(rest); _, F, N, Dd = H.hull(V); sh = P.chamfered_rest()
count = {key: sum(1 for s in col['shapes'] if s.get('site') in (None, key)) for key in ('T1', 'T2')}
Tr = sh.V[D.tris_of(sh.F)]; Wt = np.array([(i / 8, j / 8, 1 - (i + j) / 8) for i in range(9) for j in range(9 - i)]); Q = np.einsum('kw,twc->tkc', Wt, Tr).reshape(-1, 3)
unc = int((~H.inside(Q, N, Dd, 0.10)).sum())
pl = [(n, d) for n, d, _ in P.rest_planes()]                             # excess: farthest hull vertex from the chamfered solid (convex: exact at vertices)


def dist_to_solid(p):
    """distance from a point outside the convex solid to its surface (nearest point over the fan triangles of every face)"""
    best = np.inf
    for i in range(len(sh.F)):                                            # nearest point on each face polygon (fan triangles)
        f = sh.F[i]
        for a in range(1, len(f) - 1):
            A_, B_, C_ = sh.V[f[0]], sh.V[f[a]], sh.V[f[a + 1]]
            best = min(best, H_pt_tri(p, A_, B_, C_))
    return best


def H_pt_tri(p, a, b, c):
    ab, ac, ap = b - a, c - a, p - a; d1, d2 = ab @ ap, ac @ ap
    if d1 <= 0 and d2 <= 0:
        return np.linalg.norm(p - a)
    bp = p - b; d3, d4 = ab @ bp, ac @ bp
    if d3 >= 0 and d4 <= d3:
        return np.linalg.norm(p - b)
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0:
        return np.linalg.norm(p - (a + ab * d1 / (d1 - d3)))
    cp = p - c; d5, d6 = ab @ cp, ac @ cp
    if d6 >= 0 and d5 <= d6:
        return np.linalg.norm(p - c)
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0:
        return np.linalg.norm(p - (a + ac * d2 / (d2 - d6)))
    va = d3 * d6 - d5 * d4
    if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0:
        return np.linalg.norm(p - (b + (c - b) * (d4 - d3) / ((d4 - d3) + (d5 - d6))))
    den = 1.0 / (va + vb + vc); return np.linalg.norm(p - (a + ab * vb * den + ac * vc * den))


inside_solid = lambda p: all(n @ p <= d + 1e-9 for n, d in pl)
exc = max(0.0 if inside_solid(v) else dist_to_solid(v) for v in V)
dump('collision-reference.json', {
    'schema': 'k01def-p1-collision-reference/1', 'status': 'reference only: the MAIN249-accepted proposal stays the collision data; no UCX / PhysicsAsset / complex-as-simple',
    'package': COLREL, 'sha256sums': SRCS['collisionSums']['sha256'], 'acceptedBy': SRCS['collisionReceipt'],
    'proposal': {'path': COLREL + '/data/collision-proposal.json', 'sha256': sha(COLP), 'shapeCount': count},
    'budget': {'T2': {'shapes': count['T2'], 'max': C['G4']['collision']['maxShapesPerSelectedSite'], 'status': 'within budget (primary candidate, MAIN249)'},
               'T1': {'shapes': count['T1'], 'status': 'comparison only; not reduced for the budget (MAIN249)'}},
    'g4Profile': C['G4']['collision'],
    'engineNote': 'MAIN249 native: StaticMeshComponent needs Custom collision with use_default_collision off, or a reload restores the mesh default channels',
    'p1Change': {'shell': 'barrel_rest', 'shape': 'barrel_rest (%s)' % rest['shape'], 'lod0LatticeUncoveredTol0.10': unc, 'samples': int(len(Q)),
                 'maxOutwardExcessCm': round(float(exc), 4), 'rule': 'covered at 0.10 cm and <= 0.50 cm outward (E248-01 rule)',
                 'otherShells': 'unchanged P0 geometry: the accepted coverage / clearance evidence applies as is'},
    'verificationScope': 'CPU (numpy); native collision was verified by Codex on the accepted package (MAIN249), not on P1 meshes'})
print('K01P1_DATA_OK', {k: len(v) for k, v in union.items()}, 'rest uncovered', unc, 'excess', round(float(exc), 4), flush=True)
if unc or exc > 0.5:
    sys.exit('barrel_rest chamfer is not covered by the accepted collision shape within 0.50 cm')
