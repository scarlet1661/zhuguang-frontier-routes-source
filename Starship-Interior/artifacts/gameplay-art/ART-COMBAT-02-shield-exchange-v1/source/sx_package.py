# ART-COMBAT-02 (Claude): freezes staging-p0 from work/ - the twelve player images (three frames x normal / reduced motion x 720p / 1080p),
# the 1080p beauty and ID renders, the two sheets, the editable .blend with its new textures, scene.json, the checks, the event mapping
# sx-events.md (written here from scene.json and sx-check.json) and SHA256SUMS.txt - and verifies it. Refuses to freeze when the frozen C01
# scene it was built from has changed.
# Usage: python sx_package.py <ART-COMBAT-02-shield-exchange-v1 dir> <游戏 root>
import sys, os, re, json, glob, shutil, hashlib, time, math
K, ROOT = sys.argv[1:3]; W = os.path.join(K, 'work'); PKG = os.path.join(K, 'staging-p0')
if os.path.exists(PKG):
    sys.exit('staging-p0 already exists: a frozen package is never rewritten; open a new revision directory')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
C01 = 'Starship-Interior/artifacts/gameplay-art/ART-COMBAT-01-visual-integration-v1/staging-p1'
c01sums = os.path.join(ROOT, *C01.split('/'), 'SHA256SUMS.txt'); C01SUMS = sha(c01sums)
c01blend = dict((n, h) for h, n in (l.split('  ', 1) for l in open(c01sums, encoding='utf-8').read().splitlines()))['blend/C01_encounter_preview.blend']
assert sha(os.path.join(ROOT, *C01.split('/'), 'blend', 'C01_encounter_preview.blend')) == c01blend, 'the frozen C01 scene changed'
chk = json.load(open(os.path.join(W, 'sx-check.json'), encoding='utf-8')); assert chk['passed'], [k for k, v in chk['run'].items() if not v]
S = json.load(open(os.path.join(W, 'data', 'scene.json'), encoding='utf-8')); Bt = S['beats']; cam = S['camera']; info = chk['info']
X1, X2, X3 = Bt['X1'], Bt['X2'], Bt['X3']
f1 = lambda v: '%.1f' % v
L = ['# 事件映射 · 尾盾挡弹、敌艇擦甲、侧滑开背炮射界（三帧灰盒）', '',
     '本文件由 `source/sx_package.py` 按 `data/scene.json` 与 `sx-check.json` 写出。场景见 `source/sx_build.py`，渲染见 `source/sx_render.py`。', '',
     '依据《舰载武器与防护》（`Starship-Unreal-Lab/Docs/舰载武器与防护.md`，MAIN317 基线评审稿）：§三 尾盾、§四 装甲、§五 GP007 打法、§六 第一次交火与画面。尾盾是本轮新增的游戏设定，参数与画面都是提案；以下事件全部**合成**，现装客户端没有护盾、装甲区和背炮开火。', '',
     '## 同一艘船、同一艘敌艇、同一机位', '',
     '- 模型全部沿用冻结包：K-01 当前导入灰模、T2 背炮（GP010 P1 部件 + 炮口修正包炮管）、GP007-P2 LOD0、GP008 效果卡。场景从 `%s/blend/C01_encounter_preview.blend`（SHA256SUMS `%s…`）打开后另存，冻结包不动。' % (C01, C01SUMS[:8]),
     '- 机位是现装外部轨道相机：中心 (0, 0, 100)，水平视场 %d°，偏航不限，俯仰 ±1.25 rad，距离 2200–16000 cm（`WayfarerCharacter.cpp`）。默认偏航 −0.68 在左前舷，右舷侧面背对相机，第 2 帧的擦弹在那里看不见。所以在现装允许范围内搜出一个三帧共用的机位：偏航 %s°、俯仰 %.2f rad、距离 %d cm，与默认一样从船前方回看追兵。' % (
         cam['fovHDeg'], f1(math.degrees(cam['yawRad'])), cam['elevationRad'], cam['distanceCm']),
     '- 三帧船体在画面里的位置相同：船体 ID 掩码交并比 X1–X2 %.3f、X1–X3 %.3f。' % (info['sameCameraShip:X1-X2'], info['sameCameraShip:X1-X3']), '',
     '## 逐帧', '',
     '| 帧 | 玩家从画面读到 | 事件（合成、提案名） | 数 |', '|---|---|---|---|']
