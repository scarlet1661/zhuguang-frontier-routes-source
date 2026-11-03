# ART-COMBAT-03 (Claude): freezes the 4B seat keyframes into staging-p0 - the 14 unannotated player images (7 keyframes x 720p / 1080p),
# the switchable comparison page (checked with real input), the two sheets, the engineering event map, the data, the checks, README and
# SHA256SUMS - then verifies it. Refuses to freeze if a fingerprinted input moved since the frames were composed.
# Usage: python fb_package.py <游戏 root> <package dir>
import sys, os, json, shutil, hashlib, subprocess, time
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work'); SRC = os.path.join(K, 'source'); PKG = os.path.join(K, 'staging-p0')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'
GA = 'Starship-Interior/artifacts/gameplay-art/'
INPUTS = [RT + 'Private/WayfarerPursuit.cpp', RT + 'Public/WayfarerPursuit.h', RT + 'Private/WayfarerClientHUD.cpp', RT + 'Private/WayfarerInterceptor317.inl',
          RT + 'Private/WayfarerCharacter.cpp', 'Starship-Unreal-Lab/Docs/舰载武器与防护.md', 'Starship-Unreal-Lab/Docs/文案评审/玩家界面文案必读.md',
          'Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/20261102-201920-playable273-encounter1080-2978f7fc/intercept-escaping.png',
          'Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/20261102-212726-playable273-encounter720-a9dd0822/intercept-escaping.png',
          'Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/20261102-201920-playable273-encounter1080-2978f7fc/intercept-contact.png',
          'Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/20261102-212726-playable273-encounter720-a9dd0822/intercept-contact.png',
          'Starship-Unreal-Lab/Automation/Evidence/Pursuit318-r3/normal/pursuit720.json',
          GA + 'ART-COMBAT-01-visual-integration-v1/staging-p1/blend/C01_encounter_preview.blend', GA + 'ART-COMBAT-01-visual-integration-v1/source-p1/c01_common.py',
          GA + 'ART-GP-010-K01-defense-grey-v1/staging-p1-socket-fix/source/k01d_design.py', GA + 'ART-GP-008-combat-feedback-v1/staging-p1/effects.json',
          GA + 'ART-GP-007-interceptor-grey-v1/staging-p1/assembly.json', GA + 'ART-UI-09-route-helm-v1/staging-p0/data/geometry.json',
          'Starship-Interior/artifacts/freight-art-v132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_Regular.ttf',
          'Starship-Interior/artifacts/freight-art-v132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_Medium.ttf']
FP = {rel: sha(rp(rel)) for rel in INPUTS}
SIM = json.load(open(os.path.join(W, 'data', 'sim.json'), encoding='utf-8')); HULL = json.load(open(os.path.join(W, 'data', 'hull.json'), encoding='utf-8'))
CMP = json.load(open(os.path.join(W, 'data', 'compose.json'), encoding='utf-8')); CHK = json.load(open(os.path.join(W, 'fb-check.json'), encoding='utf-8'))
moved = [v['base'] for v in CMP['sizes'].values() if FP['Starship-Unreal-Lab/' + v['base']] != v['baseSha256']]
assert not moved, ('inputs moved since compose', moved)
assert CHK['passed'], [k for k, v in CHK['run'].items() if not v]
I = {v['key']: v for v in CMP['images'].values() if v['size'] == '1080'}; KEYS = SIM['keys']; A, B = SIM['branches']['A'], SIM['branches']['B']
ev = lambda br, kind: next(e for e in br['events'] if e['kind'] == kind)
# ---------------------------------------------------------------- the switchable page
times = sorted({round(KEYS[k], 2) for k in KEYS})
DATA = {'times': times, 'branches': {'A': {str(round(KEYS[k], 2)): k for k in ('K0', 'A1', 'A2')}, 'B': {str(round(KEYS[k], 2)): k for k in ('K0', 'B1', 'B2', 'B3', 'B4')}},
        'alt': {k: '驾驶座视角，%s，%.1f 秒' % ('直飞' if k[0] in 'AK' else '侧转', KEYS[k]) for k in I},
        'note': {'A': '直飞：追兵一直在船后低处，背炮被船体挡住不开火，距离一路逼近，最后被截住。',
                 'B': '侧转：右转并压低机头，追兵进入风挡、背炮射界畅通；一轮点射近失，追兵中断攻击并横移转开，距离由逼近转为拉开。'}}
