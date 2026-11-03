# ART-COMBAT-04 (Claude): freezes GP007's first return fire into staging-p0 - 20 unannotated player images (5 moments x seat / chase x
# 720p / 1080p), the clickable sample (checked with real input), three sheets, the event map, data, checks, README and SHA256SUMS - then
# verifies it. Refuses to freeze if a fingerprinted input moved since the frames were composed, or if staging-p0 already exists.
# Usage: python rf_package.py <游戏 root> <package dir>
import sys, os, json, shutil, hashlib, subprocess, time
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work'); SRC = os.path.join(K, 'source'); PKG = os.path.join(K, 'staging-p0')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'; GA = 'Starship-Interior/artifacts/gameplay-art/'; EVD = 'Starship-Unreal-Lab/Automation/Evidence/'
INPUTS = [RT + 'Private/WayfarerPursuit.cpp', RT + 'Public/WayfarerPursuit.h', RT + 'Private/WayfarerInterceptor317.inl', RT + 'Private/WayfarerClientHUD.cpp',
          'Starship-Unreal-Lab/Docs/ArtRequests.md', 'Starship-Unreal-Lab/Docs/舰载武器与防护.md', 'Starship-Unreal-Lab/Docs/文案评审/玩家界面文案必读.md',
          EVD + 'Defense319/defense-review.json',
          EVD + 'ShippingAcceptance/20261102-201920-playable273-encounter1080-2978f7fc/intercept-escaping.png',
          EVD + 'ShippingAcceptance/20261102-212726-playable273-encounter720-a9dd0822/intercept-escaping.png',
          EVD + 'ShippingAcceptance/20261102-201920-playable273-encounter1080-2978f7fc/intercept-clear.png',
          EVD + 'ShippingAcceptance/20261102-212726-playable273-encounter720-a9dd0822/intercept-clear.png',
          GA + 'ART-COMBAT-01-visual-integration-v1/staging-p1/blend/C01_encounter_preview.blend', GA + 'ART-COMBAT-01-visual-integration-v1/source-p1/c01_common.py',
          GA + 'ART-GP-010-K01-defense-grey-v1/staging-p1-socket-fix/source/k01d_design.py', GA + 'ART-GP-008-combat-feedback-v1/staging-p1/effects.json',
          GA + 'ART-GP-007-interceptor-grey-v1/staging-p1/assembly.json', GA + 'ART-UI-09-route-helm-v1/staging-p0/data/geometry.json',
          GA + 'ART-COMBAT-03-4b-first-fire-v1/staging-p0/data/probe.json', GA + 'ART-COMBAT-02-shield-exchange-v1/work/textures/T_SX_scorch.png',
          GA + 'ART-COMBAT-02-shield-exchange-v1/work/textures/T_SX_shield_hit.png',
          'Starship-Interior/artifacts/freight-art-v132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_Regular.ttf',
          'Starship-Interior/artifacts/freight-art-v132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_Medium.ttf']
FP = {rel: sha(rp(rel)) for rel in INPUTS}
SIM = json.load(open(os.path.join(W, 'data', 'sim.json'), encoding='utf-8')); HULL = json.load(open(os.path.join(W, 'data', 'hull.json'), encoding='utf-8'))
VIEWS = json.load(open(os.path.join(W, 'data', 'views.json'), encoding='utf-8'))
CMP = json.load(open(os.path.join(W, 'data', 'compose.json'), encoding='utf-8')); CHK = json.load(open(os.path.join(W, 'rf-check.json'), encoding='utf-8'))
for r, v in CMP['sizes'].items():
    assert FP['Starship-Unreal-Lab/' + v['seatBase']] == v['seatBaseSha256'] and FP['Starship-Unreal-Lab/' + v['chaseTabs']] == v['chaseTabsSha256'], ('capture moved', r)
