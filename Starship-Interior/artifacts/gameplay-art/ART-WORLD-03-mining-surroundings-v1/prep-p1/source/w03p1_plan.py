# ART-WORLD-03 P1 preparation (Claude): seam normals, per-LOD must-keep contours, per-unit / per-region LOD budgets with reduction
# rules, material zones and the shared-texture plan, and the minimal Codex question list. Reads the frozen staging-p0 FBX (raw) and the
# prep data of w03_prep_p1.py; writes prep-p1/data/{seam-normals, lod-plan, material-plan, codex-questions}.json only.
# Usage: python w03p1_plan.py <staging-p0 dir> <游戏 root> <prep-p1 dir>
import sys, os, json, math, hashlib
import numpy as np
PKG, ROOT, OUT = [os.path.abspath(a) for a in sys.argv[1:4]]
sys.path.insert(0, os.path.join(PKG, 'source')); sys.dont_write_bytecode = True
import w03_kit as K, fbx_raw as FR
M = json.load(open(os.path.join(PKG, 'manifest.json'), encoding='utf-8')); J = lambda n: json.load(open(os.path.join(OUT, 'data', n), encoding='utf-8'))
LB, BE, CB, MR = J('locked-borders-lod.json'), J('bench-edges.json'), J('chunk-borders.json'), J('material-reuse.json')
CFG = json.load(open(os.path.join(OUT, 'config', 'p1_params.json'), encoding='utf-8'))
AP, AH = CFG['pins']['answers']; assert hashlib.sha256(open(os.path.join(ROOT, AP), 'rb').read()).hexdigest() == AH, 'MAIN271 answer contract changed'
AC = json.load(open(os.path.join(ROOT, AP), encoding='utf-8'))['decisions']                     # Codex answers to Q1 - Q5 (MAIN271)
G = K.Ground(ROOT); src = CB['source']; CC = math.cos(math.radians(CFG['normals']['creaseDeg']))
TER = [p for p in M['pieces'] if p['group'] in ('nearTerrain', 'farTerrain')]
U = {}
for pc in TER:
    m = FR.model_mesh(os.path.join(PKG, pc['fbx']), pc['unit']); raw = np.array(m['vertices']); F = np.array(m['polygons']); Nr = np.array(list(m['normals'].values())[0])
    B = np.c_[-raw[:, 1], raw[:, 0], raw[:, 2]]; NB = np.c_[-Nr[:, 1], Nr[:, 0], Nr[:, 2]].reshape(-1, 3, 3)
    T = B[F]; fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); fn /= np.linalg.norm(fn, axis=1)[:, None]
    r = K.raw_mesh(os.path.join(PKG, pc['fbx'])); U[pc['unit']] = {'pc': pc, 'B': B, 'F': F, 'N': NB, 'fn': fn, 'slot': [r['slots'][s] for s in r['slot']]}

# ---------------------------------------------------------------- 1 seam normals at every shared (locked) node
corners = {}
for n, u in U.items():
    for t, f in enumerate(u['F']):
        for c, v in enumerate(f):
            corners.setdefault(tuple(u['B'][v]), []).append((n, u['fn'][t], u['N'][t, c]))
smooth, crease = [], []
for p, cs in corners.items():
    if len({c[0] for c in cs}) < 2:
        continue
    Fn = np.array([c[1] for c in cs]); Nn = np.array([c[2] for c in cs]); Nn /= np.linalg.norm(Nn, axis=1)[:, None]
    if (Fn @ Fn.T).min() >= CC:
        ref = Nn.mean(0); ref /= np.linalg.norm(ref); gap = math.degrees(math.acos(min(1.0, (Nn @ Nn.T).min())))
        smooth.append({'nodeB': list(p), 'units': sorted({c[0] for c in cs}), 'normalB': [round(float(x), 6) for x in ref], 'p0GapDeg': round(gap, 4)})
    else:
        crease.append({'nodeB': list(p), 'units': sorted({c[0] for c in cs}), 'cornerNormalsB': [[c[0]] + [round(float(x), 6) for x in c[2]] for c in cs],
                       'maxFaceAngleDeg': round(math.degrees(math.acos(max(-1.0, (Fn @ Fn.T).min()))), 2)})