g = lambda b: b['gp007']
L.append('| X1 尾盾挡住第一轮点射 | GP007 在右后方（方位 %s°，%s m），两道曳光打在船尾后方的盾面上，盾只在命中点周围亮一小片青色六边形，弹道止于盾外；背炮收起 | `targetFired` ×2（IF-35 现有）→ `shieldDeflected` ×2（新） | 两发离盾轴 %s°、%s°（盾锥半角 %d°）；盾片离船体 %s cm、%s cm；电容按评审稿灰盒算例 30 → 16 → 2，尾甲受冲击 0 |' % (
    f1(g(X1)['azDeg']), f1(g(X1)['rangeM']), f1(X1['shots'][0]['offAxisDeg']), f1(X1['shots'][1]['offAxisDeg']), S['shield']['halfAngleDeg'],
    f1(X1['shots'][0]['standoffFromHullCm']), f1(X1['shots'][1]['standoffFromHullCm'])))
L.append('| X2 敌艇绕到右侧，炮弹擦过舷甲 | GP007 绕到右舷低处（方位 %s°，%s m），曳光从盾锥外打来，在右舷甲上打出火花和焦痕，弹头偏转飞走；盾不亮；背炮已展开但压不下来 | `targetFired` ×2 → `armorHit` ×2（新，未击穿） | 入射角离板面 %s°、%s°（斜擦，止于装甲）；离盾轴 %s°，盾不拦截、电容不扣（仍 2）；背炮需俯 %s°，下限 −5° |' % (
    f1(g(X2)['azDeg']), f1(g(X2)['rangeM']), f1(X2['shots'][0]['grazeDeg']), f1(X2['shots'][1]['grazeDeg']),
    '、'.join(f1(s['shieldOffAxisDeg']) for s in X2['shots'] if s['shieldOffAxisDeg'] is not None) or '—', f1(X2['turret']['aimNeededDeg'][1])))
L.append('| X3 红隼侧滑让出背炮射界，迫使敌艇转开 | 右舷姿控喷口外喷，红隼向左滑开 %s m；敌艇相对落进背炮射界，背炮两道曳光从敌艇机首前方掠过；敌艇压坡 %d° 转开、拉开距离、停火 | `navSideSlip`（新）→ `ownTurretFired` ×2（G2，MAIN248 计划）→ `targetBreakOff`（新，敌艇意图） | 背炮俯 %s°（在 −5°–75° 内）；两发离敌艇中心 %s m、%s m；距离 %s → %s m |' % (
    f1(X3['kestrel']['sideSlipToPortCm'] / 100), abs(round(g(X3)['rollDeg'])), f1(X3['turret']['aimDeg'][1]),
    f1(X3['shots'][0]['missDistanceCm'] / 100), f1(X3['shots'][1]['missDistanceCm'] / 100), f1(g(X2)['rangeM']), f1(g(X3)['rangeM'])))
