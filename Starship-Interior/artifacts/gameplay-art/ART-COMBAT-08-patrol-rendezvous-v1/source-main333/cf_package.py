# ART-COMBAT-08 MAIN333 / 334 (Claude): freezes the conflict check into staging-main333 - one new unannotated player image per view (the
# independent diagnostic composition, seat and chase, 720p and 1080p), three boards (real-track evidence crops K1-K3, diagnostic, occlusion /
# rhythm / hooks / reuse), conflict-hooks.json and the scan / render / compose / prominence data, cf-conflict.md (real enemy bearing, frames,
# cameras, rhythm, occlusion, hooks, the 0.02 s sampling note, the MAIN333 locker review, the reused staging-p0 key frames with SHA), README,
# source-main333 and SHA256SUMS - then verifies. Refuses if a check failed, an input moved, or staging-main333 already exists.
# Usage: python cf_package.py <游戏 root> <package dir>
import sys, os, json, shutil, hashlib, time
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work-main333'); SRC = os.path.join(K, 'source-main333'); PKG = os.path.join(K, 'staging-main333'); P0 = os.path.join(K, 'staging-p0')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
GA = 'Starship-Interior/artifacts/gameplay-art/'; RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'; EV = 'Starship-Unreal-Lab/Automation/Evidence/'
C08 = GA + 'ART-COMBAT-08-patrol-rendezvous-v1/staging-p0/'
INPUTS = [C08 + 'SHA256SUMS.txt', C08 + 'data/rendezvous-beacons.json', C08 + 'data/beacons.json', C08 + 'data/compose.json',
          GA + 'ART-COMBAT-01-visual-integration-v1/staging-p1/blend/C01_encounter_preview.blend', GA + 'ART-GP-007-interceptor-grey-v1/staging-p1/assembly.json',
          GA + 'ART-FLIGHT-01-flight-visuals-v1/staging-p1/SHA256SUMS.txt', GA + 'ART-COMBAT-07-drive-pod-damage-v1/staging-p0/SHA256SUMS.txt',
          'Starship-Unreal-Lab/Docs/ArtRequests.md', 'Starship-Unreal-Lab/Docs/文案评审/玩家界面文案必读.md',
          RT + 'Private/WayfarerPursuit.cpp', RT + 'Private/WayfarerInterceptor317.inl', RT + 'Private/WayfarerFlightVisuals.cpp', RT + 'Private/WayfarerDrivePlumes330.inl',
          EV + 'Inset333/嵌入柜前后对照.jpg', EV + 'Inset333/clearance.json', EV + 'ShippingAcceptance/20261103-160022-playable273-locker1080-f4b447f9/locker-full.png',
          EV + 'ShippingAcceptance/20261103-160022-playable273-locker1080-f4b447f9/locker-pull.png', EV + 'ShippingAcceptance/20261103-160022-playable273-locker1080-f4b447f9/locker-one.png',
          EV + 'ShippingAcceptance/20261103-160022-playable273-locker1080-f4b447f9/locker-empty.png', EV + 'ShippingAcceptance/20261103-160753-playable273-supply720-e98f4cce/supply-locker.png']
