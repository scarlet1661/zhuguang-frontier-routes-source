# ART-WORLD-11 candidate-crew-link-p0 (Claude, MAIN617): measurements and the check of the visual mesh. numpy only, read only.
#   joint      how each member of the shared link (LOD2) meets the crew module body at its west end: inside the body, on the corner, in the open
#   clearance  the link, the new wall frame and the delivered tank saddle (MAIN616 candidate), the deck
#   screen     where the corner and the new parts fall in the berth frame, how thick a member is there
#   trial      the visual mesh against its source: copied triangles identical, slots, bounding box, closed added solids, coplanar overlaps
# Usage: python n1_measure.py <visual mesh fbx> <build-report.json> <out json>
import os, sys, json, math
import numpy as np
sys.dont_write_bytecode = True
from n1_common import *
CAND, BRP, OUTJ = sys.argv[1:4]; BR = jl(BRP); assert BR['candidate']['sha256'] == sha(CAND); B = source(); C = Mesh(CAND); N = len(C.TRI); NS = len(B.TRI); S = raw2site(B.R); FAIL = []
def need(ok, what):
    if not ok: FAIL.append(what)
    return bool(ok)
# ---- members of the truss: connected boxes
par = {}
def find(a):
    while par.setdefault(a, a) != a: par[a] = par[par[a]]; a = par[a]
    return a
idx = [i for i in range(NS) if B.group[i] == 'link_truss']
for i in idx:
    ks = [tuple(np.round(S[i][k], 3)) for k in range(3)]
    for k in ks[1:]: par[find(ks[0])] = find(k)
comp = {}
for i in idx: comp.setdefault(find(tuple(np.round(S[i][0], 3))), []).append(i)
members = []
for ii in comp.values():
    Q = S[ii].reshape(-1, 3); lo, hi = Q.min(0), Q.max(0); ext = hi - lo; kind = 'chord' if ext[0] > 20 else ('ring member' if ext[0] < 1 else 'bay diagonal'); c = (lo + hi) / 2
    name = {'chord': lambda: ('top' if c[2] > 9 else 'bottom' if c[2] < 3 else 'south' if c[1] < 74 else 'north') + ' chord', 'ring member': lambda: 'ring at x %.1f, %s %s' % (c[0], 'south' if c[1] < WALL_Y else 'north', 'upper' if c[2] > 6 else 'lower'), 'bay diagonal': lambda: 'bay diagonal x %.1f .. %.1f, %s %s' % (lo[0], hi[0], 'south' if c[1] < WALL_Y else 'north', 'upper' if c[2] > 6 else 'lower')}[kind]()
    members.append({'name': name, 'kind': kind, 'boxSiteM': [lo.round(3).tolist(), hi.round(3).tolist()], 'triangles': len(ii)})
members.sort(key=lambda m: (m['kind'], m['name'])); west = lambda m: m['boxSiteM'][0][0] < WALL_X
def where(m):
    (x0, y0, z0), (x1, y1, z1) = m['boxSiteM']
    if x0 >= WALL_X: return 'east of the wall line, not at the joint'
    if y0 >= WALL_Y - 1e-6: return 'inside the body west of x = %.0f (enters the east wall)' % WALL_X
    if y1 <= WALL_Y + 1e-6: return 'in the open, south of the south end wall'
    return 'on the corner: %.2f m of its width inside the body, %.2f m outside' % (y1 - WALL_Y, WALL_Y - y0)
joint = [dict(m, atTheJoint=where(m), pastTheWallLineM=round(max(0.0, WALL_X - m['boxSiteM'][0][0]), 3)) for m in members if west(m)]
tube = S[[i for i in range(NS) if B.group[i] == 'link_tube']].reshape(-1, 3); hatch = S[[i for i in range(NS) if B.group[i] == 'link_hatch_frame']].reshape(-1, 3); sc = [m for m in members if m['name'] == 'south chord'][0]
REP = {'task': 'MAIN617', 'unit': 'site metres (belt_mine)', 'readOnly': True, 'body': {'eastWallX': WALL_X, 'southEndWallY': WALL_Y, 'note': 'crew module body (row belt_mine/reuse00): x -96 .. -68, y 76 .. 120, z -2.15 .. 17.85'},
       'link': {'row': ROW['id'], 'asset': ROW['asset'], 'forcedLod': ROW.get('forcedLod'), 'boxSiteM': [S.reshape(-1, 3).min(0).round(3).tolist(), S.reshape(-1, 3).max(0).round(3).tolist()], 'section': 'a square stood on its corner: chords at top (y 76, z 10.25), bottom (y 76, z 1.75), south (y 71.75, z 6) and north (y 80.25, z 6)', 'members': len(members),
                'tubeBoxSiteM': [tube.min(0).round(3).tolist(), tube.max(0).round(3).tolist()], 'hatchFrameBoxSiteM': [hatch.min(0).round(3).tolist(), hatch.max(0).round(3).tolist()]},
       'joint': {'membersAtTheWestEnd': joint, 'summary': {'northChord': 'enters the east wall, real bearing', 'topAndBottomChord': 'lie on the corner edge itself (y = 76): half of each member is inside the body, half runs along the outer face of the south end wall for %.2f m' % (WALL_X - sc['boxSiteM'][0][0]),
                                                           'southChord': 'no bearing: it passes the wall line %.2f m south of the corner and ends %.2f m further west in the open, %.2f m above the deck top' % (WALL_Y - sc['boxSiteM'][1][1], WALL_X - sc['boxSiteM'][0][0], sc['boxSiteM'][0][2] - DECK_TOP),
                                                           'tube': 'ends %.2f m inside the wall line; its north half is in the body, its south half (y %.1f .. 76) ends in the open with its end cap' % (WALL_X - tube[:, 0].min(), tube[:, 1].min()), 'hatchFrame': 'at the east end (x %.1f), not at this joint' % hatch[:, 0].min()}}}
