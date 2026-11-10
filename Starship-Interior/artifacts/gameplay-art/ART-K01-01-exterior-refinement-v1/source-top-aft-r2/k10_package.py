# ART-K01-01 top aft R2 (Claude, MAIN422): freeze the candidate package. Copies the FBX, the two textures, the one preview pair and the data from
# the work folder, the scripts from this folder, writes binding.json, README.md (limitations first), manifest.json and SHA256SUMS.txt.
# The AO bake image and the mask frame are work files and are not shipped. Refuses to overwrite, refuses when the top MAIN section or the
# contract changed, when a report is missing, failed or belongs to another FBX, and re-runs k10_check from the package's own source folder
# (--no-write) before the SHA list is written.
# Usage: python k10_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil, subprocess
G, OUT, PKG = sys.argv[1:4]; SRC = os.path.dirname(os.path.abspath(__file__))
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jl(p): return json.load(open(p, encoding='utf-8'))
def ent(rel, what=None): e = {'path': rel, 'sha256': sha(gp(rel))}; e.update({'what': what} if what else {}); return e
def n(x): return format(int(x), ',')
PR = jl(os.path.join(SRC, 'k10_params.json')); PID = PR['part']; req = open(gp('Starship-Unreal-Lab/Docs/ArtRequests.md'), encoding='utf-8').read(); i = req.index('## MAIN'); top = req[i:req.index('## MAIN', i + 1)]
assert top.startswith('## MAIN422') and 'top-aft-r2-main422' in top and 'R2' in top and 'a98728f4' in top, 'the top MAIN section changed: read it again before freezing\n' + top[:200]
CON = jl(gp(PR['contract']['path'])); assert sha(gp(PR['contract']['path'])) == PR['contract']['sha256'], 'the contract changed'; AC = CON['allowedChanges']
assert os.path.normcase(os.path.abspath(PKG)) == os.path.normcase(os.path.abspath(CON['outputDirectory'])), 'output folder is not the contract one'
FBX = os.path.join(OUT, 'fbx', PID + '.fbx'); fs = sha(FBX); DATA = ['face-map.json', 'uv-islands.json', 'candidate.json', 'build-log.json', 'bake-log.json', 'textures-log.json', 'preview.json', 'blender-import.json', 'cpu-report.json']
D = {f: jl(os.path.join(OUT, 'data', f)) for f in DATA}; REP, BI, BL, PV, TL, UI, BK = D['cpu-report.json'], D['blender-import.json'], D['build-log.json'], D['preview.json'], D['textures-log.json'], D['uv-islands.json'], D['bake-log.json']
assert REP['passed'] == REP['total'] >= 22 and REP['candidate']['sha256'] == fs == BI['candidateSha256'] == BL['fbx']['sha256'] == PV['candidateFbxSha256'] and BI['passed'], 'a report is missing, failed or is for another FBX'
assert os.path.getmtime(os.path.join(OUT, 'data', 'cpu-report.json')) >= max(os.path.getmtime(os.path.join(OUT, 'textures', t['name'])) for t in AC['newTextures']), 're-run k10_check after the textures changed'
assert not os.path.exists(PKG), 'package exists: ' + PKG
FINAL = PKG; PKG = FINAL + '.building'                                                               # built beside the final name and renamed at the end: a failed run leaves no half package
if os.path.isdir(PKG): shutil.rmtree(PKG)
SRCF =['k1_fbx.py', 'k1_mat.py', 'k6_fbxio.py', 'k10_params.json', 'k10_look.json', 'k10_views.json', 'k10_build.py', 'k10_bake.py', 'k10_tex.py', 'k10_scene.py', 'k10_pstat.py', 'k10_verify.py', 'k10_check.py', 'k10_package.py']
for d in ('fbx', 'textures', 'data', 'source', os.path.join('renders', 'cpu-720')): os.makedirs(os.path.join(PKG, d))
shutil.copyfile(FBX, os.path.join(PKG, 'fbx', PID + '.fbx'))
for t in AC['newTextures']: shutil.copyfile(os.path.join(OUT, 'textures', t['name']), os.path.join(PKG, 'textures', t['name']))
for f in ('rear_before.png', 'rear_after.png'): shutil.copyfile(os.path.join(OUT, 'renders', 'cpu-720', f), os.path.join(PKG, 'renders', 'cpu-720', f))
for f in DATA: shutil.copyfile(os.path.join(OUT, 'data', f), os.path.join(PKG, 'data', f))
for f in SRCF: shutil.copyfile(os.path.join(SRC, f), os.path.join(PKG, 'source', f))
SC = BL['fbx']['slotCounts']; EB = CON['engineBindings']; MAT = PR['material']; TS = REP['textures']; RO = BL['roles']; PADD = next(c for c in REP['checks'] if c['check'].startswith('atlas padding'))['detail']
BIND_OLD = ['/Game/Wayfarer/Materials/Instances/MI_mat_0237', '/Game/Wayfarer/Materials/Instances/MI_mat_0239', '/Game/Wayfarer/Materials/Instances/MI_mat_0241', '/Game/Exterior408/Materials/MI_K01Port', '/Game/Exterior417/Materials/MI_K01StarboardHullFore']
BIND = {'part': PID, 'name': 'Hull_Main', 'fbx': 'fbx/%s.fbx' % PID, 'sha256': fs, 'builtOn': {'path': PR['base']['fbx'], 'sha256': PR['base']['sha256'], 'what': PR['base']['what']},
        'slots': [{'index': k, 'slot': s, 'material': (BIND_OLD[k] if k < 5 else MAT['instance'] + ' (new, to be created by engineering)'), 'trianglesBase': SC['base'].get(s, 0), 'trianglesCandidate': SC['candidate'][s],
                   'change': 'unchanged' if SC['base'].get(s) == SC['candidate'][s] else ('new slot: takes the 398 faces' if k == 5 else 'gives the 398 faces')} for k, s in enumerate(PR['slots'])],
        'newMaterialInstance': {'name': MAT['instance'], 'parent': MAT['parent'], 'textureParameters': {'BaseColor': 'textures/' + MAT['bc'], 'ORM': 'textures/' + MAT['orm']}, 'scalars': EB['scalars'],
                                'engineTextureNames': EB['textureParameters'], 'normalMap': False, 'emissive': False, 'opacity': False},
        'textures': [{'file': 'textures/' + MAT['bc'], 'sha256': sha(os.path.join(PKG, 'textures', MAT['bc'])), 'size': [1024, 1024], 'colourSpace': 'sRGB', 'ue': 'sRGB on, TC_Default'},
                     {'file': 'textures/' + MAT['orm'], 'sha256': sha(os.path.join(PKG, 'textures', MAT['orm'])), 'size': [1024, 1024], 'colourSpace': 'linear', 'channels': 'R AO / G roughness / B metallic', 'ue': 'sRGB off, TC_Masks'}],
        'fbxChanges': {'propertiesThatDiffer': ['LayerElementMaterial Materials', "LayerElementUV 'UVMap' UV", "LayerElementUV 'UVMap' UVIndex", 'Definitions Count', 'Definitions ObjectType Material Count'],
                       'recordsAdded': ['one Material record (%s)' % PR['newSlot'], 'one connection of it to the model'], 'everythingElse': 'base bytes'},
        'changedFaces': {'count': BL['selection']['faces'], 'list': 'data/face-map.json', 'uv0Corners': 3 * BL['selection']['faces'], 'uv0EntriesAdded': BL['fbx']['uvEntries']['added']},
        'roles': RO['byRole'], 'zones': PR['zones']['boxes'], 'installed': False, 'gpuVerified': False, 'unrealVerified': False}
