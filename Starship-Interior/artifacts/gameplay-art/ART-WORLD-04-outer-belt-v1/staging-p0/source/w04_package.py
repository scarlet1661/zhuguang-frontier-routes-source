# ART-WORLD-04 outer belt P0 (Claude, MAIN425): freeze staging-p0. Copies the piece FBX, the data files, the six CPU frames, the editable scene and the scripts,
# writes README.md (limitations first), manifest.json and SHA256SUMS.txt. Refuses to overwrite, refuses when the contract changed or the check is missing /
# failed / older than the FBX, re-runs w04_check from the package's own source folder (--no-write), builds beside the final name and renames at the end.
# Usage: python w04_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil, subprocess
G, WORK, PKG = sys.argv[1:4]; SRC = os.path.dirname(os.path.abspath(__file__))
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jl(p): return json.load(open(p, encoding='utf-8'))
def jd(o, p): json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
def n(x): return format(int(x), ',')
ASM = jl(os.path.join(WORK, 'data', 'assembly.json')); REP = jl(os.path.join(WORK, 'data', 'check.json')); EXP = jl(os.path.join(WORK, 'data', 'export.json')); REU = jl(os.path.join(WORK, 'data', 'reuse.json')); MARK = jl(os.path.join(WORK, 'data', 'markers.json'))
CONP = ASM['contract']['path']; assert sha(gp(CONP)) == ASM['contract']['sha256'], 'the contract changed'; CON = jl(gp(CONP))
req = open(gp('Starship-Unreal-Lab/Docs/ArtRequests.md'), encoding='utf-8').read(); i = req.index('## MAIN'); top = req[i:req.index('## MAIN', i + 1)]
assert 'MAIN425' in top and '外部灰盒' in top, 'the top MAIN section no longer keeps the MAIN425 greybox task: read it again before freezing\n' + top[:300]
assert REP['passed'] == REP['total'] >= 27, 'the check is missing or failed'; fbx = sorted(os.listdir(os.path.join(WORK, 'fbx')))
assert os.path.getmtime(os.path.join(WORK, 'data', 'check.json')) >= max(os.path.getmtime(os.path.join(WORK, 'fbx', f)) for f in fbx), 're-run w04_check after the export'
assert len(EXP['frames']) <= CON['limits']['previewFramesTotal'] and not os.path.exists(PKG), 'too many frames or the package exists'; BLD = PKG + '.building'; assert not os.path.exists(BLD)
for d in ('fbx', 'data', 'frames', 'blend', 'source'): os.makedirs(os.path.join(BLD, d))
for f in fbx: shutil.copyfile(os.path.join(WORK, 'fbx', f), os.path.join(BLD, 'fbx', f))
for f in ('assembly.json', 'markers.json', 'reuse.json', 'check.json', 'build-log.json', 'export.json'): shutil.copyfile(os.path.join(WORK, 'data', f), os.path.join(BLD, 'data', f))
for fr in EXP['frames']: shutil.copyfile(os.path.join(WORK, fr['file'].replace('/', os.sep)), os.path.join(BLD, fr['file'].replace('/', os.sep)))
shutil.copyfile(os.path.join(WORK, 'blend', 'ART-WORLD-04_P0_greybox.blend'), os.path.join(BLD, 'blend', 'ART-WORLD-04_P0_greybox.blend'))
srcs = sorted(f for f in os.listdir(SRC) if f.endswith('.py'))
for f in srcs: shutil.copyfile(os.path.join(SRC, f), os.path.join(BLD, 'source', f))
S = ASM['sites']; ck = {c['check']: c['detail'] for c in REP['checks']}; ov = ck['silent_relay pad edge: between the pad floor and the keep-clear top nothing comes nearer to the axis than the pad edge']['information_overhangAboveTheKeepClearTop']
rows = '\n'.join('| %s | %s | %s | %s | %s | %s | %d 件 / %d 处 | %d 处 |' % (s['name'], k, n(s['triangles']['newGreybox']), n(s['triangles']['reusedLod2']), n(s['triangles']['total']), n(s['triangles']['budget']), len(s['pieces']), len(s['instances']), len(s['reuse'])) for k, s in S.items())
readme = f"""# ART-WORLD-04 外缘矿带三地点外部灰盒 P0（MAIN425）

北辰补给站、砾环采掘点、寂静中继站的外部灰盒、空间关系和分件；同包附进近航标位置和旧模块复用索引。

## 先说限制

- **这是灰盒。** 只有体块、比例和位置，三种灰材质槽，没有贴图、PBR、LOD 和碰撞。碰撞、停机坪和所有可行走表面归工程（契约 `floor.collisionOwner`）。
- **没有进引擎。** 全部检查是 CPU 上读文件做的；6 张图是作者 CPU 预览（灰色预览材质、一个太阳、没有引擎光照），不是 Unreal 实拍。三个作者标记保持 false。
- **只做了一次尝试**（契约允许两次）。没有做替代布局。
- **复用件按 LOD2 计数。** 预算把复用的旧站体模块按其最低一档 LOD 的三角数算进去；用更高 LOD 会超出这里的统计。复用件在预览里统一显示为一种灰，实际槽位见 `data/reuse.json` 的映射建议。
- **进近方向是假设。** 三道进近门放在 -X 一侧（按飞船沿 +X 进场、船首朝 +X 停靠）。若工程从 +X 进场，把 X 取反即可；这一项和航标发光参数等未知接口在 `data/markers.json` 的 `unknown` 里留空，没有猜。
- **寂静中继站有高空悬垂物。** 桅顶的环形天线伸到停机坪正上方，最低点 Z {ov['lowestZCm']:.0f} cm（约 {ov['lowestZCm'] / 100:.0f} 米），高于保护体顶面 3,500 cm，契约的两个盒子都没有碰；离港是否介意请工程判断。
- **北辰航站楼是外壳。** 它围着 MAIN426 的站内候选空间（X ±1200、Y 8500–11600、Z -205–350）和连接通道（X ±240、Y 6000–8500、Z -205–185）留空，没有做内饰、地板和门扇；通道两端敞开。
- 岩体是低面数的变形球，只表示体量，不是最终矿岩。

## 三处地点

| 地点 | id | 新灰盒三角 | 复用 LOD2 三角 | 合计 | 预算 | 分件 / 实例 | 复用 |
| --- | --- | --- | --- | --- | --- | --- | --- |
{rows}

- **北辰补给站**：带窗带和门洞的低矮航站楼，一条连接通道接到停机坪边缘，楼顶塔台；航站楼两侧和停机坪对面各有一片储罐区，后面是高的居住舱体和天线。读法：落脚、补给。
- **砾环采掘点**：一大两小三块岩体，岩脚有台阶式采掘面，上面立着井架；破碎机房和两个缓冲仓，斜廊通到停机坪边缘的装车门架，溜槽朝向泊位。对面是三个矿仓和设备堆场。读法：生产、外运，没有航站楼。
- **寂静中继站**：倾斜 14° 的残余桅杆，断成两截的主梁，脱离支座的大小天线，三块撕裂的阵列板和漂浮碎片；停机坪边只剩一块平板和一块下沉倾斜的板，上面有一个还托着中继核心的支架。读法：没人运行的废站，只有一件东西可回收。

## 坐标与装配

- 地点局部坐标：Unreal 厘米，+X 船首、+Y 右、+Z 上，原点为该地点的停船原点；停机坪顶面 Z -165 归工程。
- FBX：原生厘米，顶点相对分件轴心，作者坐标轴为 x 右、y 前、z 上；节点约定与已验收的 006A / 006B / WORLD-02 站体件相同。**分件局部 UE = (raw.y, raw.x, raw.z)**。
- 摆放：`data/assembly.json` 每个实例给出 `locationUeCm`、三根轴 `xAxisUe / yAxisUe / zAxisUe` 和统一缩放。三根轴是分件局部 UE 轴的像，构成正旋转；它们不是 FRotator，请直接用三根轴建变换。每个分件附三个轴向见证点（raw → 分件局部 → 地点坐标）。
- 复用件：22 处摆放、16 种 WORLD-02 P1 单元，按路径和 SHA 引用，没有复制或重导出。

## 检查

只读检查 {REP['passed']}/{REP['total']}（`data/check.json`），不引用构建脚本，直接读导出的 FBX 重新装配：

- 三处地点的三角总数都在预算内，新分件每处不超过 3 个共享灰槽、0 贴图。
- 没有任何三角进入进近保护体或停机坪保护体（深于 1 mm 的判定）；保护体高度范围内最近的物体都不越过停机坪边缘。
- 没有共面重叠面（阈值 1 mm²），没有 Unreal 会丢弃的退化三角。
- 北辰的站内与通道候选空间内没有任何外部灰盒三角。
- 每处三道进近门、左右各一个航标，都在保护体之外，各对应一个航标浮标实例。
- FBX 的三角数、槽位与装配表一致；厘米单位；见证点误差不超过 0.001 cm。
- 复用文件的 SHA 与 WORLD-02 P1 冻结包一致。

没有检查的：碰撞、可行走性、引擎导入、游戏内观感。

## 备用项（同包）

- `data/markers.json`：三处各三道进近门（X -40000 / -25000 / -10000）的门心和左右航标位置，左琥珀、右青（沿用 MAIN262 站点约定）；另有 4 个作者提案点（通道口、航站楼门、溜槽末端、回收支架）。
- `data/reuse.json`：16 种复用单元的路径、SHA、三角数、槽位、装配轴心规则和用途，以及灰盒阶段的槽位映射建议。

## 文件

- `fbx/`：29 个分件（21 个各用一次的地点件，8 个多次摆放的共用件）。
- `data/assembly.json`、`markers.json`、`reuse.json`、`check.json`、`build-log.json`、`export.json`。
- `frames/`：6 张 720p 作者 CPU 预览，每处「进场」和「俯瞰」各一张；机位写在 `export.json`。
- `blend/ART-WORLD-04_P0_greybox.blend`：可编辑场景，每处一个场景，含复用件的查看副本、工程停机坪、飞船尺寸盒和两个保护体线框（参考，不导出）。
- `source/`：生成脚本。重跑检查：`python source/w04_check.py <游戏根目录> <本包目录> --no-write`。
"""
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme)
jd({'package': 'ART-WORLD-04-outer-belt-v1/staging-p0', 'task': 'MAIN425 outer belt greybox P0', 'author': 'Claude', 'contract': ASM['contract'], 'dispatch': {'topSectionWhenFrozen': top.split('\n', 1)[0]},
    'sites': {k: {'name': s['name'], 'triangles': s['triangles'], 'greySlots': s['greySlots'], 'pieces': len(s['pieces']), 'instances': len(s['instances']), 'reusedUnits': len(s['reuse'])} for k, s in S.items()},
    'fbx': {f: sha(os.path.join(BLD, 'fbx', f)) for f in fbx}, 'reuse': {'package': REU['package'], 'units': len(REU['units'])}, 'frames': [{k: fr[k] for k in ('site', 'view', 'file', 'eyeUeCm', 'targetUeCm', 'fovH')} for fr in EXP['frames']],
    'checks': {'cpu': '%d/%d' % (REP['passed'], REP['total']), 'attempts': 1, 'attemptsAllowed': 2}, 'tools': {'blender': EXP['blender']}, 'source': {f: sha(os.path.join(BLD, 'source', f)) for f in srcs},
    'cpuOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
r = subprocess.run([sys.executable, os.path.join(BLD, 'source', 'w04_check.py'), G, BLD, '--no-write'], capture_output=True, text=True, encoding='utf-8', errors='replace'); assert r.returncode == 0 and 'W04_CHECK %d/%d' % (REP['total'], REP['total']) in r.stdout, r.stdout[-800:] + r.stderr[-800:]
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('W04_PACKAGE_OK', len(files) + 1, 'files; SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