gaps = np.array([s['p0GapDeg'] for s in smooth])
json.dump({'source': src, 'rule': {'smoothNodes': 'one normal per locked node, written identically by every unit and every LOD (tolerance 0.1 deg); reference = normalB below '
                                                   '(P0 FBX corner normals averaged; P0 spread is Blender custom-normal encoding noise only)',
                                   'creaseNodes': 'locked nodes on a hard edge: keep the per-side normals of cornerNormalsB (same crease on both units)',
                                   'computation': 'P1 computes corner normals once over all 8 terrain units together (angle weighted, 32 deg crease), never per chunk'},
           'p0Baseline': {'smoothNodes': len(smooth), 'creaseNodes': len(crease), 'maxGapDeg': float(gaps.max()), 'p99GapDeg': float(np.percentile(gaps, 99))},
           'smoothNodes': smooth, 'creaseNodes': crease}, open(os.path.join(OUT, 'data', 'seam-normals.json'), 'w', encoding='utf-8'), ensure_ascii=False)

# ---------------------------------------------------------------- 2 regions per unit and LOD budgets
ra, rb = np.array(K.DUMP_RAMP['a']), np.array(K.DUMP_RAMP['b']); ru = (rb - ra) / np.linalg.norm(rb - ra); rl = np.linalg.norm(rb - ra)
kx0, kx1, ky0, ky1 = K.PIT['block']; bx0, bx1, by0, by1 = K.grid_x(kx0), K.grid_x(kx1), K.grid_x(ky0), K.grid_x(ky1)


def regions(u):
    T = u['B'][u['F']]; c = T.mean(1); xy = c[:, :2]; zs = T[:, :, 2]
    flat = (np.abs(zs - K.GG).max(1) < 1e-6) & (G.zone_distance(xy) <= K.FLAT_IN + K.CELL)
    pit = (xy[:, 0] >= bx0) & (xy[:, 0] <= bx1) & (xy[:, 1] >= by0) & (xy[:, 1] <= by1) & (u['pc']['unit'] == 'SM_W03_Near_NW')
    dump = (K.rrect_sdf(xy, K.DUMP['c'], K.DUMP['half'], K.DUMP['corner']) < 15) | ((np.abs((xy - ra) @ np.array([-ru[1], ru[0]])) < K.DUMP_RAMP['hw'] + 30) & ((xy - ra) @ ru > -5) & ((xy - ra) @ ru < rl + 5))
    dpond = K.poly_dist(xy, G.pond); dam = (dpond > 5) & (dpond < 45)
    ridge = G.shiji(xy) > 5
    return np.select([pit, dump, dam, flat, ridge], ['pitBlock', 'dump', 'dam', 'flatZone', 'shijiRidge'], 'natural')


RULETXT = {'pitBlock': 'steps per turn %s (crest / toe / rim / floor kept exactly at those steps)' % ' -> '.join(map(str, CFG['pit']['stepsPerTurnByLod'])),
           'dump': 'tier crests / toes and ramp edges kept to LOD1; LOD2 keeps plateau edge + ramp edges',
           'dam': 'crest pair + inner toe kept to LOD1',
           'flatZone': 'planar at GG: re-triangulate between the zone outlines only (outline nodes kept, interior free)',
           'shijiRidge': 'skyline crest kept in all LODs, scarp ledges to LOD1 (the approach skyline)',
           'natural': 'quadric reduction with locked borders; height error <= %s m near / %s m far (LOD1), %s m / %s m (LOD2)' % (
               CFG['heightErrorBudgetM']['near'][1], CFG['heightErrorBudgetM']['far'][1], CFG['heightErrorBudgetM']['near'][2], CFG['heightErrorBudgetM']['far'][2])}
