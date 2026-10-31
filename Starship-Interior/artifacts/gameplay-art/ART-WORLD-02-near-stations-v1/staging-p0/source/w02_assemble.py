# ART-WORLD-02 (Claude): assemble the meadow / relay greybox pieces and measure them. Reads the frozen r4 concept meshes (sizes unchanged),
# splits their parts into the proposed named pieces (w02_spec.PIECES), adds the PROPOSAL approach crowns, and writes
#   work/obj/W02_<station>_greybox.obj   one 'o' group per <piece>__<part>, site metres (station165)
#   work/data/pieces.json                per piece: concept parts, roles, triangles, bounds, size, proposed pivot, kit, identity role
#   work/data/clearance.json             per piece: exact triangle / box overlaps with the three StellarEnvironment168 reserves (must be 0),
#                                        surface-sampled distances to each reserve, to the K-01 hull at the berth and swept along the
#                                        straight approach line (gate 300 m -> berth), to the six MAIN235 buoy slots; angular size of each
#                                        station and piece from the cockpit eye at 6 km / 1.5 km / 300 m / 120 m on the approach line
# and the three MAIN260 contract files:
#   work/data/station-layouts.json       per station: MAIN253 frame, baseline (r4 concept parts, sizes), proposed (named pieces), the
#                                        baseline -> proposed differences, the known reserves with their source, approach references, pending
#   work/data/parts-reuse.json           per piece: reuse / new, source path + SHA, suggested LOD intent and material slots (not limits)
#   work/data/approach-shots.json        per station 2 groups (approach, near berth), each a first / third person pair (+ a diagnostic
#                                        dragged view kept apart); every position / camera with its source or marked PROPOSAL
# Usage: python w02_assemble.py <source dir> <游戏 root> <work dir>
import sys, os, json, math
import numpy as np
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w02_spec as S
os.makedirs(os.path.join(WORK, 'obj'), exist_ok=True); os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
CON = json.load(open(os.path.join(ROOT, S.SE168, 'contract.json'), encoding='utf-8')); PL = {p['id']: p for p in CON['places']}


def tri_box_overlap(T, lo, hi):
    """exact separating-axis test, (n,3,3) triangles vs one AABB -> bool (n,)"""
    c = (np.asarray(lo) + np.asarray(hi)) / 2; h = (np.asarray(hi) - np.asarray(lo)) / 2; v = T - c
    ok = np.ones(len(T), bool)
    for i in range(3):                                                # box face normals
        ok &= ~((v[:, :, i].min(1) > h[i]) | (v[:, :, i].max(1) < -h[i]))
    e = [v[:, 1] - v[:, 0], v[:, 2] - v[:, 1], v[:, 0] - v[:, 2]]; n = np.cross(e[0], e[1])
    r = np.abs(n) @ h; d = (n * v[:, 0]).sum(1); ok &= ~(np.abs(d) > r)    # triangle normal
    for ed in e:                                                      # 9 edge cross axes
        for i in range(3):
            a = np.zeros(3); a[i] = 1.0; ax = np.cross(ed, a); p = np.einsum('nkj,nj->nk', v, ax)
            r = np.abs(ax) @ h; ok &= ~((p.min(1) > r) | (p.max(1) < -r))
    return ok


def samples(T, step=1.5):
    """points on every triangle, spaced <= step (vertices + barycentric grid)"""
    out = [T.reshape(-1, 3)]
    L = np.max(np.linalg.norm(T - np.roll(T, 1, axis=1), axis=2), axis=1); n_all = np.clip(np.ceil(L / step).astype(int), 1, 250)
    for n in np.unique(n_all):
        sel = T[n_all == n]
        if n < 2:
            out.append(sel.mean(1)); continue
        bw = np.array([(i, j, n - i - j) for i in range(n + 1) for j in range(n + 1 - i)], float) / n
        out.append(np.einsum('kj,tjc->tkc', bw, sel).reshape(-1, 3))
    return np.vstack(out)


