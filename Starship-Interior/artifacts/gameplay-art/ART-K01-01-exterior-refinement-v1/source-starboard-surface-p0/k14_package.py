# ART-K01-01 starboard surface continuity, trial 3 (Claude, MAIN423 + user go-ahead): freeze the candidate package. One changed FBX (part_02488), its data, one
# 720p CPU pair, one diagnostic tile, README (limitations first), manifest and SHA list. The unchanged cowl, the materials and textures are referenced by path and
# SHA in data/reuse.json. Refuses to overwrite, refuses when the dispatch or the contract changed or a report is missing / failed / for another FBX, re-runs
# k14_check from this source folder (--no-write) on the built package, builds beside the final name and renames at the end.
# Usage: python k14_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil, subprocess
G, OUT, PKG = sys.argv[1:4]; SRC = os.path.dirname(os.path.abspath(__file__))
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jl(p): return json.load(open(p, encoding='utf-8'))
def jd(o, p): json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
PR = jl(os.path.join(SRC, 'k14_params.json')); PID = PR['part']; req = open(gp('Starship-Unreal-Lab/Docs/ArtRequests.md'), encoding='utf-8').read(); i = req.index('## MAIN'); top = req[i:req.index('## MAIN', i + 1)]; j = req.index('## MAIN423'); sec = req[j:req.index('## MAIN', j + 1)]
# MAIN425 as rewritten at 13:14 ("已发布"): "MAIN423已有成果保留、不重包、不销毁". The prep package is untouched; this candidate is a new folder made on the user's go-ahead for a third trial.
assert top.startswith('## MAIN425') and 'MAIN423已有成果保留' in top, 'the top MAIN section changed: read it again before freezing\n' + top[:200]
assert 'surface-continuity-main423' in sec and 'candidate' not in sec.split('契约')[0][-1:], 'the MAIN423 section changed'; CON = jl(gp(PR['contract']['path'])); assert sha(gp(PR['contract']['path'])) == PR['contract']['sha256'], 'the contract changed'
assert os.path.normcase(os.path.abspath(PKG)) == os.path.normcase(os.path.abspath(CON['outputDirectory'])), 'output folder is not the contract one'; assert not os.path.exists(PKG), 'package exists: ' + PKG; BLD = PKG + '.building'; assert not os.path.exists(BLD), BLD
FBX = os.path.join(OUT, 'fbx', PID + '.fbx'); fs = sha(FBX); D = {f: jl(os.path.join(OUT, 'data', f)) for f in ('blend-log.json', 'changed-corners.json', 'cpu-report.json', 'blender-import.json', 'preview.json')}; LOG, REP, BI, PV = D['blend-log.json'], D['cpu-report.json'], D['blender-import.json'], D['preview.json']
DG = jl(os.path.join(OUT, 'diag_patch.json')); assert REP['passed'] == REP['total'] >= 12 and REP['candidate']['sha256'] == fs == BI['candidateSha256'] == LOG['fbx']['sha256'] == PV['candidateFbxSha256'] and BI['passed'], 'a report is missing, failed or is for another FBX'
for d in ('fbx', 'data', 'renders/cpu-720', 'diagnostic'): os.makedirs(os.path.join(BLD, d.replace('/', os.sep)))
shutil.copyfile(FBX, os.path.join(BLD, 'fbx', PID + '.fbx'))
for f in D: shutil.copyfile(os.path.join(OUT, 'data', f), os.path.join(BLD, 'data', f))
shutil.copyfile(os.path.join(OUT, 'renders', 'rear_before_engRear.png'), os.path.join(BLD, 'renders', 'cpu-720', 'rear_before.png')); shutil.copyfile(os.path.join(OUT, 'renders', 'rear_after_engRear.png'), os.path.join(BLD, 'renders', 'cpu-720', 'rear_after.png'))
shutil.copyfile(os.path.join(OUT, 'diag_patch.png'), os.path.join(BLD, 'diagnostic', 'patch-normals-1080-x5.png')); shutil.copyfile(os.path.join(OUT, 'diag_patch.json'), os.path.join(BLD, 'diagnostic', 'patch-normals-1080-x5.json'))
rel = 'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/'; CP = {p['id']: p for p in CON['parts']}; tdir = rel + 'candidate-starboard-section-p0/textures'
jd({'rule': 'nothing below is repacked: referenced by path (from the 游戏 root) and SHA256', 'unchangedPart': dict(PR['unchangedPart'], slotMaterials=CP[PR['unchangedPart']['id']]['slotMaterials']),
    'textures': [{'path': tdir + '/' + f, 'sha256': sha(gp(tdir + '/' + f))} for f in sorted(os.listdir(gp(tdir)))], 'materials': 'the installed instances named in the contract slotMaterials; no new material, instance, slot or texture',
    'evidence': [{'path': rel + 'candidate-starboard-section-p0/data/contacts.json', 'sha256': sha(gp(rel + 'candidate-starboard-section-p0/data/contacts.json')), 'what': 'MAIN412 contact samples: positions are unchanged, not measured again'},
                 {'path': rel + 'prep-starboard-surface/SHA256SUMS.txt', 'sha256': sha(gp(rel + 'prep-starboard-surface/SHA256SUMS.txt')), 'what': 'the located patch, its cause and trials 1 and 2'}]}, os.path.join(BLD, 'data', 'reuse.json'))
