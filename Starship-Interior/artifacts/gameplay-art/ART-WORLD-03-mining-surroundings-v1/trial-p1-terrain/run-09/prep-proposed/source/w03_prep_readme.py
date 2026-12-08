# ART-WORLD-03 P1 preparation (Claude): README.md and SHA256SUMS of prep-p1 from its data/*.json (+ the run reports, if given).
# Usage: python w03_prep_readme.py <prep-p1 dir> [<report dir outside>]
import sys, os, json, hashlib
OUT = os.path.abspath(sys.argv[1]); REPD = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else None
J = lambda n: json.load(open(os.path.join(OUT, 'data', n), encoding='utf-8'))
CB, BE, MR, LB, SN, LP, MP, QQ, SR = (J(n) for n in ('chunk-borders.json', 'bench-edges.json', 'material-reuse.json', 'locked-borders-lod.json', 'seam-normals.json', 'lod-plan.json',
                                                      'material-plan.json', 'codex-questions.json', 'shape-rules.json'))
CFG = json.load(open(os.path.join(OUT, 'config', 'p1_params.json'), encoding='utf-8')); R_ = SR['rules']
pb, rp, sh, dt, dm = R_['pitBenches'], R_['dumpRamp'], R_['surfaceHaulRoads'], R_['dumpTiers'], R_['dam']
sag = CFG['pit']['stepsPerTurnByLod']
SHEETCN = {'new': '新制', 'new MI on the shared rock textures': '新建 MI（共用岩面贴图）', 'reuse (installed flat MI)': '直接复用（现装平色）'}
TILECN = {'MI_W01_MoonRegolith': '世界对齐 XY；近处 %.0f m 一块（%.0f px/m），%.0f m 外渐变到 %.0f m 一块（%.0f px/m），过渡 200 m' % (
              CFG['textures']['tileNearM'], CFG['textures']['sizePx'] / CFG['textures']['tileNearM'], CFG['textures']['farTileStartM'], CFG['textures']['tileFarM'], CFG['textures']['sizePx'] / CFG['textures']['tileFarM']),
          'MI_W01_MinePitRock': '三平面（或沿用 P0 盒投影 UV0），%.0f m 一块（%.0f px/m）；台阶层理保持水平' % (CFG['textures']['tileNearM'], CFG['textures']['sizePx'] / CFG['textures']['tileNearM']),
          'MI_W03_DumpRock': '三平面 6 m 一块（碎石更粗）', 'MI_AGP005B_VHaulRoad': '—', 'MI_AGP005B_VGravel': '—', 'MI_AGP005B_VPond': '—'}
PARCN = {'MI_W01_MoonRegolith': '近处色相 = 现装 VGround，远处过渡到矿月轨道均值；粗糙度 0.92–0.97；不烘光',
         'MI_W01_MinePitRock': '比月壤暗，粗糙度 0.88–0.95；不烘光', 'MI_W03_DumpRock': '比坑壁浅、偏暖（翻倒的废石），粗糙度 0.95',
         'MI_AGP005B_VHaulRoad': '不改；与现装运矿路同色，运矿方向读成一张路网', 'MI_AGP005B_VGravel': '不改', 'MI_AGP005B_VPond': '不改（粗糙度 0.2）'}
rows11 = '\n'.join('| `%s` | %s | %s | %s | %s | %s |' % (s['material'], s['zones'], SHEETCN.get(s['status'], s['status']), s['textures'] if s['textures'] != 'none' else '无', TILECN[s['material']], PARCN[s['material']])
                   for s in MP['materialSheet'])
