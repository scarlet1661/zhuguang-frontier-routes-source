# ART-K01-01 top aft T2 (Claude, MAIN421): freeze the candidate package. Copies the FBX and the data from the work folder, the scripts from this
# folder, writes reuse.json, replacement.json, README.md, manifest.json and SHA256SUMS.txt. No texture and no image is copied or made.
# Refuses to overwrite, refuses when the contract changed, when the art list no longer names this task, when a report is missing, failed or
# belongs to another FBX, and re-runs k9_check from the package's own source folder (--no-write) before the SHA list is written.
# Usage: python k9_package.py <游戏 root> <work dir with fbx/ and data/> <package dir>
import sys, os, json, hashlib, shutil, subprocess
G, OUT, PKG = sys.argv[1:4]; SRC = os.path.dirname(os.path.abspath(__file__))
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jl(p): return json.load(open(p, encoding='utf-8'))
def ent(rel, what=None): e = {'path': rel, 'sha256': sha(gp(rel))}; e.update({'what': what} if what else {}); return e
def n(x): return format(int(x), ',')
PR = jl(os.path.join(SRC, 'k9_params.json')); PID = PR['part']; REQ = gp('Starship-Unreal-Lab/Docs/ArtRequests.md'); req = open(REQ, encoding='utf-8').read(); i = req.index('## MAIN'); top = req[i:req.index('## MAIN', i + 1)]
lst = open(gp('Starship-Unreal-Lab/Docs/美术资源与优化清单.md'), encoding='utf-8').read()
assert ('candidate-top-aft-p0' in top) or ('candidate-top-aft-p0' in lst and 'MAIN421' in lst), 'neither the top MAIN section nor the art list names this task: read them again before freezing'
assert not any(w in top for w in ('candidate-top-aft-p0 停', 'T2 取消', '撤回T2')), 'the top MAIN section may have withdrawn this task: read it'
assert PR['contract']['path'].endswith('-r1.json') and 'top-aft-main421-r1' in top and 'a98728f4' in top, 'the top MAIN section no longer names the r1 contract / base: read it again'
CON = jl(gp(PR['contract']['path'])); assert sha(gp(PR['contract']['path'])) == PR['contract']['sha256'], 'the contract changed'; M = CON['material']
assert os.path.normcase(os.path.abspath(PKG)) == os.path.normcase(os.path.abspath(CON['output'])) and os.path.normcase(SRC) == os.path.normcase(os.path.abspath(CON['editableSource'])), 'output / source folders are not the contract ones'
FBX = os.path.join(OUT, 'fbx', PID + '.fbx'); fs = sha(FBX); DATA = ['face-map.json', 'delta.json', 'build-log.json', 'cpu-report.json', 'uv-footprint.json', 'blender-import.json']
D = {f: jl(os.path.join(OUT, 'data', f)) for f in DATA}; REP, FT, BI, DL, BL = D['cpu-report.json'], D['uv-footprint.json'], D['blender-import.json'], D['delta.json'], D['build-log.json']
assert REP['passed'] == REP['total'] >= 20 and REP['candidate']['sha256'] == fs == FT['candidate']['sha256'] == BI['candidateSha256'] == DL['candidate']['sha256'] == BL['fbx']['sha256'] and BI['passed'], 'a report is missing, failed or is for another FBX'
assert not os.path.exists(PKG), 'package exists: ' + PKG
SRCF = ['k1_fbx.py', 'k6_fbxio.py', 'k9_params.json', 'k9_build.py', 'k9_uvfoot.py', 'k9_check.py', 'k9_verify.py', 'k9_package.py']
for d in ('fbx', 'data', 'source'): os.makedirs(os.path.join(PKG, d))
shutil.copyfile(FBX, os.path.join(PKG, 'fbx', PID + '.fbx'))
for f in DATA: shutil.copyfile(os.path.join(OUT, 'data', f), os.path.join(PKG, 'data', f))
for f in SRCF: shutil.copyfile(os.path.join(SRC, f), os.path.join(PKG, 'source', f))
ISL = DL['uv0']['island']; SC = BL['fbx']['slotCounts']; NS = DL['material']['changedTriangles']; BD = REP['boundary']
BIND = ['/Game/Wayfarer/Materials/Instances/MI_mat_0237', '/Game/Wayfarer/Materials/Instances/MI_mat_0239', '/Game/Wayfarer/Materials/Instances/MI_mat_0241', '/Game/Exterior408/Materials/MI_K01Port', '/Game/Exterior417/Materials/MI_K01StarboardHullFore']
REUSE = {'mode': 'R1: reuse only', 'materialInstance': M['materialInstance'], 'parent': M['parent'], 'slot': {'name': M['targetSlot'], 'index': M['targetSlotIndex']},
         'textures': [dict(t, size=[PR['page']['size']] * 2, copiedIntoThisPackage=False) for t in M['reuseTextures']], 'newTextures': 0, 'newSlots': 0, 'newMaterialInstances': 0,
         'uvRegion': {'page': M['reuseTextures'][0]['sourcePath'], 'cleanRectanglePx': PR['page']['cleanRectPx'], 'contractPixelEdges': M['uv0']['usablePixelEdges'], 'islandPagePixelBox': ISL['pagePixelBox']},
         'frozenInputs': [ent(PR['base']['fbx'], 'base: MAIN417 right-only candidate FBX (fixed-camera review accepted, ordinary release pending)'), ent(PR['scope']['path'], 'prep-hull-continuity scope table (face mapping, groups, old border numbers)'),
                          ent(PR['contract']['path'], 'MAIN421 r1 contract'), ent(PR['contract']['supersedes']['path'], 'first MAIN421 contract, superseded by r1 (base only)'), ent(PR['pending598']['faceMap'], 'the 598 starboard fore faces kept on the fifth slot'),
                          ent(PR['closedTopFore']['fbx'], 'closed T1 candidate: read only to prove its delta is absent'), ent(PR['installedHull']['fbx'], 'installed four-slot hull: read only for the comparison, never a base'), ent(PR['source']['fbx'], 'source batch')],
         'reusedReports': [ent(PR['reusedReports']['prepReadme'], 'T2 preparation: borders, sampled contacts, UV landing (accepted MAIN419)'), ent(PR['reusedReports']['topForeUvFootprint'], 'UV footprint and box-mip report of the same page region (from the closed T1 candidate)'),
                           ent(PR['reusedReports']['materialBudget'], 'MAIN418 material budget'), ent(PR['reusedReports']['visualReview'], 'MAIN421 fixed-camera review: right-only accepted, T1 closed')]}
