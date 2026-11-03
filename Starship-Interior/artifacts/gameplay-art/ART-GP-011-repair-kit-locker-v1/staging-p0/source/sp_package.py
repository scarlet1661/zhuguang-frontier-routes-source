# ART-GP-011 (Claude): freezes the repair-kit / kit-locker candidate into staging-p0 - the two FBX meshes, the author blend (links the MAIN325
# bench reference), kit.json (parts, slots, placement, checks, render overlays), the raw-FBX coplanar report, the clean renders, three review
# boards, kit.md, README, source and SHA256SUMS - then verifies. Refuses if a check failed, an input moved, or staging-p0 already exists.
# Usage: python sp_package.py <游戏 root> <package dir>
import sys, os, json, shutil, hashlib, time
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work'); SRC = os.path.join(K, 'source'); PKG = os.path.join(K, 'staging-p0')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
INPUTS = ['Starship-Unreal-Lab/Automation/Evidence/RobotBench325/K01-maintenance-bench.blend', 'Starship-Unreal-Lab/Docs/ArtRequests.md',
          'Starship-Unreal-Lab/Docs/文案评审/玩家界面文案必读.md', 'Starship-Interior/artifacts/gameplay-art/ART-UI-10-damaged-return-v1/staging-p0/SHA256SUMS.txt',
          'Starship-Interior/artifacts/gameplay-art/ART-UI-10-damaged-return-v1/staging-e325/SHA256SUMS.txt']