rows12 = '\n'.join('| %s | `%s` | %d |' % (z['zone'], z['slot'], z['triangles']) for z in MP['paintZones'])
FMT = CFG['textures']['formats']
SNCN = {'author the two tiling texture sets (regolith, rock) and the three MI parameter sheets - no light baked, independent of pit position and sun':
        '制作月壤、岩面两套平铺贴图和三个 MI 参数表（不烘光，不依赖坑位和太阳）',
        'P1 tool chain: rebuild from the formulas, insert the analytic constraint lines, whole-terrain normals, locked-border LOD reduction; dry-run it on the P0 layout and gate it with w03p1_lodcheck.py (dry runs are not deliveries)':
        'P1 工具链：按公式重建、插入约束线、8 块合算法线、锁边减面；先在 P0 布局上试跑，并用 w03p1_lodcheck.py 把关（试跑不是交付）',
        'keep this preparation reproducible: w03p1_run.py after any parameter change': '任何参数改动后重跑 w03p1_run.py，保持本准备可复现'}
NRCN = {'formal P1 terrain geometry (pit position / terrain refinement follow the real approach camera and sweeps)': '正式 P1 地形几何（坑位和细化跟真实进近机位与扫掠走）',
        'any pit move or sun change': '任何挪坑或改太阳方向', 'LOD switch distances, streaming / loading range, Nanite choice (Q1)': 'LOD 切换距离、流送 / 加载范围、是否 Nanite（Q1）',
        'terrain collision channel (Q5)': '地形碰撞通道（Q5）', 'LOD switch distances and streaming / loading range (traditional LOD0-2, no Nanite: Q1 answered)': 'LOD 切换距离与流送 / 加载范围（已定传统 LOD0–2、不用 Nanite）',
'VistaGround / VistaRidges replacement at runtime (no duplicate ground)': '运行时替换 VistaGround / VistaRidges（不出现重复地面）'}
PNCN = {'native FBX axis / unit / normal correspondence': '原生 FBX 轴向 / 单位 / 法线对应', 'current approach / whole-ship / camera sweep': '当前进近、整船与相机扫掠',
        '19-degree sun and pit readability in actual cockpit / chase views': '19° 太阳下实际驾驶舱 / 追尾视角的矿坑可读性', 'runtime replacement / loading without duplicate ground': '运行时替换 / 加载不出现重复地面'}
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
ACN = {'Q1': '传统 LOD0/1/2，不用 Nanite；屏幕阈值由 Codex 在运行时定', 'Q2': '导入作者提供的角点法线和切线，不重算；源头接缝 ≤ 0.1°，原生接缝由 Codex 导入后验证',
       'Q3': '允许顶点色遮罩：R 岩面混合、G 扬尘、B 矿粉、A = 1；三个通道独立（不要求加和为 1），材质适配由 Codex 实现',
       'Q4': '批准两套共享 2048（月壤、岩面），估算约 21.3 MiB；不设第三套，废石场复用岩面', 'Q5': '本次交付地形保持 NoCollision；相机查询代理要等原生航路复核后单独做，不用复杂碰撞顶替'}
rows10 = '\n'.join('| %s | %s | %s |' % (q['id'], QCN[q['id']], ACN[q['id']]) for q in QQ['questions'])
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
dv = [v for v in next(c for c in base['checks'] if c['check'] == 'analyticLines')['detail']['maxVerticalDeviationM'].values() if v is not None] if base else []
devrng = '%.1f–%.1f m' % (min(dv), max(dv)) if dv else '（运行后填入）'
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
- **审美方向：** 工业采矿环境，优先整体尺度、功能可读性和运输方向（矿坑 → 运矿路 → 选矿厂 → 货坪）；不堆小装饰，不加说明文字。
- **只是 CPU 自检：** 本目录的检查都在 CPU 上跑，不等于实机通过。原生导入、扫掠和光照由 Codex 验收。

## 1 现在能做什么、要等什么

**可直接开工（不依赖待定结论）：**

{chr(10).join('- ' + SNCN[x] for x in QQ['startNow'])}

**需工程放行：**

{chr(10).join('- ' + NRCN[x] for x in QQ['needsRelease'])}