jd({'parts': {PID: {'fbx': 'fbx/%s.fbx' % PID, 'sha256': fs, 'base': PR['base'], 'slotMaterials': CP[PID]['slotMaterials'], 'triangles': CP[PID]['triangles'], 'nativePathOfTheInstalledPart': CP[PID]['nativePath']}}, 'newMaterials': 0, 'newTextures': 0, 'newSlots': 0, 'newTriangles': 0,
    'importNote': 'import the explicit normals and the UV0 tangents / binormals of the file; do not recompute normals. UV1 tangent layers keep the installed bytes.'}, os.path.join(BLD, 'data', 'candidate.json'))
ck = {c['check'].split(':')[0]: c['detail'] for c in REP['checks']}; CH = LOG['changed']; CO = ck['continuity improves']; ST = DG['horizontalStepsBetweenNeighbourSubPixels']; ins, can = ST['installed normals'], [v for k, v in ST.items() if k.startswith('candidate')][0]; dv = PV['difference']
readme = f"""# ART-K01-01 右舷动力肩表面连续性候选（MAIN423，试做 3）

右舷动力肩 part_02488 上侧面那片阶梯状明暗的修复候选。只改 {CH['corners']} 个角点的显式法线和对应的 UV0 切线/副切线，其它一律不动。

## 先说限制

- **这是第三次试做。** 契约给的是两次，前两次无收益已按停止条件收口（见同级 `prep-starboard-surface/`）。第三次是用户 2026-11-10 在聊天里明确要求「再试一次法线」后做的。
- **整船视距的收益没有被作者证明。** 720p CPU 前后图最多差 {dv['maxOf255']}/255、{dv['pixelsOver3']} 个像素超过 3/255：作者预览的灯光复现不出机库里的阶梯感。这组图只能说明船上别处没有变化。是否有正常视距收益，要看工程两档同机位实拍。
- 诊断图是按 FBX 法线在工程尾部机位做的软件复算（只看法线，不含材质和灯光），不是 Unreal 实拍，也不是渲染。
- 只让受光连贯，不改形状：轮廓和折线位置还是原来的锯齿扭面。要得到真正的弧形曲面必须动几何，不在本契约内。
- 门侧上角的放射条纹只减轻、没有消除：那里的顶点在真折线上，按规则保留了已验的凸棱柔边。
- 只处理了实拍定位到的这一处（{CH['triangles']} 个三角、{CH['areaM2']} m²）。全件还有 {LOG['blendCorners']['facetLine'] - LOG['blendCorners']['facetLineInLocatedSurface']} 个同类角点没有碰，左舷动力肩也没有碰。
- 发动机罩 part_02479 未改，按路径和 SHA 引用，没有重新打包。碰撞、接触和轮廓沿用 MAIN412 证据，没有重测。
- 三个作者标记保持 false。

## 做了什么

- 原因（详见 prep 包）：MAIN412 重建时把这块扭面内部的分面线逐角点混合，同一顶点上相邻面的角点取到不同法线，画出阶梯和放射条纹。
- 规则：这块面上带分面线混合角点、且没有真折线（原始折角 ≥ {PR['rule']['creaseFoldDeg']:g}° 或开放边）经过的顶点，汇聚到它的所有角点改用同一个法线，取周围各面法线按角点夹角加权的平均。
- 结果：{LOG['vertices']['unified']} 个顶点统一，{LOG['vertices']['keptAgree']} 个本来就一致。改动角点 {CH['corners']} 个（b {CH['lettersOfChangedCorners'].get('b', 0)}、s {CH['lettersOfChangedCorners'].get('s', 0)}），移动中位 {CH['moveDeg']['median']}°、最大 {CH['moveDeg']['max']}°。扭面保护角点（t）和背向面的角点一个没动。
- FBX：SHA `{fs}`，2,332 个三角、两个槽、两层 UV 全部与现装件相同。与现装件相比只有 4 条记录不同：法线、法线索引、UV0 切线、UV0 副切线。

## 检查

- 只读 CPU 报告 {REP['passed']}/{REP['total']}（`data/cpu-report.json`），不引用构建脚本，从文件重新量：
  - 改动三角的各条边上，法线差没有一条变大；{CO['splitShrankOn']['edges']} 条边（{CO['splitShrankOn']['lengthM']} 米）变小。按长度加权的平均法线差 {CO['meanSplitDeg']['installed']}° → {CO['meanSplitDeg']['candidate']}°，超过 2° 的边 {CO['edgesOver2Deg']['installed']} → {CO['edgesOver2Deg']['candidate']} 条。
  - 全件没有任何一条边新增法线分裂。
  - 没有改动角点落在真折线上；最近的离折线 {ck['accepted soft creases stay']['nearestChangedCornerCm']} cm。
  - 改动角点与自身面法线的夹角最大 {ck['no inverted normal']['maxAngleToOwnFaceDeg']['after']}°（原 {ck['no inverted normal']['maxAngleToOwnFaceDeg']['before']}°），没有反向。
  - UV0 切线只在改动角点上更新，与新法线正交，手性不变；UV1 的切线层保持现装字节。
- 第二读取器：Blender 自带 FBX 导入器，结论相同（`data/blender-import.json`）。候选一侧每个改动角点读数与角点表相差不超过 {BI['cornerNormals']['listedCandidateReadErrorMaxDeg']}°。
- 构建重跑一遍，FBX 逐字节相同。
- 备用（同包）：角点表 `data/changed-corners.json`；未改数组见上；接缝与发动机罩前缘高光——发动机罩文件没有改，本件顶点没有动，CPU 前后图里变化像素全部落在动力肩上侧面（像素框 {dv['bboxOver3']}）。

## 诊断图怎么读

`diagnostic/patch-normals-1080-x5.png`：rear-before 1080p 原图像素框 [984, 496, 1068, 574] 放大 5 倍，三格依次是几何本身、现装法线、候选。现装一格里亮带下沿有一处错位、带内有放射条纹；候选一格里错位消失，亮带变成一条连续的柔和过渡。相邻子像素之间超过 0.02 的跳变 {ins['stepsOver0.02']} → {can['stepsOver0.02']} 处，超过 0.05 的 {ins['stepsOver0.05']} → {can['stepsOver0.05']} 处。

## 文件

- `fbx/part_02488.fbx`：唯一改动的资源。
- `data/blend-log.json`、`data/changed-corners.json`：处理记录和角点表。
- `data/cpu-report.json`、`data/blender-import.json`、`data/preview.json`：检查与预览统计。
- `data/candidate.json`、`data/reuse.json`：槽位绑定和按路径/SHA 引用的未改文件。
- `renders/cpu-720/rear_before.png`、`rear_after.png`：作者 CPU 预览，工程尾部机位，不含机库。
- 可编辑处理源在同级 `source-starboard-surface-p0/`（k14_*.py）。

导入提示：请使用文件里的显式法线和 UV0 切线/副切线，不要重算法线。
"""
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme)
srcs = sorted(f for f in os.listdir(SRC) if f.endswith(('.py', '.json')))
jd({'package': os.path.basename(PKG), 'task': PR['task'], 'contract': PR['contract'], 'dispatch': {'topSection': top.split('\n', 1)[0], 'main423SectionSha256': hashlib.sha256(sec.encode('utf-8')).hexdigest()}, 'trial': {'number': 3, 'contractBudget': CON['budget']['internalTrials'], 'authority': 'user go-ahead in chat, 2026-11-10 ("再试一次法线")', 'earlier': rel + 'prep-starboard-surface'},
    'changed': {PID: {'fbx': 'fbx/%s.fbx' % PID, 'sha256': fs, 'base': PR['base'], 'corners': CH['corners'], 'triangles': CH['triangles']}}, 'unchanged': PR['unchangedPart'], 'checks': {'cpu': '%d/%d' % (REP['passed'], REP['total']), 'blenderImport': BI['passed'], 'deterministicRebuild': True},
    'source': {'folder': '../source-starboard-surface-p0', 'files': {f: sha(os.path.join(SRC, f)) for f in srcs}}, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
r = subprocess.run([sys.executable, os.path.join(SRC, 'k14_check.py'), G, BLD, '--no-write'], capture_output=True, text=True, encoding='utf-8', errors='replace'); assert r.returncode == 0 and 'K14_CHECK %d/%d' % (REP['total'], REP['total']) in r.stdout, r.stdout[-600:] + r.stderr[-600:]
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs2 in os.walk(BLD) for f in fs2)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('K14_PACKAGE_OK', len(files) + 1, 'files; SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
