# ART-COMBAT-05 (Claude): freezes "tail shield or T2 arc" into staging-p0 - 20 unannotated player images (5 moments x seat / third x
# 720p / 1080p), the clickable sample (checked with real input), three sheets, the event map, data, checks, README and SHA256SUMS - then
# verifies it. Refuses to freeze if a fingerprinted capture moved since the frames were composed, or if staging-p0 already exists.
# Usage: python sh_package.py <游戏 root> <package dir>
import sys, os, json, shutil, hashlib, subprocess, time
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work'); SRC = os.path.join(K, 'source'); PKG = os.path.join(K, 'staging-p0')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'; GA = 'Starship-Interior/artifacts/gameplay-art/'; EVD = 'Starship-Unreal-Lab/Automation/Evidence/'
INPUTS = [RT + 'Private/WayfarerPursuit.cpp', RT + 'Public/WayfarerPursuit.h', 'Starship-Unreal-Lab/Docs/ArtRequests.md', 'Starship-Unreal-Lab/Docs/舰载武器与防护.md',
          'Starship-Unreal-Lab/Docs/文案评审/玩家界面文案必读.md',
          EVD + 'ShippingAcceptance/20261102-201920-playable273-encounter1080-2978f7fc/intercept-escaping.png',
          EVD + 'ShippingAcceptance/20261102-212726-playable273-encounter720-a9dd0822/intercept-escaping.png',
          EVD + 'ShippingAcceptance/20261102-201920-playable273-encounter1080-2978f7fc/intercept-clear.png',
          EVD + 'ShippingAcceptance/20261102-212726-playable273-encounter720-a9dd0822/intercept-clear.png',
          GA + 'ART-COMBAT-01-visual-integration-v1/staging-p1/blend/C01_encounter_preview.blend', GA + 'ART-COMBAT-01-visual-integration-v1/source-p1/c01_common.py',
          GA + 'ART-GP-010-K01-defense-grey-v1/staging-p1-socket-fix/source/k01d_design.py', GA + 'ART-GP-008-combat-feedback-v1/staging-p1/effects.json',
          GA + 'ART-GP-007-interceptor-grey-v1/staging-p1/assembly.json', GA + 'ART-UI-09-route-helm-v1/staging-p0/data/geometry.json',
          GA + 'ART-COMBAT-03-4b-first-fire-v1/staging-p0/data/probe.json', GA + 'ART-COMBAT-02-shield-exchange-v1/work/textures/T_SX_shield_hit.png',
          GA + 'ART-COMBAT-02-shield-exchange-v1/work/textures/T_SX_shield_field.png',
          'Starship-Interior/artifacts/freight-art-v132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_Regular.ttf',
          'Starship-Interior/artifacts/freight-art-v132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_Medium.ttf']
FP = {rel: sha(rp(rel)) for rel in INPUTS}
SIM = json.load(open(os.path.join(W, 'data', 'sim.json'), encoding='utf-8')); HULL = json.load(open(os.path.join(W, 'data', 'hull.json'), encoding='utf-8'))
CMP = json.load(open(os.path.join(W, 'data', 'compose.json'), encoding='utf-8')); CHK = json.load(open(os.path.join(W, 'sh-check.json'), encoding='utf-8'))
for r, v in CMP['sizes'].items():
    assert FP['Starship-Unreal-Lab/' + v['seatBase']] == v['seatBaseSha256'] and FP['Starship-Unreal-Lab/' + v['chaseTabs']] == v['chaseTabsSha256'], ('capture moved', r)
assert CHK['passed'], [k for k, v in CHK['run'].items() if not v]
KEYS = SIM['keys']; S, T = SIM['branches']['S'], SIM['branches']['T']; SH = SIM['proposals']['SH']
evt = lambda br, kind: [e for e in br['events'] if e['kind'] == kind]
C_ = CMP['style']['card']; y0 = C_['bottom'] - C_['height']
DATA = {'evadeBox': [965, y0 + 66, 1102, y0 + 111],
        'alt': {'K1': 'GP007 已对准，自卫未开', 'S2': '守尾盾，GP007 第一发出膛', 'S3': '同一发撞上尾盾', 'T2': '自卫已开、侧滑 22°，GP007 第一发出膛', 'T3': '同一发打在右舷艉部装甲，背炮开火'},
        'note': {'K1': '追兵已对准。点卡片上的「自卫」或按 F：导航侧滑让出背炮射界；点「下一刻」：船尾继续对着追兵，用尾盾迎弹。',
                 'S2': '船尾对着追兵，GP007 第一发出膛。', 'S3': '同一发在艉后 8 m 撞上尾盾；主仪表尾盾弧余量下降。',
                 'T2': '自卫已开，导航侧滑 22°，背炮转向追兵；GP007 第一发出膛。', 'T3': '同一发越出盾区，打在右舷艉部装甲；背炮开火；主仪表右后方标受击。损伤后果不在玩家图里预报。'}}