**最小工程待定清单：**
- Codex 回执中的待验项：{'；'.join(PNCN[x] for x in QQ['pendingNativeReceipt']['items'])}（`{QQ['pendingNativeReceipt']['source']}`）。
- Q1–Q5 已由 Codex 答复（`{QQ['answeredBy']['path']}`，SHA `{QQ['answeredBy']['sha256']}`），见 §8；其中贴图样板已放行，在 `staging-p1-material-sample` 制作。

## 2 八块地形、边界锁点与接缝法线（`data/locked-borders-lod.json`、`data/seam-normals.json`）

| 分块 | 区 | 锁定点 | 相邻块 | 内容 |
|---|---|---|---|---|
{rows1}

- **锁定点：** 每块与其他块的全部共享节点，加上落在 ±8 km 外缘上的节点。坐标按 FBX 的 float32 原值全精度保存，要逐位比对；近远接缝 640 点就是近区 8.125 m 网格的边界。
- **接缝法线：**
  - 共享节点 {sn['smoothNodes'] + sn['creaseNodes']} 个，其中无折边 {sn['smoothNodes']} 个、折边 {sn['creaseNodes']} 个。
  - 无折边节点：P1 每块每档都写同一个法线（`normalB`），两侧差 ≤ 0.1°。P0 实测最大 {sn['maxGapDeg']:.3f}°，只是 Blender 自定义法线的编码噪声。
  - 折边节点：两侧按 `cornerNormalsB` 保留同一条折边。
  - P1 的法线要把 8 块合在一起计算（角度加权，32° 折边），不能逐块单算。

## 3 共享边界与跨界特征（`data/chunk-borders.json`，含每条边界的节点折线）

| 边界 | 类型 | 共享节点 | 共享边 |
|---|---|---|---|
{rows2}

跨越边界的特征（两侧必须一起改）：

| 边界 | 类型 | 跨越的特征 |
|---|---|---|
{rows3}

## 4 保形规则：矿坑台阶、运矿路、废石场、坝（`data/shape-rules.json`、`data/bench-edges.json`、`data/lod-plan.json`）

设计值按 P0 公式算出，各档 LOD 都不能破坏：

| 对象 | 设计值 | 各档保形要求 |
|---|---|---|
| 矿坑台阶 = 坑内运矿路（顺时针下行） | {pb['turns']} 圈 × {pb['benchHeightM']:.0f} m = 深 {pb['depthM']:.0f} m；路面宽 {pb['benchWidthM'][0]}–{pb['benchWidthM'][1]} m；坡面水平宽 {pb['faceRunM'][0]}–{pb['faceRunM'][1]} m，坡面角 {pb['faceAngleDeg'][0]}–{pb['faceAngleDeg'][1]}°；路坡度坑口 {pb['roadGradePercent']['rim']}%、坑底 {pb['roadGradePercent']['floor']}% | 坡肩 / 坡脚按档取点（每圈 {sag[0]} / {sag[1]} / {sag[2]}）且点位精确；路面宽 ≥ 设计的 {CFG['pit']['benchWidthMinShareOfDesign'] * 100:.0f}%；坡面角在 {CFG['pit']['faceAngleRangeDeg'][0]:.0f}–{CFG['pit']['faceAngleRangeDeg'][1]:.0f}° 内；坑口处取点间弦线内缩 LOD1 约 {pb['chordSagRimM']['LOD1']:.2f} m、LOD2 约 {pb['chordSagRimM']['LOD2']:.2f} m，台阶不会消失 |
| 废石场坡道（运矿路） | 宽 {rp['widthM']:.0f} m，起点平段 {rp['flatStartM']:.0f} m，升 {rp['riseM']:.0f} m，坡度 {rp['gradePercent']}%；挖方坡 {rp['cutSlopeDeg']}°，填方坡 {rp['fillSlopeDeg']}° | 两侧路边所有档保留（≤ {CFG['analyticLineToleranceM'][0]} / {CFG['analyticLineToleranceM'][1]} / {CFG['analyticLineToleranceM'][2]} m）；挖方坡肩、填方坡脚保留到 LOD1 |
| 地面运矿路 | 运矿路宽 {sh['widthM']['ore']:.0f} m、废石路宽 {sh['widthM']['waste']:.0f} m；路下及外 {sh['flatMarginM']:.0f} m 严格等于现装地面，再用 {sh['blendM']:.0f} m 过渡 | 每档都保持平地轮廓；漆面间隙 {CFG['paintGapM'][0] * 1000:.0f}–{CFG['paintGapM'][1] * 1000:.0f} mm |
| 废石场三层 | 每层升 {dt['riseM']:.0f} m、坡宽 {dt['runM']:.0f} m（{dt['faceAngleDeg']}°）、平台 {dt['benchM']:.0f} m | 坡肩 / 坡脚保留到 LOD1；LOD2 保留顶面边缘 |
| 尾矿坝 | 高 {dm['heightM']} m，内坡宽 {dm['innerRunM']:.0f} m，坝顶 {dm['crestM']:.0f} m，外坡宽 {dm['outerRunM']:.0f} m | 坝顶两线 + 内坡脚保留到 LOD1 |
| 接缝 | — | 不得开裂：每块开放边界上的顶点都必须是锁点（无 T 形接点）；锁点逐位相同；接缝法线 ≤ {CFG['normals']['seamToleranceDeg']}° |

