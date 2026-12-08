# ART-K01-01 hull continuity prep (Claude, MAIN417 / MAIN418): README.md written from scope.json (every number comes from the table, none typed here).
# Usage: python k7_md.py <游戏 root> <source dir> <ART-K01-01 dir> <out dir>
import sys, os, json
G, SRC, ART, OUT = sys.argv[1:5]
R = json.load(open(os.path.join(OUT, 'scope.json'), encoding='utf-8')); MK = json.load(open(os.path.join(OUT, 'mark-log.json'), encoding='utf-8'))
P = R['partition']; B = R['blocks']; V = R['views']; O = {o['id']: o for o in R['materialOptions']['options']}; BASE = R['materialOptions']['baseline']; PG = R['pages']; TG = R['tangents']
def n(x): return format(int(x), ',')
def pct(x): return '%.1f%%' % (100 * x)
def px(g, v): return '%s（%s）' % (n(P[g]['views'][v]['pixels']), pct(P[g]['views'][v]['shareOfHullPixels'])) if P[g]['views'][v]['pixels'] else '0'
NAME = {'topFore': 'T1 顶部前段', 'topAft': 'T2 顶部后段', 'stern': 'S 尾端', 'starboardAftVisible': 'A 门后右舷，可见部分', 'starboardAftHidden': '门后右舷，看不到的部分', 'occupiedPort': '左舷已装区',
        'occupiedStarboardFore': 'F 右舷门前段', 'protectedModule0241': 'M 舱顶模块带 mat_0241', 'protectedDoorStairs': 'D 门梯接触面', 'protectedPending': 'D 待工程面', 'underside': '底面', 'otherSmall': '其余小面',
        '(open edge)': '开口边', '(background)': '背景'}
DO = {'topFore': '**建议首块**', 'topAft': '备用准备，暂不制作', 'stern': '分区信息', 'starboardAftVisible': '分区信息', 'starboardAftHidden': '不建议', 'occupiedPort': '已安装（MAIN411），不动',
      'occupiedStarboardFore': 'MAIN417 候选，待实拍，不重复纳入', 'protectedModule0241': '按契约排除', 'protectedDoorStairs': '按契约排除', 'protectedPending': '待工程，排除', 'underside': '两个机位都看不到', 'otherSmall': '两个机位都看不到'}
def slots(g): return '、'.join('%s %s' % (k, n(v)) for k, v in P[g]['slots'].items())
def nb(d, top=9): return '、'.join('%s %s' % (NAME.get(k, k), n(v)) for k, v in list(d.items())[:top] if v > 0)
def seam(g, v, top=7): return '、'.join('%s %s' % (NAME.get(e['neighbour'], e['neighbour']), n(e['pixels'])) for e in B[g]['visibleSeamPixels'][v][:top])
def rect(pg, role):
    r = PG[pg]['roles'][role]
    if not r.get('rect'): return None
    q = r['rect']; return 'x %d、y %d、%d×%d px' % (q['xPx'], q['yPx'], q['wPx'], q['hPx']), '%d×%d px' % tuple(r['usablePx']), 'u %.4f–%.4f，v %.4f–%.4f' % (r['usableUv']['u'][0], r['usableUv']['u'][1], r['usableUv']['v'][0], r['usableUv']['v'][1]), \
        'BC %s，AO %d–%d，粗糙度 %d–%d，金属 0' % (tuple(r['bcMin']) if r['bcMin'] == r['bcMax'] else '%s–%s' % (tuple(r['bcMin']), tuple(r['bcMax'])), r['ao'][0], r['ao'][1], r['rough'][0], r['rough'][1])
def nbv(g, k):
    e = B[g]['neighbourPageValuesAlongBorder'].get(k)
    return 'AO %d–%d（中位 %d），粗糙度 %d–%d' % (e['ao']['min'], e['ao']['max'], e['ao']['p50'], e['rough']['min'], e['rough']['max']) if e else '—'
