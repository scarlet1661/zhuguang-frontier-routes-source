# ART-WORLD-03 P1 preparation (Claude): README.md and SHA256SUMS of prep-p1 from its data/*.json (run after w03_prep_p1.py).
# Usage: python w03_prep_readme.py <prep-p1 dir>
import sys, os, json, hashlib
OUT = os.path.abspath(sys.argv[1]); J = lambda n: json.load(open(os.path.join(OUT, 'data', n), encoding='utf-8'))
CB, BE, MR, LB = J('chunk-borders.json'), J('bench-edges.json'), J('material-reuse.json'), J('locked-borders-lod.json')
src = CB['source']; CNK = {'nearTerrain': '近区', 'farTerrain': '远区'}; KIND = {'near-far seam': '近远接缝', 'near quadrant line': '近区象限线', 'far sector line': '远区扇区线'}
lod = {x['unit']: x for x in LB['lodBudgets']}
CTN = {'spiral pit (150 m)': '螺旋台阶矿坑（深 150 m）', 'tailings dam': '尾矿坝', 'waste dump (3 x 10 m)': '三层废石场（3 × 10 m）', 'dump ramp': '废石场坡道',
       '石脊 ridge': '石脊', 'far range 4.3 - 8 km': '远山环（4.3–8 km）'}
rows1 = '\n'.join('| `%s` | %s | %d | %d | %d | %d | %s | %s |' % (c['unit'], CNK[c['group']], c['triangles'], lod[c['unit']]['LOD1Max'], lod[c['unit']]['LOD2Max'], lod[c['unit']]['lockedBorderNodes'],
                                                              '、'.join(n.replace('SM_W03_', '') for n in c['neighbours']), '；'.join(CTN.get(x, x) for x in c['contains']) or '—') for c in CB['chunks'])
rows2 = '\n'.join('| %s ↔ %s | %s | %d | %d |' % (b['units'][0].replace('SM_W03_', ''), b['units'][1].replace('SM_W03_', ''), KIND[b['kind']], b['sharedNodes'], b['sharedEdges']) for b in CB['borders'])
FCN = {'石脊 ridge (crest crosses this line; keep the crest node heights identical on both sides)': '石脊脊线跨线（两侧脊线节点高度保持一致）', 'far range (4.3 - 8 km)': '远山环',
       'approach-valley flank ridge': '进近谷地两侧碎石垄', 'haul road corridor (flat at GG on both sides)': '运矿路走廊（两侧都是现装地面高度）'}
rows3 = '\n'.join('| %s ↔ %s | %s | %s |' % (x['units'][0].replace('SM_W03_', ''), x['units'][1].replace('SM_W03_', ''), KIND[x['kind']], '、'.join(FCN.get(f, f) for f in x['features'])) for x in CB['featuresCrossingBorders'])
CCN = {'pit': '矿坑台阶', 'dump': '废石场', 'dam': '尾矿坝', 'shiji': '石脊', 'farRange': '远山', 'other': '其他（陨坑、碎石垄）'}
RULE = {'pit': 'LOD0–2 都保留：每圈坡肩 / 坡脚、坑口螺旋、坑底环；LOD1 横向偏差 ≤ 0.25 m，LOD2 ≤ 1 m；每圈角步 180 → 90 → 45',
        'dump': 'LOD0–1 保留三层坡肩 / 坡脚和坡道两边；LOD2 只留顶面边缘和坡道两边', 'dam': 'LOD0–1 保留坝顶两线和内坡脚（外坡脚可软）',
        'shiji': '远区：LOD0–1 保留脊线和南坡台阶线', 'farRange': '只要剪影，可自由简化', 'other': '可自由简化，不要求硬边'}
rows4 = []
for c, g in BE['classes'].items():
    for k in ('crest', 'toe'):
        if k in g:
            s = g[k]; rows4.append('| %s | %s | %d | %d | %.0f | %.1f – %.1f | %s |' % (CCN[c], s['cn'], s['hardEdges'], s['polylinesOver4m'], s['totalLengthM'], s['zRangeM'][0], s['zRangeM'][1], RULE[c] if k == 'crest' else '同上'))
rows4 = '\n'.join(rows4)
ANA = {'dumpTier1_toe': '废石场一层坡脚', 'dumpTier1_crest': '一层坡肩', 'dumpTier2_toe': '二层坡脚', 'dumpTier2_crest': '二层坡肩', 'dumpTier3_toe': '三层坡脚', 'dumpTier3_crest': '三层坡肩（顶面边）',
       'dumpRamp_left_edge': '坡道左边', 'dumpRamp_right_edge': '坡道右边', 'dam_innerToe': '坝内坡脚', 'dam_crestInner': '坝顶内线', 'dam_crestOuter': '坝顶外线'}
