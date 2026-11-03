# ART-COMBAT-08 (Claude): freezes the 巡逻接应区识别 candidate into staging-p0 - 36 unannotated player frames (seat / chase x 远处辨认 / 接近边界 /
# 进入接应 x A / B / C x 720p / 1080p), four boards, the engineering hooks (rendezvous-beacons.json), beacons / compose / extras data, the branch-A
# track, rv-beacons.md (cameras, triggers, resource references with SHA), README, source and SHA256SUMS - then verifies. Refuses if a check
# failed, an input moved, or staging-p0 already exists.
# Usage: python rv_package.py <游戏 root> <package dir>
import sys, os, json, shutil, hashlib, time
import numpy as np
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work'); SRC = os.path.join(K, 'source'); PKG = os.path.join(K, 'staging-p0')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
GA = 'Starship-Interior/artifacts/gameplay-art/'; RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'; EV = 'Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/'
F01, C06, C07, G08 = GA + 'ART-FLIGHT-01-flight-visuals-v1/staging-p1/', GA + 'ART-COMBAT-06-drive-repair-v1/', GA + 'ART-COMBAT-07-drive-pod-damage-v1/staging-p0/', GA + 'ART-GP-008-combat-feedback-v1/staging-p1/'
INPUTS = [GA + 'ART-COMBAT-01-visual-integration-v1/staging-p1/blend/C01_encounter_preview.blend', GA + 'ART-COMBAT-01-visual-integration-v1/source-p1/c01_common.py',
          C06 + 'staging-p0/SHA256SUMS.txt', C06 + 'staging-p0/data/pod.json', C06 + 'source/dp_sim.py', C06 + 'source/dp_compose.py', C07 + 'SHA256SUMS.txt'] + \
         [C07 + 'textures/T_K01_DriveBreach_%s.png' % t for t in ('BC', 'N', 'ORM')] + \
         [F01 + f for f in ('SHA256SUMS.txt', 'markers.json', 'fbx/SM_MK_NavBuoy_LOD0.fbx', 'fbx/SM_MK_NavBuoy_LOD1.fbx', 'fbx/SM_MK_BuoyFarCard.fbx', 'textures/T_MK_BeaconHalo.png')] + \
         [G08 + 'SHA256SUMS.txt', G08 + 'effects.json', G08 + 'textures/standard/T_GP008_thrust.png', 'Starship-Unreal-Lab/Docs/ArtRequests.md', 'Starship-Unreal-Lab/Docs/文案评审/玩家界面文案必读.md'] + \
         [RT + p for p in ('Public/WayfarerPursuit.h', 'Private/WayfarerPursuit.cpp', 'Private/WayfarerInterceptor317.inl', 'Private/WayfarerFlightVisuals.cpp',
                           'Private/WayfarerDrivePlumes330.inl', 'Private/WayfarerClientHUD.cpp')] + \
         [EV + p for p in ('20261102-201920-playable273-encounter1080-2978f7fc/intercept-escaping.png', '20261102-212726-playable273-encounter720-a9dd0822/intercept-escaping.png',
                           '20261103-120013-playable273-patch1080-767e3c72/patch-limited.png', '20261103-120013-playable273-patch1080-767e3c72/patch-arrival.png',
                           '20261103-120013-playable273-patch1080-767e3c72/phase-80.json', '20261103-120131-playable273-patch720-f7840875/patch-limited.png',
                           '20261103-120131-playable273-patch720-f7840875/patch-arrival.png', '20261103-120131-playable273-patch720-f7840875/phase-80.json')]
FP = {rel: sha(rp(rel)) for rel in INPUTS}
CHK = json.load(open(os.path.join(W, 'rv-check.json'), encoding='utf-8')); assert CHK['passed'], [k for k, v in CHK['run'].items() if not v]
CMP = json.load(open(os.path.join(W, 'data', 'compose.json'), encoding='utf-8')); BEA = json.load(open(os.path.join(W, 'data', 'beacons.json'), encoding='utf-8'))
HK = json.load(open(os.path.join(W, 'data', 'rendezvous-beacons.json'), encoding='utf-8')); SIM = json.load(open(os.path.join(W, 'data', 'sim.json'), encoding='utf-8'))
I = CMP['images']; MOM = ['far', 'near', 'enter']; VARS = ['A', 'B', 'C']; MNAME = {'far': '远处辨认', 'near': '接近边界', 'enter': '进入接应'}
names = ['%s-%s-%s-%s.png' % (v, k, var, r) for v in ('seat', 'chase') for k in MOM for var in VARS for r in ('720', '1080')]
assert all(n in I and os.path.exists(os.path.join(W, 'player', n)) for n in names) and len(names) == 36
for v in ('seat', 'chase'):                                                  # 720p lamp positions at 2/3 of 1080p
    for k in MOM:
        for var in VARS:
            a = np.array([l['xy'] for l in I['%s-%s-%s-720.png' % (v, k, var)]['lamps']]); b = np.array([l['xy'] for l in I['%s-%s-%s-1080.png' % (v, k, var)]['lamps']]) * 2 / 3
            assert np.abs(a - b).max() <= 1.0, (v, k, var, (a - b).tolist())