def box_dist(P, lo, hi):
    return np.linalg.norm(np.maximum(np.maximum(np.asarray(lo) - P, P - np.asarray(hi)), 0), axis=1)


def ang(P, eye):
    """azimuth (deg, + = right of the view toward -Y, i.e. toward -x) and elevation of points seen from eye"""
    d = P - eye; az = np.degrees(np.arctan2(-d[:, 0], -d[:, 1])); el = np.degrees(np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1])))
    return az, el


pieces, clear = {}, {}
for st in S.STATIONS:
    G = S.read_obj_groups(os.path.join(ROOT, S.R4, 'data', '%s_mesh.obj' % st)); used = []
    cm = json.load(open(os.path.join(ROOT, S.R4, 'data', '%s_collision-map.json' % st), encoding='utf-8')); roles = {p['id']: p['collisionRole'] for p in cm['parts']}
    named, rec = [], []
    for pid, parts, role, ident, kit in S.PIECES[st]:
        T = np.vstack([G[p] for p in parts]); used += parts
        named += [('%s__%s' % (pid, p), G[p]) for p in parts]
        rec.append({'piece': 'SM_W02_%s_%s' % (st.capitalize(), pid), 'id': pid, 'conceptParts': parts, 'roles': {p: roles[p] for p in parts},
                    'function': role, 'identity': ident, 'kit': kit, 'proposal': False, 'tris': T})
    cr = S.crown(st)
    named += [('ApproachCrown__%s' % k, v) for k, v in cr.items()]
    rec.append({'piece': 'SM_W02_%s_ApproachCrown' % st.capitalize(), 'id': 'ApproachCrown', 'conceptParts': [], 'roles': {k: S.CROWN_ROLES[k] for k in cr},
                'function': 'PROPOSAL (optional): function-specific crown above the +Y hangar mouth, behind the sign board',
                'identity': '近（300→160 m）：视野正中的功能提示（可选）', 'kit': None, 'proposal': True, 'tris': np.vstack(list(cr.values()))})
    missing = sorted(set(G) - set(used)); dup = sorted({p for p in used if used.count(p) > 1})
    assert not missing and not dup and set(used) == set(roles), (missing, dup)
    S.write_obj(os.path.join(WORK, 'obj', 'W02_%s_greybox.obj' % st), named, 'ART-WORLD-02 %s greybox scheme, site-local Blender metres (station165), one o group per <piece>__<part>' % st)
    pl = PL[st]; res = {k['kind']: (k['min'], k['max']) for k in pl['newSolidExclusionVolumesBlenderM']}
    hull = pl['hullBlenderM']; sweep = ([hull['min'][0], hull['min'][1], hull['min'][2]], [hull['max'][0], S.GATE_Y + hull['max'][1], hull['max'][2]])
    pieces[st] = []; clear[st] = {'reserves': {k: {'min': v[0], 'max': v[1]} for k, v in res.items()}, 'hullAtBerth': hull, 'approachSweep': {'min': sweep[0], 'max': sweep[1]},
                                  'buoys': [list(b) for b in S.BUOYS], 'pieces': [], 'views': {}}
    pts = []
    for r in rec:
        T = r.pop('tris'); lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0); P = samples(T); pts.append(P)
        hits = {k: int(tri_box_overlap(T, *v).sum()) for k, v in res.items()}
        cl = {'piece': r['piece'], 'reserveTriangleHits': hits, 'minDistance_m': {k: round(float(box_dist(P, *v).min()), 3) for k, v in res.items()}}
        cl['minDistance_m']['hullAtBerth'] = round(float(box_dist(P, hull['min'], hull['max']).min()), 3)
        cl['minDistance_m']['approachSweep'] = round(float(box_dist(P, *sweep).min()), 3)
        cl['minDistance_m']['nearestBuoy'] = round(float(min(np.linalg.norm(P - np.array(b), axis=1).min() for b in S.BUOYS)), 3)
        clear[st]['pieces'].append(cl)
        r.update(triangles=int(len(T)), boundsSiteM={'min': lo.round(3).tolist(), 'max': hi.round(3).tolist()}, sizeM=(hi - lo).round(2).tolist(),
                 proposedPivotSiteM=[float(round((lo[0] + hi[0]) / 2)), float(round((lo[1] + hi[1]) / 2)), float(round(lo[2]))],
                 pivotRule='PROPOSAL: bounds centre in x / y, base in z, whole metres; final pivot with the FBX pass', samplePoints=int(len(P)))
        pieces[st].append(r)
    allP = np.vstack(pts)
    crP = pts[-1]; hv = math.degrees(math.atan(math.tan(math.radians(S.COCKPIT_FOV / 2)) * 9 / 16)); vis = []
    for y in np.arange(60.0, 6001.0, 10.0):                               # how far down the approach line the crown stays in the cockpit view
        a, e = ang(crP, np.array([0.0, y, S.EYE_Z])); vis.append((float(y), float(((np.abs(a) <= S.COCKPIT_FOV / 2) & (np.abs(e) <= hv)).mean())))
    clear[st]['crownInView'] = {'fullyInViewFromY_m': min(y for y, s in vis if s >= 0.999), 'halfInViewFromY_m': min(y for y, s in vis if s >= 0.5),
                                'note': 'cockpit eye on the straight approach line looking -Y, FOV 76 at 16:9; inside this distance the crown leaves the top of the view'}
    for vk, y in S.VIEWS.items():
        eye = np.array([0.0, y, S.EYE_Z]); v = {}
        az, el = ang(allP, eye); v['station'] = {'azimuthDeg': [round(float(az.min()), 3), round(float(az.max()), 3)], 'elevationDeg': [round(float(el.min()), 3), round(float(el.max()), 3)]}
        per = {}
        for r, P in zip(pieces[st], pts):
            a, e = ang(P, eye); hv = math.degrees(math.atan(math.tan(math.radians(S.COCKPIT_FOV / 2)) * 9 / 16))   # 16:9 vertical half-FOV
            inside = (np.abs(a) <= S.COCKPIT_FOV / 2) & (np.abs(e) <= hv)
            per[r['id']] = {'azimuthDeg': [round(float(a.min()), 2), round(float(a.max()), 2)], 'elevationDeg': [round(float(e.min()), 2), round(float(e.max()), 2)],
                            'inCockpitViewShare': round(float(inside.mean()), 3)}
        v['pieces'] = per; clear[st]['views'][vk] = dict(v, eye=eye.tolist())
    print('W02_ASSEMBLE', st, 'pieces', len(rec), 'tris', sum(r['triangles'] for r in pieces[st]), 'reserve hits', {k: sum(c['reserveTriangleHits'][k] for c in clear[st]['pieces']) for k in res},
          'min to sweep', min(c['minDistance_m']['approachSweep'] for c in clear[st]['pieces']), flush=True)