html = open(os.path.join(SRC, 'sh-sample.template.html'), encoding='utf-8').read().replace('/*@DATA@*/{}', json.dumps(DATA, ensure_ascii=False))
open(os.path.join(W, 'sh-sample.html'), 'w', encoding='utf-8', newline='\n').write(html)
DEP = os.path.join(os.path.expanduser('~'), '.cache', 'codex-runtimes', 'codex-primary-runtime', 'dependencies')
subprocess.run([os.path.join(DEP, 'node', 'bin', 'node.exe'), os.path.join(SRC, 'sh_viewer_check.js'), os.path.join(DEP, 'node', 'node_modules', 'playwright-core'),
                'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', os.path.join(W, 'sh-sample.html'), os.path.join(W, 'sh-viewer-check.json')], check=True)
VCH = json.load(open(os.path.join(W, 'sh-viewer-check.json'), encoding='utf-8')); assert VCH['passed'], VCH['errors']
# ---------------------------------------------------------------- documents
hS, hT = HULL['hits']['S'], HULL['hits']['T']; refs = HULL['references']; permit = evt(T, 'FirePermitOn')[0]['t']
own = T['ownFired']; brk = evt(T, 'RaiderBreak'); i0 = next(e['t'] for e in evt(S, 'ShieldIntercept') if e['round'] == 0)
cm = lambda v: ', '.join('%.0f' % x for x in v)
md = ['# 守尾盾还是开背炮 · 事件与参数（staging-p0）', '',
      '依据 MAIN320、MAIN321、《舰载武器与防护》与《玩家界面文案必读》。运动、背炮火控、侧滑和追兵侧闪逐行移植 MAIN319 `WayfarerPursuit.cpp`；初局为演练初态（2400 m、双方 80 m/s、GP007 正后方）。尾盾与 GP007 第一轮还击（沿用 ART-COMBAT-04 提案 P1）是候选。', '',
      '## 一个初局、一发来弹、两种处置', '',
      '- 共同：%.2f 秒追兵取得射击解（K1 = %.2f 秒，卡片上「自卫」未开）；%.2f 秒 GP007 第 1 发出膛，两分支是同一发（同一出膛点、同一速度）。' % (S['solutionT'], KEYS['K1'], S['fireT']),
      '- 守尾盾（S）：「自卫」保持关闭，导航让船尾对着追兵。第 1 发 %.2f 秒在艉后 8 m 撞上尾盾，入盾点偏离盾轴 %.1f°；第 2–4 发同样落在盾上。背炮在正后方 ±5° 的线缆死角内，不开火。' % (i0, hS[0]['shield']['offAxisDeg']),
      '- 开背炮（T）：%.2f 秒打开「自卫」，导航按现装 16°/s 侧滑到 22°，背炮 70°/s 转向，%.2f 秒首发，追兵按现装规则侧闪（%s）。同一发的入盾点偏离盾轴 %.1f° > %d°，越出盾区，%.2f 秒打在右舷艉部 (%s) cm；第 2 发打在右舷艉部侧板，第 3、4 发掠过。' % (
          permit, own[0]['t'], '%.2f 秒' % brk[0]['t'] if brk else '无', hT[0]['shield']['offAxisDeg'], SH['halfAngleDeg'], hT[0]['hit']['t'], cm(hT[0]['hit']['pointUe'])), '',
      '## 关键帧', '', '| 帧 | 驾驶座 | 第三人称 |', '|---|---|---|',
      '| K1 · %.2f 秒（共同） | 正后方标记带瞄准圈；卡片「脱离」「自卫」（关）；主仪表候选件显示尾盾弧（满）和追兵方位 | 追逐演练机位：船体 + GP007（瞄准圈） |' % KEYS['K1'],
      '| S2 · %.2f 秒 | 标记双圈 | 追逐演练机位：GP007 炮口焰 |' % KEYS['S2'],
      '| S3 · %.2f 秒 | 窗内无光；主仪表尾盾弧亮段降到 16/30，盾弧上标拦截方位 | 外部环绕（右舷后方）：艉后两处盾面六角光贴在实际拦截点 |' % KEYS['S3'],
      '| T2 · %.2f 秒 | 「自卫」开；星空随 22° 侧滑转动；标记移到右后 | 追逐演练机位：船侧滑、背炮转向、GP007 炮口焰 |' % KEYS['T2'],
      '| T3 · %.2f 秒 | 窗内无光；主仪表右后方（盾弧外）标装甲受击 | 同一外部环绕：右舷艉部推进舱火花贴船体交点，背炮炮口焰 |' % KEYS['T3'], '',
      '## 可定位参照（红隼坐标，厘米）', '', '| 参照 | 坐标 | 说明 |', '|---|---|---|',
      '| 舰尾 | (%s) | 艉面中线，从正后方沿 +X 射线落在冻结船体上 |' % cm(refs['stern']),
      '| 盾区边缘 | (%s) | 8 m 盾冠上偏离盾轴 %d° 的点，在 T 分支来弹一侧（右舷） |' % (cm(refs['shieldEdge']), SH['halfAngleDeg']),
      '| 装甲命中点 | (%s) | T 分支第 1 发的冻结船体射线交点 |' % cm(refs['armourHit']),
      '| 盾面拦截点 | (%s) | S 分支第 1 发进入盾冠的点 |' % cm(refs['shieldIntercept']), '',
      '屏幕位置见 `data/hull.json` 的 `referenceScreens`，标在 `sh-03-参照.png`。', '',
      '## 参数与假设', '',
      '- 尾盾（候选）：发射器在艉面中心 (%s) m，盾冠半径 %.0f m，盾区为绕船尾轴 ±%d°。弹的相对航迹先进入球面、且入点在盾区内才拦截。' % (', '.join('%.2f' % v for v in SH['emitter']), SH['radius'], SH['halfAngleDeg']),
      '- 为什么是 ±%d°：按《舰载武器与防护》灰盒 ±%d°，22° 侧滑后第 1 发入点 %.1f° 仍在盾内，许可自卫和尾盾同时占优；该文要求这种配装重新检查射界与代价。取 ±45° 只留不到 2° 余量。' % (
          SH['halfAngleDeg'], SH['docHalfAngleDeg'], hT[0]['shield']['offAxisDeg']),
      '- 储能沿用文档算例：电容 30，每发冲击 14；第 1、2 发后余 16、2，第 3 发起溢出。仪表盾弧的亮段 = 余量（S3 为 16/30）。',
      '- 现装：许可开关、22° 侧滑、背炮火控（920 m/s、±175° 线缆限位、−7.2° 俯角、0.32 秒冷却）、追兵 8 m 侧闪。提案：GP007 第一轮还击（P1）、尾盾、主仪表候选件。', '',
      '## 事件（候选字段）', '', '| 事件 | 字段 | 本样板 |', '|---|---|---|',
      '| `FirePermit` | `on, t` | T：%.2f 秒（现装开关） |' % permit,
      '| `RaiderRoundFired` | `round, muzzle, t, launchCm, velocityMps` | %.2f–%.2f 秒 4 发（P1） |' % (S['fireT'], S['fireT'] + 0.36),
      '| `ShieldIntercept` | `round, t, pointCm, offAxisDeg, chargeBefore, chargeAfter` | S：4 发；第 1 发 %.2f 秒、%.1f°、30 → 16 |' % (i0, hS[0]['shield']['offAxisDeg']),
      '| `ShieldMiss` | `round, entryOffAxisDeg, halfAngleDeg` | T：第 1 发 %.1f° > %d° |' % (hT[0]['shield']['offAxisDeg'], SH['halfAngleDeg']),
      '| `HullHit` | `round, t, pointCm, normal, plate` | T：第 1 发 %.2f 秒，右舷艉部 |' % hT[0]['hit']['t'],
      '| `TurretRoundFired` / `RaiderBreak` | 现装 | T：首发 %.2f 秒；追兵侧闪 %s |' % (own[0]['t'], '%.2f 秒' % brk[0]['t'] if brk else '无'), '',
      '## 自查（MAIN321 小修三项）', '',
      '- 盾光穿舱：驾驶座窗内不画盾光；第三人称盾面光在艉后 8 m 的实际拦截点，外圈波纹 9°，不与船体轮廓重叠。透明底渲染里，落在空处的发光按预乘方式还原，不会只剩叠在船体上的部分。',
      '- 火花落错甲面：火花放在冻结船体射线交点，朝反射方向；交点法线与入射方向相对。',
      '- 未受击先报损：驾驶座仪表只在 S3 / T3 标受击；玩家图无损伤读数。', '',
      '## 给 Codex 的观察', '',
      '1. ART-COMBAT-04（c68a4418）的追尾帧也用透明底渲染，合成时丢了落在空处的发光：D3 的侧推喷焰约 1.3 万像素、D2 约 460 像素没画出来。命中火花在艉面上，不受影响。需要时另出 p0r1。',
      '2. 演练的背炮曳光是暖橙色；本样板己方曳光用 GP008 己方色 #BFE8FF，与敌方 #FFB46A 区分。']