# trimmed track: branch A every 0.1 s plus the end
A = SIM['samples']['A']; keep = [s for i, s in enumerate(A) if i % 5 == 4] + ([A[-1]] if (len(A) - 1) % 5 != 4 else [])
json.dump({'generator': 'rv_sim.py (branch A only, every 0.1 s)', 'installed': SIM['installed'], 'shipping': SIM['shipping'], 'gate': SIM['gate'], 'summaryA': SIM['summary']['A'],
           'otherBranches': {k: {kk: v[kk] for kk in ('result', 'end', 'gateMissM')} for k, v in SIM['summary'].items() if k != 'A'}, 'samples': keep},
          open(os.path.join(W, 'data', 'track-A.json'), 'w', encoding='utf-8'), ensure_ascii=False, default=float)
im = lambda v, k, var, r='1080': I['%s-%s-%s-%s.png' % (v, k, var, r)]
fd = lambda m: ('%.2f km' % (m / 1000)) if m >= 1000 else ('%.0f m' % m)
inst = CMP['installed']; first = CMP['installedFirstInFrame']; off = abs(inst['limited-1080']['zoneYawFromAxisDeg'])
md = ['# 巡逻接应区识别（ART-COMBAT-08 · staging-p0 候选）', '',
      '依据 MAIN331 / MAIN332。沿用现装接应区（`Field.Patrol`，半径 38 m）、ART-FLIGHT-01 航标原件和推进舱抢修演练航迹；不改 Unreal、判定、航速、碰撞或存档。', '',
      '## 结论', '',
      '- **推荐 C 三灯**：接应区左 / 右 / 顶三盏现有浮标，白光，三灯同步长亮短灭（1.2 s，灭 0.3 s），远景卡最小 6 px，进入后常亮。',
      '- 形状（三角）与节奏（长亮短灭）区分接应信号：航道门是两点短闪，敌艇是无灯暗点加红色角框。灰度、色弱、640 × 360 下仍成立。',
      '- 不补新件：只改 Tint、节奏、远景卡下限，加一个参考点。', '',
      '## 三帧（配平 + 派轮机员，47.72 s 进入，与 Shipping 767e3c72 / f7840875 一致）', '',
      '| 帧 | 时间 | 距边界 | 演练状态 | 航速 |', '|---|---|---|---|---|']
for k in MOM:
    m = im('seat', k, 'A'); md.append('| %s | %.2f s | %s | %s | %.0f m/s |' % (MNAME[k], m['t'], fd(max(0.0, m['zoneM'] - 38.0)), m['status'], m['speed']))
md += ['', '静帧取各方案最常见相位（A 暗相，B / C 亮相）；另一相位见 `rv-03-识别检验.png`。', '',
       '| 方案 | 灯 | 颜色 | 节奏 | 远景卡最小 |', '|---|---|---|---|---|',
       '| A 现装 | 左 / 右 ±38 m | 琥珀 / 青绿 | 每秒单闪 0.18 s（平时 1，闪 6） | 3 px |',
       '| B 节奏 | 左 / 右 | 同 A | 同步长亮短灭 1.2 s（灭 0.3 s，亮 6） | 6 px |',
       '| C 三灯 | 左 / 右 / 顶，半径 38 m | 白 | 同 B | 6 px |', '',
       '## 机位', '',
       '- 驾驶座：ART-COMBAT-01 座位相机，眼点 (725, 0, 187) cm，沿航向水平，76°。演练没有驾驶座视角，此为同一航迹的座位相机；驾驶卡、主仪表与身后来袭标记沿用 ART-COMBAT-06。',
       '- 追尾（提案，接应段）：船后 40 m、上 11 m，沿航向，下俯 9°，64°。',
       '- 现装演练外视：惯性系 (−35, −32, 15.5) m 对准船身，64°；接应区偏离视轴 %.0f°（半视角 32°），右灯到 %.2f s（距中心 %.0f m）才进画面。进入时右灯投影 (%.0f, %.0f)，与 `patch-arrival.png` 实拍 (1040, ~292) 相符。' % (
           off, first['t'], first['zoneM'], inst['enter-1080']['px']['right'][0], inst['enter-1080']['px']['right'][1]),
       '- 驾驶座在进入接应那一刻窗内看不到接应灯（三灯在侧向 51° 外）；追尾提案中左右灯在画面两侧。', '',
       '## 触发条件与挂点（`data/rendezvous-beacons.json`）', '',
       '| 项 | 内容 |', '|---|---|'] + ['| %s | %s |' % (a, b.replace('|', '\\|')) for a, b in HK['table']] + ['', '## 资源引用（冻结，只引用不重渲）', '',
       '| 资源 | 路径 | SHA256 |', '|---|---|---|']
