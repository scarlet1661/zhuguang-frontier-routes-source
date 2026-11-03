# ART-UI-09-ROUTE-HELM (Claude): writes helm-fields.md from geometry.json / scene.json and freezes staging-p0 - the player views
# (720p / 1080p, unannotated), the three sheets, the data, the checks, README and SHA256SUMS - then verifies it. Refuses to freeze
# when a source the frames or numbers were read from has changed since rh_prep.py ran, or when a check failed.
# Usage: python package_helm.py <ART-UI-09-route-helm-v1 dir> <游戏 root>
import sys, os, re, json, shutil, hashlib, time
K, ROOT = sys.argv[1:3]; W = os.path.join(K, 'work'); PKG = os.path.join(K, 'staging-p0')
if os.path.exists(PKG):
    sys.exit('staging-p0 already exists: a frozen package is never rewritten; open a new revision directory')
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); lab = lambda rel: os.path.join(LAB, *rel.split('/'))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
G = json.load(open(os.path.join(W, 'geometry.json'), encoding='utf-8')); S = json.load(open(os.path.join(W, 'scene.json'), encoding='utf-8'))
chk = json.load(open(os.path.join(W, 'helm-check.json'), encoding='utf-8'))
assert chk['passed'] and not chk['errors'] and all(chk['run'].values()), 'helm check did not pass'
moved = [r for r, h in G['sourceSha256'].items() if sha(lab(r)) != h] + [r for r, h in G['files'].items() if sha(lab(r)) != h]
RC = os.path.join(ROOT, *G['routeChoice']['path'].split('/'))
if sha(RC) != G['routeChoice']['sha256']: moved.append(G['routeChoice']['path'])
if moved: sys.exit('sources changed since rh_prep.py: %s - run the whole pipeline again' % moved)
sl = lambda *ks: '、'.join('`%s:%d`' % (G['source'][k][0].split('/')[-1], G['source'][k][1]) for k in ks)
D = G['planDuration']; PV = G['route']['previewData']; M = {m['id']: m for m in G['moments']}; R, Gt = S['scene']['rails'], S['scene']['gate']
g1, g7 = G['sizes']['1080'], G['sizes']['720']
p_start = (g1['bar']['fills']['flight-28-01-on']['progress'] + g7['bar']['fills']['flight-28-01-on']['progress']) / 2
rem = lambda p: D * (1 - p); cruise_start = rem(p_start); cruise_end = cruise_start - PV['cruiseSeconds']
NAMES = {'m1': '巡逻航段', 'm2': '进入无人区', 'm3': '无人区中', 'm4': '离开无人区'}
L = ['# 字段映射 · 选路后的驾驶投影（方案）', '',
     '本文件由 `source/package_helm.py` 按 `geometry.json` 与 `scene.json` 写出。取数见 `source/rh_prep.py`，合成见 `source/rh_compose.py`，核对见 `source/rh_check.py`。', '',
     '## 先说结论', '',
     '- **航线**：启明港 → 远望站，「%s」。它是 route-choice staging-p0 的方案，耗时沿用今天的量子段 %d 秒（`%s`，SHA-256 `%s…`）。' % (G['route']['name'], G['route']['seconds'], G['routeChoice']['path'], G['routeChoice']['sha256'][:16]),
     '- **这是方案**：备选航路实施前只在设计比较图中出现（%s）。航段的进入、离开边界属于契约第 2 步，尚未实现（%s）。所以所有航区读数都是设计候选；玩家视图不加标注，逐项状态只画在 `helm-03-方案.png`。' % (sl('contractScheme'), sl('contractSegments')),
     '- **玩家怎么读**：窗外看灯，仪表看标签和分段条，两处说同一件事。HUD 不加通知（MAIN302：HUD 只用于告警）。', '',
     '| 时刻 | 窗外 | 航行台 |', '|---|---|---|',
     '| 巡逻航段 · 46 秒 | 两侧青色航道灯一路通向前方远处的一圈琥珀灯；灯环之后没有航道灯 | 标签「巡逻航段」；分段条上无人区一段为暗琥珀，填充还在它前面 |',
     '| 进入无人区 · 44 秒 | 琥珀灯环从近处掠过，环内前方一片暗 | 标签变为琥珀色「无人区」；填充恰好到无人区起点 |',
     '| 无人区中 · 35 秒 | 实拍原样：没有任何航道灯 | 标签「无人区」；填充在琥珀段中部 |',
     '| 离开无人区 · 26 秒 | 出口灯环从近处掠过，环内青色航道灯恢复，向前汇聚 | 标签回到「巡逻航段」；琥珀段已填满 |', '',
     '## 文件', '',
     '- 玩家视图（无标注）：`player/m1-巡逻航段-720.png` … `player/m4-离开无人区-1080.png`，四个时刻、两档共 8 张。',
     '- `helm-01-四刻.png` 720p 四刻拼板；`helm-02-仪表.png` 1080p 航行台原尺寸对照（左一为今天实机原图）；`helm-03-方案.png` 逐项标出已实现 / 设计候选。',
     '- `data/geometry.json`（取数与量测）、`data/scene.json`（窗外灯光常数与每张图的落点）、`data/sky-*.png`（窗外遮罩）、`helm-check.json`（核对）。', '',
     '## 底图与读数（已实现）', '']