assert CHK['passed'], [k for k, v in CHK['run'].items() if not v]
KEYS = SIM['keys']; D, H = SIM['branches']['D'], SIM['branches']['H']
I = lambda view, k: CMP['images']['%s-%s-1080.png' % (view, k)]
evt = lambda br, kind: [e for e in br['events'] if e['kind'] == kind]
# ---------------------------------------------------------------- clickable sample
C_ = CMP['style']['card']; y0 = C_['bottom'] - C_['height']
DATA = {'evadeBox': [965, y0 + 66, 1102, y0 + 111],
        'alt': {'K1': 'GP007 已对准，尚未开火', 'D2': '规避中，GP007 第一发出膛', 'D3': '规避后四发近失', 'H2': '保持航向，GP007 第一发出膛', 'H3': '未及时机动，艉部中弹'},
        'note': {'K1': '追兵已取得射击解、尚未开火。点卡片上的「规避　C」或按 C 规避；点「下一刻」表示不机动。',
                 'D2': '规避中：右舷侧推已开 1.5 秒，GP007 第一发出膛。', 'D3': '四发都从左舷外掠过（近失）。', 'H2': '保持航向，GP007 第一发出膛。',
                 'H3': '两发打在艉部，两发从艉下擦过。损伤后果只在评审候选格里，不进玩家图。'}}
html = open(os.path.join(SRC, 'rf-sample.template.html'), encoding='utf-8').read().replace('/*@DATA@*/{}', json.dumps(DATA, ensure_ascii=False))
open(os.path.join(W, 'rf-sample.html'), 'w', encoding='utf-8', newline='\n').write(html)
DEP = os.path.join(os.path.expanduser('~'), '.cache', 'codex-runtimes', 'codex-primary-runtime', 'dependencies')
subprocess.run([os.path.join(DEP, 'node', 'bin', 'node.exe'), os.path.join(SRC, 'rf_viewer_check.js'), os.path.join(DEP, 'node', 'node_modules', 'playwright-core'),
                'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', os.path.join(W, 'rf-sample.html'), os.path.join(W, 'rf-viewer-check.json')], check=True)
VCH = json.load(open(os.path.join(W, 'rf-viewer-check.json'), encoding='utf-8')); assert VCH['passed'], VCH['errors']
# ---------------------------------------------------------------- documents
P = SIM['proposals']; sol = H['solutionT']; fire = H['fireT']; e0 = evt(D, 'EvadeStarted')[0]['t']; e1 = evt(D, 'EvadeEnded')[0]['t']
hD, hH = HULL['hull']['D'], HULL['hull']['H']; hits = [h for h in hH if h['hit']]; grazes = [h for h in hH if not h['hit']]
sD3 = min(D['samples'], key=lambda s: abs(s['t'] - KEYS['D3']))
lab = lambda k: '%s　%s' % tuple(I('seat', k)['labels'])
tail = VIEWS['cameras']['D3']
rows = [('K1 · %.2f 秒' % KEYS['K1'], '共同', '追兵 %.2f 秒取得射击解（现装：2150 m 内、速度对准视线），保持中，未开火' % sol,
         '窗外无敌艇；正后方标记带瞄准圈，「%s」；卡片出现「规避　C」' % lab('K1'), '追逐机位：船体 + 目标框（瞄准圈）中的 GP007', '`RaiderSolution{Started}`、`ContactTrack`'),
        ('D2 · %.2f 秒' % KEYS['D2'], '规避', '%.2f 秒（对准后 0.5 秒）起右舷侧推；%.2f 秒第 1 发出膛' % (e0, fire), '同 K1，标记圈实心闪亮，按钮变「规避中」',
         '追逐机位：GP007 炮口焰；左舷侧推喷口点亮', '`EvadeStarted`、`RaiderRoundFired`'),
        ('D3 · %.2f 秒' % KEYS['D3'], '规避', '4 发全部近失，离船体最近 %s m；侧推到 %.2f 秒；红隼已横移 %.1f m' % (' / '.join('%.1f' % (h['closestPassCm'] / 100) for h in hD), e1, sD3['hp'][1]),
         '弹迹从窗前左下方掠向远处；无受击光', '艉后机位：弹迹沿左舷外飞过，侧推仍亮，船体无火花', '`RoundResolved{NearMiss}` ×4、`EvadeEnded`'),
        ('H2 · %.2f 秒' % KEYS['H2'], '未及时机动', '保持航向；%.2f 秒第 1 发出膛' % fire, '同 K1，标记圈实心闪亮，「规避　C」仍在', '追逐机位：GP007 炮口焰，无侧推',
         '`RaiderRoundFired`'),
        ('H3 · %.2f 秒' % KEYS['H3'], '未及时机动', '%d 发命中艉部（%s），%d 发从艉下 %s m 擦过' % (len(hits), '、'.join('%.2f 秒' % h['hit']['t'] for h in hits), len(grazes),
         ' / '.join('%.1f' % (h['closestPassCm'] / 100) for h in grazes)), '窗内底边短暂受击光；不画损伤读数', '艉后机位：命中点火花（GP008 metal_hit），擦过的弹从艉下飞过',
         '`RoundResolved{Hit}` ×%d、`RoundResolved{NearMiss}` ×%d' % (len(hits), len(grazes)))]
