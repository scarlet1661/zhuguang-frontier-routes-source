# ART-K01-01 starboard surface continuity (Claude, MAIN423): freeze the read-only finding package. The contract's stop condition applies (two cheap trials, no
# benefit that the author can show at whole-ship distance), so NO FBX is shipped: the package holds the located patch, the cause, the two trial records and
# one diagnostic image. The trial FBX stays an unfrozen work file and is named by SHA only.
# Usage: python k13_package.py <游戏 root> <work dir of trial 2> <diagnostic png> <fan trial log json> <package dir>
import sys, os, json, hashlib, shutil, collections
G, OUT, DIAG, FANLOG, PKG = sys.argv[1:6]; SRC = os.path.dirname(os.path.abspath(__file__))
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jl(p): return json.load(open(p, encoding='utf-8'))
def jd(o, p): json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
PR = jl(os.path.join(SRC, 'k13_params.json')); PID = PR['part']; req = open(gp('Starship-Unreal-Lab/Docs/ArtRequests.md'), encoding='utf-8').read(); i = req.index('## MAIN'); top = req[i:req.index('## MAIN', i + 1)]; j = req.index('## MAIN423'); sec = req[j:req.index('## MAIN', j + 1)]
# MAIN425 (read 2026-11-10 12:44) moves the author to the outer-belt greybox and keeps the MAIN423 work: "已有细化保留，不销毁或重复出包". This package is the first and only MAIN423 delivery.
assert top.startswith('## MAIN425') and 'MAIN423已有细化保留' in top, 'the top MAIN section changed: read it again before freezing\n' + top[:200]
assert sec.startswith('## MAIN423') and 'surface-continuity-main423' in sec, 'the MAIN423 section changed'; assert sha(gp(PR['contract']['path'])) == PR['contract']['sha256'], 'the contract changed'
assert not os.path.exists(PKG), 'package exists: ' + PKG; BLD = PKG + '.building'; assert not os.path.exists(BLD), BLD
LOG = jl(os.path.join(OUT, 'data', 'restore-log.json')); REP = jl(os.path.join(OUT, 'data', 'cpu-report.json')); FAN = jl(FANLOG)['parts'][PID]; trial_fbx = os.path.join(OUT, 'fbx', PID + '.fbx'); assert sha(trial_fbx) == LOG['fbx']['sha256'] == REP['candidate']['sha256']
os.makedirs(os.path.join(BLD, 'data')); os.makedirs(os.path.join(BLD, 'diagnostic'))
for f in ('restore-log.json', 'changed-corners.json', 'cpu-report.json'): shutil.copyfile(os.path.join(OUT, 'data', f), os.path.join(BLD, 'data', 'trial2-' + f))
shutil.copyfile(DIAG, os.path.join(BLD, 'diagnostic', 'patch-normals-1080-x5.png'))
ck = {c['check'].split(':')[0]: c for c in REP['checks']}; failed = [c['check'] for c in REP['checks'] if not c['passed']]
F = {'task': PR['task'], 'contract': PR['contract'], 'outcome': 'stop condition: two cheap internal trials, no benefit the author can show at whole-ship distance; no FBX delivered',
     'original': PR['original'], 'camera': PR['camera'], 'part': {'id': PID, 'name': LOG['name'], 'installed': PR['base']},
     'patch': {'what': 'upper side of the starboard power shoulder, between the top edge and the service hatch: stepped light / dark blocks and rays towards the door-side corner', 'seedBoxPx1080': PR['seedBoxPx'], 'located': LOG['located'], 'region': LOG['region']},
     'classification': {'geometry': 'a twisted surface built from long zigzag triangles; neighbouring triangles fold by 8 to 30 degrees (real, also in the source part)',
                        'sourceNormals': 'designed explicit normals: an even band with a few crisp facet lines, no rays (software shading from the source part at the same camera)',
                        'installedNormals': 'the MAIN412 rebuild blended these facet lines per corner ("b" in normal-sources.json). Corners of neighbouring faces at one vertex then disagree, which draws the steps and rays',
                        'lightResponse': 'not examined; the author preview light does not reproduce the hangar light',
                        'notTheCause': 'design creases of 30 degrees or more (the accepted soft convex edges) and the designed twist corners'},
     'blendCorners': LOG['blendCorners'], 'letters': LOG['letters'],
     'trial1': {'what': 'coplanar corners at one vertex share one normal (flat-fan rule, 3 and 8 degree thresholds), run on the installed part before MAIN423 was read', 'counts': FAN['counts'], 'shadingLinesOnFlatSurfaceM': {'source': FAN['source'], 'installed': FAN['before'], 'trial': FAN['after']},
                'result': 'the short splits inside the 1 cm support strips go away, but the located patch keeps its blocks and one new streak appears at its lower corner; CPU whole-ship difference at most 9 / 255 on a few dozen pixels'},
     'trial2': {'what': 'the facet-line blend corners of the located surface return to the source normal field (171 corners, 102 triangles), UV0 tangents re-orthogonalised', 'log': 'data/trial2-restore-log.json', 'corners': 'data/trial2-changed-corners.json', 'report': 'data/trial2-cpu-report.json',
                'unfrozenWorkFbx': {'path': os.path.relpath(trial_fbx, G).replace(os.sep, '/'), 'sha256': LOG['fbx']['sha256'], 'note': 'a work file, not a delivered candidate'}, 'checks': '%d of %d passed' % (REP['passed'], REP['total']), 'failedChecks': failed,
                'continuity': ck['continuity inside the changed region improves']['detail'], 'newSplitsOnNearlyFlatEdges': ck['no new shading line elsewhere']['detail'],
                'result': 'rays and the jog in the patch disappear in software shading; the splits at the rim of the blended set shrink on 36 of 41 edges (37.6 m), but 35 inner edges (33.2 m) get the crisp designed facet lines back (about 15 to 20 degrees). The 720p whole-ship CPU pair differs by at most 7 / 255 on 186 pixels: no benefit the author can show at normal distance'},
     'dependency': ['A (normals only, needs one more trial): blend the facet lines of this surface per VERTEX instead of per corner, so that the rim splits go without bringing the crisp lines back. Rays may partly stay, because they come from the zigzag geometry.',
                    'B (geometry, needs a triangle budget): cut the long zigzag triangles in their own planes (outline and contacts unchanged) so that the normals can follow the twist. This is the only way to remove the rays completely.',
                    'C (engineering): one native look at the unfrozen trial-2 FBX would show whether crisp designed lines read better than the present steps in the hangar light.'],
     'unrealVerified': False, 'gpuVerified': False, 'installed': False}
