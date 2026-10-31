# ART-WORLD-03 P1 preparation (Claude): README.md and SHA256SUMS of prep-p1 from its data/*.json (+ the run reports, if given).
# Usage: python w03_prep_readme.py <prep-p1 dir> [<report dir outside>]
import sys, os, json, hashlib
OUT = os.path.abspath(sys.argv[1]); REPD = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else None
J = lambda n: json.load(open(os.path.join(OUT, 'data', n), encoding='utf-8'))
CB, BE, MR, LB, SN, LP, MP, QQ = (J(n) for n in ('chunk-borders.json', 'bench-edges.json', 'material-reuse.json', 'locked-borders-lod.json', 'seam-normals.json', 'lod-plan.json',
                                                  'material-plan.json', 'codex-questions.json'))
src = CB['source']; CNK = {'nearTerrain': '近区', 'farTerrain': '远区'}; KIND = {'near-far seam': '近远接缝', 'near quadrant line': '近区象限线', 'far sector line': '远区扇区线'}
lockn = {x['unit']: x['lockedBorderNodes'] for x in LB['lodCaps']}; plan = {u['unit']: u for u in LP['units']}
CTN = {'spiral pit (150 m)': '螺旋台阶矿坑（深 150 m）', 'tailings dam': '尾矿坝', 'waste dump (3 x 10 m)': '三层废石场（3 × 10 m）', 'dump ramp': '废石场坡道',
       '石脊 ridge': '石脊', 'far range 4.3 - 8 km': '远山环（4.3–8 km）'}
rows1 = '\n'.join('| `%s` | %s | %d | %s | %s |' % (c['unit'], CNK[c['group']], lockn[c['unit']], '、'.join(n.replace('SM_W03_', '') for n in c['neighbours']),
                                                   '；'.join(CTN.get(x, x) for x in c['contains']) or '—') for c in CB['chunks'])
rows2 = '\n'.join('| %s ↔ %s | %s | %d | %d |' % (b['units'][0].replace('SM_W03_', ''), b['units'][1].replace('SM_W03_', ''), KIND[b['kind']], b['sharedNodes'], b['sharedEdges']) for b in CB['borders'])
FCN = {'石脊 ridge (crest crosses this line; keep the crest node heights identical on both sides)': '石脊脊线跨线（两侧脊线节点高度一致）', 'far range (4.3 - 8 km)': '远山环',
       'approach-valley flank ridge': '进近谷地两侧碎石垄', 'haul road corridor (flat at GG on both sides)': '运矿路走廊（两侧都是现装地面高度）'}
rows3 = '\n'.join('| %s ↔ %s | %s | %s |' % (x['units'][0].replace('SM_W03_', ''), x['units'][1].replace('SM_W03_', ''), KIND[x['kind']], '、'.join(FCN.get(f, f) for f in x['features'])) for x in CB['featuresCrossingBorders'])
CCN = {'pit': '矿坑台阶', 'dump': '废石场', 'dam': '尾矿坝', 'shiji': '石脊', 'farRange': '远山', 'other': '其他（陨坑、碎石垄）'}
rows4 = '\n'.join('| %s | %s | %d | %d | %.0f | %.1f – %.1f |' % (CCN[c], g[k]['cn'], g[k]['hardEdges'], g[k]['polylinesOver4m'], g[k]['totalLengthM'], g[k]['zRangeM'][0], g[k]['zRangeM'][1])
                  for c, g in BE['classes'].items() for k in ('crest', 'toe') if k in g)
COCN = {'lockedBorderNodes': '分块锁定点', 'flatZoneOutlines': '保留平地轮廓（场坪、走廊、现装分区、场地外廓、新运矿路 + 12 m）', 'pitRimSpiral+floorLoop': '坑口螺旋 + 坑底环',
        'pitCrestToe': '矿坑每圈坡肩 / 坡脚', 'shijiCrest': '石脊脊线（进近天际线）', 'dumpRampEdges+plateauEdge': '废石场坡道两边 + 顶面边缘', 'dumpTierCrestToe': '废石场三层坡肩 / 坡脚',
        'damCrest+innerToe': '坝顶两线 + 内坡脚', 'shijiScarpLedges': '石脊南坡台阶线', 'flankRidgeCrests': '进近谷地碎石垄脊线', 'craterRims+farRange': '陨坑缘、远山'}