hs, hr = info['hue:std'], info['hue:red']
L += ['', '敌艇方位的变化：画面中心 X1 %s → X2 %s → X3 %s（1080p 像素）。' % tuple(str([round(v) for v in info['gp007ScreenCentre'][b]]) for b in ('X1', 'X2', 'X3')), '',
      '## 命中盾与命中装甲怎样一眼分清', '',
      '| | 盾（X1） | 装甲（X2） |', '|---|---|---|',
      '| 颜色 | 青色，色相 %s°（减少动态 %s°） | 琥珀暖白，色相 %s°（减少动态 %s°） |' % (f1(hs['shield']['hueDeg']), f1(hr['shield']['hueDeg']), f1(hs['armor']['hueDeg']), f1(hr['armor']['hueDeg'])),
      '| 位置 | 悬在船尾外的盾面上，离船体 1 m 以上 | 贴在舷甲上，标记八成以上紧挨船体轮廓（%.0f%%） |' % (100 * info['armour mark on the hull:std']),
      '| 形状 | 六边形格，只亮命中点附近一小片，从不画整个罩子 | 火花扇面 + 顺擦弹方向拉长的焦痕，弹头折射飞走 |',
      '| 减少动态 | 无闪光：静态六边形轮廓 + 中心点 | 无火花爆散：贴板琥珀环标 + 焦痕 |', '',
      '减少动态按评审稿第六节，用静态标记代替闪白与抖动：炮口闪光、火花爆散不画；曳光和弹道保留，作为静态方位。盾击 99 分位亮度普通 %.2f、减少动态 %.2f。' % (hs['shield']['p99Luma'], hr['shield']['p99Luma']), '',
      '## 提案事件字段（给 Codex）', '',
      '- `shieldDeflected`：epoch / sequence、发射器 id（尾盾）、命中点与盾面法线、本次抵消冲击、电容前后值、瞬时输出余量。',
      '- `armorHit`：命中点与板面法线、装甲区（艏部 / 左右货舱 / 艉部推进 / 外置部件）、入射角、是否穿透、穿过的剩余冲击。',
      '- `ownTurretFired`：沿用 MAIN248 计划的 G2 身份（T2，炮口 muzzle_l / muzzle_r）。',
      '- `navSideSlip`、`targetBreakOff`：本样板的命名，按需改为工程的实际事件。',
      '- GP008 只订阅这些新事件（评审稿第一节第 5 条），读档不重放整轮炮火。', '',
      '## 没画、待定', '',
      '- 尾盾发射器的实物位置和外形待装配验证；本样板只把盾面画在以船尾中心为球心、半径 8 m 的球面上，覆盖轴两侧各 60°。',
      '- 座舱主仪表的威胁方位与盾弧、追尾视角的 HUD 状态都没画；声音没做。',
      '- 表现尺寸：GP008 卡片在这个距离太小（与 C01-I03 同类），样板把炮口闪光与曳光放大 2.5 倍、火花 2.2 倍，弹道宽 45 cm。实际尺寸由运行时定。',
      '- 这是 CPU Cycles 灰盒（48 采样）。长渲染排在灰盒验证之后。', '']
open(os.path.join(W, 'sx-events.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
readme = open(os.path.join(W, 'README-package.md'), encoding='utf-8').read()
assert readme.count('@CHECKS@') == 1; readme = readme.replace('@CHECKS@', str(chk['checks']))
files = {'sx-events.md': os.path.join(W, 'sx-events.md'), 'sx-check.json': os.path.join(W, 'sx-check.json'), 'data/scene.json': os.path.join(W, 'data', 'scene.json'),
         'sx-01-三帧.png': os.path.join(W, 'sx-01-三帧.png'), 'sx-02-盾与甲.png': os.path.join(W, 'sx-02-盾与甲.png'),
         'blend/SX_shield_exchange.blend': os.path.join(W, 'blend', 'SX_shield_exchange.blend')}
for p in glob.glob(os.path.join(W, 'player', '*.png')):
    files['player/' + os.path.basename(p)] = p
for p in glob.glob(os.path.join(W, 'renders', 'X*.png')):
    files['renders/' + os.path.basename(p)] = p
for p in glob.glob(os.path.join(W, 'textures', '*.png')):
    files['textures/' + os.path.basename(p)] = p
assert sum(k.startswith('player/') for k in files) == 12 and sum(k.startswith('renders/') for k in files) == 12
tmp = PKG + '.partial'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for rel, src in files.items():
    dst = os.path.join(tmp, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(tmp, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); files['README.md'] = None
open(os.path.join(tmp, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(tmp, *rel.split('/'))), rel) for rel in sorted(files)))
for i in range(6):   # the rename once hit WinError 5 (ART-UI-04 P1); retry a few seconds later
    try: os.rename(tmp, PKG); break
    except PermissionError:
        if i == 5: raise
        time.sleep(3)
entries = {}
for line in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines():
    m = re.fullmatch(r'([0-9a-fA-F]{64})\s+\*?(.+)', line); assert m, line; entries[m[2]] = m[1]
actual = {os.path.relpath(os.path.join(a, n), PKG).replace('\\', '/') for a, _, ns in os.walk(PKG) for n in ns}
assert actual == set(entries) | {'SHA256SUMS.txt'}, actual ^ (set(entries) | {'SHA256SUMS.txt'})
assert all(sha(os.path.join(PKG, *n.split('/'))) == d for n, d in entries.items())
size = sum(os.path.getsize(os.path.join(PKG, *n.split('/'))) for n in entries)
print('PACKAGE', PKG, 'files', len(entries) + 1, '%.1f MB' % (size / 1e6), 'checks', chk['checks'], 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
for n in sorted(entries):
    if n.startswith('player/') and n.endswith('-720.png'):
        print('PLAYER', n, entries[n])