json.dump(REUSE, open(os.path.join(PKG, 'data', 'reuse.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
REPL = {'part': PID, 'name': 'Hull_Main', 'fbx': 'fbx/%s.fbx' % PID, 'sha256': fs, 'builtOn': {'path': PR['base']['fbx'], 'sha256': PR['base']['sha256'], 'status': CON['baseFbx']['status']},
        'slotBindings': [{'index': k, 'slot': s, 'material': BIND[k], 'trianglesBase': SC['base'][s], 'trianglesCandidate': SC['candidate'][s],
                          'note': 'unchanged' if SC['base'][s] == SC['candidate'][s] else ('gives the %d faces' % NS if k == M['oldSelectedSlotIndex'] else 'takes the %d faces' % NS)} for k, s in enumerate(M['slots'])],
        'installedTarget': ent('Starship-Unreal-Lab/Content/Exterior408/Meshes/batch_013_part_02484.uasset', 'installed Hull_Main mesh (MAIN411 port sample): not touched by the author'),
        'importNote': 'same import as MAIN417 (normals and tangents from the file); origin, transform, units and axes are the base bytes', 'integration': CON['integration'], 'installed': False, 'gpuVerified': False}
json.dump(REPL, open(os.path.join(PKG, 'data', 'replacement.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
# ---------------------------------------------------------------- README
st = REP['notes']['staleTangents']; LV = FT['levels']; mt = ISL['marginToContractEdgesPx']; mc = ISL['marginToCleanRectanglePx']; s = ISL['scalePxPerCm']
spill = FT['result']['mipsWithPointsOutOfTolerance']; clean = FT['result']['mipsWithEveryPointInsideTolerance']; l0 = LV[0]; l6 = LV[-1]
GN = {'protectedModule0241': '舱顶模块带 mat_0241', 'stern': '尾端', 'occupiedPort': '左舷已装区', 'starboardAftVisible': '门后右舷（可见部分）', 'starboardAftHidden': '门后右舷（看不到的部分）', 'topFore': '顶部前段'}
AC = {'same K01 paint': '同一种 K01 壳漆，连续', 'original material': '原材质，分色还在', 'mixed': '部分原材质', 'corner contact only, no shared length': '只在角点相接，没有共用边'}
small = [w for w in BD['originalPaintBesideTheSelection'] if w['faces'] < 100]
L = ['# ART-K01-01 顶部后段 T2 材质连续性候选 · candidate-top-aft-p0（Claude，MAIN421）', '',
     'R1 候选，只做这一次，按 MAIN421 的 r1 契约。只改主船壳 part_02484 的 %d 个面的材质槽和 UV0，其它都不动。没有新贴图，没有渲染。它单独等后续验收，不拖当前版本的发布。' % NS, '',
     '## 结论', '',
     '- **范围**：`prep-hull-continuity/scope.json` 的 `blockFaces.topAft`，%d 个面，与 MAIN421 契约的面表逐项相同（源面号 %d–%d、基底三角号 %d–%d，编号不连续，以面表为准）。' % (
         NS, BL['selection']['sourceFaceRange'][0], BL['selection']['sourceFaceRange'][1], BL['selection']['baseTriangleRange'][0], BL['selection']['baseTriangleRange'][1]),
     '- **改动**：这 %d 面从 mat_0239 改到已有的 mat_k01port（第 4 槽，索引 3），并换成一个新的 UV0 平面岛，落在已核定的壳漆区域内。' % NS,
     '- **基底**：MAIN417 的右舷候选 FBX（`%s…`）。它已通过同机位实拍评审，普通发布还没完成。右舷 598 面仍在第 5 槽，UV0 原样保留。' % PR['base']['sha256'][:8],
     '- **不含顶部前段的增量**：顶部前段候选在实拍后因正常整船视距差异太弱而关闭。按 r1 契约，本候选直接从右舷候选做，那 700 面保持基线（仍在 mat_0239，UV0 是原值）。',
     '- **同样的风险**：本候选和顶部前段用的是同一种做法，可能得到同样的实拍结论。契约只允许这一次，看不出明确收益就收口，不追加贴图、刻缝、几何或扩大范围。',
     '- **候选文件**：`fbx/part_02484.fbx`，SHA `%s…`，%s 字节，%s 个三角，5 个槽的名称和顺序不变。' % (fs[:8], n(os.path.getsize(FBX)), n(BL['fbx']['triangles'])),
     '- **没有新增**：贴图 0、槽 0、材质实例 0。包内没有贴图或图片，两张现装贴图只按路径和 SHA 引用。',
     '- **文件里只有 3 条记录与基底不同**：材质下标、UV0 坐标表、UV0 下标。其余记录逐字节相同。',
     '- **预期**：顶部后段的色相和粗糙度与左舷壳漆连续。它不增加结构、法线贴图或局部烘焙 AO。它与模块带、尾端、门后侧壳相接的边，对侧仍是原材质，分色还在（见"备用"）。',
     '- **检查**：只读 CPU 报告 %d 项全部通过（`data/cpu-report.json`）；Blender 自带的 FBX 导入器作为第二读取器，结论相同。' % REP['total'], '',
     '## 槽位与复用', '',
     '| 索引 | 槽 | 绑定 | 三角数（基底 → 候选） | 说明 |', '|---|---|---|---|---|']
for b in REPL['slotBindings']:
    note = '不变' if b['note'] == 'unchanged' else ('减少 %d 面' % NS if b['note'].startswith('gives') else '增加 %d 面' % NS)
    L.append('| %d | %s | `%s` | %s → %s | %s |' % (b['index'], b['slot'], b['material'], n(b['trianglesBase']), n(b['trianglesCandidate']), note + ('；MAIN417 候选，未安装' if b['index'] == 4 else '')))
L += ['', '- **复用的材质实例**：`%s`，父材质 `%s`。' % (M['materialInstance'], M['parent']), '- **复用的贴图**（不复制进本包）：']
for t in M['reuseTextures']: L.append('  - `%s`，源文件 `%s`，SHA `%s…`' % (t['asset'], t['sourcePath'], t['sha256'][:8]))
L += ['- 机器可读的同一份内容在 `data/reuse.json` 和 `data/replacement.json`。', '',
      '## UV0 差分', '',
      '- **一个平面岛，一个比例**：%.4f px/cm，%s 个顶点。' % (s, n(ISL['vertices'])),
      '- **投影平面**：垂直于这 %d 面按面积加权的平均外法线，UE 坐标 (%.3f, %.3f, %.3f)。' % (NS, ISL['normalUe'][0], abs(ISL['normalUe'][1]), ISL['normalUe'][2]),
      '  - 顶部后段不是一个平面：各面相对投影平面的倾斜余弦最低 %.3f，按面积平均 %.3f。倾斜的面拿到的纹素按余弦减少。落区是常量值，所以不影响画面。' % (ISL['faceTiltToPlane']['minCos'], ISL['faceTiltToPlane']['areaWeightedMeanCos']),
      '- **方向**：%s。U（页面向右）是%s方向，UE (%.3f, %.3f, %.3f)；V（FBX 的 v，页面向上）是%s方向，UE (%.3f, %.3f, %.3f)。U × V 等于外法线，没有镜像的面。' % (
          '转了 90°，因为这样比例更大' if ISL['quarterTurn'] else '没有转 90°', '船头' if ISL['quarterTurn'] else '右舷', ISL['uAxisUe'][0], abs(ISL['uAxisUe'][1]), ISL['uAxisUe'][2],
          '左舷' if ISL['quarterTurn'] else '船头', ISL['vAxisUe'][0], ISL['vAxisUe'][1], abs(ISL['vAxisUe'][2])),
      '- **大小**：%.0f × %.0f cm，落在页面上是 %.2f × %.2f px。' % (ISL['sizeCm'][0], ISL['sizeCm'][1], ISL['sizePx'][0], ISL['sizePx'][1]),
      '- **落区**（2K 左舷页，原点在左上，x 向右，y 向下）：x %.2f–%.2f，y %.2f–%.2f。' % (ISL['pagePixelBox'][0], ISL['pagePixelBox'][2], ISL['pagePixelBox'][1], ISL['pagePixelBox'][3]),
      '  - 契约允许的区域是 x %d–%d、y %d–%d。岛离它的四边：左右各 %.2f px，上下各 %.2f px。' % (M['uv0']['usablePixelEdges']['x'][0], M['uv0']['usablePixelEdges']['x'][1], M['uv0']['usablePixelEdges']['y'][0], M['uv0']['usablePixelEdges']['y'][1], mt['left'], mt['top']),
      '  - 离壳漆干净矩形的四边：左右各 %.2f px，上下各 %.2f px，满足至少 8 px。' % (mc['left'], mc['top']),
      '- **UV 条目**：基底的 %s 条原位保留、数值不变，新坐标追加 %s 条，只有这 %d 面的 %s 个角点改指新条目。' % (n(DL['uv0']['entriesInBase']), n(DL['uv0']['entriesAdded']), NS, n(DL['uv0']['changedCorners'])),
      '- **逐项数据**：`data/delta.json` 有每个新顶点的 UV、页面像素和 UE 坐标，以及每个角点的旧条目、旧值和新条目。`data/face-map.json` 是面表。', '',
      '## 未改部分的证据', '',
      '都在 `data/cpu-report.json`，要点：', '',
      '- **逐记录对比基底**：记录树相同，只有 3 条属性的字节不同。',
      '- **几何数组与基底字节相同**：顶点、多边形、边、法线及其下标、两层切线、两层副切线、UV1 及其下标，共 11 个。',
      '- **其它记录**：文件头、设置、定义、连接、模型和 5 条材质记录逐字节相同。',
      '- **未选的角点**：19,743 个角点的 UV0 逐值不变，全部 20,937 个角点的 UV1 不变。',
      '- **其余各组逐组核对**，材质下标、UV0 数值和下标都没变：左舷已装区 1,110、右舷门前 598（仍在第 5 槽）、顶部前段 700（基线，仍在 mat_0239）、mat_0241 272、门梯 118、待工程 97、尾端 888、门后右舷可见 435 和看不到的 963、底面 1,235、其余小面 165。加上本次 398 面，正好是全部 6,979 个三角。',
      '- **不含顶部前段的增量**：对照已关闭的顶部前段候选 FBX，那 700 个三角在本文件里仍在 mat_0239 上，没有一个角点带着它的坐标；UV0 表里只有基底的条目和本次的岛。',
      '- **对照现装的 4 槽船壳**：顶点、角点次序和法线相同，材质下标只在右舷 598 面和这 %d 面上不同。左舷成果没有被回退。' % NS,
      '- **岛本身**：%d 个三角连成一个岛，内部没有 UV 接缝；是一次平面投影、一个比例；没有镜像，没有重叠。' % NS, '',
      '## 备用：接界与 UV', '',
      '没有重新扫描整船。接界是在候选 FBX 上按共用边重新量的，分组名和旧数字取自已冻结的准备表。', '',
      '| 对侧 | 共用边长 | 与准备表 | 对侧现在的材质 | 对侧是否被本候选改动 |', '|---|---|---|---|---|']
for b in BD['borders']:
    L.append('| %s | %s cm | %s | %s | 没有 |' % (GN.get(b['neighbour'], b['neighbour']), n(b['lengthCm']), '一致' if b['lengthCm'] == b['prepLengthCm'] else '不一致', AC[b['acrossTheBorder']]))
L += ['', '- **没有越界**：模块带、尾端、门后右舷（可见和看不到的）、左舷已装区、顶部前段，与这 %d 面没有共用的面，本候选一个也没改。' % NS,
      '- **发动机罩和散热器**：它们是别的部件，不在这个 FBX 里。准备表里采样到的接触是 %s。本候选只改材质和 UV，不动几何。' % '、'.join('%s %d 面' % (c['name'], c['faces']) for c in BD['otherParts']['sampledContactsFromPrep']),
      '- **没有开口边，选区内没有洞**。',
      '- **没有新增的孤立露白**：选区旁边仍是原壳漆（mat_0239）的面，没有哪一组被 K01 漆完全围住。']
for w in small:
    L.append('  - 有一组很小的需要说明：尾端的 %d 个原壳漆面，共 %.0f cm²，宽约 %.1f cm，在 UE x %.0f、y %.0f…%.0f、z %.0f…%.0f（尾端左后角）。它的边界有 %.0f cm 贴着已装的左舷漆、%.0f cm 贴着本次选区，其余 %.0f cm 贴着 mat_0237。' % (
        w['faces'], w['areaCm2'], w['approxWidthCm'], w['boundsUeCm'][0][0], w['boundsUeCm'][0][1], w['boundsUeCm'][1][1], w['boundsUeCm'][0][2], w['boundsUeCm'][1][2],
        w['itsBorderBySlotCm'].get('mat_k01port', 0), w['itsBorderBySlotCm'].get('mat_k01port (this selection)', 0), w['itsBorderBySlotCm'].get('mat_0237', 0)))
    L.append('    它属于尾端，没有放行，保持原色。这条细边在左舷安装后就已经贴着新漆，本候选只是多贴了一小段。正常视距下不到一个像素，近看是一条细的原色线。')
L += ['- **仍会分色的边**（对侧没有放行，保持原材质；这些在准备包的 README 里已经列过）：']
for b in BD['colourBordersThatRemain']: L.append('  - 与%s相接的 %s cm。' % (GN.get(b['neighbour'], b['neighbour']), n(b['lengthCm'])))
L += ['  - 其中与尾端相接的那条边，对侧全是尾端上沿的原壳漆面。顶部后段变成壳漆色后，这圈原色面会夹在它和尾端深色面板之间。是否可见、是否要处理，由工程在实拍后定。',
      '- **UV 落区**：整个岛都在契约区域内。基础级读到的 %s 个纹素没有一个伸出干净矩形，岛内所有点的取值都在容差内（BaseColor 最大差 %.2f，AO %.1f–%.1f，粗糙度 %.1f–%.1f）。' % (
          n(l0['texelsReadByBilinear']), l0['spill']['maxBaseColourDiffAtPoints'], l0['valuesAtPoints']['ao'][0], l0['valuesAtPoints']['ao'][1], l0['valuesAtPoints']['rough'][0], l0['valuesAtPoints']['rough'][1]),
      '- **缩小采样**：顺带算了 box mip 1–6，结果与此前同一区域的报告一致：mip %d–%d 没有串色；mip 6 有（%s 个点里 %s 个越限，AO 最低 %.1f）。这是 PNG 页面上的算术，不是引擎烘焙 mip 或各向异性过滤的验证。数字在 `data/uv-footprint.json`。' % (
          min(clean), max(clean), n(l6['spill']['points']), n(l6['spill']['pointsOutOfTolerance']), l6['spill']['minAoAtPoints']),
      '- **直接引用、没有重做的**：准备包里顶部后段的接界、采样接触和 UV 落区准备；MAIN418 的材质预算；同一区域此前的 mip 报告；MAIN421 的实拍评审。路径和 SHA 在 `data/reuse.json` 的 `reusedReports`。', '',
      '## 限制，请工程留意', '',
      '1. **切线是旧的**：契约要求切线和副切线不变，所以两层都是基底的字节。这 %d 面的 UVMap 切线仍对应原来逐面的 UV0：与新 UV0 的切线方向中位相差 %.0f°，%.1f%% 的角点超过 30°。母材质没有法线输入，画面不受影响。以后要接法线贴图或各向异性，先重算这些面的切线。' % (NS, st['medianDeg'], 100 * st['shareOver30Deg']),
      '2. **只有色相和粗糙度的连续**：落区是常量值，没有局部烘焙 AO，没有结构细节。散热器下面的接触阴影交给引擎光照。',
      '3. **基底的普通发布还没完成**：本候选叠在 MAIN417 右舷候选之上。按契约，右舷基底通过普通发布、或工程明确给出新基底后才能接入。如果基底被否决，作者不会自行丢弃 598 面，也不自行重做，等工程决定。',
      '4. **只做了 CPU 核对**：没有 Unreal 导入，没有实拍，没有安装。', '',
      '## 接入', '',
      '- 用本 FBX 替换右舷候选的 Hull_Main 网格。5 个槽的绑定不变，不需要任何新资产。',
      '- 导入方式与 MAIN417 相同（法线和切线取自文件）。原点、变换、单位和轴向是基底的字节。',
      '- 回退：保留基底即可，基底路径和 SHA 在 `data/replacement.json`。', '',
      '## 可重现', '',
      '- `source/k9_build.py` 是确定性的：同样的输入重跑一遍，FBX 和差分文件逐字节相同。它与 source-top-fore 的 k8_build 是同一个做法，只换了基底、面表和参数。',
      '- `source/k9_check.py` 只需要本包、包内脚本和契约点名的冻结文件，不依赖工作目录缓存。在冻结包上用 `--no-write` 直接跑，打包时已经这样跑过一遍。', '',
      '## 包内容', '',
      '- `fbx/part_02484.fbx`：候选网格。',
      '- `data/face-map.json`：面表（源面号、基底三角号、改前槽、改后槽、角色）和契约、基底、面表的 SHA。',
      '- `data/delta.json`：材质与 UV0 的精确差分，岛的方向和数值。',
      '- `data/cpu-report.json`：只读 CPU 报告，含备用项的接界数据（`boundary`）。',
      '- `data/uv-footprint.json`：UV 落区与缩小采样。',
      '- `data/blender-import.json`：第二读取器的结果。',
      '- `data/reuse.json`、`data/replacement.json`：复用引用和槽位绑定。',
      '- `data/build-log.json`：构建记录。',
      '- `source/`：k9_build、k9_uvfoot、k9_check、k9_verify、k9_package、k9_params.json，以及原样沿用的 k1_fbx 和 k6_fbxio。',
      '- `manifest.json`、`SHA256SUMS.txt`。',
      '- 验证状态：`unrealVerified`、`gpuVerified`、`installed` 都是 false。', '']
open(os.path.join(PKG, 'README.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L))
# ---------------------------------------------------------------- the check, run from the package itself
r = subprocess.run([sys.executable, '-B', '-X', 'utf8', os.path.join(PKG, 'source', 'k9_check.py'), G, PKG, '--no-write'], capture_output=True, text=True, encoding='utf-8', errors='replace')
last = [l for l in r.stdout.splitlines() if l.startswith('K9_CHECK')]; assert r.returncode == 0 and last and last[-1] == 'K9_CHECK %d of %d' % (REP['total'], REP['total']), ('check from the package failed', r.stdout[-600:], r.stderr[-600:])
assert not any(f.endswith('.pyc') for d, _, fs_ in os.walk(PKG) for f in fs_) and not os.path.isdir(os.path.join(PKG, 'source', '__pycache__'))
files = sorted(os.path.relpath(os.path.join(d, f), PKG).replace(os.sep, '/') for d, _, fs_ in os.walk(PKG) for f in fs_)
prompt = 'Starship-Unreal-Lab/Automation/Evidence/Exterior421/claude-prompt.txt'
MAN = {'task': PR['task'], 'package': 'candidate-top-aft-p0', 'author': 'Claude', 'attempt': '1 of %d' % CON['acceptance']['attempts'], 'mode': 'R1: material index and UV0 of %d faces, reuse only' % NS,
       'dispatch': {'how': 'relayed by the user in chat first (MAIN421 rule), then the contract and the art list', 'artRequestsTopSectionAtFreeze': top.split('\n', 1)[0], 'artRequests': ent('Starship-Unreal-Lab/Docs/ArtRequests.md'),
                    'artList': ent('Starship-Unreal-Lab/Docs/美术资源与优化清单.md'), 'prompt': ent(prompt) if os.path.isfile(gp(prompt)) else None, 'contract': ent(PR['contract']['path']),
                    'supersededContract': ent(PR['contract']['supersedes']['path']), 'baseCorrection': PR['contract']['supersedes']['why']},
       'candidate': {'path': 'fbx/%s.fbx' % PID, 'sha256': fs, 'bytes': os.path.getsize(FBX), 'triangles': BL['fbx']['triangles'], 'slots': BL['fbx']['slots'], 'slotCounts': SC},
       'base': {'path': PR['base']['fbx'], 'sha256': PR['base']['sha256'], 'packageSha256sums': PR['base']['packageSha256sums'], 'status': CON['baseFbx']['status']},
       'selection': {'block': 'topAft', 'faces': NS, 'sourceFaceRange': BL['selection']['sourceFaceRange'], 'baseTriangleRange': BL['selection']['baseTriangleRange'], 'contiguousIds': DL['material']['contiguous'],
                     'mappingSha256': PR['scope']['mappingSha256'], 'from': DL['material']['from'], 'to': DL['material']['to']},
       'island': {k: ISL[k] for k in ('scalePxPerCm', 'sizeCm', 'sizePx', 'pagePixelBox', 'quarterTurn', 'orientation', 'marginToContractEdgesPx', 'marginToCleanRectanglePx', 'faceTiltToPlane')},
       'newResources': {'textures': 0, 'slots': 0, 'materialInstances': 0, 'imagesInPackage': 0},
       'checks': {'cpuReport': '%d of %d' % (REP['passed'], REP['total']), 'rerunFromThisPackage': last[-1], 'secondReader': BI['importer'] + ': passed', 'uvFootprint': {'cleanMips': clean, 'mipsWithSpill': spill}},
       'boundary': {'borders': [[b['neighbour'], b['lengthCm'], b['acrossTheBorder']] for b in BD['borders']], 'colourBordersThatRemain': BD['colourBordersThatRemain'],
                    'smallOriginalPaintSetsBesideTheSelection': small, 'closedInWhitePatches': sum(1 for w in BD['originalPaintBesideTheSelection'] if w['closedInByK01Paint'])},
       'flags': {'unrealVerified': False, 'gpuVerified': False, 'installed': False, 'frozenPackagesModified': False, 'personalSaveAccessed': False, 'gpuUsed': False, 'renders': 0, 'images': 0},
       'stop': CON['acceptance']['stop'], 'integration': CON['integration'],
       'files': [{'path': f, 'bytes': os.path.getsize(os.path.join(PKG, f.replace('/', os.sep))), 'sha256': sha(os.path.join(PKG, f.replace('/', os.sep)))} for f in files]}
json.dump(MAN, open(os.path.join(PKG, 'manifest.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
files = sorted(os.path.relpath(os.path.join(d, f), PKG).replace(os.sep, '/') for d, _, fs_ in os.walk(PKG) for f in fs_)
open(os.path.join(PKG, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(PKG, f.replace('/', os.sep))), f) for f in files))
print('K9_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')), '|', last[-1], 'from the package')
for f in files: print('  %9d  %s' % (os.path.getsize(os.path.join(PKG, f.replace('/', os.sep))), f))