WHY = {'seams': '接缝', 'installed yard and paint unchanged': '现装场地与地面漆面不变', 'pit outline seen from the approach': '进近看得到的坑口轮廓',
       'north / west benches visible on the approach (P0 visibility)': '进近可见的北 / 西侧台阶', 'approach skyline': '进近天际线', 'diagonal ramp on the dump face facing the approach': '正对进近的斜坡道',
       'stepped silhouette right of the approach': '进近右侧的台阶剪影', 'ring around the installed pond': '现装尾矿池外的坝环', 'layering of the back ridge': '背后山脊的层次',
       'approach-valley frame (descent / chase)': '进近谷地框架（下降 / 追尾视角）', 'texture-scale relief only': '只是纹理尺度起伏'}
TOL = {'exact (bit-identical)': '逐位相同', 'exact GG inside (zone + 12 m); paint gap 5 - 50 mm': '区内严格等于现装地面；漆面间隙 5–50 mm',
       'vertices at the LOD step (180 / 90 / 45 per turn), exact': '按档取点（每圈 180 / 90 / 45），点位精确',
       'vertices at the LOD step, exact; lateral <= 0.25 m (LOD1), 1 m (LOD2) between them': '按档取点精确；点间横向 ≤ 0.25 m（LOD1）/ 1 m（LOD2）',
       'lateral <= 2 m (LOD1), 8 m (LOD2)': '横向 ≤ 2 m（LOD1）/ 8 m（LOD2）', '<= 0.25 m (LOD0 / 1), 1 m (LOD2)': '≤ 0.25 m（LOD0 / 1）/ 1 m（LOD2）', '<= 0.25 m': '≤ 0.25 m',
       '<= 2 m': '≤ 2 m', '<= 1 m': '≤ 1 m', 'free in LOD1 / 2 within the height error budget': 'LOD1 / 2 在高度误差预算内自由'}
rows5 = '\n'.join('| %d | %s | %s | %s | %s |' % (c['priority'], COCN[c['id']], ' / '.join('LOD%d' % l for l in c['lods']), TOL.get(c['tol'], c['tol']), WHY.get(c['why'], c['why'])) for c in LP['contours'])
RCN = {'pitBlock': '矿坑块', 'dump': '废石场', 'dam': '尾矿坝', 'flatZone': '保留平地', 'shijiRidge': '石脊', 'natural': '自然地面'}
RRULE = {'pitBlock': '每圈角步 180 → 90 → 45，坡肩 / 坡脚 / 坑口 / 坑底按档精确保留', 'dump': '三层坡肩 / 坡脚和坡道两边保留到 LOD1；LOD2 只留顶面边缘和坡道两边',
         'dam': '坝顶两线和内坡脚保留到 LOD1', 'flatZone': '平面：只在保留区轮廓之间重新三角化（轮廓点保留，内部自由）',
         'shijiRidge': '脊线所有档保留，南坡台阶线保留到 LOD1（进近天际线）', 'natural': '锁边二次误差减面；高度误差 近 0.3 m / 远 2 m（LOD1），近 1.2 m / 远 8 m（LOD2）'}
rows6 = '\n'.join('| `%s` | %d | %d | %d | %s |' % (u['unit'], u['LOD0'], u['LOD1'], u['LOD2'], '，'.join('%s %d→%d→%d' % (RCN[r], c, u['regionBudgets'][r]['LOD1'], u['regionBudgets'][r]['LOD2']) for r, c in u['regions'].items()))
                  for u in LP['units'])