- **坡度说明：** P0 README 和 D3 图写的“坡道 12.6%”按全长计，没扣起点 16 m 平段，实际是 {rp['gradePercent']}%。这是非阻断的文字误差，冻结包不改。

**坡肩 / 坡脚来源：** 冻结网格中两侧法线夹角 > {CFG['normals']['creaseDeg']:.0f}° 的边，按凸 / 凹分为坡肩 / 坡脚。矿坑坡肩、坡脚各是一条连续螺旋，并附生成公式，P1 按公式重建。

| 地形 | 类型 | 硬边数 | 折线（≥ 4 m） | 总长 m | 高程 m |
|---|---|---|---|---|---|
{rows4}

**各档必须保留的轮廓**（按进近时的地形层次和运动参照排优先级，1 最高）：

| 优先级 | 轮廓 | 保留到 | 精度 | 原因 |
|---|---|---|---|---|
{rows5}

- **公式采样线：** 废石场三层、坡道（含挖方坡肩、填方坡脚）、坝在 P0 的 8 m 网格上被抹软了，与公式高度差 {devrng}，见 §7 基线。P1 要把这些线作为约束边插入，偏差压到 ≤ {CFG['analyticLineToleranceM'][0]} m。
- **减面次序：** 先减陨坑 / 远山，再减自然地面，保留平地重新三角化；优先级 1–2 的轮廓一律不动。

## 5 逐件 LOD 面数预算与减面规则（`data/lod-plan.json`）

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

## 6 材质分区与共享贴图（`data/material-plan.json`）

**材质表（月壤、坑壁、运矿路、废石场、尾矿池）：**

| 材质 | 分区 | 复用 / 新制 | 贴图 | 铺展尺度与 UV | 参数 |
|---|---|---|---|---|---|
{rows11}

**新贴图通道与尺寸：** 每张 {CFG['textures']['sizePx']} px（格式定义见 `config/p1_params.json`）。
- BC：sRGB，BC1（RGB 反照率，无 alpha）
- N：线性，BC5（RG），DirectX（Y−）切线空间；按 WORLD02 已验收约定，导入时不翻绿
- ORM：线性，BC1（R 环境光遮蔽，G 粗糙度，B 金属度 = 0）

**地形分区（P0 三角形，按区域）：**

| 分区 | 区域 | P0 槽 | P0 三角形 |
|---|---|---|---|
{rows8}

**地面分区（GroundPaint，单独一件，材质全部复用）：**