REFS = [('ART-FLIGHT-01 P1 清单', F01 + 'SHA256SUMS.txt'), ('浮标 LOD0', F01 + 'fbx/SM_MK_NavBuoy_LOD0.fbx'), ('浮标 LOD1', F01 + 'fbx/SM_MK_NavBuoy_LOD1.fbx'),
        ('远景卡', F01 + 'fbx/SM_MK_BuoyFarCard.fbx'), ('光晕贴图', F01 + 'textures/T_MK_BeaconHalo.png'), ('航标规格', F01 + 'markers.json'),
        ('ART-COMBAT-07 清单（破口贴花）', C07 + 'SHA256SUMS.txt'), ('ART-COMBAT-06 清单（命中点、座位合成）', C06 + 'staging-p0/SHA256SUMS.txt'),
        ('GP008 清单（尾焰）', G08 + 'SHA256SUMS.txt'), ('C01 场景（红隼外壳）', GA + 'ART-COMBAT-01-visual-integration-v1/staging-p1/blend/C01_encounter_preview.blend')]
md += ['| %s | `%s` | `%s` |' % (a, b, FP[b]) for a, b in REFS]
md += ['', '## 需要工程确认', '',
       '- 亮度按一张实拍（进入时右灯 LOD0）校准，远景卡沿用同一系数；请在引擎里看 2–3 km 的实际亮度。',
       '- 顶灯需要第 7 个浮标槽，或占用船后航道门的 0 / 1 槽。',
       '- 「进入」要显式设为常亮：演练时钟在结果处停止，现装灯会定格在当时相位。', '',
       '## 文件', '',
       '- `player/`：36 张无标注玩家图 `<seat|chase>-<far|near|enter>-<A|B|C>-<720|1080>.png`（far = 远处辨认，near = 接近边界，enter = 进入接应）。',
       '- 图板 `rv-01-驾驶座.png`、`rv-02-追尾.png`、`rv-03-识别检验.png`、`rv-04-挂点与触发.png`。',
       '- `data/`：`rendezvous-beacons.json`（工程字段）、`beacons.json`、`beacons-extras.json`、`compose.json`、`track-A.json`、`inputs.json`；`rv-check.json`；`source/`。']
open(os.path.join(W, 'rv-beacons.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
readme = '\n'.join(['# ART-COMBAT-08 · 巡逻接应区识别（staging-p0 候选）', '',
    '推进舱抢修演练航迹上，驾驶座与追尾各三帧（远处辨认、接近边界、进入接应），现装 A、节奏 B、三灯 C 同机位对照。推荐 C：三盏现有浮标成三角，白光，同步长亮短灭；不补新件。', '',
    '机位、触发条件与资源引用见 `rv-beacons.md`；工程字段在 `data/rendezvous-beacons.json`。'])
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write(readme)
files = {'README.md': os.path.join(W, 'README-package.md'), 'rv-beacons.md': os.path.join(W, 'rv-beacons.md'), 'rv-check.json': os.path.join(W, 'rv-check.json')}
for n in sorted(os.listdir(os.path.join(W, 'boards'))): files[n] = os.path.join(W, 'boards', n)
for n in names: files['player/' + n] = os.path.join(W, 'player', n)
for n in ('rendezvous-beacons.json', 'beacons.json', 'beacons-extras.json', 'compose.json', 'track-A.json'): files['data/' + n] = os.path.join(W, 'data', n)
for n in sorted(os.listdir(SRC)):
    if os.path.isfile(os.path.join(SRC, n)): files['source/' + n] = os.path.join(SRC, n)
json.dump({'inputs': FP, 'generator': 'rv_package.py'}, open(os.path.join(W, 'data', 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
files['data/inputs.json'] = os.path.join(W, 'data', 'inputs.json')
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