rows7 = '\n'.join('| %s | %.2f | %.2f | %s |' % (RCN[r], f['LOD1'], f['LOD2'], RRULE[r]) for r, f in LP['regionFactors'].items())
rows8 = '\n'.join('| %s | %s | `%s` | %d |' % (z['zone'], RCN.get(z['region'], z['region']), z['p0Slot'], z['triangles']) for z in MP['zones'])
STCN = {'new MI (N-mine-terrain candidate name)': '新建 MI（候选名）', 'new MI only (no new texture)': '新建 MI（不新做贴图）', 'direct reuse (installed)': '直接复用现装'}
rows9 = '\n'.join('| `%s` | %s | %s | %s |' % (m['mi'], STCN.get(m['status'], m['status']), m['textures'], m['uses']) for m in MP['materials'])
QCN = {'Q1': '矿港地形导入走 Nanite，还是传统 LOD0–2 链？', 'Q2': '地形导入时是否原样保留 FBX 角点法线（不重算），保证分块接缝两侧一致？',
       'Q3': '地形材质能否读取顶点色（R 岩面 / G 扬尘 / B 矿粉）？', 'Q4': '矿港新增两套 2048 平铺贴图（含 mip 约 %.0f MB）是否在预算内？' % MP['newTextureMB'],
       'Q5': 'P1 地形碰撞保持 NoCollision，还是近区 4 块只对 Camera 通道做 complex-as-simple（追尾吊臂）？'}
QWHY = {'Q1': '若用 Nanite，只做 LOD0 + 回退网格，本表 LOD 预算改作回退预算', 'Q2': '接缝规则要求两侧差 ≤ 0.1°；WORLD02 回执的最小点积 0.9815 是全部站件的统计，不针对地形接缝',
        'Q3': '不能读则分区混合只靠两种 MI 和坡度分槽', 'Q4': '不行则岩面套降到 1024', 'Q5': 'P0 碰撞提案默认关闭'}
rows10 = '\n'.join('| %s | %s | %s |' % (q['id'], QCN[q['id']], QWHY[q['id']]) for q in QQ['questions'])
base = neg = None
if REPD and os.path.isfile(os.path.join(REPD, 'lodcheck-p0-baseline.json')):
    base = json.load(open(os.path.join(REPD, 'lodcheck-p0-baseline.json'), encoding='utf-8')); neg = {}
    for m in ('locked', 'budget', 'paint', 'normal'):
        p = os.path.join(REPD, 'lodcheck-neg-%s.json' % m)
        if os.path.isfile(p):
            neg[m] = [c['check'] for c in json.load(open(p, encoding='utf-8'))['checks'] if c['enforced'] and not c['ok']]
basetxt = ('P0 基线（冻结 FBX 当作 LOD0，p0-baseline 模式）：%d 项强制检查 %s；公式线偏差仅作信息：%s。' % (
    sum(1 for c in base['checks'] if c['enforced']), '全部通过' if base['ok'] else '未全通过',
    '、'.join('%s %.2f m' % (k, v) for k, v in next(c for c in base['checks'] if c['check'] == 'analyticLines')['detail']['maxVerticalDeviationM'].items() if v is not None))) if base else '（运行后填入）'