for r, g in (('1080', g1), ('720', g7)):
    L.append('- %sp：`Starship-Unreal-Lab/%s/`。底图 `flight-28-01-on.png`（巡航起点，显示 46 秒）与 `flight-28-02-on.png`（稳定巡航，44 秒），座舱前视、量子特效开。SHA-256：28-01 `%s…`，28-02 `%s…`。' % (
        r, g['run'], G['files'][g['run'] + '/flight-28-01-on.png'][:16], G['files'][g['run'] + '/flight-28-02-on.png'][:16]))
L += ['- 读数「至进近点 约 N 秒」= ceil(计划时长 − 已航时间)，进度条 = 已航时间 ÷ 计划时长（%s、%s）。由三张实拍的读数和填充终点反推，计划时长 %.2f–%.2f 秒，取 %.2f 秒；两档量得一致。' % (
          sl('etaProgress'), sl('instrumentCard'), G['planDurationRange'][0], G['planDurationRange'][1], D),
      '- 今天的量子段：充能 %d 秒、巡航 %.2f 秒、退出 %d 秒。巡航起点（28-01）距进近点约 %.1f 秒，巡航结束约 %.1f 秒。' % (PV['chargeSeconds'], PV['cruiseSeconds'], PV['exitSeconds'], cruise_start, cruise_end),
      '- 读数 46 / 44 秒为实拍原样。35 / 26 秒由同一航班的实拍字形拼成，数字为等宽字形：',
      '  - 35：左位「3」取 `flight-29-01-on.png` 右位的「3」，平移一个字距（1080p 60 px、720p 40 px）；右位「5」取 `flight-29-06-on.png`。',
      '  - 26：左位「2」取 `flight-29-03-on.png`，右位「6」取 `flight-28-01-on.png`。',
      '  - 核对逐像素确认每个字形与来源相同。左位「3」是唯一平移过的字形，实机渲染时会有亚像素差异。', '',
      '## 航段时间轴（设计候选）', '',
      '| 量 | 值 | 怎么定的 |', '|---|---|---|',
      '| 进入无人区 | 进度 %.4f，距进近点 %.1f 秒（显示 44） | 取 28-02 实拍那一刻，让「进入」一帧就是实机原图 |' % (G['zone']['entryProgress'], rem(G['zone']['entryProgress'])),
      '| 离开无人区 | 进度 %.4f，距进近点 %.1f 秒（显示 26） | 设在巡航结束前约 %.1f 秒 |' % (G['zone']['exitProgress'], rem(G['zone']['exitProgress']), rem(G['zone']['exitProgress']) - cruise_end),
      '| 无人区中 | 进度 %.4f，距进近点 %.1f 秒（显示 35） | 无人区段中点附近 |' % (M['m3']['progress'], rem(M['m3']['progress'])),
      '| 巡逻航段 | 进度 %.4f，距进近点 %.1f 秒（显示 46） | 28-01 实拍那一刻 |' % (M['m1']['progress'], rem(M['m1']['progress'])), '',
      '按这条时间轴，无人区整段都在量子巡航之内。真实边界应来自契约第 2 步的航段距离，由导航按航程换算成进度。', '',
      '## 画面元素映射', '',
      '| 画面元素 | 读什么 / 怎么画 | 状态 |', '|---|---|---|',
      '| 标签（原「全程」处） | 船当前所在航段的名称：巡逻段为「%s」，用原标签色；无人区为「%s」，用琥珀 %s。位置和字号沿用 `Text(300,104,…,28,…)`（%s）。实拍拟合字体为 Noto Sans SC Medium，1080p %.1f px、720p %.1f px | 设计候选 |' % (
          S['scene']['labels']['patrol'], S['scene']['labels']['wild'], tuple(S['scene']['amber']), sl('instrumentCard'), g1['label']['font']['px'], g7['label']['font']['px']),
      '| 分段进度条 | 仍是全程：底轨 `Box(300,146,188,14)` 按航段边界切开，段间留 %.0f px 缝；无人区底轨为暗琥珀 %s；填充仍是 `188*S.Progress`，落在无人区内的部分为琥珀 | 设计候选；填充公式现装 |' % (
          S['scene']['gapPx1080'], tuple(S['scene']['amberTrack'])),
      '| 读数「N 秒」 | `S.Eta` 不变 | 现装 |',
      '| 航道灯（青） | 只在巡逻航段出现。两侧导轨距航线 ±%.0f m、低于视线 %.0f m，每 %.0f m 一盏；按飞行方向拉出 %.0f m 的流光 | 设计候选 |' % (R['x'], R['y'], R['spacing'], R['streak']),
      '| 区界灯环（琥珀） | 每个航段边界一圈 %d 盏，半径 %.0f m，绕航线一周，再加一条淡色环线。巡逻时在 700 m 外的灯环处结束；掠过时在 70 m 处 | 设计候选 |' % (Gt['lamps'], Gt['radius']),
      '| 支柱、控制台、HUD 页签 | 实拍原样，灯光只画在窗外遮罩内 | 现装 |', '',
      '- 窗外按 ART-UI-07-window-motion-v1 复原的座舱相机投影：水平、居中，1080p 焦距 %.2f px。灯光是航段边界的表现层，叠在量子隧道上，并非按真实尺度飞过的物体；间距和大小按座舱里读得清来选。' % G['focal1080'],
      '- 支柱两侧边缘由隐藏特效的 28-02-off 拟合，残差 ≤ %.2f px。' % max(v['fitResidualPx'] for g in (g1, g7) for v in g['window']['struts'].values()), '',
      '## 给 Codex 的接口与待定', '',
      '1. 每条有向航路需要航段表：种类（巡逻 / 无人区 / 进近）、进入与离开的沿航线距离（契约第 2 步）。导航把距离换算成进度，用来切分进度条并决定何时经过灯环。',
      '2. 航行台：标签读「当前航段」，取代 `pfd.progress.whole`「全程」（%s）；分段条按航段画，填充公式不变。' % sl('copyWhole'),
      '3. 窗外：航道灯只在巡逻段出现，每个航段边界放一圈区界灯，进入和离开都会掠过。这是量子隧道上的表现层，不进碰撞，也不生成实体。',
      '4. **遭遇时机待定**：按这条时间轴，无人区整段都在量子巡航之内，而契约规定量子巡航中不直接生成敌船（%s），首版相遇点在进近边界（%s）。三级穿越航路的必遇一次放在哪里，需要工程定，例如在无人区内设一个出量子的转向点。' % (
          sl('contractNoQuantumSpawn'), sl('contractApproachMeet')),
      '5. 离开无人区后的航段这里叫「巡逻航段」。进近段从进近点（进度条终点）开始；如果契约把出无人区后直接算作进近段，标签就改成「进近段」。',
      '6. 长片（连续的进入→离开）排在这批静帧验收之后。', '']
open(os.path.join(W, 'helm-fields.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
readme = open(os.path.join(W, 'README-package.md'), encoding='utf-8').read()
assert readme.count('@CHECKS@') == 1; readme = readme.replace('@CHECKS@', str(chk['checks']))
files = {'helm-fields.md': os.path.join(W, 'helm-fields.md'), 'helm-check.json': os.path.join(W, 'helm-check.json'),
         'helm-01-四刻.png': os.path.join(W, 'helm-01-四刻.png'), 'helm-02-仪表.png': os.path.join(W, 'helm-02-仪表.png'), 'helm-03-方案.png': os.path.join(W, 'helm-03-方案.png'),
         'data/geometry.json': os.path.join(W, 'geometry.json'), 'data/scene.json': os.path.join(W, 'scene.json'),
         'data/sky-1080.png': os.path.join(W, 'sky-1080.png'), 'data/sky-720.png': os.path.join(W, 'sky-720.png')}
for m in G['moments']:
    for r in ('720', '1080'):
        files['player/%s-%s-%s.png' % (m['id'], NAMES[m['id']], r)] = os.path.join(W, 'player', '%s-%s.png' % (m['id'], r))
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
    if n.startswith('player/'): print('PLAYER', n, entries[n])