jd(F, os.path.join(BLD, 'data', 'findings.json'))
R = LOG['region']; BC = LOG['blendCorners']; C2 = F['trial2']['continuity']
readme = f"""# ART-K01-01 右舷动力肩表面连续性：定位结论（MAIN423，不含 FBX）

**结论：按契约停止条件收口，本包不交 FBX。** 两次低成本试做都没有做出作者能在整船视距证明的改善；最显眼的一处已定位到面和角点，原因和依赖写在下面。

## 先说限制

- 本包只有定位、两次试做的记录和一张诊断图，没有可安装的资源。三个作者标记保持 false。
- 诊断图是按 FBX 法线在工程尾部机位做的软件复算（只看法线，不含材质和机库灯光），不是 Unreal 实拍，也不是渲染。
- 作者预览的灯光复现不出机库里的阶梯感，所以「受光」这一项没有判断，留给工程的光照/材质定位项。
- 没有重测碰撞、接触和轮廓：两次试做都没有动顶点和拓扑，沿用 MAIN412 的证据。

## 最显眼的一处

- 位置：右舷动力肩（part_02488）上侧面，顶棱与检修盖之间。rear-before 1080p 原图像素框 {PR['seedBoxPx']}（原图 SHA `{PR['original']['sha256'][:16]}…`）。
- 对应网格：{R['faces']} 个三角、{R['areaM2']} m²，船体坐标范围见 `data/findings.json`。
- 现象：阶梯状明暗块，外加朝门侧上角收拢的放射条纹。

## 原因分类

| 项 | 判断 |
| --- | --- |
| 几何 | 这是一块扭面，由长条锯齿三角拼成，相邻三角折 8–30°。原始件就是这样，属于真实形状。 |
| 原始法线 | 原始件在这里存的是设计好的显式法线：一条均匀的亮带加几条清晰分面线，没有放射条纹。 |
| 现装法线 | MAIN412 重建时把这些分面线按「柔边」逐角点重新混合（normal-sources 里的 b）。同一顶点上相邻面的角点因此取到不同法线，画出了阶梯和放射条纹。 |
| 不是原因 | 30° 以上的设计折线（已验的凸棱柔边）和设计扭面角点（t）。 |

全件 {BC['all']} 个混合角点里，{BC['onASourceHardEdge_keptAsSoftCrease']} 个在真折线上（已验柔边，没有碰），{BC['facetLine']} 个在扭面内部的分面线上，其中 {BC['facetLineInRegion']} 个属于这一处。

## 两次试做

1. **同平面角点共用一个法线**（3° 和 8° 两档阈值）。支撑窄条里的短分裂消失，但这一处的明暗块还在，下角还多出一道亮纹。整船 CPU 差异最多 9/255、几十个像素。
2. **这一处的分面线角点恢复为原始法线场**（171 个角点、102 个三角，UV0 切线同步正交化）。记录在 `data/trial2-*.json`。
   - 好的一面：软件复算里放射条纹和错位消失；混合区边缘的法线错位在 41 条边里有 36 条变小，共 37.6 米。
   - 坏的一面：区内 35 条边（33.2 米）重新出现原设计的清晰分面线，法线差约 15–20°；区内平均法线差从 {C2['meanSplitDeg']['installed']}° 升到 {C2['meanSplitDeg']['candidate']}°。
   - 整船 720p CPU 前后图最多差 7/255、186 个像素，看不出净收益。
   - 独立检查 {REP['passed']}/{REP['total']}：三项未过，其中两项就是上面这条实质发现，一项是「角点等于面法线」的计数（原始法线场本身如此）。没有为了通过去改检查。
   - 试做 FBX 留在工作目录，未冻结，不算交付：SHA `{LOG['fbx']['sha256']}`。

## 依赖（需要工程决定其一）

- **A 只改法线，再给一次试做**：把这块面的分面线改成按顶点混合（现在是按角点）。可以去掉边缘错位又不带回清晰线；放射条纹可能只减轻，因为它来自锯齿几何。
- **B 动几何，需要三角预算**：在原平面内把长条锯齿三角切细，轮廓和接触点不变，让法线能跟着扭面走。只有这样才能彻底去掉放射条纹。
- **C 工程一次原生查看**：直接看未冻结的试做 2，判断机库灯光下「清晰设计线」是否比现在的阶梯更好。

## 文件

- `data/findings.json`：定位、分类、两次试做的数字和依赖。
- `data/trial2-restore-log.json`、`data/trial2-changed-corners.json`、`data/trial2-cpu-report.json`：试做 2 的处理记录、角点表和独立检查。
- `diagnostic/patch-normals-1080-x5.png`：同一像素框放大 5 倍，三格依次是几何本身、现装法线、试做 2。
- 可编辑处理源在同级 `source-starboard-surface/`（k13_*.py）。未改的发动机罩 part_02479 没有碰，SHA `{PR['unchangedPart']['sha256'][:16]}…`。
"""
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme)
srcs = sorted(f for f in os.listdir(SRC) if f.endswith(('.py', '.json')))
jd({'package': os.path.basename(PKG), 'task': PR['task'], 'kind': 'read-only finding, no FBX', 'contract': PR['contract'], 'dispatch': {'topSection': top.split('\n', 1)[0], 'main423SectionSha256': hashlib.sha256(sec.encode('utf-8')).hexdigest()},
    'inputs': {'installedPart': PR['base'], 'unchangedPart': PR['unchangedPart'], 'normalSources': PR['normalSources'], 'original': PR['original']}, 'source': {'folder': '../source-starboard-surface', 'files': {f: sha(os.path.join(SRC, f)) for f in srcs}},
    'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('K13_PACKAGE_OK', len(files) + 1, 'files; SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