FP = {rel: sha(rp(rel)) for rel in INPUTS}
D = json.load(open(os.path.join(W, 'data', 'kit.json'), encoding='utf-8')); CP = json.load(open(os.path.join(W, 'data', 'coplanar-raw.json'), encoding='utf-8'))
C = D['checks']
assert D['benchSha256'] == FP[INPUTS[0]] == 'f931528dd9001a4731cadbc15bc83116c35db6ccbf3d28b8bb6876858b23d55c', 'reference moved'
assert not any(D['boxFaceCoplanar'][k] for k in ('kit', 'locker', 'stored')), 'box faces share a plane'
assert all(s['positiveAreaPairs'] == 0 for s in CP['sets'].values()) and set(CP['sets']) == {'pieces', 'stored'}, 'raw FBX coplanar hit'
assert not C['lockerOverlaps'] and not any(C['kitOverlaps'].values()), 'overlap with the bench'
assert all(v['triangleOverlaps'] == 0 and v['minGapCm'] > 0.05 for v in C['kitInLocker'].values()), 'kit touches its locker'
assert all(not z['benchTriangleOverlaps'] and not z['benchVerticesInside'] for z in C['pickZones']), 'bench part inside a pick zone'
assert min(C['robotRootToLockerCm'], C['robotPathToLockerCm'], C['robotRootToPickZonesCm'], C['robotPathToPickZonesCm']) > 0, 'robot capsule reaches the locker'
for s in D['locker']['slots']: assert min(s['restGaps'].values()) > 0, s['restGaps']
P, S, KT, L = D['placement'], D['locker']['slots'], D['kit'], D['locker']; s0, s1 = S
f1 = lambda v: ('%.1f' % v); f2 = lambda v: ('%.2f' % v); vec = lambda p, f=f1: '(' + ', '.join(f(x) for x in p) + ')'
grip = next(p['boxCm'] for p in KT['parts'] if p['name'] == 'handle grip'); GRIP = [round((grip[0] + grip[1]) / 2, 2), 0.0, round((grip[4] + grip[5]) / 2, 2)]
D['kit']['gripLocal'] = GRIP; json.dump(D, open(os.path.join(W, 'data', 'kit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
pk, pl = D['pieces']['SM_RepairKit'], D['pieces']['SM_KitLocker2']
md = ['# 抢修包与双格备件柜（ART-GP-011 · staging-p0 候选）', '',
      '依据 ArtRequests MAIN329「Claude 下一项」与 ART-UI-10「港口买一件、船上用一件」。尺度对照工程检修台参照 `K01-maintenance-bench.blend`（SHA `f931528d…`，MAIN325，链接引用、未拷贝未改动）。没有覆盖 Unreal，冻结包均未改动。价格、工时与诊断文字留在对应工作台，模型上不写字。', '',
      '## 先查：现有可复用的柜格、箱体和备件架', '',
      '- 舱内现有唯一的备件实物是设备工位的泵芯罐 `part_02651`（24 × 24 × 38 cm，240 三角形，`batch_014.fbx`），立在开放搁板 `part_02652`（45 × 65 cm，顶面 z 96）上；运行时只有 `spare` / `spare_issued` 两个布尔量，`!spare_issued` 时显示该罐（CabinPresentation 角色 spare）。',
      '- 舱内没有现成的箱体、备件架或带柜格的柜子。搁板在泵芯罐两侧各只剩约 20 cm，放不下 42 cm 长的抢修包，更放不下两只。',
      '- 因此：泵芯罐和搁板保持原样（是否并入抢修包由工程定）；新做一只抢修包 `SM_RepairKit` 和一个两格落地柜 `SM_KitLocker2`，对应 ART-UI-10 的「抢修包 n / 2」。', '',
      '## 两件网格', '',
      '| 网格 | 外形（cm） | 三角形 | 材质槽 | 原点与朝向 |', '|---|---|---|---|---|',
      '| `SM_RepairKit`（可领用道具） | %s × %s × %s（箱体 42 × 30 × 14） | %d | %s | 箱底中心（护角底面 z −0.3）；+X = 提手端 |' % (f1(KT['overallCm'][0]), f1(KT['overallCm'][1]), f1(KT['overallCm'][2]), pk['triangles'], ' / '.join(pk['materials'])),
      '| `SM_KitLocker2`（固定件） | %s × %s × %s | %d | %s | 柜底地面中心；+X = 开口 / 取件方向 |' % (f1(L['sizeCm'][0]), f1(L['sizeCm'][1]), f1(L['sizeCm'][2]), pl['triangles'], ' / '.join(pl['materials'])), '',
      '- 抢修包：箱底与箱盖（0.2 cm 合缝，内衬深色合缝芯）、八个护角、两只侧扣、前端金属提手（伸出 3 cm）、前面与盖面的青色标识带。提手握杆中心（箱子局部）%s cm，可作手部 / 取件挂点。' % vec(GRIP),
      '- 备件柜：封闭底柜（深色面板）、两侧板、背板、顶盖；每格有格底板、两条导轨（在护角正下方）、后挡、1.5 cm 前挡边和浅色空格地垫（42 × 13 cm，箱子在格内时被盖住）。两格净高 19.9 cm，格底面 z 72 / 94。',
      '- 颜色：青色 `#5ED3C5` 取自 ART-UI-10 工作台「在柜」格，箱子在格里就像工作台上那格是满的；琥珀色在界面里表示「买入」，模型上不用。材质为纯色 PBR 候选，暂无贴图。',
      '- 逐件尺寸、材质见 `sp-02-分件.png` 与 `data/kit.json`（`kit.parts` / `locker.parts`，盒体局部坐标）。', '',
      '## 摆放（候选）', '',
      '- 工程检修台右端：柜背面（作者系 x 60.94）在台后板 `part_00241` 外包框（x 61.24）前 0.3 cm，离检修台最近的实际表面 %s cm（`%s`）；在右侧模块（止于作者系 y −87.9）之外、墙件 `part_00240` 端头（y −130.7）之内；正面朝机器人一侧，底面离地 0.2 cm。' % (
          f1(C['lockerMinDistCm'][0]), C['lockerMinDistCm'][1].split('__')[0]),
      '- 柜体原点：作者系（`RobotRoot_work` 为原点，+X 前、+Y 左）%s cm，偏航 180°；**UE 船体系 %s cm，偏航 %s°**。' % (vec(P['origin'], f2), vec(P['ueOrigin'], f2), f2(P['ueYawDeg'])),
      '- 备选：设备工位搁板旁的地面，同一柜体整体平移，坐标由工程按实船定。', '',
      '## 柜格原点、取件方向与净空', '',
      '| 量 | 上格（先取） | 下格 |', '|---|---|---|',
      '| 柜格原点（箱底中心）· 柜体局部 | %s | %s |' % (vec(s1['kitOriginLocal']), vec(s0['kitOriginLocal'])),
      '| 柜格原点 · 作者系 | %s | %s |' % (vec(P['slotsAuthor'][1], f2), vec(P['slotsAuthor'][0], f2)),
      '| 柜格原点 · UE 船体系 | %s | %s |' % (vec(P['slotsUe'][1], f2), vec(P['slotsUe'][0], f2)),
      '| 取件净空 · 柜体局部（min → max） | %s → %s | %s → %s |' % (vec(s1['clearanceLocal']['min']), vec(s1['clearanceLocal']['max']), vec(s0['clearanceLocal']['min']), vec(s0['clearanceLocal']['max'])),
      '| 存放间隙（后挡 / 前挡边 / 导轨 / 侧板 / 上方） | %s / %s / %s / %s / %s cm | %s / %s / %s / %s / %s cm |' % tuple(
          f1(s['restGaps'][k]) for s in (s1, s0) for k in ('toBackStopCm', 'toLipCm', 'toRailsCm', 'toWallCm', 'aboveKitCm')), '',
      '- 箱子朝向与柜体相同（箱子 +X = 柜体 +X），入柜不转向。',
      '- **取件方向**：柜体局部 +X；作者系 %s；UE %s。' % (vec(P['pickDirectionAuthor'], lambda v: '%.3f' % v), vec(P['pickDirectionUe'], lambda v: '%.3f' % v)),
      '- **取件动作**：先抬 %s cm（护角底面越过 1.5 cm 前挡边，余 %s cm），再沿 +X 外拉 %s cm，箱尾离开柜面 2.8 cm 后即可离柜。放回按相反顺序。' % (
          f1(L['pick']['liftCm']), f1(s0['restGaps']['overLipAfterLiftCm']), f1(L['pick']['pullCm'])),
      '- **净空**：每格前方 48.4 × 36 cm、高 %s cm 的盒子（上表）；UE 八角点见 `kit.json` → `placement.clearanceUeCorners`。' % f1(s1['clearanceLocal']['max'][2] - s1['clearanceLocal']['min'][2]), '',
      '## 库存显示规则（建议，供接实际库存）', '',
      '- 柜内件数 n ∈ {0, 1, 2}，与 ART-UI-10 工作台的「抢修包 n / 2」一致。**先放下格，先取上格**：n = 2 两格都有箱；n = 1 只有下格有箱；n = 0 两格都空。',
      '- 港口买一件：新箱出现在上格（柜内 +1）。船上用一件：上格的箱子按取件动作离柜（柜内 −1），空格露出浅色地垫。',
      '- 同机位对照见 `sp-01-领用前后.png`：2 / 2 → 领用中 → 1 / 2 → 0 / 2，以及柜格近景三态。原始无标注图在 `renders/`。', '',
      '## 检查', '',
      '- 盒体面解析（所有朝向）：同一网格内、以及柜体 + 两只箱子的入柜组合，共面且重叠 > 1 mm² 的面 **0** 处。',
      '- 原始 FBX 水平三角形共面（`coplanar_raw.py`，与工程 check_port_assembly 同法）：单件 %d 处，入柜组合 %d 处。' % (CP['sets']['pieces']['positiveAreaPairs'], CP['sets']['stored']['positiveAreaPairs']),
      '- 与检修台参照件：柜体与两只箱子三角形相交 0；柜体最近 %s cm（%s），箱子 %s / %s cm；两格取件净空内没有参照件。' % (
          f1(C['lockerMinDistCm'][0]), C['lockerMinDistCm'][1].split('__')[0], f1(C['kitMinDistCm']['P_Kit0'][0]), f1(C['kitMinDistCm']['P_Kit1'][0])),
      '- 箱子与柜体：相交 0，最小间隙 %s cm（护角离导轨 0.1 cm，不接触）。' % f2(min(v['minGapCm'] for v in C['kitInLocker'].values())),
      '- 四轮机器人（胶囊 r 32 cm）：工位到柜体 %s cm、到取件净空 %s cm；等候点 → 工位路径到柜体 %s cm、到取件净空 %s cm。' % (
          f1(C['robotRootToLockerCm']), f1(C['robotRootToPickZonesCm']), f1(C['robotPathToLockerCm']), f1(C['robotPathToPickZonesCm'])), '',
      '## 文件', '',
      '- `fbx/SM_RepairKit.fbx`、`fbx/SM_KitLocker2.fbx`：各在自身原点，1 单位 = 1 cm，−Y 前 / Z 上（与 P1 机器人一致）。',
      '- `blend/RepairKit_locker.blend`：两件网格 + 摆好的柜体与两只箱子（P_Locker、P_Kit0 下格、P_Kit1 上格）+ 链接的检修台（相对路径，与 work/ 同深度）。',
      '- `data/kit.json`：分件、柜格、取件、摆放（作者系与 UE）、检查与渲染投影点；`data/build.json` 与 `stored/data/build.json`：共面检查用的单件与入柜组合；`data/coplanar-raw.json`。',
      '- `sp-01-领用前后.png`、`sp-02-分件.png`、`sp-03-摆放与净空.png`：评审图板（有标注）；`renders/`：无标注原图（1280×720，Cycles CPU）。', '',
      '## 仍需工程确认', '',
      '- 摆放只对 MAIN325 检修台参照（台体与地面）验证过；参照里没有检修台右端以外（作者系 y < −131）的舱壁，请按实船核对柜体占地和 48 cm 取件净空。',
      '- 没有附碰撞体；如采用，建议柜体按底柜、侧板、背板、顶盖、格底板分件做简单盒，箱子一个盒。',
      '- 泵芯罐 `part_02651` 是否收进抢修包、抢修包与 `spare` 布尔量如何对应，由工程决定。']
open(os.path.join(W, 'kit.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
readme = '\n'.join(['# ART-GP-011 · 抢修包与双格备件柜（staging-p0 候选）', '',
    '红隼舱内可领用的抢修备件：一只抢修包 `SM_RepairKit`（42 × 30 × 14 cm）和放在工程检修台右端的两格落地柜 `SM_KitLocker2`（48 × 38 × 116 cm）。沿用 ART-UI-10「港口买一件、船上用一件」：满格是带青色标识的灰色硬箱，取走后空格露出浅色地垫。没有覆盖 Unreal，冻结包均未改动；价格与工时留给工程，模型上不写字。', '',
    '- 柜体 UE 原点 %s cm，偏航 %s°；上格原点 UE %s，下格 %s；取件 = 抬 1 cm 后沿柜体 +X 外拉 48 cm。' % (vec(P['ueOrigin']), f1(P['ueYawDeg']), vec(P['slotsUe'][1]), vec(P['slotsUe'][0])),
    '- 与检修台、机器人和柜内箱子都无相交；共面检查 0 处。', '', '详见 `kit.md`。'])
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write(readme)
files = {'README.md': os.path.join(W, 'README-package.md'), 'kit.md': os.path.join(W, 'kit.md'), 'data/kit.json': os.path.join(W, 'data', 'kit.json'),
         'data/build.json': os.path.join(W, 'data', 'build.json'), 'stored/data/build.json': os.path.join(W, 'stored', 'data', 'build.json'),
         'data/coplanar-raw.json': os.path.join(W, 'data', 'coplanar-raw.json'), 'blend/RepairKit_locker.blend': os.path.join(W, 'blend', 'RepairKit_locker.blend'),
         'fbx/SM_RepairKit.fbx': os.path.join(W, 'fbx', 'SM_RepairKit.fbx'), 'fbx/SM_KitLocker2.fbx': os.path.join(W, 'fbx', 'SM_KitLocker2.fbx')}
for nme in ('sp-01-领用前后.png', 'sp-02-分件.png', 'sp-03-摆放与净空.png'): files[nme] = os.path.join(W, nme)
for r in D['renders']: files['renders/' + r['file']] = os.path.join(W, 'renders', r['file'])
for nme in sorted(os.listdir(SRC)):
    if os.path.isfile(os.path.join(SRC, nme)): files['source/' + nme] = os.path.join(SRC, nme)
json.dump({'inputs': FP, 'generator': 'sp_package.py'}, open(os.path.join(W, 'data', 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); files['data/inputs.json'] = os.path.join(W, 'data', 'inputs.json')
assert not os.path.exists(PKG), 'staging-p0 exists'
tmp = PKG + '.partial'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for rel, src in files.items():
    dst = os.path.join(tmp, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(tmp, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(tmp, *r.split('/'))), r) for r in sorted(files)))
for i in range(6):
    try: os.rename(tmp, PKG); break
    except OSError: time.sleep(3)
for line in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines():
    hh, rel = line.split('  ', 1); assert sha(os.path.join(PKG, *rel.split('/'))) == hh, rel
size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(PKG) for f in fs)
print('PACKAGE', PKG, 'files', len(files) + 1, '%.1f MB' % (size / 1e6), 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
