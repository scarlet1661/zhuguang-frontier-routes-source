# ART-WORLD-03 P0 (Claude): assemble the staging-p0 package from the work dir, write manifest.json / README.md / SHA256SUMS, then run the
# read-only checker on it and three negative copies (outside the package). Refuses to touch an existing package (frozen after delivery).
# Usage: python package_w03.py <source dir> <游戏 root> <work dir> <staging dir> <report dir outside the package>
import sys, os, json, shutil, hashlib, subprocess, math
import numpy as np
SRC, ROOT, WORK, PKG, REP = [os.path.abspath(a) for a in sys.argv[1:6]]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w03_kit as K
if os.path.exists(PKG) and os.listdir(PKG):
    raise SystemExit('package exists and is frozen: %s' % PKG)
if os.path.commonpath([PKG, REP]) == PKG:
    raise SystemExit('reports must stay outside the package')
os.makedirs(REP, exist_ok=True); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
J = lambda *p: json.load(open(os.path.join(WORK, *p), encoding='utf-8'))
BJ, KF, SJ, CJ, SC = J('data', 'build.json'), J('data', 'keyframes.json'), J('data', 'seams.json'), J('data', 'collision_proposals.json'), J('data', 'selfcheck.json')
PV = J('data', 'pit_visibility.json')
pct = lambda x: '%d%%' % round(100 * x)
vis_rows = '\n'.join('| %s | %s | %s | %s | %s / %s / %s / %s |' % (
    s['name'] + ' · ' + {'bench': '台阶', 'face': '坑壁', 'rim': '坑口'}[kd], pct(s[kd]['seenFromApproachLegShare']), pct(s[kd]['seenAndLitShare']), pct(s[kd]['seenShadedShare']),
    *[pct(s[kd]['byKeyframe'][k]) for k in ('A_approach_1st', 'A_approach_3rd', 'B_landing_1st', 'B_landing_3rd')])
    for w in ('W', 'S', 'N', 'E') for s in [PV['walls'][w]] for kd in ('bench', 'face', 'rim'))
if not all(v['ok'] for v in SC.values()):
    raise SystemExit('self-check of the work dir failed; run w03_selfcheck.py first')
K.check_pins(ROOT)
for d in ('fbx', 'obj', 'data', 'previews', 'diagnostic', 'source'):
    os.makedirs(os.path.join(PKG, d), exist_ok=True)
for u in BJ['units']:
    shutil.copy2(os.path.join(WORK, 'fbx', u['unit'] + '.fbx'), os.path.join(PKG, 'fbx')); shutil.copy2(os.path.join(WORK, u['obj']), os.path.join(PKG, 'obj'))
for fn in ('build.json', 'seams.json', 'collision_proposals.json', 'keyframes.json', 'pit_visibility.json'):
    shutil.copy2(os.path.join(WORK, 'data', fn), os.path.join(PKG, 'data', fn))
boards = sorted(os.listdir(os.path.join(WORK, 'boards')))
for b in boards:
    shutil.copy2(os.path.join(WORK, 'boards', b), os.path.join(PKG, 'previews' if '-K' in b else 'diagnostic', b))
for fn in sorted(os.listdir(SRC)):
    if fn.endswith('.py'):
        shutil.copy2(os.path.join(SRC, fn), os.path.join(PKG, 'source', fn))
shutil.copy2(os.path.join(WORK, 'blend', 'W03_P0.blend'), os.path.join(PKG, 'source', 'W03_P0.blend'))
inst, plan, port = K.installed(ROOT)