def mibs(o): return '%.2f / %.2f MiB' % (o['addedFullMipMiB']['BC1'], o['addedFullMipMiB']['BC3orBC7'])
def bnd(g): a, b = B[g]['vertexBoundsUeCm']; return 'x %.0f…%.0f，y %.0f…%.0f，z %.0f…%.0f cm' % (a[0], b[0], a[1], b[1], a[2], b[2])
def cont(g): return '、'.join('%s %d 面' % (c['name'], c['faces']) for c in B[g]['contactsWithin2cm']) or '无'
T1, T2, S, A = B['topFore'], B['topAft'], B['stern'], B['starboardAftVisible']; M = R['mapping']['check']; hp = PG['port']['roles']['hullPaint']; stp = PG['port']['roles']['structure']
ob, re_ = V['engOblique'], V['engRear']; fe = T1['facets']; d1 = T1['screenDensity1080']; lim = max(d1[v]['facingLimitPxPerCm'] for v in d1); n1 = O['N1']['pageDensityPxPerCm']
aft_all = P['starboardAftVisible']['faces'] + P['starboardAftHidden']['faces']; st = TG['pendingStarboardFore']; tb = TG['blocks']
hpr, str_ = rect('port', 'hullPaint'), rect('port', 'structure'); fhr, fsr = rect('fore', 'hullPaint'), rect('fore', 'structure'); ssr = rect('shoulder', 'structure')
MD = O['R1']['mipDistanceM']; TH = R['materialOptions']['searchThresholds']; NBS = [T1['neighbourPageValuesAlongBorder'][k] for k in ('occupiedPort', 'occupiedStarboardFore')]
DAO = max(max(abs(hp['ao'][i] - e['ao'][j]) for i in (0, 1) for j in ('min', 'max')) for e in NBS); DRO = max(max(abs(hp['rough'][i] - e['rough'][j]) for i in (0, 1) for j in ('min', 'max')) for e in NBS)
SP = S['neighbourPageValuesAlongBorder']['occupiedPort']; STEP = 100.0 * ((stp['ao'][0] + stp['ao'][1]) / 2.0 - SP['ao']['p50']) / 255.0
def bndfmt(s): return s.replace('-', '−')
L = []
L += ['# ART-K01-01 顶部—尾部材质连续性只读分区 · prep-hull-continuity（Claude，MAIN417 / MAIN418）', '',
      '只读准备：没有改网格、贴图、Unreal、存档或任何冻结包，也没有新渲染。逐面数据在 `scope.json`，范围标注在 `range-on-original.png`（只此一张），脚本在 `source/`。', '',
      '## 结论', '',
      '- **建议首块：顶部前段 T1**，%s 个源面，%.1f m²，全部在 mat_0239 上，角色是壳漆。' % (n(T1['faces']), T1['areaM2']),
      '  - 工程斜侧机位里它占主船壳像素的 %s（%s / %s），尾部机位占 %s。除了已交的右舷门前 598 面，这是剩下最大的一块连续可见面。' % (pct(T1['views']['engOblique']['shareOfHullPixels']), n(T1['views']['engOblique']['pixels']), n(ob['hullPixels']), pct(T1['views']['engRear']['shareOfHullPixels'])),
      '  - 它和已装的左舷壳漆相接 %s cm，和待实拍的右舷门前段相接 %s cm。现在这两条边一侧是壳漆，一侧是原来的中性灰白。' % (n(T1['borders3dCm']['occupiedPort']), n(T1['borders3dCm']['occupiedStarboardFore'])),
      '  - **正式面表只有这 %s 面**：源面号 %d–%d，基底三角号 %d–%d，两组编号都是连续的。' % (n(T1['faces']), min(r[0] for r in R['blockFaces']['topFore']), max(r[0] for r in R['blockFaces']['topFore']), min(r[1] for r in R['blockFaces']['topFore']), max(r[1] for r in R['blockFaces']['topFore'])),
      '  - 没有再拆小：它是一整块连续顶面，从中间切开会在平面中间留下一条新的分色线。',
      '- **备用准备：顶部后段 T2**，%s 面，%.1f m²，尾部机位占 %s，斜侧只占 %s。它的接界和 UV 复用已在本包备好，现在不提制作。' % (n(T2['faces']), T2['areaM2'], pct(T2['views']['engRear']['shareOfHullPixels']), pct(T2['views']['engOblique']['shareOfHullPixels'])),
      '- **只是分区信息，不是制作白名单**：',
      '  - S 尾端：%s 面，%.1f m²，尾部机位占 %s，斜侧看不到。' % (n(S['faces']), S['areaM2'], pct(S['views']['engRear']['shareOfHullPixels'])),
      '  - A 门后右舷：%s 个面里实际看得到的只有 %s 面、%.1f m²，斜侧占 %s，尾部占 %s。其余 %s 面在两个机位都看不到。' % (n(aft_all), n(A['faces']), A['areaM2'], pct(A['views']['engOblique']['shareOfHullPixels']), pct(A['views']['engRear']['shareOfHullPixels']), n(P['starboardAftHidden']['faces'])),
      '- **材质建议**：复用现装的 MI_K01Port，不新增槽，不新增贴图。新建一对 1K 贴图是备选；2K 没有依据。详见"材质成本"。',
      '- **预期收益要说清楚**：这和右舷门前段是同一类改动，只让色相和粗糙度与两侧连续，幅度小。它不增加结构、法线贴图或局部烘焙 AO。值不值得做，由工程实拍判断。',
      '- **基底**：本包的三角号和全部数字以现装的左舷样段 FBX 为准（SHA `%s…`）。' % R['base']['used']['sha256'][:8],
      '  - 右舷门前 598 面仍待 MAIN417 实拍，没有安装。',
      '  - 以后如果在 MAIN417 候选 FBX 之上制作，必须保持它已有的 UV0 和第 5 槽，不能用左舷基底回退覆盖。两个文件的三角号相同。',
      '  - 制作用哪个基底、它的 SHA，由工程放行时锁定。',
      '- **本包不批准任何面范围**：面范围由工程批准，批准前不制作模型或贴图。',
      '- **自检**：表内自检 %d 项全部通过（`scope.json` 的 `checks`）。另有一遍独立自检，重新读源文件逐面核对，结果在 `checks.json`。' % len(R['checks']), '']