md = ['# GP007 第一轮还击 · 工程事件映射（staging-p0）', '',
      '依据 MAIN319、《舰载武器与防护》与《玩家界面文案必读》。运动逐行移植 MAIN319 `WayfarerPursuit.cpp`：0.02 秒步长；演练初态红隼在原点、GP007 正后方 2400 m、双方 80 m/s；满载 2 m/s²、120 m/s，GP007 3 m/s²、125 m/s；射击解 = 2150 m 内、速度与视线 cos > 0.94、保持 2 秒（桌面「满载直逃」39.50 秒被截住）。本样板沿用「满载直逃」：红隼不开火。下面标「提案」的规则与全部新事件名都是候选，桌面未实现。', '',
      '## 两条分支', '',
      '- 共同：%.2f 秒追兵取得射击解（敌炮对准），%.2f 秒保持满 2 秒。' % (sol, fire),
      '- 提案 P1：射击解稳定时 GP007 不结束演练，而是从自己的两门前炮开一轮：4 发、左右交替、间隔 %.2f 秒、相对它 %.0f m/s（同 T2 `ShotSpeed`），瞄准红隼中心的提前量；提前量用的是 2 秒瞄准期内观测到的平均速度，另加固定 %.1f mrad 散布环。射击解期间机首按 %.0f°/s 转向提前量（姿态），速度仍按现装追击。' % (
          P['P1']['spacingS'], P['P1']['muzzleMps'], P['P1']['dispersionMrad'], P['P1']['noseRateDegS']),
      '- 提案 P2（规避）：对准后 %.1f 秒起，导航以满推力 2 m/s² 向右舷侧推（与现装自卫侧滑同一种世界推力指令；必须替换导航指令，否则导航会抵消横向漂移），航向不变，直到最后一发越过船头 30 m。' % P['P2']['reactionS'],
      '- 未及时机动：保持导航直飞。两条分支同一时刻出膛，规避不推迟开火。', '',
      '## 关键帧', '', '| 帧 | 分支 | 发生了什么 | 驾驶座 | 追尾 | 事件 |', '|---|---|---|---|---|---|'] + \
     ['| %s |' % ' | '.join(r) for r in rows] + ['',
      '## 命中判定（冻结 K-01 船体，逐 0.02 秒相对航段射线）', '',
      '- 规避：%s。' % '；'.join('第 %d 发最近 %.1f m' % (h['i'] + 1, h['closestPassCm'] / 100) for h in hD),
      '- 未及时机动：%s。' % '；'.join(('第 %d 发 %.2f 秒命中 (%.0f, %.0f, %.0f) cm' % (h['i'] + 1, h['hit']['t'], *h['hit']['pointUe'])) if h['hit'] else
                                   ('第 %d 发从艉下最近 %.1f m 擦过' % (h['i'] + 1, h['closestPassCm'] / 100)) for h in hH),
      '- 命中只在实际相交之后表现：火花放在船体射线的交点上；已命中的弹不再画弹迹。损伤（装甲焦痕、盾面受阻）只放在 `rf-03-候选格.png`，不进玩家图。', '',
      '## MAIN319 的四个事件与本样板需要的数据', '', '| 数据 | 事件 · 字段 | 本样板的值 | 状态 |', '|---|---|---|---|',
      '| 敌炮对准 | `RaiderSolution{state: Started / Stable / Reset, heldS}` | %.2f 秒起、%.2f 秒稳定 | 现装 `InFiringSolution`；对外事件候选 |' % (sol, fire),
      '| 实际出膛 | `RaiderRoundFired{round, muzzle, t, launchCm, velocityMps, leadPointCm}` | %.2f–%.2f 秒 4 发 | 候选（P1） |' % (fire, fire + 3 * P['P1']['spacingS']),
      '| 规避 | `EvadeStarted{t, thrust}` / `EvadeEnded{t}` | %.2f / %.2f 秒，右舷 2 m/s² | 候选（P2） |' % (e0, e1),
      '| 近失 | `RoundResolved{result: NearMiss, closestCm}` | 规避 4 发；未及时机动 %d 发 | 候选 |' % len(grazes),
      '| 真实命中 | `RoundResolved{result: Hit, pointCm, normal, plate}` | 未及时机动 %d 发，艉面 | 候选；后果留给候选格与 4C |' % len(hits),
      '| 许可 / 改向 | 现装 `Gun.Authorized`、`BreakRemaining` | 本样板红隼不开火，GP007 不规避 | 现装，未触发 |', '',
      '## 机位与朝向', '',
      '- 驾驶座：现装座位眼点、FOV 76，看 +X。GP007 在正后方，窗内只看得到越过船头的弹；对准与出膛靠正后方标记和卡片。',
      '- 追尾（对准、出膛）：现装追逐演练机位（看向接触点，FOV 64）。它从接触点的对面看船，朝向追兵的艉面看不到。',
      '- 追尾（结果）：现装外部环绕机位拖到艉后（yaw %.0f°、仰 %.2f rad、%.0f m、FOV 52），用冻结船体射线选出同时看清艉面命中、左舷掠过与侧推的位置；GP007 在镜头后。' % (
          __import__('math').degrees(tail['yawRad']), tail['elRad'], tail['distCm'] / 100),
      '- 表现比例：GP007 炮口焰按 GP008 炮口卡 ×17（2.1 km 外 1 m 卡不足一像素）；命中火花 ×2.6；侧推 ×0.8；弹迹按 0.05 秒余迹画、2.5 秒燃尽，统一用 GP008 敌方色 #FFB46A。', '',
      '## 设计候选（玩家图上）', '',
      '- 威胁标记三态：跟踪（只有角框或箭头）、对准（加红圈）、出膛（红圈实心闪亮）。目标在镜头后时用底边向下箭头，读数同目标框。',
      '- 遭遇卡「脱离」之外，对准期间出现「规避　C」；按下后变「规避中」。',
      '- 驾驶座在真实命中后，窗口底边短暂受击光（来袭方向在正后方）。不显示损伤读数。', '',
      '## 给 Codex 的观察', '',
      '1. MAIN319 桌面的 T2 曳光是暖橙色，与 GP008 敌方色 #FFB46A 接近；GP007 一开火，敌我弹迹会分不清。GP008 己方色是 #BFE8FF（ART-COMBAT-03 已用）。',
      '2. 演练导航会抵消任何横向漂移（`Thrust = (Desired - V) / ...`）；规避推力必须替换这条指令，叠加无效。',
      '3. 追逐演练机位永远从接触点对面看船，朝向追兵的受击面看不到；受击结果需要另一个追尾机位，或在 HUD 上表现。',
      '4. ART-COMBAT-03 的 4B 样板起点为双方 120 / 125 m/s；MAIN319 统一为 80 m/s。本样板用 MAIN319 初态；4B 包冻结未改。']