# ---- manifest
PURPOSE = {'SM_W03_Near_SW': '近区西南块：进近走廊西侧低碎石垄（高约 15 m）、陨坑；走廊投影保持现装地面', 'SM_W03_Near_SE': '近区东南块：东侧低碎石垄（高约 13 m）、陨坑、现装东向运矿路沿线地面',
           'SM_W03_Near_NW': '近区西北块：螺旋台阶矿坑（10 圈 × 15 m = 深 150 m，台阶即下行运矿路）、尾矿池 4.5 m 坝、运矿路起点', 'SM_W03_Near_NE': '近区东北块：三层废石场（3 × 10 m）与 12.6% 坡道、选矿厂周边保留地面',
           'SM_W03_Far_S': '远区南：平原、大陨坑、远山（4.3–8 km）', 'SM_W03_Far_E': '远区东：平原、大陨坑、现装东向运矿路尽端、远山', 'SM_W03_Far_N': '远区北：石脊（1.0–1.9 km，台阶状南坡）与北侧远山',
           'SM_W03_Far_W': '远区西：平原、大陨坑、远山', 'SM_W03_GroundPaint': '地面分区：现装 VistaGround 六个分区多边形逐字复制 + 新运矿路（矿坑 → 选矿厂）与废石路',
           'SM_W03_NearRefs': '近坪尺度参照：两道 1.8 m 防护堤、6 根 8 m 色环杆（1 m 一段）、巨石、运矿路旁半埋轮胎'}
LOD = {'nearTerrain': 'LOD0 only in P0; candidate LOD1 50% / LOD2 25% with every chunk border node locked and bench / face edges kept',
       'farTerrain': 'LOD0 only in P0; candidate LOD1 50% (border nodes locked); far chunks are backdrop only', 'paint': 'single LOD (24 triangles)', 'refs': 'single LOD; candidate: boulders 10-vertex hulls, tyres 8 segments beyond 300 m'}
LOAD = {'nearTerrain': 'candidate: resident while at mine_surface (gate / approach / pad)', 'farTerrain': 'candidate: resident with the near chunks as horizon backdrop (+-8 km)',
        'paint': 'with the near chunks', 'refs': 'with the near chunks; cull beyond ~1.5 km'}
pieces = []
for u in BJ['units']:
    z = np.load(os.path.join(WORK, u['npz'])); V = z['V'].astype(np.float32).astype(np.float64); wit = []
    for i in sorted({int(np.argmin(V[:, 0])), int(np.argmax(V[:, 1])), int(np.argmax(V[:, 2]))}):
        B = V[i]; wit.append({'vertex': i, 'B': B.tolist(), 'UEcm': (100 * np.array([B[1], B[0], B[2]])).tolist(), 'rawFbx': [B[1], -B[0], B[2]]})
    fp = os.path.join(PKG, 'fbx', u['unit'] + '.fbx'); op = os.path.join(PKG, 'obj', u['unit'] + '.obj'); bb = np.array(u['boundsB'])
    pieces.append({'unit': u['unit'], 'group': u['group'], 'purpose': PURPOSE[u['unit']], 'fbx': 'fbx/%s.fbx' % u['unit'], 'sha256': sha(fp), 'obj': 'obj/%s.obj' % u['unit'], 'objSha256': sha(op),
                   'pivot_ue_cm': [0, 0, 0], 'rotation_ue': [0, 0, 0], 'scale': [1, 1, 1], 'triangles': u['triangles'], 'vertices': u['vertices'], 'boundsB': u['boundsB'],
                   'boundsLocal_ue_cm': [(100 * bb[0][[1, 0, 2]]).round(2).tolist(), (100 * bb[1][[1, 0, 2]]).round(2).tolist()], 'slots': u['slots'], 'triangleSlots': u['triangleSlots'],
                   'axisWitnesses': wit, 'lodCandidates': LOD[u['group']], 'loadRangeCandidate': LOAD[u['group']],
                   'collision': [c['id'] for c in CJ['proposals'] if u['unit'] in c['partIds']], 'contains': u.get('contains', [])})
reuse = []
for q in inst:
    rep = q['name'] in ('SM_AGP005B_VistaGround', 'SM_AGP005B_VistaRidges')
    reuse.append({'name': q['name'], 'sourcePath': q['sourcePath'], 'sha256': q['sha256'], 'triangles': q['triangles'], 'proposedState': 'replaced' if rep else 'kept',
                  'note': {'SM_AGP005B_VistaGround': '5 km base polygon replaced by the W03 terrain (the pit lies below it); its six zone polygons are copied verbatim into SM_W03_GroundPaint',
                           'SM_AGP005B_VistaRidges': '14 rocks + 26 hills replaced by the W03 near / far terrain (石脊, flanks, far range); rocks would float or sink on the new relief'}.get(q['name'], 'unchanged, same import row (pivot / rotation / slots / NoCollision)')})