html = open(os.path.join(SRC, 'fb-sample.template.html'), encoding='utf-8').read().replace('/*@DATA@*/{}', json.dumps(DATA, ensure_ascii=False))
open(os.path.join(W, 'fb-sample.html'), 'w', encoding='utf-8', newline='\n').write(html)
DEP = os.path.join(os.path.expanduser('~'), '.cache', 'codex-runtimes', 'codex-primary-runtime', 'dependencies')
subprocess.run([os.path.join(DEP, 'node', 'bin', 'node.exe'), os.path.join(SRC, 'fb_viewer_check.js'), os.path.join(DEP, 'node', 'node_modules', 'playwright-core'),
                'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', os.path.join(W, 'fb-sample.html'), os.path.join(W, 'fb-viewer-check.json')], check=True)
VCH = json.load(open(os.path.join(W, 'fb-viewer-check.json'), encoding='utf-8')); assert VCH['passed'], VCH['errors']
# ---------------------------------------------------------------- documents
fc = HULL['fireControl']['B']; first = lambda reason: min(r['t'] for r in fc if r['reason'] == reason)
oc0, clear0 = first('OutOfArc'), first(None); burst = ev(B, 'TurretBurst'); sup = ev(B, 'RaiderSuppressed'); stab = ev(A, 'RaiderSolutionStable'); st0 = ev(A, 'RaiderSolutionStarted')
own = HULL['ownRounds']; ene = HULL['enemyRounds']; hit = [r for r in ene if r['hull']]; miss = [r for r in ene if not r['hull']]
lab = lambda k: '%s　%s' % tuple(I[k]['labels']); x = lambda k: I[k]['marker']['centre'][0]
P = SIM['proposals']; S0 = SIM['start']
rows = [
    ('K0', '共同', '决定时刻。自卫已许可；追兵在右后方低处，背炮到它的射线穿过艉部', '窗外无敌艇；右缘箭头 + 「%s」；卡片「自卫」下方「船体遮挡」' % lab('K0'),
     '`SelfDefenceAuthorized`、`AimInvalid{reason: HullOcclusion}`、`ContactTrack`'),
    ('A1', '直飞', '保持满载限速直飞，追兵仍在船后低处', '同 K0，读数「%s」；不画开火' % lab('A1'), '`AimInvalid{HullOcclusion}`（持续）'),
    ('A2', '直飞', '追兵在 %.1f 秒取得射击解，%.1f 秒保持满两秒（现装规则 Intercepted），随即一轮 4 发' % (st0['t'], stab['t']),
     '读数「%s」；%d 发近失的曳光从左下窗边掠过；%d 发打在艉部左下（座舱看不到，不画）' % (lab('A2'), len(miss), len(hit)),
     '`RaiderSolution{Stable}`、`RaiderFired` ×4、`RoundResolved{NearMiss}` ×%d / `{Hit}` ×%d' % (len(miss), len(hit))),
    ('B1', '侧转', '%.0f 秒起停推力，右转 %.0f°、再压低机头 %.0f°；%.1f 秒射线畅通，%.1f 秒点射 6 发' % (P['P2']['decideT'], P['P2']['yawDeg'], -P['P2']['pitchDeg'], clear0, burst['t']),
     '敌艇进入风挡（目标框 x %.0f）；读数「%s」；曳光从上方射向目标框' % (x('B1'), lab('B1')), '`AimValid`、`TurretBurst`、`RoundFired` ×6'),
    ('B2', '侧转', '6 发全部近失，最近 %.1f 米（GP007 外接球半径 7.0 米）' % min(r['closestToGp007M'] for r in own),
     '读数「%s」；目标框附近只有曳光，不画命中' % lab('B2'), '`RoundResolved{NearMiss}` ×6、`RaiderSuppressed`'),
    ('B3', '侧转', '追兵射击解清零，转向烧推力离开', '目标框横移到 x %.0f；读数转为「%s」；推进焰朝外' % (x('B3'), lab('B3')), '`RaiderBreakOff`'),
    ('B4', '侧转', '中断后 15 秒，追兵仍在风挡内，已拉开', '同一船姿下目标框横移到 x %.0f（共 %.0f px）；读数「%s」' % (x('B4'), x('B4') - x('B2'), lab('B4')), '`ContactTrack`（拉开）'),
]
events_md = '\n'.join([
    '# 4B 首轮无盾自卫 · 工程事件映射（staging-p0）', '',
    '依据《舰载武器与防护》第一、二、六、七节与《玩家界面文案必读》。运动用 MAIN318 现装追逐积分器（`WayfarerPursuit.cpp` 逐行移植：步长 0.02 秒，满载 2 m/s²、限速 120 m/s，GP007 3 m/s²、125 m/s，射击解 = 2150 米内、速度与视线夹角 cos > 0.94、保持 2 秒）。下面标「提案」的规则和全部事件名都是 4B 设计候选，桌面上尚未实现。', '',
    '## 起点（两条分支相同）', '',
    '- 红隼满载，%.0f m/s 直飞；GP007 在右后方 %.0f 米（方位 %.0f°），低于本船 %.0f°，%.0f m/s 沿现装追击线飞行。距离与 MAIN318 首次接触实拍的 2.4 km 相同。' % (
        S0['hauler']['v'][0], S0['raider']['rangeM'], S0['raider']['azDeg'], -S0['raider']['elDeg'], S0['raider']['speed']),
    '- 提案 P1：GP007 保持在本船下方 %.0f°（背炮的船体阴影，第二节「从盲区接近」），其余追击规则不变。' % -P['P1holdElDeg'],
    '- 自卫在 %.0f 秒（K0）已许可，两条分支一样。' % P['P2']['decideT'], '',
    '## 关键帧', '', '| 帧 | 分支 | 发生了什么 | 驾驶座看到什么 | 驱动事件 |', '|---|---|---|---|---|'] +
    ['| %s · %.1f 秒 | %s | %s | %s | %s |' % (k, KEYS[k], b, w, s, e) for k, b, w, s, e in rows] + ['',
    '## 炮控判定（冻结 K-01 船体逐 0.1 秒射线）', '',
    '- 从 T2 炮塔转轴到追兵的连线穿过船体 → `HullOcclusion`，界面只说「船体遮挡」；连线畅通但超出机械俯仰 −5° → `OutOfArc`；连线畅通、两炮口射线也畅通 → 可开火。',
    '- 直飞：0–%.1f 秒全程 `HullOcclusion`（连线在艉部上缘 x %.1f → %.1f 米处入船体，随追兵靠近而前移），从不开火。' % (
        A['endT'], HULL['fireControl']['A'][0]['hullHitUe'][0] / 100, HULL['fireControl']['A'][-1]['hullHitUe'][0] / 100),
    '- 侧转：%.1f 秒前 `HullOcclusion`，%.1f–%.1f 秒 `OutOfArc`（转向途中，没有关键帧落在这段；候选文案「超出射界」），%.1f 秒起畅通，静置 0.5 秒后于 %.2f 秒开火。' % (oc0, oc0, clear0, clear0, burst['t']),
    '- 自卫射击的 6 发都不擦本船船体；GP007 来袭 4 发中 %d 发近失（离船心 %s 米）、%d 发命中艉部左下（%s cm）。' % (
        len(miss), ' / '.join('%.1f' % r['closestToShipOriginM'] for r in miss), len(hit), ', '.join('(%.0f, %.0f, %.0f)' % tuple(r['hull']['pUe']) for r in hit)), '',
    '## MAIN318 要的六类数据', '',
    '「状态」列写明哪些字段已经现装、哪些是候选。', '',
    '| 数据 | 事件 · 字段 | 本样板的值 | 状态 |', '|---|---|---|---|',
    '| 开火许可 | `SelfDefenceAuthorized{on, t}` | %.1f 秒许可，两条分支相同 | 候选 |' % P['P2']['decideT'],
    '| 实际出膛 | `RoundFired{burstId, round, socket, t, launchCm, velocityMps}` | 侧转 %.2f–%.2f 秒 6 发，左右炮口交替；直飞 0 发 | 候选（G2 ownTurretFired 计划于 MAIN248） |' % (burst['t'], burst['t'] + 0.5),
    '| 瞄准失效 | `AimInvalid{weapon, reason, since, aimDeg, hullPointCm}` / `AimValid{since}` | 直飞全程 HullOcclusion；侧转 %.1f 秒前 HullOcclusion、%.1f–%.1f 秒 OutOfArc，%.1f 秒起有效 | 候选；冻结船体射线已算出 |' % (oc0, oc0, clear0, clear0),
    '| 近失 | `RoundResolved{result: NearMiss, closestM, targetId}` | 侧转 6 发 %.1f–%.1f 米；直飞来袭 %d 发 | 候选 |' % (min(r['closestToGp007M'] for r in own), max(r['closestToGp007M'] for r in own), len(miss)),
    '| 真实命中 | `RoundResolved{result: Hit, hitPointCm, normal, plate}` | 侧转 0 发；直飞来袭 %d 发打在艉部左下 | 候选；装甲后果留给尾盾样板与 4C |' % len(hit),
    '| 敌方改向 | `RaiderBreakOff{cause, byRound, closestM, breakDir, breakS}` + 现装 `InFiringSolution`、`Raider.Velocity` | %.2f 秒第 %d 发近失后射击解清零，转向离开 | 改向规则候选；射击解与速度现装 |' % (sup['t'], sup['byRound'] + 1), '',
    '## 事件字段（提案）', '',
    '| 事件 | 字段 | 谁消费 |', '|---|---|---|',
    '| `ContactTrack` | `contactId, rangeM, openingMps` | 目标框「x.x km」与趋势行「逼近 / 拉开 n m/s」（措辞取追逐演练 `WayfarerClientHUD.cpp:644`） |',
    '| `SelfDefenceAuthorized` | `on` | 遭遇卡「自卫」开关；可撤销，未发射的弹不再发射 |',
    '| `AimInvalid` / `AimValid` | `weapon: T2, reason: HullOcclusion / OutOfArc / MuzzleBlocked / TrackLost, aimDeg, hullPointCm` | 「自卫」旁只显示一个原因：船体遮挡 > 超出射界 > 炮口受阻 |',
    '| `TurretBurst` | `burstId, rounds 6, spacingS 0.1, aimShipDeg, leadPointCm, rangeM` | 炮控记录；一次许可内，追兵转开后停射（提案） |',
    '| `RoundFired` | `burstId, round, socket muzzle_l / muzzle_r, t, launchCm, velocityMps` | GP008 炮口焰与曳光（曳光 2.5 秒燃尽） |',
    '| `RoundResolved` | `round, result NearMiss / Hit / Expired, closestM, targetId, hitPointCm` | 只有 `Hit` 画命中；`NearMiss` 只留曳光 |',
    '| `RaiderSolution` | `state Started / Stable / Reset, heldS` | 现装 `InFiringSolution`；`Stable` = 现装 `Intercepted` |',
    '| `RaiderFired` | `round, muzzle, t` | 追兵自己的炮口与曳光（IF-35 targetFired） |',
    '| `RaiderSuppressed` / `RaiderBreakOff` | `byRound, closestM, breakS %.0f, breakDir` | 提案 P4：%.0f 米内掠过即清零射击解，%.0f 秒内全推力离开（一半远离、一半侧移），机首 %.0f°/s 转向推力方向 |' % (
        P['P4']['breakS'], P['P4']['suppressM'], P['P4']['breakS'], P['P4']['noseRateDegS']), '',
    '固定步长和稳定事件序号，30 / 60 / 120 fps 回放得到同样的命中与弹量（第七节工程边界）。', '',
    '## 数值出处', '',
    '- 现装：积分器、加速度与限速、2150 米 / 0.94 / 2 秒射击解、目标框与「%.1f km」格式、遭遇卡「敌对目标　截击艇」「脱离」、座舱底图（1080p MAIN317 r5、720p MAIN318 r3 的「脱离中」实拍，航行台「手动 120 m/s」）。',
    '- 提案：P1 低位接近 −10°；P2 右转 152°、压低 15°（现装手动转速 16°/s）；P3 一轮 6 发、0.1 秒、1200 m/s、6 mrad 固定散布环、0.5 秒静置；P4 40 米压制、15 秒脱离；P5 追兵一轮 4 发、0.25 秒、3 mrad。',
    '- 设计候选（玩家图上）：目标框下的趋势行、目标在窗外后方时的屏幕边缘箭头、遭遇卡里的「自卫」开关和「船体遮挡」。',
    '- 表现比例：2.2 km 外的 GP007 只有 3–7 px，加了观察者一侧的补光，让它像实拍里一样是一道灰影；转开时的推进焰按 GP008 推进卡长度 × 12 在 2D 画出。', '',
    '## 给 Codex 的观察', '',
    '1. 追逐演练用的是看向接触点的外部机位，敌艇始终钉在画面同一点（MAIN318 四组样本都在 x ≈ 719 / 1280）。驾驶座要靠「船姿不变时目标框的横移」读出转机，演练机位读不到这一点。',
    '2. 在机械俯仰 −5° 以内，冻结 K-01 船体从不挡住 T2（`data/probe.json`）。只有目标低于船体阴影（约 −8° 以下）时，射线才真正穿过船体；此时机械限位也已超出，原因按「船体遮挡」优先。',
    '3. 「脱离中」实拍里，出画的截击艇在原位留下半截「2.4 km」（p0r2 已报）；这里只在窗内抹掉，没有改动 HUD。'])