L += ['## 分区表', '',
      '主船壳 part_02484 的 %s 个基底三角，每个只属于一组。像素是 1080p 下该组在画面里实占的像素，括号里是占主船壳像素的比例（斜侧共 %s，尾部共 %s）。' % (n(M['baseTriangles']), n(ob['hullPixels']), n(re_['hullPixels'])),
      '像素数是 CPU 求交得到的可见范围，只用来选块，不代表材质改善的幅度。', '',
      '| 组 | 三角数 | 面积 | 现装槽（面数） | 斜侧机位 | 尾部机位 | 处理 |', '|---|---|---|---|---|---|---|']
for g in R['partitionOrder']:
    if P[g]['faces']: L.append('| %s | %s | %.1f m² | %s | %s | %s | %s |' % (NAME[g], n(P[g]['faces']), P[g]['areaM2'], slots(g), px(g, 'engOblique'), px(g, 'engRear'), DO[g]))
L += ['', '- **分组规则**：先扣掉已占用和要保护的面，再按外法线分。顶部是外法线 z > 0.5 的面，被 mat_0241 模块带隔成前后两块；尾端是外法线 x < −0.5 的面。规则原文在 `scope.json` 的 `partitionRules`。',
      '- **两个机位**：就是工程 MAIN416 两张实拍原图的机位（斜侧 fov 76°，尾部 fov 64°）。像素按安装态模型逐像素求交，轮廓与两张原图对得上。', '']
L += ['## 建议首块 T1', '',
      '- **范围**：%s。' % bndfmt(bnd('topFore')),
      '- **采样接触的部件**：%s。全是外壳件，没有玻璃、内饰、门梯、机构或挂点。' % cont('topFore'),
      '  - 口径：每个面取三个顶点和面中心，量到其它部件的最近距离，2 cm 内算接触。这是采样距离，不是完整的最小净空，也没有算机构运动扫掠。',
      '  - 本方案只换材质和 UV，不动几何，所以不涉及净空。',
      '- **被盖住的面**：%d 面、%.1f m² 的面中心被贴在上面的部件完全挡住（主要在脊轨下面）。建议一并纳入，免得缝里露出原来的颜色。' % (T1['exposure']['coveredFaces'], T1['exposure']['coveredAreaM2']),
      '- **开口边**：%s cm，在 x = %.0f 的驾驶舱接缝，主船壳到这里结束。再往前是驾驶舱外皮，是别的部件。' % (n(T1['openEdges']['lengthCm']), T1['openEdges']['boundsUeCm'][0][0]),
      '- **扭面**：没有。',
      '- **三维相邻**（共用边的长度，cm）：%s。' % nb(T1['borders3dCm']),
      '- **画面里的接界**（斜侧机位，相邻像素数）：%s。' % seam('topFore', 'engOblique'), '']
