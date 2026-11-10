# ART-K01-01 top fore T1 (Claude, MAIN419): freeze the candidate package. Copies the FBX and the data from the work folder, the scripts from this
# folder, writes reuse.json, replacement.json, README.md, manifest.json and SHA256SUMS.txt. No texture and no image is copied or made.
# Refuses to overwrite, refuses when the top MAIN section or the contract changed, when a report is missing, failed or belongs to another FBX,
# and re-runs k8_check from the package's own source folder (--no-write) before the SHA list is written.
# Usage: python k8_package.py <游戏 root> <work dir with fbx/ and data/> <package dir>
import sys, os, json, hashlib, shutil, subprocess, math
G, OUT, PKG = sys.argv[1:4]; SRC = os.path.dirname(os.path.abspath(__file__))
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jl(p): return json.load(open(p, encoding='utf-8'))
def ent(rel, what=None): e = {'path': rel, 'sha256': sha(gp(rel))}; e.update({'what': what} if what else {}); return e
def n(x): return format(int(x), ',')
PR = jl(os.path.join(SRC, 'k8_params.json')); PID = PR['part']; REQ = gp('Starship-Unreal-Lab/Docs/ArtRequests.md'); req = open(REQ, encoding='utf-8').read(); i = req.index('## MAIN'); top = req[i:req.index('## MAIN', i + 1)]
assert top.startswith('## MAIN419') and 'candidate-top-fore-p0' in top and '700' in top, 'the top MAIN section changed: read it again before freezing\n' + top[:200]
CON = jl(gp(PR['contract']['path'])); assert sha(gp(PR['contract']['path'])) == PR['contract']['sha256'], 'the contract changed'; M = CON['material']
assert os.path.normcase(os.path.abspath(PKG)) == os.path.normcase(os.path.abspath(CON['output'])) and os.path.normcase(SRC) == os.path.normcase(os.path.abspath(CON['editableSource'])), 'output / source folders are not the contract ones'
FBX = os.path.join(OUT, 'fbx', PID + '.fbx'); fs = sha(FBX); DATA = ['face-map.json', 'delta.json', 'build-log.json', 'cpu-report.json', 'uv-footprint.json', 'blender-import.json']
D = {f: jl(os.path.join(OUT, 'data', f)) for f in DATA}; REP, FT, BI, DL, BL = D['cpu-report.json'], D['uv-footprint.json'], D['blender-import.json'], D['delta.json'], D['build-log.json']
assert REP['passed'] == REP['total'] >= 17 and REP['candidate']['sha256'] == fs == FT['candidate']['sha256'] == BI['candidateSha256'] == DL['candidate']['sha256'] == BL['fbx']['sha256'] and BI['passed'], 'a report is missing, failed or is for another FBX'
assert not os.path.exists(PKG), 'package exists: ' + PKG
SRCF = ['k1_fbx.py', 'k6_fbxio.py', 'k8_params.json', 'k8_build.py', 'k8_uvfoot.py', 'k8_check.py', 'k8_verify.py', 'k8_package.py']
for d in ('fbx', 'data', 'source'): os.makedirs(os.path.join(PKG, d))
shutil.copyfile(FBX, os.path.join(PKG, 'fbx', PID + '.fbx'))
for f in DATA: shutil.copyfile(os.path.join(OUT, 'data', f), os.path.join(PKG, 'data', f))
for f in SRCF: shutil.copyfile(os.path.join(SRC, f), os.path.join(PKG, 'source', f))
ISL = DL['uv0']['island']; SC = BL['fbx']['slotCounts']; BIND = ['/Game/Wayfarer/Materials/Instances/MI_mat_0237', '/Game/Wayfarer/Materials/Instances/MI_mat_0239', '/Game/Wayfarer/Materials/Instances/MI_mat_0241',
                                                              '/Game/Exterior408/Materials/MI_K01Port', '/Game/Exterior417/Materials/MI_K01StarboardHullFore']