ana = '、'.join('%s（%d 点）' % (ANA[k], v['points']) for k, v in BE['analyticLines'].items())
SCN = {'MI_W01_MoonRegolith': '矿壤', 'MI_W01_MinePitRock': '坑壁 / 岩面', 'MI_AGP005B_VHaulRoad': '运矿路 / 台阶路面', 'MI_AGP005B_VGravel': '碎石（坝、废石场顶面、防护堤、现装碎石场）',
       'MI_AGP005B_VPond': '尾矿池', 'MI_AGP005B_VRock': '巨石', 'MI_AGP005B_VRockDark': '巨石（暗）', 'MI_AGP005B_VTyre': '轮胎', 'MI_AGP005B_HazardYellow': '色环杆黄', 'MI_AGP005B_HazardBlack': '色环杆黑'}
PCN = {'MI_W01_MoonRegolith': '新建一套平铺 PBR（BaseColor / Normal DirectX / ORM，2048，4 m 一块，世界对齐 UV）；近区保持现装 VGround 色相，远区过渡到矿月轨道反照率均值',
       'MI_W01_MinePitRock': '新建第二套平铺 PBR，用于 > 28° 的面（坑壁、废石场坡面、石脊南坡）；三平面 / 盒投影（P0 UV0 已是 4 m 盒投影），更暗更粗糙，与矿壤共用 ORM 通道布局',
       'MI_AGP005B_VHaulRoad': '沿用现装平色 MI：台阶路面、坡道、新运矿路和废石路、现装运矿路（不新做贴图）'}