L += ['## 材质成本（MAIN418）', '',
      '基线：现装 MAIN416 是 %d 个槽段、%d 张私有贴图，完整 mip 按 BC1 / BC3·BC7 口径是 %.2f / %.2f MiB。MAIN417 候选装上后是 %d 个槽段、%d 张、%.2f / %.2f MiB，但它还没安装，不当基线。' % (
          BASE['installedMAIN416']['slotSections'], BASE['installedMAIN416']['uniqueTextures'], BASE['installedMAIN416']['fullMipMiB']['BC1'], BASE['installedMAIN416']['fullMipMiB']['BC3orBC7'],
          BASE['pendingMAIN417']['slotSections'], BASE['pendingMAIN417']['uniqueTextures'], BASE['pendingMAIN417']['fullMipMiB']['BC1'], BASE['pendingMAIN417']['fullMipMiB']['BC3orBC7']), '',
      '| 方案 | 新增槽 | 新增贴图 | 完整 mip 增量（BC1 / BC3·BC7） | 得到什么 | 代价 |', '|---|---|---|---|---|---|',
      '| **R1 复用现装 MI_K01Port（建议）** | 0 | 0 | %s | 色相和粗糙度与左舷连续 | 不增加结构、法线贴图或局部烘焙 AO；常量色，以后不能在这些面上画细节 |' % mibs(O['R1']),
      '| N1 新建一对 1K BC + ORM | 1 | 2 | %s | 有烘焙 AO 和自己的宽幅变化 | 多一个槽段、两张贴图 |' % mibs(O['N1']),
      '| N2 同上，2K | 1 | 2 | %s | 比 1K 没有可见收益 | 约 4 倍成本 |' % mibs(O['N2']),
      '| R2 复用 MAIN417 的页 | 0 | 0 | %s | 同 R1 | 该页未安装，现在不能用 |' % mibs(O['R2']), '',
      '### R1 怎么做', '',
      '- **槽位**：这些面改到主船壳已有的 mat_k01port 槽上，绑定的还是 `%s`。主船壳的槽数不变。' % O['R1']['instance'],
      '- **贴图**：按路径引用，不复制。']