FACT = {r: (f[0], f[1], RULETXT[r]) for r, f in CFG['regionFactors'].items()}
plan, tot = [], {'LOD0': 0, 'LOD1': 0, 'LOD2': 0}
for n, u in U.items():
    rg = regions(u); cnt = {r: int((rg == r).sum()) for r in FACT if (rg == r).any()}
    l1 = int(sum(math.ceil(c * FACT[r][0]) for r, c in cnt.items())); l2 = int(sum(math.ceil(c * FACT[r][1]) for r, c in cnt.items()))
    plan.append({'unit': n, 'group': u['pc']['group'], 'LOD0': len(u['F']), 'LOD1': l1, 'LOD2': l2, 'regions': cnt,
                 'regionBudgets': {r: {'LOD1': math.ceil(c * FACT[r][0]), 'LOD2': math.ceil(c * FACT[r][1])} for r, c in cnt.items()}})
    tot['LOD0'] += len(u['F']); tot['LOD1'] += l1; tot['LOD2'] += l2
near = {k: sum(p[k] for p in plan if p['group'] == 'nearTerrain') for k in ('LOD0', 'LOD1', 'LOD2')}
far = {k: sum(p[k] for p in plan if p['group'] == 'farTerrain') for k in ('LOD0', 'LOD1', 'LOD2')}
cap = CFG['lodCapRatio']
assert all(g['LOD%d' % l] <= cap[l] * g['LOD0'] for g in (near, far) for l in (1, 2)), (near, far)
PIX = math.radians(CFG['screen']['hfovDeg']) / CFG['screen']['widthPx']   # one pixel at the cockpit HFOV (radians)
HE = CFG['heightErrorBudgetM']
CONT = [
    {'id': 'lockedBorderNodes', 'lods': [0, 1, 2], 'tol': 'exact (bit-identical)', 'priority': 1, 'source': 'locked-borders-lod.json lockedNodesB', 'why': 'seams'},
    {'id': 'flatZoneOutlines', 'lods': [0, 1, 2], 'tol': 'exact GG inside (zone + 12 m); paint gap 5 - 50 mm', 'priority': 1, 'source': 'installed VistaGround zones, apron, corridor, yard hulls, new roads (w03_kit Ground.zone_distance)', 'why': 'installed yard and paint unchanged'},
    {'id': 'pitRimSpiral+floorLoop', 'lods': [0, 1, 2], 'tol': 'vertices at the LOD step (180 / 90 / 45 per turn), exact', 'priority': 2, 'source': 'bench-edges.json pit crest / toe + pitAnalytic', 'why': 'pit outline seen from the approach'},
    {'id': 'pitCrestToe', 'lods': [0, 1, 2], 'tol': 'vertices at the LOD step, exact; lateral <= 0.25 m (LOD1), 1 m (LOD2) between them', 'priority': 2, 'source': 'bench-edges.json classes.pit', 'why': 'north / west benches visible on the approach (P0 visibility)'},
    {'id': 'shijiCrest', 'lods': [0, 1, 2], 'tol': 'lateral <= 2 m (LOD1), 8 m (LOD2)', 'priority': 2, 'source': 'bench-edges.json classes.shiji crest', 'why': 'approach skyline'},
    {'id': 'dumpRampEdges+plateauEdge', 'lods': [0, 1, 2], 'tol': '<= 0.25 m (LOD0 / 1), 1 m (LOD2)', 'priority': 3, 'source': 'bench-edges.json analyticLines dumpRamp_* / dumpTier3_crest', 'why': 'diagonal ramp on the dump face facing the approach'},
    {'id': 'dumpTierCrestToe', 'lods': [0, 1], 'tol': '<= 0.25 m', 'priority': 3, 'source': 'bench-edges.json analyticLines dumpTier*', 'why': 'stepped silhouette right of the approach'},
    {'id': 'damCrest+innerToe', 'lods': [0, 1], 'tol': '<= 0.25 m', 'priority': 4, 'source': 'bench-edges.json analyticLines dam_*', 'why': 'ring around the installed pond'},
    {'id': 'shijiScarpLedges', 'lods': [0, 1], 'tol': '<= 2 m', 'priority': 4, 'source': 'bench-edges.json classes.shiji toe', 'why': 'layering of the back ridge'},
    {'id': 'flankRidgeCrests', 'lods': [0, 1], 'tol': '<= 1 m', 'priority': 5, 'source': 'w03_kit FLANKS', 'why': 'approach-valley frame (descent / chase)'},
    {'id': 'craterRims+farRange', 'lods': [0], 'tol': 'free in LOD1 / 2 within the height error budget', 'priority': 6, 'source': '-', 'why': 'texture-scale relief only'}]