json.dump(BIND, open(os.path.join(PKG, 'data', 'binding.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
# ---------------------------------------------------------------- README (limitations first)
st = REP['notes']['staleTangents']; RD = REP['readability']; LV = RD['levels']; BD = REP['boundary']; ins = PV['insideNewSlot']; small = [w for w in BD['originalPaintBesideTheSelection'] if w['faces'] < 100]
RN = {'hullPaint': '壳漆', 'coat': '涂层', 'structure': '承接结构'}; ZNAME = {'radiator tray': '散热器托盘', 'centre ramp': '中段斜坡'}
GN = {'protectedModule0241': '舱顶模块带 mat_0241', 'stern': '尾端', 'occupiedPort': '左舷已装区', 'starboardAftVisible': '门后右舷（可见部分）', 'starboardAftHidden': '门后右舷（看不到的部分）'}
AC_ = {'K01 hull paint page (same palette)': '左舷壳漆页，同一套色值', 'original shared material (no page)': '原共享材质', 'corner contact only': '只在角点相接'}
area_all = sum(v['areaM2'] for v in RO['byRole'].values()); scr = RD['screen']
L = ['# ART-K01-01 顶部后段 R2 漆面贴图样段 · candidate-top-aft-r2（Claude，MAIN422）', '',
     '同一块顶部后段（398 面）的一套完整漆面贴图。只此一次候选。只改这 398 面的 UV0 和材质索引，追加一个私有槽和两张 1K 贴图；几何、轮廓、法线、切线、UV1 和其它面都不动。', '',
     '## 限制（先看）', '',
     '1. **没有实拍**。本包只做了 CPU 核对和一组 CPU 预览。预览没有机库和现装灯光，只能说明漆面在哪里变了，不能说明引擎里好不好看。是否算正常整船视距的改善，由工程两档实拍判断；看不出就关闭，不再调。',
     '2. **它不处理三角感**。屋面的折面明暗来自几何和着色。几何和法线一个都没动，这套贴图不会让它消失，也没有借机重算法线。',
     '3. **可见变化集中在中段**。两翼、最陡的尾缘带和紧贴模块带的那一条仍是壳漆，色值与已关闭的 R1 相同，所以这些地方看上去和 R1 一样。新的层次来自中段斜坡的涂层带和散热器下面的托盘。',
     '4. **托盘大部分被散热器盖住**，露出来的只是四周一圈。',
     '5. **接界处的分色还在**。与尾端、门后右舷、模块带相接的边，对侧没有放行，仍是原材质。本候选在这些边上用的是壳漆，没有把深色带到边界。',
     '6. **AO 只写在 ORM.R**，没有乘进底色。引擎里它有多明显取决于母材质和光照；CPU 预览里是光线追踪的真实遮挡，没有再乘这张 AO。',
     '7. **切线是旧的**。契约要求切线不变，这 398 面的切线仍对应原来逐面的 UV0（与新 UV0 的切线方向中位相差 %.0f°）。本包没有法线贴图，也不允许有，所以没有东西读它。' % st['medianDeg'],
     '8. **UV 在 V 方向是翻转的**，和已装的右舷门前页是同一个做法。平涂的漆面不受影响。',
     '9. **没有用第二次试做**。契约允许内部最多两次；另外两种分法一种会把深色涂到边界面上，一种会在尾端自己的白框处多出一条 4–5 像素的细亮线，所以没有采用，也没有为此再渲染。', '',
     '## 设计', '',
     '顶部后段是一块规整的尾坡：甲板、三段逐级变陡的斜面，被两条纵向折线分成中段和两翼，散热器压在甲板中段上。漆面按这些已有的折线分区，每一条分色线都落在网格本来就有的折线上（最小折角 %.1f°），没有画不存在的螺栓、通风口、接缝或投影，也没有脏污和划痕。' % RO['roleBoundaries']['smallestFoldDeg'], '',
     '| 区域 | 角色 | 面数 | 面积 | 底色（sRGB） | 粗糙度 | 依据 |', '|---|---|---|---|---|---|---|']
for r, why, where in (('hullPaint', '与左舷壳漆同值；所有边界面都在这里，接界安静', '两翼、最陡的尾缘带、靠模块带的一条'), ('coat', '动力肩和发动机罩已经在用的涂层；夹在托盘和尾缘带之间', '中段斜坡两片（x −1110…−1020，|y| ≤ 120）'),
                      ('structure', '散热器坐落的设备托盘；机组占位 x −1005…−870、|y| ≤ 100', '散热器下的甲板（x −1020…−860，|y| ≤ 120）')):
    t = TS[r]; L.append('| %s | %s | %d | %.2f m² | (%d, %d, %d) | %.2f | %s |' % (where, RN[r], RO['byRole'][r]['faces'], RO['byRole'][r]['areaM2'], t['bcMedian8'][0], t['bcMedian8'][1], t['bcMedian8'][2], t['roughMedian8'] / 255.0, why))
L += ['', '- **色值来源**：`source/k10_look.json` 与左舷包的 `k2_look.json` 逐字节相同，三个角色都是已安装的那套色值，没有新调色。',
      '- **壳漆占 %.0f%% 的面积**，样段整体仍是灰白工业船的样子；没有靠整体压暗或金属高光来制造对比，金属度全为 0。' % (100 * RO['byRole']['hullPaint']['areaM2'] / area_all),
      '- **粗糙度层次有物理原因**：三种涂层各自的粗糙度（%.2f / %.2f / %.2f），加上各自 ±0.03、约 1 m 尺度的缓变。' % (TS['hullPaint']['roughMedian8'] / 255.0, TS['coat']['roughMedian8'] / 255.0, TS['structure']['roughMedian8'] / 255.0),
      '- **底色干净**：每个角色的底色 p5–p95 只差 %.0f / 255，没有细碎噪点。' % max(TS[r]['bcSpreadP5P95'] for r in TS),
      '- **AO**：用整船作遮挡体烘焙（散热器、散热肋、动力肩、发动机罩都在内），%d 次采样、距离 %.1f m。托盘区中位 %d、最低 %d；壳漆区有 %.1f%% 的纹素低于 200。' % (BK['samples'], BK['distanceM'], TS['structure']['aoMedian8'], TS['structure']['aoMin8'], 100 * TS['hullPaint']['aoShareBelow200']), '',
      '## 绑定与改动表', '',
      '| 索引 | 槽 | 绑定 | 三角数（基底 → 候选） | 说明 |', '|---|---|---|---|---|']
for b in BIND['slots']:
    L.append('| %d | %s | `%s` | %s → %s | %s |' % (b['index'], b['slot'], b['material'].split(' (')[0], n(b['trianglesBase']), n(b['trianglesCandidate']),
             {'unchanged': '不变', 'gives the 398 faces': '减少 398 面', 'new slot: takes the 398 faces': '新增槽，需工程新建实例'}[b['change']]))
L += ['', '- **新材质实例**：`%s`，父材质 `%s`。贴图参数 BaseColor = `%s`，ORM = `%s`；标量 MetallicScale %.1f、RoughnessScale %.1f。没有法线、发光或透明贴图。' % (
          MAT['instance'], MAT['parent'], EB['textureParameters']['BaseColor'], EB['textureParameters']['ORM'], EB['scalars']['MetallicScale'], EB['scalars']['RoughnessScale']),
      '- **贴图**：`textures/%s`（sRGB，TC_Default）和 `textures/%s`（线性，TC_Masks；R 为 AO，G 为粗糙度，B 为金属度），都是 1024×1024。' % (MAT['bc'], MAT['orm']),
      '- **候选文件**：`fbx/part_02484.fbx`，SHA `%s…`，%s 字节，%s 个三角。' % (fs[:8], n(os.path.getsize(FBX)), n(BL['fbx']['triangles'])),
      '- **基底**：已装的右舷 Hull_Main（`%s…`）。不含已关闭的 T1 和 T2 R1，核对过两者的 FBX：没有一个角点带着它们的坐标。' % PR['base']['sha256'][:8],
      '- **FBX 里的改动**：与基底相比只有 5 条属性不同（材质下标、UV0 坐标表、UV0 下标、两个对象计数），另加 1 条材质记录和 1 条它到模型的连接。其余记录逐字节相同。',
      '- **改动的面**：398 面，1,194 个角点改指新追加的 %s 条 UV0 条目；基底的 %s 条原位保留。面表在 `data/face-map.json`（源面号、基底三角号、改前槽、改后槽、角色、分区、所在岛）。' % (n(BL['fbx']['uvEntries']['added']), n(BL['fbx']['uvEntries']['base'])),
      '- 机器可读的同一份内容在 `data/binding.json`。', '',
      '## UV 与贴图页', '',
      '- **图集**：%d 个岛，全图一个比例 %.3f px/cm（%.2f–%.2f px²/cm²），页面占用 %.0f%%。' % (len(UI['charts']), UI['scalePxPerCm'], BL['atlas']['texelDensityPx2PerCm2']['min'], BL['atlas']['texelDensityPx2PerCm2']['max'], 100 * TL['islandShare']),
      '- **留边**：两个岛相距 %d px，离页边 %d px，每个岛至少有 8 px 的自有留边。岛外先就近扩 %d px，再用金字塔方式填满整页。' % (min(PADD['gapBetweenIslandsPx'].values()), PADD['islandToPageEdgePx'], PR['atlas']['dilatePx']),
      '- **展开方式**：按面朝向分片做平面投影。涂层带跨在两个岛上（上片在甲板岛，下片在陡坡岛），两侧是同一个角色，颜色连续。', '',
      '## 未改部分的证据', '',
      '都在 `data/cpu-report.json`，%d 项全部通过。要点：' % REP['total'], '',
      '- **几何数组与基底字节相同**：顶点、多边形、边、法线及其下标、两层切线、两层副切线、UV1 及其下标，共 11 个。文件头、设置和模型记录逐字节相同。',
      '- **未选的角点**：19,743 个角点的 UV0 数值和下标都不变，全部 20,937 个角点的 UV1 不变。',
      '- **其余各组逐组核对**：左舷已装区 1,110、右舷门前 598（仍在第 5 槽）、顶部前段 700（基线，仍在 mat_0239）、mat_0241 272、门梯 118、待工程 97、尾端 888、门后右舷 435 + 963、底面 1,235、其余小面 165，都没变。加上本次 398 面正好是全部 6,979 个三角。',
      '- **对照 4 槽左舷船壳**：顶点、角点次序和法线相同，材质下标只在右舷 598 面和这 398 面上不同。',
      '- **第二读取器**：Blender 自带的 FBX 导入器分别导入基底和候选，结论相同（`data/blender-import.json`）。', '',
      '## 备用：接界过渡、缩小后的可读性、未选面保护', '',
      '没有重扫整船，旧的几何、碰撞和来源报告直接引用。', '',
      '### 接界过渡', '',
      '| 对侧 | 共用边长 | 对侧现在的材质 | 我这一侧 |', '|---|---|---|---|']
for b in BD['borders']:
    L.append('| %s | %s cm | %s | %s |' % (GN.get(b['neighbour'], b['neighbour']), n(b['lengthCm']), AC_.get(b['across'], b['across']), '、'.join(RN[r] for r in b['myRolesAtThisBorder'])))
pb_ = next(b for b in BD['borders'] if b['neighbour'] == 'occupiedPort'); mv, nv = pb_['myPageValuesAtTheBorder'], pb_['neighbourPageValuesAtTheBorder']
L += ['', '- 接界长度与冻结的准备表一致，没有开口边，邻面一个也没改。所有边界上我这一侧都是壳漆。',
      '- **与左舷已装区**：两页在共用边上取值相同。我这页底色 (%d, %d, %d)、粗糙度 %d–%d、AO %d–%d；左舷页底色 (%d, %d, %d)、粗糙度 %d–%d、AO %d–%d。' % (
          mv['baseColour8'][0][0], mv['baseColour8'][0][1], mv['baseColour8'][0][2], mv['rough8'][0], mv['rough8'][1], mv['ao8'][0], mv['ao8'][1], nv['baseColour8'][0][0], nv['baseColour8'][0][1], nv['baseColour8'][0][2], nv['rough8'][0], nv['rough8'][1], nv['ao8'][0], nv['ao8'][1]),
      '- **与原材质相接的三条边**：对侧是共享的原壳漆，和壳漆页有轻微色差，这与 R1 时相同，分色还在。',
      '- **没有新增的孤立露白**：选区旁仍是原壳漆的面，没有哪一组被 K01 漆围住。']
for w in small: L.append('  - 尾端左后角有 %d 个原壳漆小面（共 %.0f cm²）贴着选区 %.0f cm。它们属于尾端，没有放行，保持原色。' % (w['faces'], w['areaCm2'], w['borderToSelectionCm']))
m3 = next(l for l in LV if l['mip'] == 3); ck_r = next(c for c in REP['checks'] if c['check'].startswith('downsampled readability'))['detail']
L += ['', '### 缩小后的可读性', '',
      '- **机位用到的 mip**：尾部机位正对时，1080p 下一个屏幕像素约对应 %.1f 个页面像素（mip %.1f），720p 约 %.1f 个（mip %.1f）；斜看时更高。所以实际用到的是 mip 1–3。' % (
          scr['1080']['pagePxPerScreenPxWhenFacing'], scr['1080']['mipWhenFacing'], scr['720']['pagePxPerScreenPxWhenFacing'], scr['720']['mipWhenFacing']),
      '- **对比保留**：到 mip 3，涂层与壳漆的底色差保留 %.0f%%；各角色的平均底色漂移不超过 %.1f / 255，没有从留边或另一个岛串色。' % (100 * ck_r['contrastKeptAtMip3'], max(ck_r['roleMeanDrift8ByMip'][k] for k in ('1', '2', '3'))),
      '- **分色线**：mip 3 的一个纹素约 %.1f cm，分色线在这一级会软化约一个纹素，是 mip 的正常行为。' % m3['texelCm'],
      '- **不会出摩尔纹**：页上只有平涂的色块和缓变，没有重复图案或细线。',
      '- mip 4、5 的平均漂移是 %.1f 和 %.1f / 255，那时整船在画面里已经很小。' % (ck_r['roleMeanDrift8ByMip']['4'], ck_r['roleMeanDrift8ByMip']['5']),
      '- 这些是 PNG 页面上的 box 平均算术，不是引擎烘焙后的 mip 或各向异性过滤的验证。', '',
      '## 作者预览（CPU，不是实拍）', '',
      '- `renders/cpu-720/rear_before.png` 和 `rear_after.png`：1280×720，契约里的尾部机位。前者是已装的 MAIN421 状态，后者只换了本候选的 Hull_Main。同机位、同灯光、同曝光。',
      '- 只有船，没有机库和现装灯光；两盏固定的太阳灯，船尾在背光面，对比比实机弱。',
      '- 这块面在画面里占 %s 像素。其中平均变化 %.1f / 255，%.0f%% 的像素变化超过 12 / 255。面外的像素平均只差 %.3f / 255（渲染噪声和反弹光）。' % (n(PV['newSlotPixels']), ins['meanAbsDiff8bit'], 100 * ins['shareOver12'], PV['outsideNewSlot']['meanAbsDiff8bit']),
      '- 两张图共渲染 %.0f 秒，CPU，4 线程预算内。' % PV['totalSecondsOfTheTwoJobs'], '',
      '## 可重现', '',
      '- 构建、AO 烘焙和贴图合成各重跑过一遍，FBX、AO 图和两张贴图都逐字节相同。',
      '- `source/k10_check.py` 只需要本包、包内脚本和契约点名的冻结文件，不依赖工作目录缓存。在冻结包上用 `--no-write` 直接跑，打包时已经这样跑过一遍。',
      '- 重做贴图需要先跑 `k10_bake.py`（AO 图是工作文件，没有随包）。用法写在每个脚本开头。', '',
      '## 包内容', '',
      '- `fbx/part_02484.fbx`：候选网格。',
      '- `textures/`：BC 和 ORM 两张 1K。',
      '- `renders/cpu-720/`：一组作者 CPU 前后图。',
      '- `data/binding.json`：绑定与改动表。`data/face-map.json`：面表。`data/uv-islands.json`：两个岛的位置和比例。',
      '- `data/cpu-report.json`：只读 CPU 报告，含接界（`boundary`）和缩小可读性（`readability`）。',
      '- `data/blender-import.json`、`data/preview.json`、`data/build-log.json`、`data/bake-log.json`、`data/textures-log.json`、`data/candidate.json`。',
      '- `source/`：k10_build、k10_bake、k10_tex、k10_scene、k10_pstat、k10_verify、k10_check、k10_package，参数、色值和视图三个 json，以及原样沿用的 k1_fbx、k1_mat 和 k6_fbxio。',
      '- `manifest.json`、`SHA256SUMS.txt`。',
      '- 验证状态：`unrealVerified`、`gpuVerified`、`installed` 都是 false。', '']
open(os.path.join(PKG, 'README.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L))
# ---------------------------------------------------------------- the check, run from the package itself
r = subprocess.run([sys.executable, '-B', '-X', 'utf8', os.path.join(PKG, 'source', 'k10_check.py'), G, PKG, '--no-write'], capture_output=True, text=True, encoding='utf-8', errors='replace')
last = [l for l in r.stdout.splitlines() if l.startswith('K10_CHECK')]; assert r.returncode == 0 and last and last[-1] == 'K10_CHECK %d of %d' % (REP['total'], REP['total']), ('check from the package failed', r.stdout[-900:], r.stderr[-600:])
files = sorted(os.path.relpath(os.path.join(d, f), PKG).replace(os.sep, '/') for d, _, fs_ in os.walk(PKG) for f in fs_)
assert not any(f.endswith('.pyc') or 'ao_bake' in f or 'mask' in f or f.endswith('.npz') for f in files) and sum(1 for f in files if f.endswith('.png')) == 4
MAN = {'task': PR['task'], 'package': 'candidate-top-aft-r2', 'author': 'Claude', 'attempt': 1, 'internalTrialsUsed': 1, 'internalTrialsAllowed': 2,
       'dispatch': {'artRequestsTopSection': top.split('\n', 1)[0], 'artRequests': ent('Starship-Unreal-Lab/Docs/ArtRequests.md'), 'prompt': ent('Starship-Unreal-Lab/Automation/Evidence/Exterior422/claude-prompt.txt'),
                    'contract': ent(PR['contract']['path']), 'originalsIndex': ent('Starship-Unreal-Lab/Automation/Evidence/Exterior422/originals-for-claude.json', 'the four MAIN422 captures: read, not copied')},
       'candidate': {'path': 'fbx/%s.fbx' % PID, 'sha256': fs, 'bytes': os.path.getsize(FBX), 'triangles': BL['fbx']['triangles'], 'slots': BL['fbx']['slots'], 'slotCounts': SC},
       'base': {'path': PR['base']['fbx'], 'sha256': PR['base']['sha256'], 'packageSha256sums': PR['base']['packageSha256sums']},
       'selection': {'block': 'topAft', 'faces': BL['selection']['faces'], 'mappingSha256': PR['scope']['mappingSha256'], 'scope': {'path': PR['scope']['path'], 'sha256': PR['scope']['sha256']}},
       'design': {'roles': RO['byRole'], 'zones': PR['zones']['boxes'], 'roleBoundaries': RO['roleBoundaries'], 'keptAsField': PR['zones']['keptAsField'], 'palette': 'k10_look.json = k2_look.json (installed port palette)'},
       'newResources': {'textures': [b['file'] for b in BIND['textures']], 'slots': [PR['newSlot']], 'materialInstances': [MAT['instance']], 'normalMap': False, 'previewImages': 2},
       'atlas': {'charts': len(UI['charts']), 'scalePxPerCm': UI['scalePxPerCm'], 'islandShare': TL['islandShare']},
       'checks': {'cpuReport': '%d of %d' % (REP['passed'], REP['total']), 'rerunFromThisPackage': last[-1], 'secondReader': BI['importer'] + ': passed', 'deterministic': 'build, AO bake and composer repeated: FBX, AO image and both textures byte-identical'},
       'preview': {k: PV[k] for k in ('what', 'resolution', 'samples', 'newSlotPixels', 'insideNewSlot', 'totalSecondsOfTheTwoJobs')},
       'flags': {'unrealVerified': False, 'gpuVerified': False, 'installed': False, 'frozenPackagesModified': False, 'personalSaveAccessed': False, 'gpuUsed': False, 'longRenders': 0},
       'stopConditions': CON['stopConditions'], 'limitations': REP['notes']['notProved'],
       'files': [{'path': f, 'bytes': os.path.getsize(os.path.join(PKG, f.replace('/', os.sep))), 'sha256': sha(os.path.join(PKG, f.replace('/', os.sep)))} for f in files]}
json.dump(MAN, open(os.path.join(PKG, 'manifest.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
files = sorted(os.path.relpath(os.path.join(d, f), PKG).replace(os.sep, '/') for d, _, fs_ in os.walk(PKG) for f in fs_)
open(os.path.join(PKG, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(PKG, f.replace('/', os.sep))), f) for f in files))
os.rename(PKG, FINAL); PKG = FINAL
print('K10_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')), '|', last[-1], 'from the package')
for f in files: print('  %9d  %s' % (os.path.getsize(os.path.join(PKG, f.replace('/', os.sep))), f))