| 分区 | 槽 | 三角形 |
|---|---|---|
{rows12}

- **必须新制：** {'、'.join(MP['mustCreate'])}。新贴图约 {MP['newTextureMB']} MB（含 mip）。两套贴图共享：月壤套供近区和远区；岩面套同时给坑壁、自然陡坡、石脊南坡和废石场坡面用（废石场只换 MI 色调）。
- **直接复用：** {'、'.join(MP['directReuse'])}。
- **颜色：** 近区保持现装 VGround 色相 {MP['colourReferences']['installedVGroundLinear']}，远区过渡到矿月轨道均值 {MP['colourReferences']['miningMoonOrbitAlbedoMeanLinear']}。
- **规则：** 任何贴图都不烘焙光照、不提亮；贴图约定沿用 WORLD02 已验收结论（DirectX 法线、ORM 线性、按槽名绑定）；不做工厂、船坞、船型或采矿玩法材质。

## 7 可复现流程：构建、检查、失败即停

- **参数集中：** 所有可调参数和路径都在 `config/p1_params.json`，路径相对 `prep-p1`，冻结包 SHA 和契约 SHA 也钉在这里。
- **一键运行：** 每步成功才进入下一步；报告必须写到 `prep-p1` 和 `staging-p0` 之外。

```
python prep-p1/source/w03p1_run.py --report <包外报告目录>
```

1. **frozenP0：** 冻结包 SHA256SUMS 等于 `{src['SHA256SUMS']}`，逐文件哈希一致，没有多出的文件，契约 SHA 也一致。
2. **prepData：** `w03_prep_p1.py`，生成边界、锁点、坡肩 / 坡脚、公式线和材质复用。
3. **plan：** `w03p1_plan.py`，生成接缝法线、各档轮廓、LOD 预算、材质分区和问题清单。
4. **baseline：** `w03p1_lodcheck.py` 把冻结 P0 当作 LOD0 检查，必须通过。{basetxt}
5. **negatives：** 在内存中注入缺陷，每个都必须以退出码 1 失败，并失败在对应项上：{negtxt}。
6. **readme：** 生成本 README 和 `SHA256SUMS`。

**`w03p1_lodcheck.py` 的用法：** 只读，报告写包外，任何强制项失败即退出 1；P1 的每一档 LOD 导出后都用它检查（`--lod N --fbx <目录> --mode p1`）。检查项：
- 输入钉住；8 块齐全；锁点逐位存在；无 T 形接点；矿坑坡肩 / 坡脚按档取点存在；
- 公式线偏差（p1 模式强制 ≤ 0.25 m）；逐件预算；8 块水密；
- 漆面间隙 5–50 mm；保留地面等于现装高度；六个 keepout 零侵入；
- 接缝法线 ≤ 0.1°；面朝上 + UE 退化。

**正式 P1 的流程（等回执后）：** 按公式重建 → 插入约束轮廓 → 8 块合算法线 → 逐档减面（锁点和轮廓不动）→ 按 AGP005B 约定导出 → 逐档运行 `w03p1_lodcheck.py --mode p1` → 打包 + 负测试 → 冻结。

## 8 Codex 已答复的问题（`data/codex-questions.json`，答复见 `{QQ['answeredBy']['path']}`）

| 编号 | 问题 | Codex 答复（MAIN271） |
|---|---|---|
{rows10}

**已有结论，不再重复问：**
- pivotUeCm 直接用、按槽名绑定、持久 NoCollision profile、DirectX 法线、ORM 线性（MAIN269 回执）；
- 真实进近机位、整船 / 吊臂扫掠、19° 下矿坑可读性、坑位、加载距离——等原生回执（MAIN270 / 271）；
- VistaGround 底面 / VistaRidges 是否替换——属于 P0 验收。

## 9 文件

- `config/p1_params.json`：全部参数与相对路径。
- `data/shape-rules.json`：保形规则与设计值。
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