json.dump({'source': src, 'priorityRule': 'reduce in reverse priority: craters / far range first, then natural ground, flat zones re-triangulated; never touch priority 1 - 2 contours',
           'contours': CONT, 'regionFactors': {r: {'LOD1': f[0], 'LOD2': f[1], 'rule': f[2]} for r, f in FACT.items()}, 'units': plan,
           'totals': {'near': near, 'far': far, 'all': tot},
           'heightErrorBudgetM': {z: {'LOD1': HE[z][1], 'LOD2': HE[z][2]} for z in ('near', 'far')},
           'onePixelDistanceM': {'note': 'distance where the height error budget is one pixel (screen and HFOV from config): a candidate for Codex, not a setting',
                                 **{z: {'LOD1': round(HE[z][1] / PIX), 'LOD2': round(HE[z][2] / PIX)} for z in ('near', 'far')}},
           'separatePieces': {'SM_W03_GroundPaint': 'single LOD (26 triangles)', 'SM_W03_NearRefs': 'single LOD (3208 triangles); cull candidate ~1.5 km'}},
          open(os.path.join(OUT, 'data', 'lod-plan.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

# ---------------------------------------------------------------- 3 material zones and the shared-texture plan
zone_rows = {}
for n, u in U.items():
    rg = regions(u)
    for r_, s in zip(rg, u['slot']):
        zone_rows.setdefault((r_, s), 0); zone_rows[(r_, s)] += 1
ZONE = {('pitBlock', 'MI_W01_MinePitRock'): '坑壁', ('pitBlock', 'MI_AGP005B_VHaulRoad'): '运矿路（台阶路面 / 坑底）', ('pitBlock', 'MI_W01_MoonRegolith'): '月壤（坑口平整带）',
        ('dump', 'MI_W01_MinePitRock'): '废石场坡面', ('dump', 'MI_AGP005B_VGravel'): '废石场顶面', ('dump', 'MI_AGP005B_VHaulRoad'): '运矿路（废石场坡道）', ('dump', 'MI_W01_MoonRegolith'): '月壤（废石场周边）',
        ('dam', 'MI_AGP005B_VGravel'): '尾矿坝', ('dam', 'MI_W01_MoonRegolith'): '月壤（坝外）', ('flatZone', 'MI_W01_MoonRegolith'): '月壤（保留平地）',
        ('pitBlock', 'MI_AGP005B_VGravel'): '尾矿坝外坡（伸入矿坑块）',
        ('shijiRidge', 'MI_W01_MinePitRock'): '岩面（石脊南坡）', ('shijiRidge', 'MI_W01_MoonRegolith'): '月壤（石脊缓坡）',
        ('natural', 'MI_W01_MoonRegolith'): '月壤', ('natural', 'MI_W01_MinePitRock'): '岩面（陡坡 > 28°）'}
zones = [{'zone': ZONE.get(k, k[0] + ' / ' + k[1]), 'region': k[0], 'p0Slot': k[1], 'triangles': v} for k, v in sorted(zone_rows.items(), key=lambda kv: -kv[1])]
MI_PLAN = [
    {'mi': 'MI_W01_MoonRegolith', 'status': 'new MI (N-mine-terrain candidate name)', 'textures': '新建 T_W03_Regolith_BC / _N / _ORM', 'uses': '月壤：近区 + 远区自然地面、保留平地、坑口平整带',
     'params': 'near tint = installed VGround hue; far tint -> mining_moon orbit mean (MI parameter or vertex colour)'},
    {'mi': 'MI_W01_MinePitRock', 'status': 'new MI (N-mine-terrain candidate name)', 'textures': '新建 T_W03_Rock_BC / _N / _ORM（共享）', 'uses': '坑壁、自然陡坡、石脊南坡',
     'params': 'box / triplanar projection (P0 UV0 = 4 m box)'},
    {'mi': 'MI_W03_DumpRock', 'status': 'new MI only (no new texture)', 'textures': '共用 T_W03_Rock_*', 'uses': '废石场坡面', 'params': 'lighter, warmer tint than pit rock; rougher'},
    {'mi': 'MI_AGP005B_VHaulRoad', 'status': 'direct reuse (installed)', 'textures': '无（平色）', 'uses': '运矿路：台阶路面、坑底、废石场坡道、新运矿路 / 废石路、现装运矿路', 'params': 'unchanged'},
    {'mi': 'MI_AGP005B_VGravel', 'status': 'direct reuse (installed)', 'textures': '无（平色）', 'uses': '废石场顶面、尾矿坝、防护堤、现装碎石场', 'params': 'unchanged'},
    {'mi': 'MI_AGP005B_VPond / VRock / VRockDark / VTyre / HazardYellow / HazardBlack', 'status': 'direct reuse (installed)', 'textures': '无（平色）', 'uses': '尾矿池、巨石、轮胎、色环杆', 'params': 'unchanged'}]
TX = CFG['textures']; mbs = {'BC': 2.8, 'N': 5.6, 'ORM': 2.8}                          # 2048 px with mips: BC1 ~2.8 MB, BC5 ~5.6 MB
TEX = [{'texture': 'T_W03_%s_%s' % (s, ch), 'size': TX['sizePx'], 'tileM': TX['tileNearM'], 'format': TX['formats'][ch], 'approxMBWithMips': mbs[ch]}
       for s in ('Regolith', 'Rock') for ch in ('BC', 'N', 'ORM')]
pr = K.raw_mesh(os.path.join(PKG, 'fbx', 'SM_W03_GroundPaint.fbx'))
paint = [{'zone': {'MI_AGP005B_VPond': '尾矿池（现装分区）', 'MI_AGP005B_VGravel': '碎石场（现装分区）', 'MI_AGP005B_VHaulRoad': '地面运矿路（现装 4 段 + 新运矿路 / 废石路）'}[s],
          'slot': s, 'triangles': int((pr['slot'] == k).sum())} for k, s in enumerate(pr['slots'])]
dens = lambda tile: round(TX['sizePx'] / tile, 1)
SHEET = [
    {'material': 'MI_W01_MoonRegolith', 'zones': '月壤', 'status': 'new', 'textures': 'T_W03_Regolith_BC / _N / _ORM', 'channels': TX['formats'], 'sizePx': TX['sizePx'],
     'tiling': 'world-aligned XY, %.0f m near (%s px/m), %.0f m beyond %.0f m (%s px/m), blended over 200 m' % (TX['tileNearM'], dens(TX['tileNearM']), TX['tileFarM'], TX['farTileStartM'], dens(TX['tileFarM'])),
     'params': 'tint near = installed VGround hue, far -> mining_moon orbit mean; roughness 0.92 - 0.97; no baked light'},
    {'material': 'MI_W01_MinePitRock', 'zones': '坑壁、自然陡坡（> 28°）、石脊南坡', 'status': 'new', 'textures': 'T_W03_Rock_BC / _N / _ORM', 'channels': TX['formats'], 'sizePx': TX['sizePx'],
     'tiling': 'triplanar (or the P0 box UV0), %.0f m (%s px/m); bench strata run horizontal' % (TX['tileNearM'], dens(TX['tileNearM'])), 'params': 'darker than regolith, roughness 0.88 - 0.95; no baked light'},
    {'material': 'MI_W03_DumpRock', 'zones': '废石场坡面', 'status': 'new MI on the shared rock textures', 'textures': 'T_W03_Rock_*（共用）', 'channels': 'as rock', 'sizePx': TX['sizePx'],
     'tiling': 'triplanar 6 m (coarser broken rock)', 'params': 'lighter and warmer than pit rock (tipped waste), roughness 0.95'},
    {'material': 'MI_AGP005B_VHaulRoad', 'zones': '运矿路：坑内台阶路面、坑底、废石场坡道、地面运矿路', 'status': 'reuse (installed flat MI)', 'textures': 'none', 'channels': '-', 'sizePx': None,
     'tiling': '-', 'params': 'unchanged; same colour as the installed haul roads so the haul direction reads as one network'},
    {'material': 'MI_AGP005B_VGravel', 'zones': '废石场顶面、尾矿坝、防护堤、现装碎石场', 'status': 'reuse (installed flat MI)', 'textures': 'none', 'channels': '-', 'sizePx': None, 'tiling': '-', 'params': 'unchanged'},
    {'material': 'MI_AGP005B_VPond', 'zones': '尾矿池', 'status': 'reuse (installed flat MI)', 'textures': 'none', 'channels': '-', 'sizePx': None, 'tiling': '-', 'params': 'unchanged (roughness 0.2)'}]
json.dump({'source': src, 'zones': zones, 'paintZones': paint, 'materials': MI_PLAN, 'materialSheet': SHEET, 'newTextures': TEX, 'newTextureMB': round(sum(t['approxMBWithMips'] for t in TEX), 1),
           'mustCreate': ['T_W03_Regolith_BC / _N / _ORM', 'T_W03_Rock_BC / _N / _ORM', 'MI_W01_MoonRegolith', 'MI_W01_MinePitRock', 'MI_W03_DumpRock'],
           'directReuse': ['MI_AGP005B_VHaulRoad', 'MI_AGP005B_VGravel', 'MI_AGP005B_VPond', 'MI_AGP005B_VRock', 'MI_AGP005B_VRockDark', 'MI_AGP005B_VTyre',
                           'MI_AGP005B_HazardYellow', 'MI_AGP005B_HazardBlack', '现装 AGP005B 场坪 / 护栏 / 服务台 / 引导 / 场地材质（不动）'],
           'colourReferences': MR['colourReferences'], 'vertexColourMasks': dict(AC['Q3']['channels'], range=AC['Q3']['range'], note=AC['Q3']['note'], source=AP),
           'rules': ['no baked lighting or brightening in any texture (19 deg sun stays a runtime decision)', 'no new factory / dock / ship / mining-gameplay materials',
                     'texture conventions as accepted for WORLD02: DirectX normal (no green flip), ORM linear, slot binding by name']},
          open(os.path.join(OUT, 'data', 'material-plan.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

# ---------------------------------------------------------------- 3b shape rules (design values from the P0 formulas + what every LOD must keep)
th = np.linspace(-np.pi, np.pi, 3601)[:-1]; wob = K.pit_wobble(th); sc = np.hypot(K.PIT['sx'] * np.cos(th), K.PIT['sy'] * np.sin(th)) * wob
bw = K.PIT['B'] * sc; run = (K.PIT['P'] - K.PIT['B']) * sc; ang = np.degrees(np.arctan2(K.PIT['h'], run))


def perim(rho):
    p = K.pit_point(np.full(len(th), rho), th); return float(np.linalg.norm(np.diff(np.vstack([p, p[:1]]), axis=0), axis=1).sum())
rr = K.PIT['rho0'] - K.PIT['B'] / 2; rf = K.PIT['rho0'] - K.PIT['P'] * K.PIT['turns']; rmax = float((K.PIT['rho0'] * sc).max())
sag = {('LOD%d' % i): round(rmax * (1 - math.cos(math.pi / n)), 3) for i, n in enumerate(CFG['pit']['stepsPerTurnByLod'])}
RL = np.linalg.norm(rb - ra) - K.DUMP_RAMP['flat']
SHAPE = {
    'pitBenches': {'role': '坑内运矿路 = 每圈台阶路面（顺时针下行）', 'turns': K.PIT['turns'], 'benchHeightM': K.PIT['h'], 'depthM': K.PIT['h'] * K.PIT['turns'],
                   'benchWidthM': [round(float(bw.min()), 2), round(float(bw.max()), 2)], 'faceRunM': [round(float(run.min()), 2), round(float(run.max()), 2)],
                   'faceAngleDeg': [round(float(ang.min()), 1), round(float(ang.max()), 1)],
                   'roadGradePercent': {'rim': round(100 * K.PIT['h'] / perim(rr), 2), 'floor': round(100 * K.PIT['h'] / perim(rf + K.PIT['B']), 2)}, 'chordSagRimM': sag,
                   'lodRule': 'crest / toe vertices exact at %s steps per turn; bench width >= %.0f %% of design, face angle within %s deg; chord sag at the rim per LOD %s m' % (
                       CFG['pit']['stepsPerTurnByLod'], 100 * CFG['pit']['benchWidthMinShareOfDesign'], CFG['pit']['faceAngleRangeDeg'], sag)},
    'dumpRamp': {'role': '废石场坡道（运矿路）', 'widthM': 2 * K.DUMP_RAMP['hw'], 'flatStartM': K.DUMP_RAMP['flat'], 'riseM': K.DUMP_RAMP['h1'], 'gradePercent': round(100 * K.DUMP_RAMP['h1'] / RL, 1),
                 'cutSlopeDeg': round(math.degrees(math.atan(K.DUMP_RAMP['cut'])), 1), 'fillSlopeDeg': round(math.degrees(math.atan(K.DUMP_RAMP['fill'])), 1),
                 'lodRule': 'both ramp edges in all LODs (<= %.2f / %.2f / %.2f m); cut crest and fill toe to LOD1' % tuple(CFG['analyticLineToleranceM'])},
    'surfaceHaulRoads': {'role': '地面运矿路（矿坑 → 选矿厂，废石路 → 废石场，现装东向运矿路）', 'widthM': {'ore': K.ORE_ROAD['width'], 'waste': K.WASTE_ROAD['width']},
                         'flatMarginM': K.FLAT_IN, 'blendM': K.FLAT_BLEND, 'paintLevelsM': {'ore': K.ORE_ROAD['z'], 'waste': K.WASTE_ROAD['z']},
                         'lodRule': 'terrain under the road + %.0f m stays exactly at GG in every LOD; paint gap %s m' % (K.FLAT_IN, CFG['paintGapM'])},
    'dumpTiers': {'tiers': K.DUMP['tiers'], 'riseM': K.DUMP['rise'], 'runM': K.DUMP['run'], 'benchM': K.DUMP['bench'], 'faceAngleDeg': round(math.degrees(math.atan(K.DUMP['rise'] / K.DUMP['run'])), 1),
                  'lodRule': 'tier crests / toes to LOD1; LOD2 keeps the plateau edge'},
    'dam': {'heightM': K.DAM['h'], 'innerRunM': K.DAM['rise'], 'crestM': K.DAM['crest'], 'outerRunM': K.DAM['fall'], 'lodRule': 'crest pair + inner toe to LOD1'},
    'seams': {'rule': 'no crack: every open-boundary vertex of a unit is a locked node (no T-junction), locked nodes bit-identical, seam normals within %.2f deg' % CFG['normals']['seamToleranceDeg']}}
json.dump({'source': src, 'rules': SHAPE}, open(os.path.join(OUT, 'data', 'shape-rules.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

# ---------------------------------------------------------------- 4 minimal Codex questions (known conclusions are not asked again)
Q = {'source': src,
     'notAskedAgain': ['pivotUeCm used directly; slots bound by name; NoCollision profile persistent (MAIN269 receipt)', 'DirectX normal, ORM linear (MAIN269 receipt)',
                       'approach camera, ship / boom sweeps, 19 deg pit readability, pit position, loading distance: pending native receipt (MAIN270 / 271)',
                       'VistaGround base / VistaRidges replacement: part of the P0 acceptance, not a new question'],
     'questions': [
         {'id': 'Q1', 'ask': 'mine terrain: Nanite or a classic LOD0-2 chain?', 'why': 'with Nanite only LOD0 + fallback are built; lod-plan budgets become the fallback'},
         {'id': 'Q2', 'ask': 'terrain import keeps the FBX corner normals as written (no recompute) at chunk seams?', 'why': 'seam rule needs both sides within 0.1 deg; the WORLD02 receipt min dot 0.9815 was over all station pieces'},
         {'id': 'Q3', 'ask': 'can the terrain material read vertex colour (R rock / G dust / B ore fines)?', 'why': 'otherwise zone blends stay in the two MIs and slope slots'},
         {'id': 'Q4', 'ask': 'texture budget for mine_surface: are two new 2048 sets (~%.0f MB with mips) acceptable?' % sum(t['approxMBWithMips'] for t in TEX), 'why': 'else 1024 rock set'},
         {'id': 'Q5', 'ask': 'terrain collision in P1: keep NoCollision, or near chunks complex-as-simple on the Camera channel only (chase boom)?', 'why': 'P0 proposals default off'}],
     'pendingNativeReceipt': {'source': 'Starship-Unreal-Lab/Automation/Evidence/Stations271-20261031/world03/review.json',
                              'items': ['native FBX axis / unit / normal correspondence', 'current approach / whole-ship / camera sweep', '19-degree sun and pit readability in actual cockpit / chase views',
                                        'runtime replacement / loading without duplicate ground']},
     'startNow': ['author the two tiling texture sets (regolith, rock) and the three MI parameter sheets - no light baked, independent of pit position and sun',
                  'P1 tool chain: rebuild from the formulas, insert the analytic constraint lines, whole-terrain normals, locked-border LOD reduction; dry-run it on the P0 layout and gate it with w03p1_lodcheck.py (dry runs are not deliveries)',
                  'keep this preparation reproducible: w03p1_run.py after any parameter change'],
     'needsRelease': ['formal P1 terrain geometry (pit position / terrain refinement follow the real approach camera and sweeps)', 'any pit move or sun change',
                      'LOD switch distances, streaming / loading range, Nanite choice (Q1)', 'terrain collision channel (Q5)', 'VistaGround / VistaRidges replacement at runtime (no duplicate ground)']}
Q['answeredBy'] = {'path': AP, 'sha256': AH}
for q in Q['questions']:
    q['answer'] = AC[q['id']]
Q['needsRelease'] = [x for x in Q['needsRelease'] if 'Nanite' not in x and 'collision' not in x] + ['LOD switch distances and streaming / loading range (traditional LOD0-2, no Nanite: Q1 answered)']
json.dump(Q, open(os.path.join(OUT, 'data', 'codex-questions.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('W03P1_PLAN seam smooth', len(smooth), 'crease', len(crease), 'maxGap %.4f' % gaps.max(), 'near', near, 'far', far, 'zones', len(zones), 'texMB', round(sum(t['approxMBWithMips'] for t in TEX), 1), flush=True)
