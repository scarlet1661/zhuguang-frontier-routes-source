# ART-WORLD-05 北辰 station interior P0 (Claude, MAIN426): freeze staging-p0. Copies the piece FBX, the data files, the four CPU frames, the editable scene and
# the scripts, writes README.md (limitations first), manifest.json and SHA256SUMS.txt. Refuses to overwrite, refuses when the contract changed or the check is
# missing / failed / older than the FBX, re-runs w05_check from the package's own source folder (--no-write), builds beside the final name and renames at the end.
# Usage: python w05_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil, subprocess
G, WORK, PKG = sys.argv[1:4]; SRC = os.path.dirname(os.path.abspath(__file__))
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jl(p): return json.load(open(p, encoding='utf-8'))
def jd(o, p): json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
D = {f: jl(os.path.join(WORK, 'data', f)) for f in ('assembly.json', 'markers.json', 'collision-proposal.json', 'modules.json', 'reuse.json', 'check.json', 'build-log.json', 'export.json')}
ASM, MARK, COLL, REP, EXP, REU = D['assembly.json'], D['markers.json'], D['collision-proposal.json'], D['check.json'], D['export.json'], D['reuse.json']
CONP = ASM['contract']['path']; assert sha(gp(CONP)) == ASM['contract']['sha256'], 'the contract changed'; CON = jl(gp(CONP))
req = open(gp('Starship-Unreal-Lab/Docs/ArtRequests.md'), encoding='utf-8').read(); i = req.index('## MAIN'); top = req[i:req.index('## MAIN', i + 1)]
assert 'MAIN426' in top and '站内' in top, 'the top MAIN section no longer keeps the MAIN426 interior task: read it again before freezing\n' + top[:300]
assert os.path.normcase(os.path.abspath(PKG)) == os.path.normcase(os.path.abspath(gp(CON['deliveryRoot']))), 'not the contract delivery folder'
assert REP['passed'] == REP['total'] >= 12, 'the check is missing or failed'; fbx = sorted(os.listdir(os.path.join(WORK, 'fbx')))
assert os.path.getmtime(os.path.join(WORK, 'data', 'check.json')) >= max(os.path.getmtime(os.path.join(WORK, 'fbx', f)) for f in fbx), 're-run w05_check after the export'
assert len(EXP['frames']) <= CON['budget']['previewFramesMax'] and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
for d in ('fbx', 'data', 'frames', 'blend', 'source'): os.makedirs(os.path.join(BLD, d))
for f in fbx: shutil.copyfile(os.path.join(WORK, 'fbx', f), os.path.join(BLD, 'fbx', f))
for f in D: shutil.copyfile(os.path.join(WORK, 'data', f), os.path.join(BLD, 'data', f))
for fr in EXP['frames']: shutil.copyfile(os.path.join(WORK, fr['file'].replace('/', os.sep)), os.path.join(BLD, fr['file'].replace('/', os.sep)))
shutil.copyfile(os.path.join(WORK, 'blend', 'ART-WORLD-05_P0_interior.blend'), os.path.join(BLD, 'blend', 'ART-WORLD-05_P0_interior.blend'))
srcs = sorted(f for f in os.listdir(SRC) if f.endswith('.py'))
for f in srcs: shutil.copyfile(os.path.join(SRC, f), os.path.join(BLD, 'source', f))
ck = {c['check'].split(':')[0]: c['detail'] for c in REP['checks']}; CF = REP['conflicts'][0]; dr = {d['id']: d for d in ASM['doors']}; PL = MARK['walkPaths']['lengthsCm']; TR = CON['traversal']; rooms = ASM['rooms']
anch = '\n'.join('| `%s` | %s | %s | %s |' % (a['id'], a['positionUeCm'], a['forward'], a['status'].split(':')[0]) for a in MARK['serviceAnchors'])
guide = '\n'.join('| %s | %s | %s | %s |' % (g['id'], g['suggestedLabel'], g['pictogram'], g['backup']) for g in MARK['guidance'])
readme = f"""# ART-WORLD-05 北辰补给站站内一层 P0（MAIN426）

泊位侧连接通道 → 气闸 → 短通廊 → 服务大厅 → 原路回船的一层可通行灰盒；同包附门墙窗柜台模块索引和三处短导向。外壳沿用已验收的 WORLD-04，没有改动。

## 先说限制

- **只有空间，没有功能。** 柜台、补给窗和观察窗都只是模型和挂点提案；能不能操作、打开哪个面板、何时加载，全部归工程。不能据此说服务已接入。
- **没有进引擎。** 检查是 CPU 上读文件做的；4 张图是作者 CPU 预览（灰色预览材质、作者摆的预览灯），不是 Unreal 实拍。三个作者标记保持 false。
- **观察角现在看不到飞船（冲突 {CF['id']}）。** 从观察窗到泊位的视线被已冻结的 WORLD-04 航站楼前墙挡住：`SM_W04_Hub_Terminal` 前墙块 X 300–1214、Y 8302–8490、Z -211–365，以及它前面的窗带盒 Y 8294–8306。需要在前墙上开洞，范围约 X 430–1000、Z -75–135。契约不允许改冻结外壳，所以没有修；大厅一侧的窗、长凳和观察挂点已经就位，工程开洞后不用再改。第 4 张预览图如实显示了这堵墙。
- **步行时间没有给。** 从停机坪边缘到柜台站位的路径长 {PL['main'] / 100:.0f} 米（不含从舱门走到停机坪边缘的一段）。15–35 秒的目标取决于运行时步速，需要实机测，这里没有假设速度。
- **碰撞只是建议，默认关闭。** `data/collision-proposal.json` 给出 {len(COLL['boxes'])} 个轴对齐盒（地板和墙），运行时碰撞归工程。
- **只做了一次布局尝试**（契约允许两次）。没有精装修、贴图、LOD、灯具和 NPC。
- 门扇按开启位置摆放；门的机构和动作没有做（契约：先接口后动作）。导向牌只有牌面，图形和文字归工程/UI。

## 空间

| 段 | 范围（X × Y，cm） | 净高 | 说明 |
| --- | --- | --- | --- |
| 连接通道 | ±240 × 6000–8500 | 350 | 从停机坪边缘直通外门；侧墙和顶是 WORLD-04 的通道外皮 |
| 气闸 | ±250 × {rooms['arrival']['minXY'][1]}–{rooms['arrival']['maxXY'][1]} | {rooms['arrival']['clearHeightCm']:.0f} | 前后各一道门；不加气压读数和强制等待 |
| 短通廊 | ±200 × {rooms['spine']['minXY'][1]}–{rooms['spine']['maxXY'][1]} | {rooms['spine']['clearHeightCm']:.0f} | 从气闸一眼看到大厅和柜台 |
| 服务大厅 | ±1000 × 9900–11200 | {rooms['services']['clearHeightCm']:.0f} | 正对入口是交易/委托柜台，进门左手（+X）是补给窗，回头左侧是观察窗和长凳 |

- 门：外门、内门净宽 {dr['outer']['clearWidthCm']:.0f} cm、净高 {dr['outer']['clearHeightCm']:.0f} cm（契约下限 {TR['minDoorClearWidthCm']} × {TR['minDoorClearHeightCm']}）；门槛 1 cm（上限 {TR['thresholdHeightMaxCm']} cm）。通廊口净宽 400 cm。
- 全程同一标高，名义地面 Z -165，没有台阶、电梯。
- 三角 {ASM['triangles']:,}（上限 {ASM['budget']:,}），4 个共享灰槽，0 贴图；17 个分件、24 处摆放。

## 挂点提案

| id | 位置（cm） | 朝向 | 状态 |
| --- | --- | --- | --- |
{anch}

未知的工程接口（面板命令、交互半径、加载触发、门机构）在 `data/markers.json` 的 `unknown` 里留空，没有猜。

## 检查

只读检查 {REP['passed']}/{REP['total']}（`data/check.json`），不引用构建脚本，直接读导出的 FBX 和冻结的 WORLD-04 包重新装配：

- 所有顶点都在契约的连接段或主厅候选包络内；没有进入 MAIN425 的进近和停机坪保护体。
- 与冻结外壳不接触，最近间隙 {ck['frozen shell']['nearestGapCm']} cm；内部和对外壳都没有共面重叠面。
- 路径下方处处有地面，最高 {ck['walk surface']['highestCm']}、最低 {ck['walk surface']['lowestCm']}，唯一的高差是两道 1 cm 门槛。
- 主通路全程 {TR['minMainPathWidthCm']} cm 宽、{TR['minDoorClearHeightCm']} cm 高的净空盒内没有任何三角；两道门各有 {TR['minDoorClearWidthCm']} × {TR['minDoorClearHeightCm']} cm 净空；去补给窗和观察窗的支路按角色胶囊宽度无遮挡。
- 5 个挂点都落在地面上，站位有胶囊（半径 {TR['playerCapsuleRadiusCm']}、半高 {TR['playerCapsuleHalfHeightCm']}）的空间。
- 观察窗到飞船的 12 条视线：本包没有任何遮挡，全部被冻结外壳前墙挡住（即上面的冲突）。

没有检查的：引擎导入、运行时碰撞与相机、步行时间、服务面板、游戏内观感。

## 备用项（同包）

- `data/modules.json`：门框（结构洞 200 × 250、门扇、门槛）、墙（厚 20，两种净高）、两种窗洞、柜台、长凳、导向牌的尺寸和轴心，供后续站点复用。
- 三处短导向（`data/markers.json` 的 `guidance`）：

| 导向 | 建议短标签 | 图形 | 不靠文字的后备 |
| --- | --- | --- | --- |
{guide}

## 文件

- `fbx/`：17 个分件（12 个地点件，5 个共用件），原生厘米；分件局部 UE = (raw.y, raw.x, raw.z)，与 WORLD-04 相同。
- `data/assembly.json`、`markers.json`、`collision-proposal.json`、`modules.json`、`reuse.json`、`check.json`、`build-log.json`、`export.json`。
- `frames/`：4 张 720p 作者 CPU 预览：剖视（隐藏天花和外壳）、入口步行视角、大厅、回看泊位。
- `blend/ART-WORLD-05_P0_interior.blend`：可编辑场景，含冻结外壳的查看副本、工程停机坪和飞船尺寸盒（参考，不导出）。
- `source/`：生成脚本。重跑检查：`python source/w05_check.py <游戏根目录> <本包目录> --no-write`。
"""
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme)
jd({'package': 'ART-WORLD-05-station-interior-v1/staging-p0', 'task': 'MAIN426 北辰 station interior P0', 'author': 'Claude', 'contract': ASM['contract'], 'dispatch': {'topSectionWhenFrozen': top.split('\n', 1)[0]}, 'site': 'outer_hub',
    'triangles': ASM['triangles'], 'greySlots': ASM['greySlots'], 'pieces': len(ASM['pieces']), 'instances': len(ASM['instances']), 'fbx': {f: sha(os.path.join(BLD, 'fbx', f)) for f in fbx}, 'exteriorShell': REU['exteriorShell']['sha256'],
    'frames': [{k: fr[k] for k in ('view', 'file', 'eyeUeCm', 'targetUeCm', 'fovH', 'what')} for fr in EXP['frames']], 'checks': {'cpu': '%d/%d' % (REP['passed'], REP['total']), 'attempts': 1, 'attemptsAllowed': 2}, 'conflicts': REP['conflicts'],
    'tools': {'blender': EXP['blender']}, 'source': {f: sha(os.path.join(BLD, 'source', f)) for f in srcs}, 'cpuOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
r = subprocess.run([sys.executable, os.path.join(BLD, 'source', 'w05_check.py'), G, BLD, '--no-write'], capture_output=True, text=True, encoding='utf-8', errors='replace'); assert r.returncode == 0 and 'W05_CHECK %d/%d' % (REP['total'], REP['total']) in r.stdout, r.stdout[-800:] + r.stderr[-800:]
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('W05_PACKAGE_OK', len(files) + 1, 'files; SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