REUSE = {'mode': 'R1: reuse only', 'materialInstance': M['materialInstance'], 'parent': M['parent'], 'slot': {'name': M['targetSlot'], 'index': M['targetSlotIndex']},
         'textures': [dict(t, size=[PR['page']['size']] * 2, copiedIntoThisPackage=False) for t in M['reuseTextures']], 'newTextures': 0, 'newSlots': 0, 'newMaterialInstances': 0,
         'uvRegion': {'page': M['reuseTextures'][0]['sourcePath'], 'cleanRectanglePx': PR['page']['cleanRectPx'], 'contractPixelEdges': M['uv0']['usablePixelEdges'], 'islandPagePixelBox': ISL['pagePixelBox']},
         'frozenInputs': [ent(PR['base']['fbx'], 'base: MAIN417 candidate FBX (pending GPU, not installed)'), ent(PR['scope']['path'], 'prep-hull-continuity scope table (face mapping)'),
                          ent(PR['contract']['path'], 'MAIN419 contract'), ent(PR['pending598']['faceMap'], 'the pending 598 faces kept on the fifth slot'),
                          ent(PR['installedHull']['fbx'], 'installed four-slot hull: read only for the comparison, never a base'), ent(PR['source']['fbx'], 'source batch'),
                          ent('Starship-Unreal-Lab/Content/Exterior408/Materials/MI_K01Port.uasset', 'installed instance (read only)'),
                          ent('Starship-Unreal-Lab/Content/Exterior408/Textures/T_BaseColor.uasset', 'installed BaseColor asset (read only)'), ent('Starship-Unreal-Lab/Content/Exterior408/Textures/T_ORM.uasset', 'installed ORM asset (read only)')]}