negtxt = ('；'.join('%s → 失败于 %s' % ({'locked': '挪动一个锁点', 'budget': '超预算', 'paint': '漆面下地形抬高', 'normal': '接缝法线转 1°'}[m], '、'.join(f)) for m, f in neg.items())) if neg else '（运行后填入）'
NT, FT = LP['totals']['near'], LP['totals']['far']; px = LP['onePixelDistanceM']; sn = SN['p0Baseline']
README = f"""# ART-WORLD-03 石脊矿港 · P1 制作准备（准备清单 + 可编辑源，不出正式几何）

作者 Claude · 2026-10-31 · 依据 ArtRequests MAIN271（及 MAIN270）与用户指示。

- 全部数据只读自冻结包 `{src['path']}`（SHA256SUMS `{src['SHA256SUMS']}`，提交 51b53b5，Codex 已核对 48 文件 / 18/18）的 FBX 原始几何。冻结包不改。
- 坐标同 P0：mine_surface AGP005B Blender 系，单位米，UE cm = 100·(y, x, z)。

## 0 边界

- **只交准备清单和可编辑源。** 不重做正式几何、PBR 贴图或 LOD，不出包。
- **不自行挪坑、改灯或提亮：** 矿坑位置、19° 太阳方向和加载距离都等原生回执。不因 CPU 图背光而挪坑、改灯或烘焙提亮。
- **不动现装：** 港坪、航路、进近走廊、门梯、装卸、碰撞、存档和所有冻结资源保持原样，不写 Unreal。
- **锁点规则：** P1 只在锁定点之间重建或减面；锁定点在每块的每档 LOD 中位置逐位相同。

## 1 八块地形、边界锁点与接缝法线（`data/locked-borders-lod.json`、`data/seam-normals.json`）

| 分块 | 区 | 锁定点 | 相邻块 | 内容 |
|---|---|---|---|---|
{rows1}

- **锁定点：** 每块与其他块的全部共享节点，加上落在 ±8 km 外缘上的节点。坐标按 FBX 的 float32 原值全精度保存，要逐位比对；近远接缝 640 点就是近区 8.125 m 网格的边界。
- **接缝法线：**
  - 共享节点 {sn['smoothNodes'] + sn['creaseNodes']} 个，其中无折边 {sn['smoothNodes']} 个、折边 {sn['creaseNodes']} 个。
  - 无折边节点：P1 每块每档都写同一个法线（`normalB`），两侧差 ≤ 0.1°。P0 实测最大 {sn['maxGapDeg']:.3f}°，只是 Blender 自定义法线的编码噪声。
  - 折边节点：两侧按 `cornerNormalsB` 保留同一条折边。
  - P1 的法线要把 8 块合在一起计算（角度加权，32° 折边），不能逐块单算。

## 2 共享边界与跨界特征（`data/chunk-borders.json`，含每条边界的节点折线）

| 边界 | 类型 | 共享节点 | 共享边 |
|---|---|---|---|
{rows2}

跨越边界的特征（两侧必须一起改）：

| 边界 | 类型 | 跨越的特征 |
|---|---|---|
{rows3}

## 3 台阶坡肩 / 坡脚与各档必须保留的轮廓（`data/bench-edges.json`、`data/lod-plan.json`）

**来源：** 冻结网格中两侧法线夹角 > 32° 的边，按凸 / 凹分为坡肩 / 坡脚。矿坑坡肩、坡脚各是一条连续螺旋，并附生成公式，P1 按公式重建。

| 地形 | 类型 | 硬边数 | 折线（≥ 4 m） | 总长 m | 高程 m |
|---|---|---|---|---|---|
{rows4}

**各档必须保留的轮廓**（按进近时的地形层次和运动参照排优先级，1 最高）：

| 优先级 | 轮廓 | 保留到 | 精度 | 原因 |
|---|---|---|---|---|
{rows5}

- **公式采样线：** 废石场三层、坡道、坝在 P0 的 8 m 网格上被抹软了，与公式高度差 0.7–2.3 m，见 §6 基线。P1 要把这些线作为约束边插入，偏差压到 ≤ 0.25 m。
- **减面次序：** 先减陨坑 / 远山，再减自然地面，保留平地重新三角化；优先级 1–2 的轮廓一律不动。

## 4 逐件 LOD 面数预算与减面规则（`data/lod-plan.json`）

| 分块 | LOD0（P0） | LOD1 | LOD2 | 分区面数 LOD0→LOD1→LOD2 |
|---|---|---|---|---|
{rows6}

合计：近区 {NT['LOD0']} → {NT['LOD1']} → {NT['LOD2']}，远区 {FT['LOD0']} → {FT['LOD1']} → {FT['LOD2']}（都在 50% / 25% 上限内）。省下的面主要来自保留平地，留给矿坑、废石场和石脊。

| 分区 | LOD1 系数 | LOD2 系数 | 规则 |
|---|---|---|---|
{rows7}

- **高度误差预算：** 近区 LOD1 0.3 m / LOD2 1.2 m；远区 LOD1 2 m / LOD2 8 m。
- **1 像素距离（候选，不是设置）：** 以 1080p、水平视场 76° 计，上述误差恰为 1 像素的距离——近区 LOD1 {px['near']['LOD1']} m、LOD2 {px['near']['LOD2']} m；远区 LOD1 {px['far']['LOD1']} m、LOD2 {px['far']['LOD2']} m。实际切换距离等 Codex。
- **其余部件：** GroundPaint 单档（26 三角形）；NearRefs 单档（3,208 三角形），约 1.5 km 外可剔除（候选）。

## 5 材质分区与共享贴图（`data/material-plan.json`）

| 分区 | 区域 | P0 槽 | P0 三角形 |
|---|---|---|---|
{rows8}

| P1 材质 | 状态 | 贴图 | 用途 |
|---|---|---|---|
{rows9}

- **必须新制：** {'、'.join(MP['mustCreate'])}。新贴图约 {MP['newTextureMB']} MB（含 mip）。两套贴图共享：月壤套供近区和远区；岩面套同时给坑壁、自然陡坡、石脊南坡和废石场坡面用（废石场只换 MI 色调）。
- **直接复用：** {'、'.join(MP['directReuse'])}。
- **颜色：** 近区保持现装 VGround 色相 {MP['colourReferences']['installedVGroundLinear']}，远区过渡到矿月轨道均值 {MP['colourReferences']['miningMoonOrbitAlbedoMeanLinear']}。
- **规则：** 任何贴图都不烘焙光照、不提亮；贴图约定沿用 WORLD02 已验收结论（DirectX 法线、ORM 线性、按槽名绑定）；不做工厂、船坞、船型或采矿玩法材质。

## 6 可复现流程：构建、检查、失败即停

一键运行（每步成功才进入下一步；报告写到包外目录）：

```
python prep-p1/source/w03p1_run.py <staging-p0> <游戏根目录> <prep-p1> <包外报告目录>
```

1. **frozenP0：** 冻结包 SHA256SUMS 等于 `{src['SHA256SUMS']}`，且逐文件哈希一致。
2. **prepData：** `w03_prep_p1.py`，生成边界、锁点、坡肩 / 坡脚、公式线和材质复用。
3. **plan：** `w03p1_plan.py`，生成接缝法线、各档轮廓、LOD 预算、材质分区和问题清单。
4. **baseline：** `w03p1_lodcheck.py` 把冻结 P0 当作 LOD0 检查，必须通过。{basetxt}
5. **negatives：** 在内存中注入缺陷，每个都必须以退出码 1 失败，并失败在对应项上：{negtxt}。
6. **readme：** 生成本 README 和 `SHA256SUMS`。

**`w03p1_lodcheck.py` 的用法：** 只读，报告写包外，任何强制项失败即退出 1；P1 的每一档 LOD 导出后都用它检查（`--lod N --fbx <目录> --mode p1`）。检查项：
- 输入钉住；8 块齐全；锁点逐位存在；矿坑坡肩 / 坡脚按档取点存在；
- 公式线偏差（p1 模式强制 ≤ 0.25 m）；逐件预算；8 块水密；
- 漆面间隙 5–50 mm；保留地面等于现装高度；六个 keepout 零侵入；
- 接缝法线 ≤ 0.1°；面朝上 + UE 退化。

**正式 P1 的流程（等回执后）：** 按公式重建 → 插入约束轮廓 → 8 块合算法线 → 逐档减面（锁点和轮廓不动）→ 按 AGP005B 约定导出 → 逐档运行 `w03p1_lodcheck.py --mode p1` → 打包 + 负测试 → 冻结。

## 7 需要 Codex 回答的问题（`data/codex-questions.json`）

| 编号 | 问题 | 为什么要问 |
|---|---|---|
{rows10}

**已有结论，不再重复问：**
- pivotUeCm 直接用、按槽名绑定、持久 NoCollision profile、DirectX 法线、ORM 线性（MAIN269 回执）；
- 真实进近机位、整船 / 吊臂扫掠、19° 下矿坑可读性、坑位、加载距离——等原生回执（MAIN270 / 271）；
- VistaGround 底面 / VistaRidges 是否替换——属于 P0 验收。

## 8 文件

- `data/locked-borders-lod.json`：锁点全精度坐标。
- `data/seam-normals.json`：接缝法线。
- `data/chunk-borders.json`：分块边界。
- `data/bench-edges.json`：坡肩 / 坡脚、公式、采样线。
- `data/lod-plan.json`：各档轮廓、预算、减面规则。
- `data/material-plan.json`：分区、MI、贴图、复用。
- `data/material-reuse.json`：P0 材质槽统计。
- `data/codex-questions.json`：问题清单。
- `source/`：`w03_prep_p1.py`、`w03p1_plan.py`、`w03p1_lodcheck.py`、`w03p1_run.py`、`w03_prep_readme.py`。
- `SHA256SUMS`：本目录完整哈希。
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
