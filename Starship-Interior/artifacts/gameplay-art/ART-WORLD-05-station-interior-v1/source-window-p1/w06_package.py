# ART-WORLD-05 candidate-window-p1 (Claude, MAIN428 follow-up): freeze the increment. One replacement FBX, its data, two CPU frames, the scripts, README, manifest
# and SHA list; everything unchanged is referenced by path and SHA (data/install-index.json). Refuses to overwrite; re-runs w06_check from the package (--no-write).
# Usage: python w06_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil, subprocess
G, WORK, PKG = sys.argv[1:4]; SRC = os.path.dirname(os.path.abspath(__file__))
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jl(p): return json.load(open(p, encoding='utf-8'))
def jd(o, p): json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
CONP = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-05-station-interior-main428-followup.json'; CON = jl(gp(CONP)); REP = jl(os.path.join(WORK, 'data', 'check.json')); EXP = jl(os.path.join(WORK, 'data', 'export.json')); IDX = jl(os.path.join(WORK, 'data', 'install-index.json')); BL = jl(os.path.join(WORK, 'data', 'build-log.json'))
NAME = IDX['replace']['piece']; fbx = os.path.join(WORK, 'fbx', NAME + '.fbx'); assert REP['passed'] == REP['total'] and REP['candidate']['sha256'] == sha(fbx) and len(EXP['frames']) <= CON['authorAllowedChange']['limits']['previewFramesMax'] and not os.path.exists(PKG)
BLD = PKG + '.building'; assert not os.path.exists(BLD)
for d in ('fbx', 'data', 'frames', 'source'): os.makedirs(os.path.join(BLD, d))
shutil.copyfile(fbx, os.path.join(BLD, 'fbx', NAME + '.fbx'))
for f in ('install-index.json', 'collision-diff.json', 'check.json', 'build-log.json', 'export.json'): shutil.copyfile(os.path.join(WORK, 'data', f), os.path.join(BLD, 'data', f))
for fr in EXP['frames']: shutil.copyfile(os.path.join(WORK, fr['file'].replace('/', os.sep)), os.path.join(BLD, fr['file'].replace('/', os.sep)))
srcs = sorted(f for f in os.listdir(SRC) if f.endswith('.py'))
for f in srcs: shutil.copyfile(os.path.join(SRC, f), os.path.join(BLD, 'source', f))
ck = {c['check'].split(':')[0]: c['detail'] for c in REP['checks']}; CF = REP['conflicts'][0]; S = ck['sight line']; C = CON['authorAllowedChange']['cutRegionSiteUeCm']
readme = f"""# ART-WORLD-05 北辰观察窗小修 candidate-window-p1（MAIN428 后续契约）

给 WORLD-04 的 `SM_W04_Hub_Terminal` 另交一个替换候选：在前墙上开出观察窗洞，补洞口侧面和简洁窗框。原 WORLD-04、WORLD-05 冻结包都没有改，也没有重包。

## 先说限制

- **12 条视线只通了 8 条（冲突 {CF['id']}，未修）。** 墙洞本身已经不挡任何视线，但看向飞船尾端（目标 X -800）的 4 条，在穿过墙面之后还会撞上冻结的门框饰条：`SM_W04_Hub_Terminal` 的门框盒 X 296–420、Y 8200–8320、Z -209–300。它有一段（Y 8200–8290）在契约允许切除的范围之外，只修范围内的部分清不掉这些视线，所以没有动。观察点向 +X 横移 32 cm 时，另有视线被冻结的连接通道外皮挡住。
  - 现状：洞口在 X 420–994 之间畅通，能看到泊位的船首和中段，看不到船尾边缘。
  - 两个可选处理，请工程决定：允许把门框饰条整段收窄到 X 296–350（几乎不增加三角）；或接受 8/12。
- **没有进引擎。** 检查是 CPU 上读文件做的；2 张图是作者 CPU 预览，不是 Unreal 实拍。标记保持 false。
- **洞里没有玻璃。** 外壳洞口不放窗片；大厅墙上原有的 `SM_W05_Pane_View` 仍是唯一的窗片，透明材质由工程适配。预览图里把它隐藏了。
- 窗台、窗楣和洞上方的窗带条比原墙面/窗带面后退 1 cm（避免共面），其余顶点没有移动。
- 碰撞差分只是建议，默认关闭。只做了一次尝试（契约允许两次）。

## 改了什么

- 切口：地点 UE 厘米 X {C['min'][0]}–{C['max'][0]}、Y {C['min'][1]}–{C['max'][1]}、Z {C['min'][2]}–{C['max'][2]}（契约值）。
- 只替换了航站楼的两个盒：前墙 +X 半块 → 两个墙垛 + 窗台 + 窗楣 + 四根窗框条；+X 窗带 → 洞右侧一段 + 洞上方一条。其余全部由冻结的站点数据原样生成。
- 三角 {BL['old']} → {BL['new']}（+{BL['added']}，上限 {CON['authorAllowedChange']['limits']['newTrianglesMax']}）；槽位、轴心、摆放、单位、节点约定与冻结件相同；0 新贴图、0 新槽。
- 安装：按 `data/install-index.json` 换文件即可，位置和槽位不变。

## 检查

只读检查 {REP['passed']}/{REP['total']}（`data/check.json`），不引用构建脚本：

- 只有那两个盒变了；新面都在这两个盒或契约切口内，其余三角与冻结件逐个相同；外包络不变。
- 没有共面或退化面；与站内灰盒间隙 {ck['neighbours']['gapToTheInteriorCm']} cm；没有进入 MAIN425 保护体和 MAIN426 的站内/通道空间。
- 视线：观察站位及横移 ±32 cm、眼高 ±10 cm 共 9 个眼点 × 12 个泊位目标 = {S['rays']} 条，{S['clear']} 条畅通；没有一条再被前墙、窗带或站内灰盒挡住，剩下的见上面的冲突。逐眼点结果在 `check.json` 的 `sightLines`。
- 碰撞差分：新墙盒不封洞口；两个玻璃防坠盒独立；柜台和长凳的三个静态阻挡盒不碰主路和支路；原 27 个建议盒保留。

没有检查的：窗片及其材质、列出眼点之外的手动视角、引擎导入、运行时碰撞、实际步行。

## 备用项（同包）

`data/install-index.json` 的 `backupIndex`：窗框（替换件的一部分）、玻璃（沿用大厅窗片）、柜台/长凳静态接触的安装差异。模块表和短导向沿用已交的 WORLD-05，没有重做。

## 文件

- `fbx/SM_W04_Hub_Terminal.fbx`：替换候选。
- `data/install-index.json`、`collision-diff.json`、`check.json`、`build-log.json`、`export.json`。
- `frames/W05W_berth_after.png`（与原包 `frames/W05P0_berth.png` 同机位）、`frames/W05W_window_outside.png`。
- `source/`：差分源。重跑检查：`python source/w06_check.py <游戏根目录> <本包目录> --no-write`。
"""
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme)
jd({'package': 'ART-WORLD-05-station-interior-v1/candidate-window-p1', 'task': 'MAIN428 follow-up: view window opening', 'contract': {'path': CONP, 'sha256': sha(gp(CONP))}, 'candidate': REP['candidate'], 'replaces': IDX['replace']['frozen'], 'unchangedByReference': IDX['unchangedByReference'],
    'checks': {'cpu': '%d/%d' % (REP['passed'], REP['total']), 'sightLinesClear': '%d/%d' % (S['clear'], S['rays']), 'attempts': 1, 'attemptsAllowed': 2}, 'conflicts': REP['conflicts'], 'source': {f: sha(os.path.join(BLD, 'source', f)) for f in srcs}, 'cpuOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False},
   os.path.join(BLD, 'manifest.json'))
r = subprocess.run([sys.executable, os.path.join(BLD, 'source', 'w06_check.py'), G, BLD, '--no-write'], capture_output=True, text=True, encoding='utf-8', errors='replace'); assert r.returncode == 0 and 'W06_CHECK %d/%d' % (REP['total'], REP['total']) in r.stdout, r.stdout[-600:] + r.stderr[-600:]
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('W06_PACKAGE_OK', len(files) + 1, 'files; SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