json.dump({'schema': 'w02-pieces/1', 'frame': 'station165 Blender metres (x right, y outbound, z up)', 'sources': {
    'concept': [{'path': '%s/data/%s_mesh.obj' % (S.R4, st), 'sha256': S.sha(os.path.join(ROOT, S.R4, 'data', '%s_mesh.obj' % st))} for st in S.STATIONS],
    'contract': {'path': S.SE168 + '/contract.json', 'sha256': S.sha(os.path.join(ROOT, S.SE168, 'contract.json')), 'revision': CON['revision']}},
    'stations': pieces, 'kit': S.KIT, 'materials': S.MATERIALS, 'pending': S.PENDING},
    open(os.path.join(WORK, 'data', 'pieces.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'schema': 'w02-clearance/1', 'note': 'reserves are authoring boxes (StellarEnvironment168 rev 2), not manual-flight clearance; whole-hull rotation sweep is engineering',
           'stations': clear}, open(os.path.join(WORK, 'data', 'clearance.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# ---------------------------------------------------------------- MAIN260 contract files
ref = lambda r: {'path': r, 'sha256': S.sha(os.path.join(ROOT, r))}
SNAP = json.load(open(os.path.join(ROOT, S.SNAPSHOT[0]), encoding='utf-8')); assert S.sha(os.path.join(ROOT, S.SNAPSHOT[0])) == S.SNAPSHOT[1]
assert S.sha(os.path.join(ROOT, S.MAIN260[0])) == S.MAIN260[1], 'MAIN260 contract changed'
SLOC = {l['id']: l for l in SNAP['locations']}
contracts = {'main260': ref(S.MAIN260[0]), 'snapshot': ref(S.SNAPSHOT[0]), 'stellarEnvironment168': dict(ref(S.SE168 + '/contract.json'), revision=CON['revision']),
             'productionHandoff': ref(S.SE168 + '/production-handoff.json'), 'main235': ref(S.MAIN235)}
layouts, reuse, shots = {}, {}, {}
for st in S.STATIONS:
    cm = json.load(open(os.path.join(ROOT, S.R4, 'data', '%s_collision-map.json' % st), encoding='utf-8'))
    base = [{'part': p['id'], 'role': p['collisionRole'], 'boundsSiteM': {'min': p['boundsSiteM'][0], 'max': p['boundsSiteM'][1]},
             'sizeM': [round(p['boundsSiteM'][1][i] - p['boundsSiteM'][0][i], 3) for i in range(3)], 'triangles': p['triangleRangeInMeshObj'][1] - p['triangleRangeInMeshObj'][0]} for p in cm['parts']]
    bl = np.array([b['boundsSiteM']['min'] for b in base]).min(0); bh = np.array([b['boundsSiteM']['max'] for b in base]).max(0)
    pl_ = np.array([p['boundsSiteM']['min'] for p in pieces[st]]).min(0); ph = np.array([p['boundsSiteM']['max'] for p in pieces[st]]).max(0)
    diff = [{'type': 'regroup', 'piece': p['piece'], 'conceptParts': p['conceptParts'], 'sizeChange': 'none (triangles identical to the r4 OBJ)'} for p in pieces[st] if not p['proposal']] + \
           [{'type': 'added (PROPOSAL, optional)', 'piece': p['piece'], 'boundsSiteM': p['boundsSiteM'], 'sizeM': p['sizeM'], 'triangles': p['triangles'],
             'why': 'function cue in the centre of the 300 -> 160 m approach view; the shared hangar fills the final approach'} for p in pieces[st] if p['proposal']]
    snap = SLOC[st]
    layouts[st] = {'name': {'meadow': '麦穗站', 'relay': '远望站'}[st], 'focus': {'meadow': '农业货运中转：温室筒 + 储运场（货架、标准箱、装卸臂）在进近中可区分',
                                                                             'relay': '通信与远程补给：621 m 主桁架 + 三面天线 + 顶环给方向，泊位入口靠站牌与可选门架'}[st],
                   'frame': {'snapshotFrame': snap.get('frame'), 'station165': CON['frames']['station165'], 'origin': 'berth reference point inside the shared hangar (unchanged)',
                             'units': 'site Blender metres; UE cm = 100 * (B.y, B.x, B.z) (StellarEnvironment168 blenderToUnrealCm)'},
                   'baseline': {'source': dict(ref('%s/data/%s_mesh.obj' % (S.R4, st)), collisionMap=ref('%s/data/%s_collision-map.json' % (S.R4, st))), 'parts': base,
                                'boundsSiteM': {'min': bl.round(3).tolist(), 'max': bh.round(3).tolist()}, 'triangles': int(sum(b['triangles'] for b in base))},
                   'proposed': {'pieces': [{k: p[k] for k in ('piece', 'id', 'conceptParts', 'boundsSiteM', 'sizeM', 'proposedPivotSiteM', 'triangles', 'proposal')} for p in pieces[st]],
                                'boundsSiteM': {'min': pl_.round(3).tolist(), 'max': ph.round(3).tolist()}, 'triangles': int(sum(p['triangles'] for p in pieces[st]))},
                   'differences': diff,
                   'reserves': [{'kind': k['kind'], 'min': k['min'], 'max': k['max'], 'source': 'StellarEnvironment168 contract revision %d places[%s].newSolidExclusionVolumesBlenderM' % (CON['revision'], st)}
                                for k in PL[st]['newSolidExclusionVolumesBlenderM']],
                   'hullBlenderM': PL[st]['hullBlenderM'], 'approachReferences': {'localGateBlenderM': PL[st]['localGateBlenderM'], 'departurePolylineBlenderM': PL[st]['automaticDeparturePolylineBlenderM'],
                                                                                 'buoySlots': {'positions': [list(b) for b in S.BUOYS], 'source': 'MAIN235 referenceCandidates (+-40 m, 100 / 200 / 300 m)'}},
                   'pending': S.PENDING}
    reuse[st] = []
    for p in pieces[st]:
        kit = S.KIT.get(p['kit']) if p['kit'] else None
        reuse[st].append({'piece': p['piece'], 'status': 'NEW (PROPOSAL, optional greybox)' if p['proposal'] else 'REUSE: r4 concept geometry, regrouped, sizes unchanged',
                          'sources': [] if p['proposal'] else [ref('%s/data/%s_mesh.obj' % (S.R4, st))], 'conceptParts': p['conceptParts'],
                          'kitFamily': p['kit'], 'kitReference': (kit or {}).get('reuseFrom'), 'suggestedLod': 'PROPOSAL (not a limit): LOD0 = this greybox split; LOD1 same pivot; switch distances pending (Codex)',
                          'suggestedMaterialSlots': 'PROPOSAL: ' + S.MATERIALS, 'roles': p['roles']})
    groups = []
    for gid, note, pos, src in S.SHOT_GROUPS:
        cams = S.cameras(pos, dragged=True)
        for c in cams.values():                                      # is a camera inside a known reserve (e.g. the boom inside the hangar volume)?
            q = np.array(c['position']); c['insideReserves'] = [k['kind'] for k in PL[st]['newSolidExclusionVolumesBlenderM'] if np.all(q >= k['min']) and np.all(q <= k['max'])]
        f, r_, u = S.ship_axes()
        groups.append({'id': gid, 'note': note, 'ship': {'positionSiteM': list(pos), 'forward': f.tolist(), 'right': r_.tolist(), 'up': u.tolist(), 'source': src},
                       'default': {'firstPerson': cams['firstPerson'], 'thirdPerson': cams['thirdPersonDefault']}, 'diagnostic': {'thirdPersonDragged': cams['thirdPersonDragged']},
                       'keyframes': {'firstPerson': 'previews/%s_%s_cp.png' % (st, gid), 'thirdPerson': 'previews/%s_%s_ext.png' % (st, gid)}})
    shots[st] = {'groups': groups}
json.dump({'schema': 'w02-station-layouts/1', 'contracts': contracts, 'stations': layouts, 'unrealVerified': False, 'gpuVerified': False, 'installed': False},
          open(os.path.join(WORK, 'data', 'station-layouts.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'schema': 'w02-parts-reuse/1', 'contracts': contracts, 'stations': reuse, 'kit': S.KIT, 'note': 'LOD / slot suggestions are proposals, not final limits'},
          open(os.path.join(WORK, 'data', 'parts-reuse.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'schema': 'w02-approach-shots/1', 'contracts': contracts, 'stations': shots, 'frame': 'station165 Blender metres; camera rotation rows = right, up, forward',
           'note': 'synthetic fixed poses (visual review inputs), not a flight path; MAIN255 / 256 own the approach curve and the turn into the hangar'},
          open(os.path.join(WORK, 'data', 'approach-shots.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('W02_CONTRACT_FILES', {st: [(g['id'], {k: v['insideReserves'] for k, v in list(g['default'].items()) + list(g['diagnostic'].items())}) for g in shots[st]['groups']] for st in S.STATIONS}, flush=True)