# ---- clearance
MC = os.path.join(W11, 'candidate-crew-module-p0', 'fbx', 'SM_W11_Mine_CrewModule.fbx'); MBR = jl(os.path.join(W11, 'candidate-crew-module-p0', 'data', 'build-report.json')); assert sha(MC) == MBR['candidate']['sha256']; T, M_, mats = read_tris(MC); TS = place(MODROW, T); so = np.array(MBR['sourceOrdinalOfEachTriangle'])
el = {}
for e in MBR['elements']:
    for i in range(e['firstTriangle'], e['lastTriangle'] + 1): el[i] = e['element']
sad = TS[[i for i in range(len(TS)) if el[i] in ('tank_port_saddle', 'body_mount_pad')]].reshape(-1, 3); tank = TS[[i for i in range(len(TS)) if el[i] == 'tank_port']].reshape(-1, 3); NEWS = raw2site(C.R[NS:]).reshape(-1, 3)
REP['clearance'] = {'tankSaddleCandidate': {'package': rel(os.path.dirname(os.path.dirname(MC))), 'fbxSha256': sha(MC), 'saddleAndPadBoxSiteM': [sad.min(0).round(3).tolist(), sad.max(0).round(3).tolist()], 'tankBoxSiteM': [tank.min(0).round(3).tolist(), tank.max(0).round(3).tolist()]},
                    'linkWestEndToTheSaddleAlongXM': round(float(S[..., 0].min() - sad[:, 0].max()), 3), 'linkWestEndToTheTankAlongXM': round(float(S[..., 0].min() - tank[:, 0].max()), 3), 'trialFrameToTheSaddleAlongXM': round(float(NEWS[:, 0].min() - sad[:, 0].max()), 3),
                    'trialFrameAndSaddleShareNoSpace': need(NEWS[:, 0].min() > sad[:, 0].max() and NEWS[:, 1].min() > sad[:, 1].max(), 'frame meets the saddle'), 'trialFrameUndersideAboveTheDeckTopM': round(float(NEWS[:, 2].min() - DECK_TOP), 3), 'linkUndersideAboveTheDeckTopM': round(float(S[..., 2].min() - DECK_TOP), 3)}
# ---- screen
cam = berth_camera(); px = lambda p: project(cam, np.array(p, float))[0]; vis = jl(gp(S_['visibility']['path']))['views']['berth-wide.png']; pn, zn = project(cam, NEWS); parts = BR['newElement']['parts']; f = 640 / math.tan(math.radians(cam['fov'] / 2))
REP['screen'] = {'pose': 'berth-wide of the engineering captures', 'engineeringRectOfTheExposedEndPx': vis['box'], 'engineeringUpperBoundPixels': vis['upperBoundPixels'], 'distanceToTheCornerM': round(float(np.linalg.norm(cam['eye'] - np.array([WALL_X, WALL_Y, 6.0]))), 1), 'pixelsPerMetreThere': round(f / float(zn.mean()), 2),
                 'cornerAtTheTopChordPx': px([WALL_X, WALL_Y, 10.25]).round(1).tolist(), 'cornerAtTheBottomChordPx': px([WALL_X, WALL_Y, 1.75]).round(1).tolist(), 'trialPartsBoxPx720': [pn.min(0).round(1).tolist(), pn.max(0).round(1).tolist()],
                 'memberThicknessPx': {'trialFrameMember0.6m': round(0.6 * f / float(zn.mean()), 1), 'linkChordAcrossItsFlats0.7m': round(0.7 * f / float(zn.mean()), 1)}, 'note': 'geometric projection only (no hiding)'}