KO = K.keepouts(ROOT); th = np.linspace(-np.pi, np.pi, 721); rim = K.pit_point(np.full(len(th), K.PIT['rho0']), th); rimext = rim.max(0) - rim.min(0)
tri ={g: sum(u['triangles'] for u in BJ['units'] if u['group'] == g) for g in ('nearTerrain', 'farTerrain', 'paint', 'refs')}
manifest = {
    'asset': 'ART-WORLD-03 石脊矿港周边地形 P0', 'task': 'MAIN269', 'author': 'Claude', 'date': '2026-10-31', 'status': 'proposal-only greybox (resource acceptance first)',
    'flags': {'prototypeOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False},
    'contract': {'path': K.PINS['contract'][0], 'sha256': K.PINS['contract'][1]},
    'inputs': {k: {'path': p, 'sha256': h} for k, (p, h) in K.PINS.items()},
    'frame': {'name': 'mine_surface AGP005B Blender frame (port-local, metres)', 'axes': 'x = UE +Y / 100 (boarding side), y = UE +X / 100 (K-01 nose), z = UE Z / 100; origin = landed ship reference',
              'toUEcm': 'UE cm = 100 * (y, x, z)', 'fbx': 'build_agp005b.py convention: raw FBX metres (x, y, z) = (B.y, -B.x, B.z), UnitScaleFactor 100, Lcl Rotation (0, 0, 180); UE cm = 100 * (x, -y, z); import with pivot 0, rotation 0 like every installed AGP005B piece',
              'notStation165': True, 'groundLevelM': K.GG, 'padTopM': K.PAD_TOP},
    'pieces': pieces, 'triangles': tri, 'budgets': {'nearTerrain': 60000, 'farTerrain': 40000, 'source': 'N-mine-terrain budget proposal'},
    'groundPaintDeviations': [s['deviation'] for u in BJ['units'] if u['unit'] == 'SM_W03_GroundPaint' for s in u['sources'] if 'deviation' in s],
    'reuse': reuse, 'concept': {'path': K.PINS['concept'][0], 'sha256': K.PINS['concept'][1], 'use': 'reference only (read in Blender, nothing copied)'},
    'scheme': {'pit': {k: (list(v) if isinstance(v, tuple) else v) for k, v in K.PIT.items()}, 'pitDepthM': K.PIT['h'] * K.PIT['turns'], 'dump': BJ['dump'], 'dumpRamp': BJ['dumpRamp'], 'dam': BJ['dam'],
               'oreRoadNodesB': BJ['oreRoadNodes'], 'wasteRoadNodesB': BJ['wasteRoadNodes'], 'flanks': K.FLANKS, 'nearCraters': K.CRATERS_NEAR, 'farCraters': K.CRATERS_FAR,
               'curvature': 'z -= max(0, r - 600 m)^2 / (2 * 1800 km)', 'flatMarginM': K.FLAT_IN, 'blendM': K.FLAT_BLEND},
    'protection': {'keepouts': {k: {'min': mn.tolist(), 'max': mx.tolist(), 'trianglesInside': 0} for k, (mn, mx) in KO.items()}, 'keepoutSource': K.PINS['keepouts'][0],
                   'preservedZones': 'original apron x +-61 / y +-71, approach corridor footprint x +-40 / y -340..0, the six installed VistaGround zone polygons, the installed VistaYard part footprints; + 12 m flat margin at the installed ground level',
                   'apron': 'no W03 vertex above the ground level inside x +-61, y +-71: pad, boarding reserve (x 3..30), door / stairs, cargo lift, CargoGuide / WalkGuide / ServiceDesk untouched',
                   'pendingCodex': ['third-person boom / chase sweeps against the new relief (terrain stays NoCollision unless enabled)', 'actual cockpit eye and attitude on the approach legs',
                                    'lateral tolerance of the gate climb leg (0, -300) -> orbit', 'any rover / on-foot route outside the apron (none known)', 'runtime streaming / LOD distances']},
    'seams': {'nearChunks': 'quadrants split on x = 0 / y = 0 grid lines (8.125 m grid)', 'farChunks': 'four sectors by triangle centroid angle', 'nearFarBorderNodes': SJ['nearFarBorderCount'],
              'farRings': len(SJ['farRings']) - 1, 'rule': SJ['rule'], 'normals': 'corner normals computed over near + far together (angle weighted, 32 deg crease), so borders shade continuously'},
    'pitVisibility': {'file': 'data/pit_visibility.json', 'walls': PV['walls'], 'method': PV['method'], 'cameraSource': PV['cameraSource']},
    'collision': {'file': 'data/collision_proposals.json', 'proposals': len(CJ['proposals']), 'enabledByDefault': False, 'installedState': CJ['installedState']},
    'keyframes': [{'id': f['id'], 'group': f['group'], 'view': f['view'], 'label': f['label'], 'synthetic': True, 'shipB': f['shipB'], 'cameraB': f['cameraB'], 'hfovDeg': f['hfovDeg'], 'note': f['note'],
                   'board': 'previews/' + next(b for b in boards if f['id'] in b)} for f in KF['keyframes']],
    'diagnostics': [{'id': d['id'], 'label': d['label'] if '诊断' in d['label'] else '诊断：' + d['label'], 'board': 'diagnostic/' + next(b for b in boards if d['id'] in b)} for d in KF['diagnostics']]
                   + [{'id': 'D3_protection_map', 'label': '诊断：保护范围、方案平面与矿坑可见性', 'board': 'diagnostic/W03P0-D3-protection-map.png'}],
    'editableSource': {'blend': 'source/W03_P0.blend', 'scripts': sorted(fn for fn in os.listdir(os.path.join(PKG, 'source')) if fn.endswith('.py'))},
    'checker': 'python source/w03_check.py <this package> <游戏 root> <report json outside the package>'}
json.dump(manifest, open(os.path.join(PKG, 'manifest.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

# ---- README
P = {p['unit']: p for p in pieces}; ko_rows = '\n'.join('| %s | x %.2f..%.2f, y %.2f..%.2f, z %.3f..%s | 0 |' % (k, mn[0], mx[0], mn[1], mx[1], mn[2], '%.2f' % mx[2] if mx[2] < 1e4 else '399 km') for k, (mn, mx) in KO.items())
piece_rows = '\n'.join('| `%s` | %s | %d | x %.0f..%.0f, y %.0f..%.0f, z %.1f..%.1f | %s |' % (p['unit'], p['purpose'], p['triangles'], p['boundsB'][0][0], p['boundsB'][1][0], p['boundsB'][0][1], p['boundsB'][1][1],
                                                                                p['boundsB'][0][2], p['boundsB'][1][2], ', '.join(p['slots'])) for p in pieces)
reuse_rows = '\n'.join('| `%s` | `%s` | `%s…` | %s |' % (r['name'], r['sourcePath'].split('gameplay-art/')[-1], r['sha256'][:12], '**提案替换**：' + ('5 km 底面由 W03 地形替换，六个分区逐字进 GroundPaint' if 'Ground' in r['name'] else '由 W03 近 / 远地形替换') if r['proposedState'] == 'replaced' else '原样保留') for r in reuse)
kf_rows = '\n'.join('| %d | `%s` | %s | %s | %s |' % (i, k['board'], k['label'].split('：')[0], {'first-person (cockpit)': '第一人称', 'third-person (route chase)': '第三人称'}[k['view']], k['label'].split('：')[-1]) for i, k in enumerate(manifest['keyframes'], 1))
w0 = pieces[0]['axisWitnesses'][0]
README = f"""# ART-WORLD-03 石脊矿港周边地形 · P0 分件灰盒（提案）

作者 Claude · 2026-10-31 · 任务 MAIN269（最终一轮按 MAIN270 / MAIN271 指示）· 契约 `{K.PINS['contract'][0]}`（SHA `{K.PINS['contract'][1]}`）。
完整文件哈希见 `SHA256SUMS`，逐件哈希、轴见证、包围盒见 `manifest.json`。

本包只包含最终版本：顺时针螺旋矿坑，运矿路沿坑口切向接入第一级台阶。撤回的初稿（从未交付）不作为返修依据。

## 0 边界（先读）

- **只是提案。** `prototypeOnly: true`；`unrealVerified`、`gpuVerified`、`installed` 都是 false。没有写 Unreal / Unity，没读写存档，没改任何冻结包。
- **现装不动。** 港坪、进近 / 起降 / 出发航路、门梯、货梯、装卸区、碰撞、存档都不变。现装 9 件里 7 件原样复用；只有 `SM_AGP005B_VistaGround` 的 5 km 底面和 `SM_AGP005B_VistaRidges` 在“提案状态”里被 W03 地形替换。是否替换由 Codex 决定。
- **不新增**工厂、船坞、船型、采矿玩法或生产线动画。不加运行时灯光或大气；预览图只用 MAIN257 的太阳方向。
- **碰撞只交提案**，全部 `enabledByDefault: false`。现装状态（九件 NoCollision + Codex 六个 UBox 接触）不变。
- **机位是合成的。** 矿港没有原生进近相机帧，四张关键帧按合同航线（r3 快照折线）摆位，都标了“待 Codex 原生复核”。
- 契约里的 190 m 坑深、近区 ±650 m、远区 ±8 km 都按候选处理。本版坑深取 150 m，原因是要把整个坑和坑口过渡带放进 ±650 m 近区，并离现装尾矿池至少 45 m。

## 1 具体改进建议（请 Codex 决定）

1. **安装方式：** 用 W03 的 8 块地形和 `SM_W03_GroundPaint` 替换 VistaGround 与 VistaRidges，其余 7 件不动。GroundPaint 里的 6 个现装分区是原坐标逐字复制，港区地面观感不变。导入同 AGP005B：轴心 0、旋转 0、缩放 1。
2. **碰撞：** 维持 NoCollision。只有将来允许离开港坪的步行 / 车辆时，才启用近区 4 块的 `triangleSurface` 提案；远区永远不需要。
3. **加载候选：** 近区 4 块（{tri['nearTerrain']} 三角形）和远区 4 块（{tri['farTerrain']}）随 mine_surface 常驻；近坪参照 1.5 km 外可剔除。
4. **正式 LOD：** 锁住全部分块边界节点（{SJ['nearFarBorderCount']} 个近远边界节点 + 近区象限边线 + 远区扇区边线），并保留台阶的坡肩 / 坡脚边。
5. **原生复核：** 请在 GPU 上确认驾驶舱视线、追尾默认取景，以及低太阳（仰角 19°、正对机头方向）下矿坑的可读性。
   - 按射线统计，进近方向看到的坑壁大多背光；受光的只有西侧台阶和近侧坑口（见 §9 表）。
   - 坑位和灯光等 Codex 用真实进近机位复核后再定。如果坑确实太暗，建议把坑往西挪，让面朝东的台阶更正对进近方向；不改光照。
6. **待 Codex 的运行时扫掠：** 第三人称吊臂 / 追尾扫掠是否碰到新地形；进近各段实际姿态；从 (0, −300) 爬升到出发门的侧向容差；坪外是否会有车辆或步行路线（目前未知，按“没有”处理）；流送 / LOD 距离。
7. **材质：** `MI_W01_MoonRegolith`、`MI_W01_MinePitRock` 是 N-mine-terrain 的候选名，P0 用平色预览。台阶路面、坡道复用 `MI_AGP005B_VHaulRoad`；坝和废石场平台复用 `MI_AGP005B_VGravel`。

## 2 方案：给进近和落坪的运动参照

太阳从机头前偏右 14°、仰角 19° 照来（MAIN257），所以玩家看到的多是背光面。方案用“亮平台 / 暗陡坎”交替来拉开层次，每一层都在不同距离上，飞行时产生视差：

- **近（0–100 m）：** 港坪北、西两道 1.8 m 防护堤；6 根 8 m 色环杆（黄黑 1 m 一段，坪北 4 根、坪西 2 根）；坪外散落 0.8–5 m 巨石。落坪时这些给出离地高度和下降速度。
- **中（150–650 m）：**
  - **矿坑（西北）：** 中心 ({K.PIT['c'][0]:.0f}, {K.PIT['c'][1]:.0f})，口部约 {rimext[0]:.0f} × {rimext[1]:.0f} m（东西 × 南北）。10 圈螺旋台阶，每圈 15 m，坑深 150 m，坡面 70°。台阶本身就是一圈圈往下走的运矿路，入口在东南侧坑口。
  - **运矿方向：** 运矿路从坑口东南出发，经港坪北侧斜穿到现装选矿厂的碎石场；路两侧每 30 m 一个半埋大轮胎。矿料走向是：矿坑 → 选矿厂 → 堆场 → 货坪 → 飞船。
  - **废石场（东北）：** 3 层，每层 10 m，带一条 12.6% 坡道。坡道斜穿向南的立面，从进近方向能看到。
  - **尾矿池（现装）：** 外加 4.5 m 坝。
  - **两侧低碎石垄：** 13–15 m 高，夹出进近谷地。
- **远（1.0–1.9 km）：石脊。** 北侧一道连续岩脊，脊高约 130–230 m。南坡是台阶状陡坎，正对进近方向，在天际线上形成一道锯齿状剪影；北坡平缓。
- **更远（4.3–8 km）：** 远山环。它挡住远区边缘（±8 km），从 120 m 高度看不到“世界边缘”。曲率按 1800 km 半径，在 600 m 外起算。

## 3 新增清单：W03 分件（全部轴心 0、旋转 0，单位米，B 系）

| 分件 | 用途 | 三角形 | 包围盒 B (m) | 材质槽 |
|---|---|---|---|---|
{piece_rows}

预算：近区 {tri['nearTerrain']} ≤ 60 000，远区 {tri['farTerrain']} ≤ 40 000（N-mine-terrain 提案）。

LOD 与加载候选写在 manifest 每件的 `lodCandidates`、`loadRangeCandidate`。P0 只交 LOD0。

## 4 复用清单：现装 / 提案对照（来源取自 import-plan sourceHashes，逐路径 SHA 已核对）

| 现装分件 | 路径（gameplay-art/ 下） | SHA | 提案状态 |
|---|---|---|---|
{reuse_rows}

概念稿 `{K.PINS['concept'][0]}` 只作参照，没有复制它的几何。

**唯一的逐字复制例外：** 现装 VistaGround 的两段服务路（多边形 4、5）因 float32 舍入本身重叠 1.37 mm²：
- 多边形 4 的下边从 x −114 处的 y 66.0000076 斜到 x 64 处的 66.0；
- 多边形 5 的上边水平在 66.0000076。

GroundPaint 把多边形 5 的角点 (−106, 66.0000076) 下移一个 float32 单位到 66.0。重叠变成 7.6 µm 的空隙；其余坐标逐位相同。这个例外记在 manifest `groundPaintDeviations` 里，检查器按它比对。

## 5 坐标与轴见证

- **坐标系：** mine_surface 现装 AGP005B Blender 系（不是 station165）。x = UE +Y / 100（登船侧），y = UE +X / 100（机头），z = UE Z / 100；原点 = 着陆船参考点。UE cm = 100·(y, x, z)。
- **FBX 约定：** 与 `build_agp005b.py` 相同。网格先绕 Z 转 −90°，再用 axis_forward −Y、up Z、FBX_SCALE_UNITS 导出。原始 FBX 米 = (B.y, −B.x, B.z)，UnitScaleFactor 100，Lcl Rotation (0, 0, 180)，UE cm = 100·(x, −y, z)。检查器会和现装 Floor 的 GlobalSettings 逐项比对。
- **见证示例：** `{pieces[0]['unit']}` 顶点 {w0['vertex']}：B {[round(x, 3) for x in w0['B']]} → UE cm {[round(x, 1) for x in w0['UEcm']]} → 原始 FBX {[round(x, 3) for x in w0['rawFbx']]}。每件都有 2–3 个见证，见 manifest。
- **高度基准：** 现装地面 `{K.GG}` m（VistaGround 底面原值），坪顶 `{K.PAD_TOP}` m。

## 6 保护范围

| 保护体积（r4 碰撞图 `{K.PINS['keepouts'][0].split('/')[-1]}`） | 范围 (m) | W03 三角形侵入 |
|---|---|---|
{ko_rows}

- **保留区（地形 = 现装地面 −2.105 m，外加 12 m 平地边）：** 原始场坪 x ±61、y ±71；进近走廊投影 x ±40、y −340..0；现装 6 个地面分区；现装 VistaYard 各部件的平面外廓。之后再用 35 m 过渡到自然地形。
- **门梯装卸净空：** 场坪框内（含登船保留带 x 3..30、门梯、货梯、CargoGuide / WalkGuide / ServiceDesk）没有任何 W03 顶点高于地面。
- **地面分区上浮：** 所有分区比其下地形高至少 10 mm（检查器按 1 m 采样）。

## 7 接缝与高度连续

- **近区：** 160 × 160 网格（8.125 m），按 x = 0、y = 0 分 4 块。矿坑块用螺旋网格，坑口过渡带直接缝到网格边节点上，不另加顶点。
- **远区：** 从近区边界外扩 {len(SJ['farRings']) - 1} 圈方环到 ±8 km，按方向分 4 块。最内圈就是近区的 {SJ['nearFarBorderCount']} 个边界节点，逐位相同。
- **高度：** 近区和远区共用同一个高度函数，所以接缝处高度连续。整片地形水密（检查器按边配对），没有 T 形接点。
- **法线：** 角点法线是近区 + 远区合起来算的（角度加权，32° 折边），所以分块边界的明暗是连续的。

## 8 碰撞提案（`data/collision_proposals.json`，{len(CJ['proposals'])} 条，全部默认关闭）

- **地形 8 块：** `triangleSurface`（复杂即简单，LOD0 三角形）。只在允许坪外行走时才启用。
- **近坪参照：** 防护堤和巨石用精确凸包（≤ 64 顶点），色环杆用盒子，轮胎只作装饰、不给碰撞。所有提案都不进入六个保护体积。

## 9 对照图（`previews/` 四张关键帧 + `diagnostic/` 三张诊断）

| # | 文件 | 组 | 视角 | 舰位 |
|---|---|---|---|---|
{kf_rows}

- 每张关键帧左边是现装、右边是提案，同一合成舰位。驾驶舱视点放在风挡处（UE 舰体坐标 (8.2, 0, 2.0) m，水平视场 76°）。追尾视角在舰后 40 m、高 12 m（水平视场 52°）。
- 诊断图 D1（平面正交）、D2（西南高空总览）、D3（保护范围平面）都标了“诊断”，不是玩家视角。D3 把每个坑壁面按“进近可见且受光 / 可见但背光 / 看不到”上色。
- 所有图都是 CPU Cycles 预览，不是 Unreal / GPU 画面。

**驾驶员能看见哪些台阶、哪些坑壁在阴影里**（`data/pit_visibility.json`）

- **算法：** 在 1 m 近区高度场上做射线检测。太阳方向用 MAIN257，仰角 19°，位于机头前偏右 14°。
- **机位来源：**
  - 进近航线取合同折线（`{K.PINS['portSnapshot'][0]}`，出发门 (0, −300, 120) → 坪上 (0, 0, 120)）上的 7 个驾驶舱高度点；
  - 四张关键帧是合成机位，按各自视锥统计。矿港没有原生进近机位，真实机位待 Codex 复核。
- **口径：** 台阶 = 螺旋下行运矿路面，坑壁 = 70° 坡面，坑口 = 坑缘外约 20 单位的地面。

| 部位 | 进近航线可见 | 可见且受光 | 可见但背光 | 关键帧 A1 / A3 / B1 / B3 可见 |
|---|---|---|---|---|
{vis_rows}

- **西侧台阶**（坑壁面朝东）：是进近方向唯一能看到又受光的台阶，约四成可见部分受光。
- **近侧坑口**（南侧）：坑口一圈都可见且受光。南侧只露出顶部几级台阶（受光）；南侧坑壁朝北背向机位，完全看不到。
- **背光坑壁：**
  - 远侧（北侧）台阶和坑壁看得最多（约四成），但全在阴影里；
  - 东侧只露出约一成，而且背光。
- 远区石脊对深部坑底的阴影没有计入。坑位和灯光等 Codex 用真实进近机位复核后再定，本版不改。

## 10 检查器（只读，失败即非零退出，报告写到包外）

```
python source/w03_check.py <本包> <游戏根目录> <包外报告.json>
```

共 18 项：文件哈希、标志、钉住的输入、现装复用、FBX 原始回读（与 OBJ 及现装约定比对）、轴见证、接缝水密 + 近远边界节点、面朝上 + UE 退化、保留区平地、分区上浮、分区逐字复制、保护体积、场坪无新物体、预算与范围、碰撞提案、共面重叠、关键帧 / 诊断、README 顺序 + 相对路径。

可编辑源在 `source/`：`w03_kit.py`（输入与高度函数）、`w03_build.py`、`w03_verify.py`、`w03_selfcheck.py`、`w03_frames.py`、`w03_blender.py`（经 `freight-art-v132/run_bl.ps1` 运行）、`w03_boards.py`、`package_w03.py`、`w03_check.py`、`W03_P0.blend`。

## 11 文件

`fbx/`（10 个 FBX）、`obj/`（同序 OBJ，B 系米）、`data/`（build / seams / collision_proposals / keyframes）、`previews/`、`diagnostic/`、`source/`、`manifest.json`、`SHA256SUMS`。
"""
open(os.path.join(PKG, 'README.md'), 'w', encoding='utf-8', newline='\n').write(README)


def write_sums(pkg):
    rows = []
    for dp, _, fs in os.walk(pkg):
        for fn in fs:
            rel = os.path.relpath(os.path.join(dp, fn), pkg).replace(os.sep, '/')
            if rel != 'SHA256SUMS':
                rows.append('%s  %s' % (sha(os.path.join(dp, fn)), rel))
    open(os.path.join(pkg, 'SHA256SUMS'), 'w', encoding='utf-8', newline='\n').write('\n'.join(sorted(rows, key=lambda r: r.split('  ', 1)[1])) + '\n')


write_sums(PKG)
CHK = os.path.join(PKG, 'source', 'w03_check.py')
run = lambda pkg, rep: subprocess.run([sys.executable, CHK, pkg, ROOT, rep], capture_output=True, text=True, encoding='utf-8')
r = run(PKG, os.path.join(REP, 'check-staging-p0.json')); print(r.stdout[-2500:], r.stderr[-1500:], flush=True)
if r.returncode != 0:
    raise SystemExit('package check failed')
# ---- negative copies (outside the package): each must fail on its own check
neg = {}


def _tamper_obj(d):
    p = os.path.join(d, 'obj', 'SM_W03_Near_SW.obj'); t = open(p, encoding='utf-8').read().split('\n'); i = next(k for k, l in enumerate(t) if l.startswith('v '))
    x = t[i].split(); x[3] = repr(float(x[3]) + 0.25); t[i] = ' '.join(x); open(p, 'w', encoding='utf-8', newline='\n').write('\n'.join(t)); return 'fbxReadBack'


def _proposal(d):
    p = os.path.join(d, 'data', 'collision_proposals.json'); j = json.load(open(p, encoding='utf-8'))
    c = next(c for c in j['proposals'] if c['shape'] == 'box'); c['centre'] = [0.0, -150.0, 3.0]; json.dump(j, open(p, 'w', encoding='utf-8'), indent=1); return 'collisionProposals'


def _flag(d):
    p = os.path.join(d, 'manifest.json'); j = json.load(open(p, encoding='utf-8')); j['flags']['installed'] = True
    json.dump(j, open(p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False); return 'flags'


for name, fn in (('objVertexTampered', _tamper_obj), ('proposalIntoCorridor', _proposal), ('installedFlagTrue', _flag)):
    d = os.path.join(REP, 'neg-' + name)
    if os.path.exists(d):
        shutil.rmtree(d)
    shutil.copytree(PKG, d); want = fn(d); write_sums(d)
    rr = run(d, os.path.join(REP, 'neg-%s.json' % name)); rep = json.load(open(os.path.join(REP, 'neg-%s.json' % name), encoding='utf-8'))
    failed = [c['check'] for c in rep['checks'] if not c['ok']]; neg[name] = {'exit': rr.returncode, 'failed': failed, 'expected': want, 'ok': rr.returncode == 1 and want in failed}
    shutil.rmtree(d)
json.dump(neg, open(os.path.join(REP, 'negatives.json'), 'w', encoding='utf-8'), indent=1)
print('W03_PACKAGE', PKG, 'files', sum(len(fs) for _, _, fs in os.walk(PKG)), 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS')), 'negatives', {k: v['ok'] for k, v in neg.items()}, flush=True)
if not all(v['ok'] for v in neg.values()):
    raise SystemExit('a negative copy did not fail as expected: %s' % neg)