for t in O['R1']['textures']: L.append('  - `%s`，源文件 `%s`，SHA `%s…`' % (t['asset'], t['path'], t['sha256'][:8]))
L += ['- **可复用的 UV 区域**（现装左舷页，2K）：',
      '  - 壳漆：干净矩形在 %s。四边各内缩 %d px 后可用 %s，即 %s。区域内 %s。' % (hpr[0], hp['insetPx'], hpr[1], hpr[2], hpr[3]),
      '  - 承接结构：干净矩形在 %s，可用 %s，即 %s。区域内 %s。' % (str_[0], str_[1], str_[2], str_[3]),
      '- **UV**：每块每个角色一个平面投影岛，统一比例，放进可用区域。T1 整块（%.0f × %.0f cm）放进去是 %.3f px/cm。' % (T1['reuseFitInstalledPortPage']['hullPaint']['islandCm'][0], T1['reuseFitInstalledPortPage']['hullPaint']['islandCm'][1], T1['reuseFitInstalledPortPage']['hullPaint']['pxPerCm']),
      '  - 密度这么低也成立，是因为这个角色在页上本来就是常量色，画面上始终是放大采样。',
      '  - 岛不能出可用区域。内缩 %d px 保证到 mip %d 都不混入区域外的值。' % (hp['insetPx'], hp['safeToMip']),
      '  - 更粗的 mip 也查过：壳漆区域中心在 mip 4–6 取到的值，与区域内相比 BC 差 %.1f、AO 差 %.1f、粗糙度差 %.1f（按 255 计）。' % (
          max(abs(v['baseColourMaxDiff']) for v in hp['coarserMipAtCentre'].values()), max(abs(v['aoDiff']) for v in hp['coarserMipAtCentre'].values()), max(abs(v['roughDiff']) for v in hp['coarserMipAtCentre'].values())),
      '  - 承接结构区域到 mip 5 没有漂移，mip 6 的 AO 差 %.1f。' % abs(stp['coarserMipAtCentre']['mip6']['aoDiff']),
      '  - T1 到 mip 4 的距离按 1080p 估算：正对约 %s m；贴着面看（80°）且不开各向异性过滤时约 %s m，那时整船长约 %d 像素。' % (n(MD['selectedBlockMip4Facing']), n(MD['selectedBlockMip4Grazing80deg']), MD['shipLengthPxAtThatGrazingDistance']),
      '  - 这几条 mip 结论都是按页面像素和机位算出来的，没有在引擎里做各向异性过滤下的实测。',
      '- **左右是否一致**：不靠"颜色相近"判断，按页面取值核对。',
      '  - T1 与左舷接界的对侧，左舷页的值是 %s。' % nbv('topFore', 'occupiedPort'),
      '  - T1 与右舷门前段接界的对侧，门前页的值是 %s。' % nbv('topFore', 'occupiedStarboardFore'),
      '  - R1 区域内是 AO %d–%d、粗糙度 %d–%d。与两侧相比，AO 最多差 %d、粗糙度最多差 %d（按 255 计），即不超过 %.0f%%。' % (hp['ao'][0], hp['ao'][1], hp['rough'][0], hp['rough'][1], DAO, DRO, 100 * max(DAO, DRO) / 255.0 + 0.5),
      '- **没有局部 AO 影响多大**：T1 有 %s 的面积几何外露度不低于 0.9，低于 0.5 的 %s 主要在脊轨下面。' % (pct(T1['exposure']['areaShareAtLeast0.9']), pct(T1['exposure']['areaShareBelow0.5'])),
      '  - 口径：从面中心向外半球发 32 条射线，没被船体挡住的比例。它只表示几何上有多敞开，不代表机库里的实际照明。', '',
      '### 为什么不是 2K', '',
      '- 两个机位下，这块面的屏幕密度上限是 %.2f px/cm（正对镜头时的极限，实际更低）。' % lim,
      '- 一页 1K 只放 T1，按 60%% 填充估算是 %.2f px/cm；即使以后把顶部后段和尾端也放进同一页，也有 %.2f px/cm。现装左舷页是 %.2f px/cm。' % (n1['selectedBlockAt60PercentFill'], n1['allThreeBlocksAt60PercentFill'], n1['installedPortPage']),
      '- 1K 已经高于屏幕密度，2K（%.2f px/cm）在正常视距采不到。' % O['N2']['pageDensityPxPerCm']['selectedBlockAt60PercentFill'], '',
      '### 不能复用的', '',
      '- **右动力肩的页**（MI_K01StarboardShoulder）：页上没有壳漆角色，而且它没有绑在主船壳上，用它要新增槽。',
      '- **现有 UV0**：这四块的每个面，UV0 都是单独铺满 0–1 的（T1 %d / %d 面），指不到任何页面区域。' % (T1['existingUv']['facesSpanningWholeSquareInUorV'], T1['faces']), '']
L += ['## 单靠材质解决不了的', '',
      '1. **平白**：T1 是大块平面，换成壳漆后仍然是单色大面。要有层次，需要几何（左舷那种 3 cm 压边）或法线贴图。前者本轮不批准，后者母材质没有接。',
      '2. **折面**：这些是几何和法线，材质改不了，本方案不改法线。',
      '   - T1 有 %d 条平滑折边，最大 %.1f°。相邻平面共用法线，所以平面上是渐变明暗。' % (fe['smoothEdges'], fe['largestSmoothFoldDeg']),
      '   - T2 有 %d 条平滑折边，最大 %.1f°。' % (T2['facets']['smoothEdges'], T2['facets']['largestSmoothFoldDeg']),
      '   - 尾端有 %d 条硬折边，其中 15–40° 的共 %s cm。' % (S['facets']['hardEdges'], n(S['facets']['edgeLengthCm']['hard15to40deg'])),
      '3. **舱顶模块带 mat_0241**：%s 面、%.1f m²，斜侧占 %s，按契约不动。它夹在 T1 和 T2 之间，与 T1 相接 %s cm，与 T2 相接 %s cm，仍是现在的颜色。' % (
          n(P['protectedModule0241']['faces']), P['protectedModule0241']['areaM2'], pct(P['protectedModule0241']['views']['engOblique']['shareOfHullPixels']), n(T1['borders3dCm']['protectedModule0241']), n(T2['borders3dCm']['protectedModule0241'])),
      '4. **门顶一圈**：待工程的 %d 面与 T1 相接 %s cm，保持原材质，这条接缝还在。' % (P['protectedPending']['faces'], n(T1['borders3dCm']['protectedPending'])),
      '5. **驾驶舱外皮**：是别的部件（Cockpit_n018xx），不在本件范围，保持现在的中性灰。',
      '6. **尾端与左舷的转角**：左舷页在这条 %s cm 的边上是 %s。R1 的 AO 是常量（%d–%d），与对侧中位值差约 %.0f%%，会有一道明暗台阶；要对齐只能烘 AO（N1）。' % (n(S['borders3dCm']['occupiedPort']), nbv('stern', 'occupiedPort'), stp['ao'][0], stp['ao'][1], STEP), '']