json.dump(REUSE, open(os.path.join(PKG, 'data', 'reuse.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
REPL = {'part': PID, 'name': 'Hull_Main', 'fbx': 'fbx/%s.fbx' % PID, 'sha256': fs, 'builtOn': {'path': PR['base']['fbx'], 'sha256': PR['base']['sha256'], 'status': CON['baseFbx']['status']},
        'slotBindings': [{'index': k, 'slot': s, 'material': BIND[k], 'trianglesBase': SC['base'][s], 'trianglesCandidate': SC['candidate'][s],
                          'note': 'unchanged' if SC['base'][s] == SC['candidate'][s] else ('gives the 700 faces' if k == M['oldSelectedSlotIndex'] else 'takes the 700 faces')} for k, s in enumerate(M['slots'])],
        'installedTarget': ent('Starship-Unreal-Lab/Content/Exterior408/Meshes/batch_013_part_02484.uasset', 'installed Hull_Main mesh (MAIN411 port sample): not touched by the author'),
        'importNote': 'same import as MAIN417 (normals and tangents from the file); origin, transform, units and axes are the base bytes', 'integration': CON['integration'], 'installed': False, 'gpuVerified': False}
json.dump(REPL, open(os.path.join(PKG, 'data', 'replacement.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
# ---------------------------------------------------------------- README
st = REP['notes']['staleTangents']; LV = FT['levels']; mt = ISL['marginToContractEdgesPx']; mc = ISL['marginToCleanRectanglePx']; fp = 960.0 / math.tan(math.radians(38.0)); s = ISL['scalePxPerCm']
def mipd(Lv): return (2 ** (Lv - 0.5)) * fp / s / 100.0
spill = FT['result']['mipsWithPointsOutOfTolerance']; clean = FT['result']['mipsWithEveryPointInsideTolerance']; l6 = LV[-1]; l5 = next(l for l in LV if l['mip'] == 5)
graz = mipd(6) * math.cos(math.radians(80)); shippx = 2310.8 * fp / (graz * 100.0)
L = ['# ART-K01-01 顶部前段 T1 材质连续性候选 · candidate-top-fore-p0（Claude，MAIN419）', '',
     'R1 候选，只做这一次。只改主船壳 part_02484 的 700 个面的材质槽和 UV0，其它都不动。没有新贴图，没有渲染。', '',
     '## 结论', '',
     '- **范围**：源面 6997–7696，即基底三角 6007–6706，共 700 面，与 MAIN419 契约的面表逐项相同。',
     '- **改动**：这 700 面从 mat_0239 改到已有的 mat_k01port（第 4 槽，索引 3），并换成一个新的 UV0 平面岛。',
     '- **基底**：MAIN417 候选 FBX（`%s…`），它还在等实拍，没有安装。它的 598 面仍在第 5 槽，UV0 原样保留。没有从旧的 4 槽左舷 FBX 重建。' % PR['base']['sha256'][:8],
     '- **候选文件**：`fbx/part_02484.fbx`，SHA `%s…`，%s 字节，%s 个三角，5 个槽的名称和顺序不变。' % (fs[:8], n(os.path.getsize(FBX)), n(BL['fbx']['triangles'])),
     '- **没有新增**：贴图 0、槽 0、材质实例 0。包内没有贴图或图片，两张现装贴图只按路径和 SHA 引用。',
     '- **文件里只有 3 条记录与基底不同**：材质下标、UV0 坐标表、UV0 下标。其余记录逐字节相同。',
     '- **预期**：顶面的色相和粗糙度与两侧壳漆连续。它不增加结构、法线贴图或局部烘焙 AO，也不修折面。同机位整船实拍看不出明确收益就关闭 R1，不追加 2K、污渍、刻缝或扩大范围。',
     '- **检查**：只读 CPU 报告 %d 项全部通过（`data/cpu-report.json`）；Blender 自带的 FBX 导入器作为第二读取器，结论相同（`data/blender-import.json`）。' % REP['total'], '',
     '## 槽位与复用', '',
     '| 索引 | 槽 | 绑定 | 三角数（基底 → 候选） | 说明 |', '|---|---|---|---|---|']
for b in REPL['slotBindings']:
    L.append('| %d | %s | `%s` | %s → %s | %s |' % (b['index'], b['slot'], b['material'], n(b['trianglesBase']), n(b['trianglesCandidate']),
             {'unchanged': '不变', 'gives the 700 faces': '减少 700 面', 'takes the 700 faces': '增加 700 面'}[b['note']] + ('；MAIN417 候选，未安装' if b['index'] == 4 else '')))
L += ['', '- **复用的材质实例**：`%s`，父材质 `%s`。' % (M['materialInstance'], M['parent']), '- **复用的贴图**（不复制进本包）：']
for t in M['reuseTextures']: L.append('  - `%s`，源文件 `%s`，SHA `%s…`' % (t['asset'], t['sourcePath'], t['sha256'][:8]))
L += ['- 机器可读的同一份内容在 `data/reuse.json` 和 `data/replacement.json`。', '',
      '## UV0 差分', '',
      '- **一个平面岛，一个比例**：%.4f px/cm，%s 个顶点。' % (s, n(ISL['vertices'])),
      '- **投影平面**：垂直于这 700 面按面积加权的平均外法线，UE 坐标 (%.3f, %.3f, %.3f)。各面相对这个平面的倾斜余弦不低于 %.3f，所以面与面之间的纹素密度几乎相同。' % (ISL['normalUe'][0], ISL['normalUe'][1], ISL['normalUe'][2], ISL['faceTiltToPlane']['minCos']),
      '- **方向**：U（页面向右）是右舷方向，UE (%.3f, %.3f, %.3f)；V（FBX 的 v，页面向上）是船头方向，UE (%.3f, %.3f, %.3f)。%s。U × V 等于外法线，没有镜像的面。' % (
          ISL['uAxisUe'][0], ISL['uAxisUe'][1], ISL['uAxisUe'][2], ISL['vAxisUe'][0], ISL['vAxisUe'][1], ISL['vAxisUe'][2], '转了 90°' if ISL['quarterTurn'] else '没有转 90°'),
      '- **大小**：%.0f × %.0f cm，落在页面上是 %.2f × %.2f px。' % (ISL['sizeCm'][0], ISL['sizeCm'][1], ISL['sizePx'][0], ISL['sizePx'][1]),
      '- **落区**（2K 左舷页，原点在左上，x 向右，y 向下）：x %.2f–%.2f，y %.2f–%.2f。' % (ISL['pagePixelBox'][0], ISL['pagePixelBox'][2], ISL['pagePixelBox'][1], ISL['pagePixelBox'][3]),
      '  - 契约允许的区域是 x %d–%d、y %d–%d。岛离它的四边：左右各 %.2f px，上下各 %.2f px。' % (M['uv0']['usablePixelEdges']['x'][0], M['uv0']['usablePixelEdges']['x'][1], M['uv0']['usablePixelEdges']['y'][0], M['uv0']['usablePixelEdges']['y'][1], mt['left'], mt['top']),
      '  - 离壳漆干净矩形的四边：左右各 %.2f px，上下各 %.2f px，满足至少 8 px。上下多留的 %.1f px 是为了让 float32 坐标严格落在契约边界以内。' % (mc['left'], mc['top'], ISL['guardPx']),
      '- **UV 条目**：基底的 %s 条原位保留、数值不变，新坐标追加 %s 条，只有这 700 面的 %s 个角点改指新条目。' % (n(DL['uv0']['entriesInBase']), n(DL['uv0']['entriesAdded']), n(DL['uv0']['changedCorners'])),
      '- **逐项数据**：`data/delta.json` 有每个新顶点的 UV、页面像素和 UE 坐标，以及每个角点的旧条目、旧值和新条目。`data/face-map.json` 是面表。', '',
      '## 未改部分的证据', '',
      '都在 `data/cpu-report.json`，要点：', '',
      '- **逐记录对比基底**：记录树相同，只有 3 条属性的字节不同。',
      '- **几何数组与基底字节相同**：顶点、多边形、边、法线及其下标、两层切线、两层副切线、UV1 及其下标，共 11 个。',
      '- **其它记录**：文件头、设置、定义、连接、模型和 5 条材质记录逐字节相同。',
      '- **未选的角点**：18,837 个角点的 UV0 逐值不变，全部 20,937 个角点的 UV1 不变。',
      '- **保护集合逐组核对**：左舷已装区 1,110、右舷门前 598（仍在第 5 槽）、mat_0241 272、门梯 118、待工程 97、顶部后段 398、尾端 888、门后可见 435，材质下标、UV0 数值和下标都没变。',
      '- **对照现装的 4 槽船壳**：顶点、角点次序和法线相同，材质下标只在待验的 598 面和这 700 面上不同。左舷成果没有被回退。',
      '- **岛本身**：700 个三角连成一个岛，内部没有 UV 接缝；是一次平面投影、一个比例；没有镜像，没有重叠。', '',
      '## 备用：实际 UV 落区与缩小采样', '',
      'UV 取自候选 FBX 本身。岛内用每像素 8×8 的点、全部顶点和全部边去覆盖，在基础级和 box mip 1–6 上分别统计。容差是 BaseColor 与 (154, 164, 159) 相差不超过 2、AO 不低于 240、粗糙度与 120 相差不超过 10、金属度为 0（都按 255 计）。', '',
      '| mip | 单个纹素 | 双线性读到的纹素 | 其中伸出干净矩形的 | 岛内各点的取值 | 越限的点 |', '|---|---|---|---|---|---|']
for l in LV:
    v = l['valuesAtPoints']; bcd = l['spill']['maxBaseColourDiffAtPoints']
    L.append('| %d | %d px | %s | %s | BaseColor 最大差 %.2f，AO %.1f–%.1f，粗糙度 %.1f–%.1f | %s |' % (l['mip'], l['texelPagePx'], n(l['texelsReadByBilinear']), n(l['readTexelsReachingOutsideCleanRectangle']), bcd, v['ao'][0], v['ao'][1], v['rough'][0], v['rough'][1],
             ('%s / %s' % (n(l['spill']['pointsOutOfTolerance']), n(l['spill']['points']))) if l['spill']['pointsOutOfTolerance'] else '0'))
L += ['', '- **整个岛都在契约区域内**，基础级读到的纹素没有一个伸出干净矩形。',
      '- **mip %d–%d 没有串色**：岛内所有点的取值都在容差内。' % (min(clean), max(clean)),
      '- **mip 5 有 %d 个被读到的纹素本身越限**（AO 最低 %.1f），但它们的权重小，双线性之后各点的值仍在容差内。' % (l5['spill']['readTexelsOutOfTolerance'], l5['valuesOfReadTexels']['ao'][0])]
if spill:
    L += ['- **mip %s 有串色，如实记录**：%s 个点里有 %s 个越限，BaseColor 最大差 %.2f，AO 最低 %.1f。' % ('、'.join(str(x) for x in spill), n(l6['spill']['points']), n(l6['spill']['pointsOutOfTolerance']), l6['spill']['maxBaseColourDiffAtPoints'], l6['spill']['minAoAtPoints']),
          '  - mip 6 的一个纹素是 64 px，比岛还大，一定会混进矩形外的内容。',
          '  - 按 1080p、fov 76° 估算，正对时到 mip 6 约在 %.1f km；贴着面看（80°）且不开各向异性过滤时约 %.1f km，那时整船长约 %d 像素。' % (mipd(6) / 1000.0, graz / 1000.0, round(shippx))]
L += ['- **这不能证明什么**：这是在 PNG 页面上做的 box 平均算术，不是 Unreal 烘焙后的 mip、块压缩、流送或各向异性过滤的验证，以工程实拍为准。',
      '- 完整数字在 `data/uv-footprint.json`。', '',
      '## 限制，请工程留意', '',
      '1. **切线是旧的**：契约要求切线和副切线不变，所以两层都是基底的字节。这 700 面的 UVMap 切线仍对应原来逐面的 UV0：与新 UV0 的切线方向中位相差 %.0f°，%.1f%% 的角点超过 30°。母材质没有法线输入，画面不受影响。以后要接法线贴图或各向异性，先重算这些面的切线。' % (st['medianDeg'], 100 * st['shareOver30Deg']),
      '2. **只有色相和粗糙度的连续**：落区是常量值，没有局部烘焙 AO，没有结构细节。脊轨下面的接触阴影交给引擎光照。',
      '3. **基底还没安装**：本候选叠在 MAIN417 候选之上。按契约，MAIN417 自己的实拍通过、本候选也通过后才能接入。如果 MAIN417 被否决，由工程另给明确的基底，作者不会自行丢弃那 598 面。',
      '4. **仍在的接缝**：与舱顶模块带 mat_0241、门顶待工程的 97 面、驾驶舱外皮相接的边，对侧保持原材质，分色还在。这些都没有放行。',
      '5. **只做了 CPU 核对**：没有 Unreal 导入，没有实拍，没有安装。', '',
      '## 接入', '',
      '- 用本 FBX 替换 MAIN417 候选的 Hull_Main 网格。5 个槽的绑定与 MAIN417 候选相同，不需要任何新资产。',
      '- 导入方式与 MAIN417 相同（法线和切线取自文件）。原点、变换、单位和轴向是基底的字节。',
      '- 回退：保留基底即可，基底路径和 SHA 在 `data/replacement.json`。', '',
      '## 可重现', '',
      '- `source/k8_build.py` 是确定性的：同样的输入重跑一遍，FBX 和差分文件逐字节相同。',
      '- `source/k8_check.py` 只需要本包、包内脚本和契约点名的冻结文件，不依赖工作目录缓存。在冻结包上用 `--no-write` 直接跑，打包时已经这样跑过一遍。',
      '- 用法写在每个脚本的开头。', '',
      '## 包内容', '',
      '- `fbx/part_02484.fbx`：候选网格。',
      '- `data/face-map.json`：面表（源面号、基底三角号、改前槽、改后槽、角色）和契约、基底、面表的 SHA。',
      '- `data/delta.json`：材质与 UV0 的精确差分，岛的方向和数值。',
      '- `data/cpu-report.json`：只读 CPU 报告。',
      '- `data/uv-footprint.json`：备用项，UV 落区与缩小采样。',
      '- `data/blender-import.json`：第二读取器的结果。',
      '- `data/reuse.json`、`data/replacement.json`：复用引用和槽位绑定。',
      '- `data/build-log.json`：构建记录。',
      '- `source/`：k8_build、k8_uvfoot、k8_check、k8_verify、k8_package、k8_params.json，以及原样沿用的 k1_fbx 和 k6_fbxio。',
      '- `manifest.json`、`SHA256SUMS.txt`。',
      '- 验证状态：`unrealVerified`、`gpuVerified`、`installed` 都是 false。', '']
open(os.path.join(PKG, 'README.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L))
# ---------------------------------------------------------------- the check, run from the package itself
r = subprocess.run([sys.executable, '-B', '-X', 'utf8', os.path.join(PKG, 'source', 'k8_check.py'), G, PKG, '--no-write'], capture_output=True, text=True, encoding='utf-8', errors='replace')
last = [l for l in r.stdout.splitlines() if l.startswith('K8_CHECK')]; assert r.returncode == 0 and last and last[-1] == 'K8_CHECK %d of %d' % (REP['total'], REP['total']), ('check from the package failed', r.stdout[-600:], r.stderr[-600:])
assert not any(f.endswith('.pyc') for d, _, fs_ in os.walk(PKG) for f in fs_) and not os.path.isdir(os.path.join(PKG, 'source', '__pycache__'))
files = sorted(os.path.relpath(os.path.join(d, f), PKG).replace(os.sep, '/') for d, _, fs_ in os.walk(PKG) for f in fs_)
MAN = {'task': PR['task'], 'package': 'candidate-top-fore-p0', 'author': 'Claude', 'attempt': '1 of %d' % CON['acceptance']['attempts'], 'mode': 'R1: material index and UV0 of 700 faces, reuse only',
       'dispatch': {'artRequestsTopSection': top.split('\n', 1)[0], 'artRequests': ent('Starship-Unreal-Lab/Docs/ArtRequests.md'), 'prompt': ent('Starship-Unreal-Lab/Automation/Evidence/Exterior419/claude-prompt.txt'),
                    'contract': ent(PR['contract']['path']), 'prepReview': ent('Starship-Unreal-Lab/Docs/ArtContracts/ART-K01-01-hull-continuity-main419-review.json')},
       'candidate': {'path': 'fbx/%s.fbx' % PID, 'sha256': fs, 'bytes': os.path.getsize(FBX), 'triangles': BL['fbx']['triangles'], 'slots': BL['fbx']['slots'], 'slotCounts': SC},
       'base': {'path': PR['base']['fbx'], 'sha256': PR['base']['sha256'], 'status': CON['baseFbx']['status']},
       'selection': {'faces': DL['material']['changedTriangles'], 'sourceFaceRange': BL['selection']['sourceFaceRange'], 'baseTriangleRange': BL['selection']['baseTriangleRange'], 'mappingSha256': PR['scope']['mappingSha256'],
                     'from': DL['material']['from'], 'to': DL['material']['to']},
       'island': {k: ISL[k] for k in ('scalePxPerCm', 'sizeCm', 'sizePx', 'pagePixelBox', 'quarterTurn', 'orientation', 'marginToContractEdgesPx', 'marginToCleanRectanglePx')},
       'newResources': {'textures': 0, 'slots': 0, 'materialInstances': 0, 'imagesInPackage': 0},
       'checks': {'cpuReport': '%d of %d' % (REP['passed'], REP['total']), 'rerunFromThisPackage': last[-1], 'secondReader': BI['importer'] + ': passed',
                  'uvFootprint': {'cleanMips': clean, 'mipsWithSpill': spill}},
       'flags': {'unrealVerified': False, 'gpuVerified': False, 'installed': False, 'frozenPackagesModified': False, 'personalSaveAccessed': False, 'gpuUsed': False, 'renders': 0, 'images': 0},
       'stop': CON['acceptance']['stop'], 'integration': CON['integration'],
       'files': [{'path': f, 'bytes': os.path.getsize(os.path.join(PKG, f.replace('/', os.sep))), 'sha256': sha(os.path.join(PKG, f.replace('/', os.sep)))} for f in files]}
json.dump(MAN, open(os.path.join(PKG, 'manifest.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
files = sorted(os.path.relpath(os.path.join(d, f), PKG).replace(os.sep, '/') for d, _, fs_ in os.walk(PKG) for f in fs_)
open(os.path.join(PKG, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(PKG, f.replace('/', os.sep))), f) for f in files))
print('K8_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')), '|', last[-1], 'from the package')
for f in files: print('  %9d  %s' % (os.path.getsize(os.path.join(PKG, f.replace('/', os.sep))), f))