open(os.path.join(W, 'sh-events.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
readme = '\n'.join([
    '# ART-COMBAT-05 · 守尾盾还是开背炮 · 驾驶座与第三人称可点击关键帧（staging-p0）', '',
    '同一满载红隼、同一初局、同一发来弹（GP007 第一轮还击的第 1 发）。追兵对准时，船长选择不开自卫、让船尾对着追兵用尾盾迎弹，或打开自卫、导航侧滑 22° 让出背炮射界、侧后装甲接弹。驾驶座与第三人称各 720p / 1080p 一组无标注关键帧。没有覆盖 Unreal；Blender 只读打开冻结 C01 场景；复用 GP007 / GP008 / GP010 与 ART-COMBAT-02 盾面贴图。', '',
    '## 看得出的差别', '',
    '- 守尾盾：第三人称艉后 8 m 处盾面六角光（实际拦截点）；驾驶座主仪表尾盾弧余量下降，盾弧上标拦截方位。背炮不动。',
    '- 开背炮：星空随侧滑转 22°；第三人称右舷艉部推进舱火花（船体交点），背炮转向追兵并开火；驾驶座主仪表在盾弧外的右后方标装甲受击。',
    '- 驾驶座窗内不画盾光或火光；损伤后果不进玩家图。', '',
    '## 文件', '',
    '- `player/`：`seat-` 与 `third-` × K1、S2、S3、T2、T3 × 720p / 1080p，共 20 张。',
    '- `sh-sample.html`：可点击样板（与 `player/` 放在一起打开，`?r=720|1080&view=seat|third`）。K1 时点卡片上的「自卫」或按 F 进入开背炮分支；点「下一刻」为守尾盾。',
    '- `sh-01-对照.png`：两分支 × 两视角拼板。`sh-02-工程页.png`：航迹与盾区、侧滑敏感度、时间线、假设。`sh-03-参照.png`：舰尾、盾区边缘、装甲命中点等参照。',
    '- `sh-events.md`：分支、关键帧、参照坐标、参数、事件字段、自查与观察。`data/`、`renders/`、`source/`。', '',
    '## 核对', '',
    '`sh-check.json`：%d 项全过；`sh-viewer-check.json`：%d 项全过，无页面错误。' % (CHK['checks'], VCH['checks']), '',
    '- 驾驶座图除窗外、卡片、标记和仪表候选件外与实拍逐像素相同；命中不往窗内加青光。',
    '- 两分支同一发、同一出膛时刻；守尾盾第 1 发被盾挡下且拦截点离船体 1 m 以上；开背炮同一发越出盾区并真实命中船体。',
    '- 盾光只在守尾盾、只在拦截之后；火花只在开背炮、只在命中之后，交点法线与入射方向相对。侧滑与背炮只在开背炮分支。',
    '- 720p 标记位置为 1080p 的 2/3。'])
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write(readme)
# ---------------------------------------------------------------- freeze
files = {}
for view in ('seat', 'third'):
    for k in ('K1', 'S2', 'S3', 'T2', 'T3'):
        for r in ('720', '1080'): files['player/%s-%s-%s.png' % (view, k, r)] = os.path.join(W, 'player', '%s-%s-%s.png' % (view, k, r))
for n in ('sh-sample.html', 'sh-01-对照.png', 'sh-02-工程页.png', 'sh-03-参照.png', 'sh-events.md', 'sh-check.json', 'sh-viewer-check.json'): files[n] = os.path.join(W, n)
files['README.md'] = os.path.join(W, 'README-package.md')
for n in ('sim.json', 'hull.json', 'views.json', 'compose.json'): files['data/' + n] = os.path.join(W, 'data', n)
for k in ('K1', 'S2', 'T2', 'S3', 'T3'): files['renders/%s-chase.png' % k] = os.path.join(W, 'renders', k + '-chase.png')
for n in sorted(os.listdir(SRC)): files['source/' + n] = os.path.join(SRC, n)
json.dump({'inputs': FP, 'generator': 'sh_package.py'}, open(os.path.join(W, 'data', 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
files['data/inputs.json'] = os.path.join(W, 'data', 'inputs.json')
assert not os.path.exists(PKG), 'staging-p0 exists: frozen packages are never overwritten'
tmp = PKG + '.partial'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for rel, src in files.items():
    dst = os.path.join(tmp, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(tmp, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(tmp, *rel.split('/'))), rel) for rel in sorted(files)))
for i in range(6):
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