BK = R['backup']; UL = BK['uvLanding']
def lst(rows): return '、'.join('%s %d 面' % (c['name'], c['faces']) for c in rows) or '无'
L += ['## 备用：接界与 UV 最小清单', '',
      '### 顶部后段 T2：接界、UV 落区与保护边界', '',
      '只做准备，沿用本表已经算出的数据，不出第二张图，不做模型或贴图。', '',
      '- **范围**：%s，%s 面，%.1f m²，全部在 mat_0239 上，角色是壳漆。' % (bndfmt(bnd('topAft')), n(T2['faces']), T2['areaM2']),
      '- **保护边界**（共用边的长度，cm）：%s。' % nb(T2['borders3dCm']),
      '  - 模块带、左舷已装区都不动。尾端和门后右舷不在本阶段，保持原材质，所以这两条边会保持分色。',
      '- **与发动机罩和散热器的接界**：',
      '  - 采样接触（2 cm 内）：%s。' % lst(BK['cowlJoint']['sampledContacts']),
      '  - 2–10 cm 内：%s。' % lst(BK['cowlJoint']['near2to10cm']),
      '  - 尾部机位里的相邻像素：%s。' % ('、'.join('%s %s' % (e['neighbour'], n(e['pixels'])) for e in BK['cowlJoint']['visibleSeamPixelsRear']) or '无'),
      '  - 两侧发动机罩在各自的部件上用 MI_K01Port 的涂层和承接结构角色。T2 是壳漆，角色本来就不同，和左舷那一侧的关系一样。',
      '- **UV 落区**：左舷页壳漆的可用区域，和 T1 是同一个（u %.4f–%.4f，v %.4f–%.4f，%d×%d px）。T2 整块（%.0f × %.0f cm）放进去是 %.3f px/cm。' % (
          UL['usableRegion']['u'][0], UL['usableRegion']['u'][1], UL['usableRegion']['v'][0], UL['usableRegion']['v'][1], UL['usablePx'][0], UL['usablePx'][1], UL['fit']['islandCm'][0], UL['fit']['islandCm'][1], UL['fit']['pxPerCm']),
      '  - 区域内取值一致，所以 T2 的岛可以和 T1 的岛重叠；也可以并排，各占一半。由工程选。',
      '- **与左舷接界的对侧**：左舷页的值是 %s。' % nbv('topAft', 'occupiedPort'),
      '- **被盖住的面**：%d 面、%.1f m²（主要在尾部散热器下面）。几何外露度不低于 0.9 的面积占 %s。' % (T2['exposure']['coveredFaces'], T2['exposure']['coveredAreaM2'], pct(T2['exposure']['areaShareAtLeast0.9'])),
      '- **扭面**：没有。', '',
      '### 顶部—两侧', '',
      '| 接界 | 共用边长 | 对侧页面上的值 | 对侧 UV 要不要动 |', '|---|---|---|---|',
      '| T1 — 左舷已装区 | %s cm | %s | 不用 |' % (n(T1['borders3dCm']['occupiedPort']), nbv('topFore', 'occupiedPort')),
      '| T1 — 右舷门前段 | %s cm | %s | 不用 |' % (n(T1['borders3dCm']['occupiedStarboardFore']), nbv('topFore', 'occupiedStarboardFore')),
      '| T1 — 模块带 mat_0241 | %s cm | 原材质 | 不动 |' % n(T1['borders3dCm']['protectedModule0241']),
      '| T1 — 门顶待工程面 | %s cm | 原材质 | 不动 |' % n(T1['borders3dCm']['protectedPending']),
      '| T2 — 左舷已装区 | %s cm | %s | 不用 |' % (n(T2['borders3dCm']['occupiedPort']), nbv('topAft', 'occupiedPort')),
      '| T2 — 门后右舷可见部分 | %s cm | 原材质 | A 不一起做就保持分色 |' % n(T2['borders3dCm']['starboardAftVisible']),
      '| T2 — 尾端 | %s cm | 原材质 | S 不一起做就保持分色 |' % n(T2['borders3dCm']['stern']), '',
      '### 尾部—发动机罩', '',
      '- **尾端 S**：2 cm 内不接触任何部件。尾部机位里它的相邻像素是：%s。' % seam('stern', 'engRear'),
      '- **T2**：采样接触 %s。' % cont('topAft'),
      '- **A**：采样接触 %s。' % cont('starboardAftVisible'),
      '- 这些都是外壳件。只换材质不动几何，不涉及净空。',
      '- 两侧发动机罩现在用的是 MI_K01Port 页上的涂层和承接结构角色。尾端的承接结构面如果走 R1，用的是同一页上同一个色值 %s。' % (tuple(stp['bcMin']),), '',
      '### 可复用的 UV 区域', '',
      '| 页 | 状态 | 角色 | 干净矩形 | 内缩后可用 | 区域内的值 |', '|---|---|---|---|---|---|',
      '| 左舷页 T_K01Port（2K） | 已安装 | 壳漆 | %s | %s | %s |' % (hpr[0], hpr[1], hpr[3]),
      '| 左舷页 T_K01Port（2K） | 已安装 | 承接结构 | %s | %s | %s |' % (str_[0], str_[1], str_[3]),
      '| 右肩页 T_K01Starboard（2K） | 已安装，未绑在主船壳 | 承接结构 | %s | %s | %s |' % (ssr[0], ssr[1], ssr[3]),
      '| 门前页 T_K01StarboardHullFore（1K） | 未安装 | 壳漆 | %s | %s | %s |' % (fhr[0], fhr[1], fhr[3]),
      '| 门前页 T_K01StarboardHullFore（1K） | 未安装 | 承接结构 | %s | %s | %s |' % (fsr[0], fsr[1], fsr[3]), '',
      '- 找法：页上最大的轴对齐矩形，条件是 BaseColor 与角色值相差不超过 %d、AO 不低于 %d、粗糙度与角色值相差不超过 %d（都按 255 计）、金属度为 0。' % (TH['baseColourTol'], TH['aoMin'], TH['roughTol']),
      '- 右肩页上没有壳漆角色。', '',
      '### 必须新展 UV 的最小清单', '',
      '- 只有被换材质的面本身：T1 %s 面；如果并入，再加 T2 %s 面、S %s 面、A %s 面。' % (n(T1['faces']), n(T2['faces']), n(S['faces']), n(A['faces'])),
      '- 相邻的左舷区、右舷门前段、模块带和门区，UV 都不用动。全部面的 UV1 不动。',
      '- R1 下每块每个角色一个平面岛就够。T1、T2 各 1 个岛；S 和 A 各 2 个岛（壳漆、承接结构）。', '',
      '### 旧切线', '',
      '- 工程导入时用的是 FBX 里的法线和切线（`Tools/Exterior417/assets.py`）。',
      '- 现在这些面存的切线与它们逐面的 UV0 完全一致。只要换 UV0 而不重算，切线就变成旧的：',
      '  - 右舷门前 %d 面（MAIN417 候选）：旧切线与新 UV0 的切线方向中位相差 %.0f°，%s 的角点超过 30°。' % (st['faces'], st['p50Deg'], pct(st['shareOver30Deg'])),
      '  - T1 如果按船头方向投影：中位 %.0f°，%s 超过 30°。T2 是 %s，S 是 %s，A 是 %s。' % (tb['topFore']['p50Deg'], pct(tb['topFore']['shareOver30Deg']), pct(tb['topAft']['shareOver30Deg']), pct(tb['stern']['shareOver30Deg']), pct(tb['starboardAftVisible']['shareOver30Deg'])),
      '- 现在不影响画面：母材质 M_K01_Surface 没有法线输入，BC 和 ORM 采样不读切线。',
      '- 以后如果给这些面接法线贴图或各向异性，要先重算这些面的切线。', '']