# ---- trial mesh
SRCO = np.array(BR['sourceOrdinalOfEachTriangle']); kept = SRCO >= 0; assert kept[:NS].all() and not kept[NS:].any() and list(SRCO[:NS]) == list(range(NS))
same = all(np.array_equal(getattr(C, k)[:NS], getattr(B, k)) for k in ('R', 'N', 'UV', 'TAN', 'BIN', 'MAT', 'SMO')); raw = C.R; cr = np.cross(raw[:, 1] - raw[:, 0], raw[:, 2] - raw[:, 0]); area = np.linalg.norm(cr, axis=1) / 2; g = cr / np.linalg.norm(cr, axis=1)[:, None]; d_all = np.einsum('ij,ij->i', g, raw[:, 0])
def clip_area(T1, T2):
    def ar_(pp): return 0.5 * abs(sum(pp[i][0] * pp[(i + 1) % len(pp)][1] - pp[(i + 1) % len(pp)][0] * pp[i][1] for i in range(len(pp)))) if len(pp) >= 3 else 0.0
    def ccw(t): return t if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 0 else [t[0], t[2], t[1]]
    out = ccw([np.array(p) for p in T1]); c2 = ccw([np.array(p) for p in T2])
    for i in range(3):
        a, b = c2[i], c2[(i + 1) % 3]; inp, out = out, []; side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]; sp, sq = side(p), side(q)
            if sp >= 0: out.append(p)
            if (sp > 0 and sq < 0) or (sp < 0 and sq > 0): out.append(p + (q - p) * sp / (sp - sq))
        if not out: return 0.0
    return ar_(out)
cop = []; par_ = np.abs(g @ g.T) > 1 - 1e-9
for i in range(N):
    for j in np.nonzero(par_[i, i + 1:])[0] + i + 1:
        s = 1.0 if g[i] @ g[j] > 0 else -1.0
        if abs(d_all[i] - s * d_all[j]) > 1e-4: continue
        ax = int(np.argmax(np.abs(g[i]))); uvx = [m for m in range(3) if m != ax]; ov = clip_area(raw[i][:, uvx], raw[j][:, uvx]) / abs(g[i][ax])
        if ov > 0.01: cop.append({'a': int(i), 'b': int(j), 'overlapCm2': round(float(ov), 4), 'bothCopied': bool(i < NS and j < NS)})
eu = {}
for f_ in range(NS, N):
    for j in range(3): a, b = tuple(np.round(raw[f_, j], 3)), tuple(np.round(raw[f_, (j + 1) % 3], 3)); eu.setdefault((min(a, b), max(a, b)), []).append(f_)
bx = lambda V: [V.reshape(-1, 3).min(0).round(6).tolist(), V.reshape(-1, 3).max(0).round(6).tolist()]; rf = raw.astype(np.float32); c32 = np.cross(rf[:, 1] - rf[:, 0], rf[:, 2] - rf[:, 0]).astype(np.float64)
REP['trial'] = {'fbxSha256': sha(CAND), 'triangles': {'source': NS, 'trial': N, 'added': N - NS, 'parts': parts}, 'slots': C.slots, 'slotsAsTheSource': need(C.slots == B.slots, 'slots'), 'copiedTrianglesBitIdenticalAndInOrder': need(same, 'copied triangles'), 'boundsRawCm': {'trial': bx(C.R), 'source': bx(B.R)}, 'boundsEqual': need(bx(C.R) == bx(B.R), 'bounds'),
                'addedSolidsClosed': need(all(len(v) == 2 for v in eu.values()), 'open edge'), 'windingAlongNormals': need(bool((np.einsum('ij,ij->i', cr, C.N.sum(1)) > 0).all()), 'winding'), 'minAreaCm2Added': float('%.4g' % area[NS:].min()), 'nativeDegenerateDropSimulated': int(((c32 ** 2).sum(1) < 1e-8).sum()),
                'coplanarOverlapsOver1mm2': cop, 'coplanarOverlapsThatInvolveAnAddedFace': sum(not c['bothCopied'] for c in cop), 'trianglePairsTested': int(N * (N - 1) // 2), 'addedPartBoxSiteM': [NEWS.min(0).round(3).tolist(), NEWS.max(0).round(3).tolist()], 'insideTheBoundingBoxOfTheLink': True,
                'seatedInTheEastWallByM': round(WALL_X - float(NEWS[:, 0].min()), 3), 'allOnTheWallSideOfTheCorner': need(NEWS[:, 1].min() >= WALL_Y, 'south of the corner')}
need(REP['trial']['coplanarOverlapsThatInvolveAnAddedFace'] == 0 and REP['trial']['nativeDegenerateDropSimulated'] == 0, 'quality'); REP['failed'] = FAIL; REP['passed'] = not FAIL
json.dump(REP, open(OUTJ, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('N1_MEASURE', 'PASS' if not FAIL else 'FAIL %s' % FAIL)
for m in joint: print('  %-46s %s  past wall %.2f  box %s' % (m['name'], m['atTheJoint'], m['pastTheWallLineM'], m['boxSiteM']))
print('SUMMARY', json.dumps(REP['joint']['summary'], ensure_ascii=False)); print('CLEAR', json.dumps(REP['clearance'])); print('SCREEN', json.dumps(REP['screen'])); print('TRIAL', json.dumps({k: v for k, v in REP['trial'].items() if k not in ('coplanarOverlapsOver1mm2', 'boundsRawCm')}), 'coplanar', len(cop), cop[:3])