open(os.path.join(W, 'rf-events.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
readme = '\n'.join([
    '# ART-COMBAT-04 · GP007 第一轮还击 · 驾驶座与追尾关键帧（staging-p0）', '',
    '同一艘满载红隼、同一来袭方向（GP007 正后方），从同一初态分出两条可点击分支：「敌炮对准 → 出膛 → 规避后近失」和「未及时机动 → 中弹」。驾驶座保留前窗和主仪表，追尾保留船体和弹道；720p 和 1080p 各一组无标注关键帧。没有覆盖 Unreal，Blender 只读打开冻结 C01 场景渲染追尾帧；复用 GP007 / GP008 / GP010。', '',
    '## 看得出的差别', '',
    '- 对准（K1）：正后方标记出现红圈，卡片出现「规避　C」。',
    '- 出膛（D2 / H2）：追尾里 GP007 炮口焰；规避分支红隼左舷侧推已亮、按钮为「规避中」。',
    '- 结果（D3 %.2f 秒 / H3 %.2f 秒，第 2 发刚到）：规避分支第 1、2 发从左舷外掠过（驾驶座窗前可见弹迹），4 发全部近失；未及时机动分支第 1、2 发打在艉部（追尾可见火花，驾驶座只有底边受击光），第 3、4 发随后从艉下擦过。' % (KEYS['D3'], KEYS['H3']),
    '- 损伤不进玩家图；装甲焦痕与尾盾受阻放在 `rf-03-候选格.png`。', '',
    '## 文件', '',
    '- `player/`：`seat-` 与 `chase-` × K1、D2、D3、H2、H3 × 720p / 1080p，共 20 张。',
    '- `rf-sample.html`：可点击样板（与 `player/` 放在一起打开，`?r=720|1080&view=seat|chase`）。对准时点卡片上的「规避　C」或按 C 进入规避分支；点「下一刻」不机动；「重来」回到对准。',
    '- `rf-01-对照.png`：两分支 × 两视角拼板。`rf-02-工程对照.png`：相对弹道、艉面落点、时间线、机位与朝向。`rf-03-候选格.png`：损伤候选格。',
    '- `rf-events.md`：关键帧、命中判定、事件与字段、机位、候选与观察。`data/`、`renders/`、`source/`。', '',
    '## 核对', '',
    '`rf-check.json`：%d 项全过；`rf-viewer-check.json`：%d 项全过，无页面错误。' % (CHK['checks'], VCH['checks']), '',
    '- 驾驶座图除窗外、卡片与威胁标记外与实拍逐像素相同。',
    '- 规避分支无一发触及船体；未及时机动分支至少一发真实命中，火花只在命中之后、只在交点出现；命中的弹不再画成掠过。',
    '- 炮口焰只在出膛时；侧推只在规避时；两分支在对准时刻完全相同，出膛时刻相同。',
    '- 720p 标记位置为 1080p 的 2/3。'])
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write(readme)
# ---------------------------------------------------------------- freeze
files = {}
for view in ('seat', 'chase'):
    for k in ('K1', 'D2', 'D3', 'H2', 'H3'):
        for r in ('720', '1080'): files['player/%s-%s-%s.png' % (view, k, r)] = os.path.join(W, 'player', '%s-%s-%s.png' % (view, k, r))
for n in ('rf-sample.html', 'rf-01-对照.png', 'rf-02-工程对照.png', 'rf-03-候选格.png', 'rf-events.md', 'rf-check.json', 'rf-viewer-check.json'): files[n] = os.path.join(W, n)
files['README.md'] = os.path.join(W, 'README-package.md')
for n in ('sim.json', 'hull.json', 'views.json', 'compose.json'): files['data/' + n] = os.path.join(W, 'data', n)
for k in ('K1', 'D2', 'H2', 'D3', 'H3'): files['renders/%s-chase.png' % k] = os.path.join(W, 'renders', k + '-chase.png')
for n in sorted(os.listdir(SRC)): files['source/' + n] = os.path.join(SRC, n)
json.dump({'inputs': FP, 'generator': 'rf_package.py'}, open(os.path.join(W, 'data', 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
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