open(os.path.join(W, 'fb-events.md'), 'w', encoding='utf-8', newline='\n').write(events_md.replace('「%.1f km」', '「x.x km」'))
readme = '\n'.join([
    '# ART-COMBAT-03 · 4B 首轮无盾自卫 · 驾驶座关键帧（staging-p0）', '',
    '同一艘满载红隼、同一艘 GP007、同一起点，两条分支：直飞被截住，侧转让出背炮射界、一轮点射迫使追兵转开。全部画在驾驶座实拍上，720p 和 1080p 各一套，玩家图无标注。没有覆盖 Unreal，没有新增按键；Blender 只读打开冻结的 C01 场景，渲染 GP007 机体层。尾盾样板暂未开始。', '',
    '## 怎么看出转机', '',
    '- 直飞：追兵一直在船后低处，窗外看不到，只有右缘箭头和读数：%s → %s → %s。背炮被艉部挡住，「自卫」下方写「船体遮挡」，不画开火；%.1f 秒被截住，敌弹从窗边掠过，命中艉部的那发座舱看不到，不画。' % (lab('K0'), lab('A1'), lab('A2'), stab['t']),
    '- 侧转：转向后追兵进入风挡，「船体遮挡」消失，背炮点射，曳光从上方射向目标框；6 发全部近失，不画命中。追兵随即转开：船姿不变、星点不动，目标框从 x %.0f 横移到 %.0f，读数 %s → %s → %s。' % (x('B2'), x('B4'), lab('B2'), lab('B3'), lab('B4')), '',
    '## 文件', '',
    '- `player/`：K0、A1、A2、B1–B4 七帧 × 720p / 1080p，共 14 张无标注玩家图。',
    '- `fb-sample.html`：分支切换与时间步进（与 `player/` 放在一起打开，`?r=720|1080`）；按钮在画面外。',
    '- `fb-01-对照.png`：两条分支按时间对齐的拼板。`fb-02-趋势.png`：两条分支的距离曲线，以及侧转时敌艇在风挡中的横向位置。',
    '- `fb-03-工程对照.png`：弹道、遮挡与相对航迹——两条分支的相对航迹和两轮弹道、迎弹平面上的近失、T2 连线在船体侧视上的遮挡、炮控状态时间线。',
    '- `fb-events.md`：逐帧事件、炮控判定、提案事件字段和数值出处。',
    '- `data/`：`sim.json`（两条分支逐 0.02 秒）、`hull.json`（船体射线与 GP007 位姿）、`compose.json`（每张图的读数、标记位置和绘制内容）、`probe.json`（T2 机械限位内的遮挡扫描）。`renders/`：GP007 机体层。`source/`：全部脚本。', '',
    '## 核对', '',
    '`fb-check.json`：%d 项全过；`fb-viewer-check.json`：%d 项全过，无页面错误。' % (CHK['checks'], VCH['checks']), '',
    '- 窗外、遭遇卡和目标标记以外，每张图与实拍逐像素相同；旧「脱离中」卡被完全盖住；实拍星点和残留距离字样已清掉。',
    '- 船体射线判为遮挡的帧不画己方开火并显示「船体遮挡」；开火只在射线畅通后；己方 6 发不擦本船，离 GP007 最近 %.1f 米（外接球 7.0 米），不画命中；画出的敌弹都是近失。' % min(r['closestToGp007M'] for r in own),
    '- 直飞按现装规则被截住；侧转从未取得稳定射击解。距离趋势：直飞一路逼近，侧转由逼近转为拉开；同一船姿下目标框横移 %.0f px。' % (x('B4') - x('B2')),
    '- 两档位置一致（720p 标记在 1080p 的 2/3 处，误差 ≤ 1 px）。'])
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write(readme)
# ---------------------------------------------------------------- freeze
files = {}
for k in ('K0', 'A1', 'A2', 'B1', 'B2', 'B3', 'B4'):
    for r in ('720', '1080'): files['player/%s-%s.png' % (k, r)] = os.path.join(W, 'player', '%s-%s.png' % (k, r))