order = ['MI_W01_MoonRegolith', 'MI_W01_MinePitRock', 'MI_AGP005B_VHaulRoad', 'MI_AGP005B_VGravel', 'MI_AGP005B_VPond', 'MI_AGP005B_VRock', 'MI_AGP005B_VRockDark', 'MI_AGP005B_VTyre', 'MI_AGP005B_HazardYellow', 'MI_AGP005B_HazardBlack']
ms = {r['slot']: r for r in MR['slots']}
rows5 = '\n'.join('| %s | `%s` | %s | %d | %s |' % (SCN[s], s, '新建（候选名）' if s.startswith('MI_W01') else '复用现装', ms[s]['trianglesTotal'], PCN.get(s, '沿用现装平色 MI，不改')) for s in order if s in ms)
cr = MR['colourReferences']; T = LB['totals']
README = f"""# ART-WORLD-03 石脊矿港 · P1 制作准备（只整理，不出正式几何）

作者 Claude · 2026-10-31 · 依据 ArtRequests MAIN270 / MAIN271。

- 数据全部读自冻结包 `{src['path']}`（SHA256SUMS `{src['SHA256SUMS']}`，提交 51b53b5）的 FBX 原始几何（float64）。没有改动冻结包。
- 坐标同 P0：mine_surface AGP005B Blender 系，单位米，UE cm = 100·(y, x, z)。

## 0 边界

- **只整理数据。** 不建正式几何、PBR 贴图或 LOD，不出包。
- **放行条件：** 正式几何要等 Codex 的回执，包括真实进近机位、整船扫掠，以及 19° 光照下矿坑可读性的复核。坑位和灯光也等这份回执再定。
- **不动现装：** 港坪、进近走廊、航路、门梯、货梯、装卸和现装碰撞都沿用工程接口。
- **规则：** P1 只能在下列锁定点之间重建或减面；所有锁定点在每块的每档 LOD 里位置逐位相同。

## 1 八块地形、锁定边界点与 LOD 预算

| 分块 | 区 | P0 三角形（LOD0） | LOD1 上限 | LOD2 上限 | 锁定边界点 | 相邻块 | 内容 |
|---|---|---|---|---|---|---|---|
{rows1}

- **合计：** 近区 LOD0 {T['nearLOD0']} / LOD1 ≤ {T['nearLOD1Max']} / LOD2 ≤ {T['nearLOD2Max']}；远区 LOD0 {T['farLOD0']} / LOD1 ≤ {T['farLOD1Max']} / LOD2 ≤ {T['farLOD2Max']}。
- **锁定点：** 每块的锁定点 = 它与其他块的全部共享节点 + 落在 ±8 km 外缘上的节点，坐标列在 `data/locked-borders-lod.json`。其中近远接缝 640 点就是近区 8.125 m 网格的边界。
- **其余部件：** GroundPaint 单档（26 三角形）。NearRefs 单档，约 1.5 km 外可剔除（候选）。
- **切换距离：** 待 Codex，取决于真实进近机位和流送。

## 2 共享边界与跨界特征（`data/chunk-borders.json`，含每条边界的节点折线）

| 边界 | 类型 | 共享节点 | 共享边 |
|---|---|---|---|
{rows2}

跨越边界的地形特征（两侧必须一起改）：

| 边界 | 类型 | 跨越的特征 |
|---|---|---|
{rows3}

## 3 台阶坡肩与坡脚（`data/bench-edges.json`）

- **提取口径：** 从冻结网格中挑出两侧法线夹角 > 32° 的边（即 P0 法线折边），再按凸凹分类：坡肩 = 凸边，坡脚 = 凹边。下表只计 ≥ 4 m 的折线。
- **矿坑：** 坡肩、坡脚各是一条连续螺旋，取自交付网格的顶点，是精确值。文件里另附生成公式（参数、扰动函数、顺时针展开角），P1 应按公式重建，不要描 P0 三角形。

| 地形 | 类型 | 硬边数 | 折线（≥ 4 m） | 总长 m | 高程 m | P1 保留规则 |
|---|---|---|---|---|---|---|
{rows4}

**公式采样线：** 废石场三层台阶、坡道和坝在 8 m 网格上折角大多不到 32°，只有一部分被网格表现成硬边。因此另附按 P0 高度函数采样的精确线：{ana}。P1 应把这些线作为约束边插入网格。

## 4 共享材质（矿壤、坑壁、运矿路）与复用（`data/material-reuse.json`）

| 用途 | 材质槽 | 来源 | P0 三角形 | P1 计划 |
|---|---|---|---|---|
{rows5}

- **新贴图（P1，候选）：** {'；'.join(MR['newTexturesForP1'])}。不做工厂、船坞、船型或采矿玩法材质；现装 AGP005B 材质实例一律不改。
- **颜色参照：**
  - 现装 VGround 线性值为 {cr['installedVGroundLinear']}；
  - 矿月轨道反照率均值为 {cr['miningMoonOrbitAlbedoMeanLinear']}（`{cr['miningMoonAlbedo']['path']}`，SHA `{cr['miningMoonAlbedo']['sha256']}`）；
  - 从轨道看矿月更冷、更暗。P1 用近区现装色相 → 远区轨道均值的过渡来衔接，不重染现装场地。
- **顶点色（候选，需 Codex 材质支持）：** R = 岩面权重（坡度），G = 运矿路扬尘（台阶 / 道路），B = 矿粉（场地 / 料堆）；B 与 AGP005B 地面的矿尘约定一致。

## 5 待 Codex

1. 真实进近机位与驾驶舱视线；P0 关键帧是合成机位。
2. 整船扫掠与第三人称吊臂扫掠对新地形的结果；地形默认仍为 NoCollision。
3. 19° 光照下矿坑可读性。P0 统计：西侧台阶和近侧坑口受光，北侧、东侧可见部分背光。据此决定坑位是否西移。
4. LOD 切换距离、流送范围、是否启用 Nanite。
5. 新增两套平铺材质与顶点色材质的接入方式。

## 6 文件

- `data/chunk-borders.json`：8 块、16 条边界、跨界特征。
- `data/locked-borders-lod.json`：每块锁定点坐标与 LOD 预算。
- `data/bench-edges.json`：坡肩 / 坡脚折线、公式与采样线。
- `data/material-reuse.json`：材质槽、来源、P1 计划与颜色参照。
- `source/w03_prep_p1.py`、`source/w03_prep_readme.py`：生成脚本，只读冻结包和钉住的输入。
- `SHA256SUMS`：本目录的完整哈希。
"""
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8', newline='\n').write(README)
rows = []
for dp, _, fs in os.walk(OUT):
    for fn in fs:
        rel = os.path.relpath(os.path.join(dp, fn), OUT).replace(os.sep, '/')
        if rel != 'SHA256SUMS' and '__pycache__' not in rel:
            rows.append('%s  %s' % (hashlib.sha256(open(os.path.join(dp, fn), 'rb').read()).hexdigest(), rel))
open(os.path.join(OUT, 'SHA256SUMS'), 'w', encoding='utf-8', newline='\n').write('\n'.join(sorted(rows, key=lambda r: r.split('  ', 1)[1])) + '\n')
print('W03_PREP_README', len(rows), 'files', hashlib.sha256(open(os.path.join(OUT, 'SHA256SUMS'), 'rb').read()).hexdigest())