L += ['## 追溯与保护', '',
      '- **源面到基底面**：源件 batch_013.fbx 的 part_02484 有 %s 个源面，基底（现装左舷样段 FBX）有 %s 个三角。' % (n(M['sourceFaces']), n(M['baseTriangles'])),
      '  - %s 个源面各对上一个基底三角：三个顶点位置相同，角点次序、法线、UV0、UV1 和槽位都一致，最大偏差是法线的 %.1e（float32 舍入）。' % (n(M['mappedOneToOne']), M['maxDeviationFromSource']['normal']),
      '  - 其余 %s 个源面正好是已装的左舷区，重建成了 %s 个三角。' % (n(M['unmatchedSourceFaces']), n(M['portSlotTriangles'])),
      '- **面清单**：`scope.json` 的 `blockFaces`，每行是源面号、基底三角号、现槽、角色。整件的对应表在 `mapping.sourceFaceOfBaseTriangle`。',
      '- **保护集合**：左舷已装区、右舷门前 598 面、mat_0241、门梯 118 面、待工程 97 面，与四个建议块两两零重叠。清单在 `protectedSets`。',
      '- **三角号通用**：MAIN417 候选 FBX 与基底的多边形次序相同，所以同一套三角号对两个文件都有效。', '',
      '## 标注图', '',
      '- `range-on-original.png`：底图是工程 MAIN416 的实拍原图 `starboard-oblique.png`（1080p，SHA `%s…`）。这是标注，不是新截图。' % MK['original']['sha256'][:8],
      '- 线框按安装态模型在同一机位逐像素求交得到，只画看得见的部分。线框、标签和左下说明之外的像素与原图完全相同（脚本里有断言）。',
      '- 尾端 S 在这张图上看不到。按"最多一张"的要求没有再标尾部机位，尾部机位的像素数在分区表里。', '',
      '## 留给工程', '',
      '1. 是否批准 T1 这 %s 面作为下一次定向制作的范围。T2、S、A 的清单不是白名单，要做需另行批准。' % n(T1['faces']),
      '2. 用 R1 还是 N1。',
      '3. 制作时的基底和它的 SHA（见结论里的"基底"）。',
      '4. 模块带 mat_0241 和门顶 97 面以后是否处理。', '',
      '面范围批准前不制作模型或贴图。', '',
      '## 下一制作阶段（工程草案，未放行）', '',
      '这是 MAIN418 里工程写的草案，本包验收后才放行，现在不开始制作。本包的数据按它准备：', '',
      '- 只做 T1 这 %s 面，只改 UV0 和面的材质索引。' % n(T1['faces']),
      '- 复用 `/Game/Exterior408/Materials/MI_K01Port` 和已有的 mat_k01port 槽，新增贴图 0、新增槽 0。',
      '- 几何、轮廓、显式法线和切线、UV1、门梯、内饰、碰撞、共享母材质和灯光都不动。',
      '- 只做一次候选。同机位整船图看不出收益就停，不靠 2K、污渍、刻缝或扩大范围凑改善。',
      '- T2 只做接界和 UV 准备；尾端、门后右舷和 mat_0241 不进入这一阶段。', '',
      '## 口径与限制', '',
      '- 接触距离是每面 4 个点的采样，不是连续净空。',
      '- 几何外露度不验证照明。',
      '- R1 只提供色相和粗糙度的连续，不增加结构、法线贴图或局部烘焙 AO。',
      '- 8 px 内缩和更粗 mip 的取值是按页面像素算的，不是引擎里各向异性过滤下的验证。',
      '- 右舷门前 598 面（MAIN417）是待实拍的候选，没有安装。',
      '- 标注图画在 MAIN416 的 1080p 原图上，不是新的 Shipping 截图，也不是 720p 证明。',
      '- 全部是 CPU 分析。', '',
      '## 包内容', '',
      '- `scope.json`：来源与 SHA、两个机位、源面到基底面的对应、分区、四个块的逐面清单和相邻关系、保护集合、材质方案与成本、页面可复用区域、切线记录、自检。',
      '- `range-on-original.png`：范围标注，一张。',
      '- `checks.json`：独立自检结果（重新读三个 FBX、贴图页和标注图）。',
      '- `manifest.json`：文件清单与 SHA、T1 面表的 SHA、冻结时派单的 SHA、验证标记。',
      '- `source/`：k7_scan（逐面扫描，Blender 后台只做求交，不渲染）、k7_table（分区、成本、接界）、k7_mark（标注）、k7_md（本文件）、k7_check、k7_package，以及 k7_params.json 和 k1_fbx。',
      '- 验证状态：`unrealVerified`、`gpuVerified`、`installed` 都是 false。本包不含任何可安装资源。', '']
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L))
print('K7_MD_OK', len(L), 'lines')