FP = {rel: sha(rp(rel)) for rel in INPUTS}
CHK = json.load(open(os.path.join(W, 'cf-check.json'), encoding='utf-8')); assert CHK['passed'], [k for k, v in CHK['run'].items() if not v]
CF = json.load(open(os.path.join(W, 'data', 'conflict.json'), encoding='utf-8')); HK = json.load(open(os.path.join(W, 'data', 'conflict-hooks.json'), encoding='utf-8'))
PROM = json.load(open(os.path.join(W, 'data', 'prominence.json'), encoding='utf-8')); SCAN = json.load(open(os.path.join(W, 'data', 'scan.json'), encoding='utf-8'))
names = ['%s-diag-C-%s.png' % (v, r) for v in ('seat', 'chase') for r in ('720', '1080')]       # MAIN334: one new player image per view (two sizes)
assert all(os.path.exists(os.path.join(W, 'player', n)) for n in names)
DG = json.load(open(os.path.join(W, 'data', 'diag.json'), encoding='utf-8')); EB = SCAN['enemyBearing']; F002 = SCAN['installedFirstInFrame002']
assert abs(F002['t'] - 44.62) < 1e-6, F002
P0SUM = dict(reversed(l.split('  ', 1)) for l in open(os.path.join(P0, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines())
REUSE = ['player/%s-%s-C-%s.png' % (v, k, r) for v in ('seat', 'chase') for k in ('far', 'near', 'enter') for r in ('720', '1080')]
assert all(P0SUM[p] == sha(os.path.join(P0, *p.split('/'))) for p in REUSE)
O = SCAN['occlusion']; m = {k: (t, lab) for k, lab, t, _ in CF['moments']}
e = DG['diagnostic']['enemy']
md = ['# 航道门、接应三灯、敌艇同框时的方向识别（ART-COMBAT-08 · staging-main333 候选）', '',
      '依据 MAIN333 / MAIN334。沿用 staging-p0 的 C 三灯方案；P0 与 GP-011 保持冻结，已有实帧只列路径。没有改 Unreal、判定、航速、碰撞或存档。', '',
      '## 结论', '',
      '- **能直接选对方向**：白色三灯三角、同步长亮短灭；航道门是成对的琥珀 / 青绿短闪；敌艇无灯，只有红色括角 / 角框。三者在驾驶座和追尾里形状、节奏都不同，不靠颜色也分得开。',
      '- **真实航迹上三者从不同时出现**：敌艇在船后（见下），所以另做一张独立诊断构图，与真实航迹分开。',
      '- **补一条参数（C2，可选）**：400–1500 m 浮标用 LOD1，灯头不足 1 px，C 的灯点比 3 km 时暗小，也不比更近的航道浮标显眼。接应三灯在 400 m 外也叠现有光晕卡，挂灯头，最小 6 px。不新增网格；真实亮度以工程复测为准。', '',
      '## 真实航迹（现装推进舱抢修演练，rv_sim.py）', '',
      '- **敌艇方位**：配平航迹（A）全程在正后方 %.0f°、平飞，距离 %.2f → %.2f km；未配平打转（D）时船头会扫过它（%.2f s 方位约 %.0f°），最近 %.2f km。' % (
          EB['A']['minAbsBearingDeg'], EB['A']['rangeM'][1] / 1000, EB['A']['rangeM'][0] / 1000, EB['D']['atT'], EB['D']['minAbsBearingDeg'], EB['D']['rangeM'][0] / 1000),
      '- **同框（六分支每 0.1 s）**：航道灯 + 敌艇只在未配平背向时（D 31.8–34.7 s，接应在船后）；接应 + 航道灯在 D 40.6–41.8 / 43.9–44.1 s；接应 + 敌艇为 0。',
      '- **证据裁切**（`cf-01-真实航迹.png`，不作为玩家图）：K1 %.2f s 背向时窗里只有航道门与敌艇括角、没有白色三角；K2 %.2f s 驾驶座左窗框立柱瞬时拆开三角；K3 %.2f s 离开立柱后完整。' % (
          m['k1'][0], m['k2'][0], m['k3'][0]),
      '- **采样说明**：现装外视右灯首次进画框在 **%.2f s**（距球心 %.2f m，0.02 s 步长复算，与 MAIN334 一致）；staging-p0 写的 45.02 s 是每 0.5 s 采样的首个命中，以 %.2f s 为准。' % (
          F002['t'], F002['zoneM'], F002['t']), '',
      '## 独立诊断构图（非演练航迹；每个视角一张玩家图）', '',
      '- 真实部分：分支 A %.2f s（接应 %.2f km 正前方，配平 39 %%，C 亮相），机位、船况、星场同 staging-p0。' % (DG['diagnostic']['t'], DG['frames']['seat-diag-C-720.png']['zoneDistanceM'] / 1000),
      '- 诊断部分：接应前方三道航道门（X 4500 / 4200 / 3900 m，±52 m，低 12 m，按现装进近规则闪：近接应的一道双闪）；GP007 放在前右 %.0f°、高 %.0f°、%.1f km，以 %.0f m/s 横越。' % (
          e['bearingDeg'], e['elevationDeg'], e['rangeM'] / 1000, e['speedMs']),
      '- 玩家图：`player/seat-diag-C-{720,1080}.png`、`player/chase-diag-C-{720,1080}.png`；读图见 `cf-02-诊断构图.png`。', '',
      '## 机位', '',
      '- 驾驶座：ART-COMBAT-01 座位相机 (725, 0, 187) cm，沿航向，76°；驾驶卡、主仪表、来袭标记沿用 ART-COMBAT-06 合成（窗内括角，船后箭头）。',
      '- 追尾：staging-p0 提案，船后 40 m、上 11 m，沿航向，下俯 9°，64°；敌艇用现装红色角框（720p 约 29 px）。', '',
      '## 节奏', '',
      '- 航道门：槽位 0 / 1（船后第二对）双闪，槽位 2 / 3 单闪（相位 +0.5 s），每秒一次，亮 0.18 s，平时 1、闪时 6。',
      '- 接应 C / C2：三灯同步，1.2 s 一周，前 0.3 s 灭，其余 6；进入后常亮。A 现装为单闪（相位 +0.75 s）。',
      '- 敌艇：无灯；红色角框在演练中常显。三帧前后的时间轴见 `cf-03-遮挡与节奏.png`。', '',
      '## 遮挡条件', '',
      '- 配平各分支：三灯从远处起始终在窗内与画面内，进入前 %.1f s（驾驶座）/ %.2f s（追尾）离开；从不落到驾驶卡下，追尾从不被船体挡住。' % (O['A']['end'] - O['A']['seat']['allThreeVisibleUntil'], O['A']['end'] - O['A']['chase']['allThreeVisibleUntil']),
      '- 未配平各分支：接应灯只有 1/5–1/3 的时间在窗内；扫过窗沿时窗框立柱会瞬时拆开三角（立柱占比 0.3–1.2 %）。',
      '- 航道灯与接应灯同框时最近相距 %.0f px（1080p 驾驶座），不会叠在一起。' % O['D']['seat']['closestLaneToZonePx1080'][0], '',
      '## 灯点显眼程度（720p）', '', '| 画面 | 峰值 / 亮像素 |', '|---|---|'] + ['| %s | %s |' % (a, b) for a, b in PROM['rows']] + [
      '', '## 挂点与参数（`data/conflict-hooks.json`）', '', '| 项 | 内容 |', '|---|---|'] + ['| %s | %s |' % (a, b.replace('|', '\\|')) for a, b in HK['table']] + [
      '', '## MAIN333 嵌入柜复核', '',
      '- 实拍 `Inset333/嵌入柜前后对照.jpg`、`ShippingAcceptance/20261103-160022-…locker1080-f4b447f9/locker-{full,pull,one,empty}.png`、`…160753-…supply720-e98f4cce/supply-locker.png`。',
      '- 满柜两包、青色提手、抽出方向（正对玩家外抽）、只余一包、空柜浅色地垫在 720p / 1080p 都清楚；不提局部返修。720p 补给后的取景里准星落在格下沿、未见 E 提示，属交互取景，不是柜体识别问题。', '',
      '## 复用清单（已有实帧，不重渲，路径与 SHA256）', '', '| 文件 | SHA256 |', '|---|---|'] + ['| `%s%s` | `%s` |' % (C08, p, P0SUM[p]) for p in REUSE] + [
      '', '另：现装外视实拍 `ShippingAcceptance/20261103-120013-…patch1080-767e3c72/patch-{limited,arrival}.png` 与 720 对应件（SHA 见 staging-p0 `data/inputs.json`）。', '',
      '## 文件', '',
      '- `player/`：每个视角一张无标注玩家图（独立诊断构图）`<seat|chase>-diag-C-<720|1080>.png`。',
      '- `cf-01-真实航迹.png`（敌艇方位、同框统计、K1–K3 证据裁切）、`cf-02-诊断构图.png`、`cf-03-遮挡与节奏.png`（遮挡、显眼程度、节奏、挂点、复用、采样说明）。',
      '- `data/`：`conflict-hooks.json`（工程字段）、`scan.json`（六分支可见性、同框区间、敌艇方位、0.02 s 进画复算）、`diag.json`、`conflict.json`、`compose-conflict.json`、`prominence.json`、`inputs.json`；`cf-check.json`；`source-main333/`。']
open(os.path.join(W, 'cf-conflict.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
readme = '\n'.join(['# ART-COMBAT-08 · 航道门、接应三灯、敌艇同框时的方向识别（staging-main333 候选）', '',
    '沿用 staging-p0 的 C 三灯方案。真实航迹上敌艇在正后方，三者从不同时出现；另交一张独立诊断构图（驾驶座、追尾各一张），玩家靠形状和节奏能直接选对方向。可选补一条中距光晕参数（C2）。', '',
    '敌艇方位、同框统计、遮挡条件、节奏、挂点、复用清单与 0.02 s 采样说明见 `cf-conflict.md`；工程字段在 `data/conflict-hooks.json`。'])
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write(readme)
files = {'README.md': os.path.join(W, 'README-package.md'), 'cf-conflict.md': os.path.join(W, 'cf-conflict.md'), 'cf-check.json': os.path.join(W, 'cf-check.json')}
for n in sorted(os.listdir(os.path.join(W, 'boards'))): files[n] = os.path.join(W, 'boards', n)
for n in names: files['player/' + n] = os.path.join(W, 'player', n)
for n in ('conflict-hooks.json', 'scan.json', 'diag.json', 'conflict.json', 'compose-conflict.json', 'prominence.json'): files['data/' + n] = os.path.join(W, 'data', n)
for n in sorted(os.listdir(SRC)):
    if os.path.isfile(os.path.join(SRC, n)) and n.endswith(('.py', '.ps1')): files['source-main333/' + n] = os.path.join(SRC, n)
json.dump({'inputs': FP, 'reusedStagingP0': {C08 + p: P0SUM[p] for p in REUSE}, 'generator': 'cf_package.py'}, open(os.path.join(W, 'data', 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
files['data/inputs.json'] = os.path.join(W, 'data', 'inputs.json')
assert not os.path.exists(PKG), 'staging-main333 exists'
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