for n in ('fb-sample.html', 'fb-01-对照.png', 'fb-02-趋势.png', 'fb-03-工程对照.png', 'fb-events.md', 'fb-check.json', 'fb-viewer-check.json'): files[n] = os.path.join(W, n)
files['README.md'] = os.path.join(W, 'README-package.md')
for n in ('sim.json', 'hull.json', 'compose.json'): files['data/' + n] = os.path.join(W, 'data', n)
files['data/probe.json'] = os.path.join(W, 'probe.json')
for k in ('B1', 'B2', 'B3', 'B4'): files['renders/%s.png' % k] = os.path.join(W, 'renders', k + '.png')
for n in sorted(os.listdir(SRC)): files['source/' + n] = os.path.join(SRC, n)
json.dump({'inputs': FP, 'generator': 'fb_package.py'}, open(os.path.join(W, 'data', 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
files['data/inputs.json'] = os.path.join(W, 'data', 'inputs.json')
assert not os.path.exists(PKG), 'staging-p0 exists: frozen packages are never overwritten'
tmp = PKG + '.partial'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for rel, src in files.items():
    dst = os.path.join(tmp, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(tmp, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(tmp, *rel.split('/'))), rel) for rel in sorted(files)))
for i in range(6):   # the rename once hit WinError 5 (ART-UI-04 P1); retry a few seconds later
    try: os.rename(tmp, PKG); break
    except OSError:
        time.sleep(3)
entries = {}
for line in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines():
    h, rel = line.split('  ', 1); entries[rel] = h; assert sha(os.path.join(PKG, *rel.split('/'))) == h, rel
actual = {os.path.relpath(os.path.join(d, f), PKG).replace('\\', '/') for d, _, fs in os.walk(PKG) for f in fs}
assert actual == set(entries) | {'SHA256SUMS.txt'}, actual ^ (set(entries) | {'SHA256SUMS.txt'})
size = sum(os.path.getsize(os.path.join(PKG, *r.split('/'))) for r in actual)
print('PACKAGE', PKG, 'files', len(actual), '%.1f MB' % (size / 1e6), 'checks', CHK['checks'], VCH['checks'], 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
