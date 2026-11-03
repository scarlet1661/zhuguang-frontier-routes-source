# ART-UI-09-ROUTE-CHOICE (Claude): freezes staging-p0 from work/ - the sample, player views (720p / 1080p), the frames of every state,
# the state sheet, the 方案 sheet, routes.json, the checks, route-fields.md (written here from routes.json) and SHA256SUMS.txt - and
# verifies it. Refuses to freeze when any source the numbers were read from has changed since rc_prep.py ran.
# Usage: python package_route.py <ART-UI-09-route-choice-v1 dir> <游戏 root>
import sys, os, re, json, glob, shutil, hashlib, time
K, ROOT = sys.argv[1:3]; W = os.path.join(K, 'work'); PKG = os.path.join(K, 'staging-p0')
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab')
if os.path.exists(PKG):
    sys.exit('staging-p0 already exists: a frozen package is never rewritten; open a new revision directory')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
lab = lambda rel: os.path.join(LAB, *rel.split('/'))
check = json.load(open(os.path.join(W, 'shots', 'route-check.json'), encoding='utf-8'))
assert check['passed'] and not check['pageErrors'] and all(check['run'].values()), 'route check did not pass'
D = json.load(open(os.path.join(W, 'routes.json'), encoding='utf-8'))
moved = [rel for rel, h in D['sourceSha256'].items() if sha(lab(rel)) != h] + [r for r, h in ((D['preview'], D['previewSha256']), (D['offerShot'], D['offerShotSha256'])) if sha(lab(r)) != h]
if moved:
    sys.exit('sources changed since rc_prep.py: %s - run the whole pipeline again' % moved)
sl = lambda *ks: '、'.join('`%s:%d`' % (D['source'][k][0].split('/')[-1], D['source'][k][1]) for k in ks)
fmt = lambda n: '{:,}'.format(n)
RT, O, PV = D['routes'], D['orders'], D['previewData']
ST = {'implemented': '已实现', 'candidate': '设计候选'}
L = ['# 字段映射 · 同一票货选航路（方案）', '',
     '本文件由 `source/package_route.py` 按 `routes.json` 写出。取数见 `source/rc_prep.py`，样板见 `route-choice-sample.html`。', '',
     '## 先说结论', '',
     '- **上一包没有阻断项**：短链回执 `Starship-Unreal-Lab/%s` 的阻断返修为空，所以没有另开返修目录。回执允许的下一项就是这份样板：「%s」' % (D['receipt'], D['receiptAllowedNext']),
     '- **这是方案**：MAIN317 规定每对港口目前只有一条实际航线，两条备选航路实施前只在设计比较图中出现（%s）。所以玩家视图不加标注，逐格的「已实现 / 设计候选」只画在 `route-02-方案.png`。' % sl('contractRoutes', 'contractScheme'),
     '- **精密仪器转运 8 U**：申报货值 %s CR，单凭货值就是 Ⅲ。两条路都是 Ⅲ 高危、津贴 %s CR、预计净收 %s CR，绕行不会把它降级，这正是回执要验证的点。按现行规则，玩家能看到的差别只有耗时（%d 秒对 %d 秒）。要让巡逻绕行对贵重货有意义，需要契约第 4 步的护航费、绕行燃料、损失等进入账本（%s），或给巡逻航段另定保护规则。这是工程待定的设计问题，样板没有补数。' % (
         fmt(RT[0]['quotes']['precision']['declared']), fmt(RT[0]['quotes']['precision']['premium']), fmt(RT[0]['quotes']['precision']['net']), RT[0]['seconds'], RT[1]['seconds'], sl('contractLater')),
     '- **边境补给 12 U（对照）**：申报货值 %s CR。巡逻绕行 %s，预计净收 %s CR；穿越无人区 %s，含津贴 %s CR，预计净收 %s CR，快 %d 秒。这票货能看出航区的影响。' % (
         fmt(RT[0]['quotes']['relief']['declared']), RT[0]['quotes']['relief']['grade'], fmt(RT[0]['quotes']['relief']['net']), RT[1]['quotes']['relief']['grade'],
         fmt(RT[1]['quotes']['relief']['premium']), fmt(RT[1]['quotes']['relief']['net']), RT[0]['seconds'] - RT[1]['seconds']), '',
     '## 玩家视图', '',
     '- `player/启明港-精密仪器-选航路-720.png`、`-1080.png`',
     '- `player/启明港-边境补给-选航路-720.png`、`-1080.png`',
     '- 五个状态（两种货、选巡逻、选穿越、接取后锁定）在 `frames/720/` 与 `frames/1080/`；拼板 `route-01-状态.png`。', '',
     '选择时每条航路只显示三项：耗时、风险（等级和一条主要成因）、预计净收。两条航路并排在同一屏。右栏只写货单本身（货量、去向）和「接取委托」，不重复任何航路的数。截击概率、报酬和津贴在签约后的委托详情与账本里看（见 route-risk 与 risk-ledger 两包）。', '',
     '## 逐格出处', '',
     '| 货单 | 航路 | 格 | 玩家看到 | 状态 | 依据 |', '|---|---|---|---|---|---|']
for oid in ('precision', 'relief'):
    for rt in RT:
        Q = rt['quotes'][oid]
        L.append('| %s | %s | 耗时 | 量子 %d 秒 | %s | %s |' % (O[oid]['name'], rt['name'], rt['seconds'], ST[rt['status']['time']], rt['why']['time']))
        L.append('| %s | %s | 风险 | %s　%s | %s | %s |' % (O[oid]['name'], rt['name'], Q['grade'], Q['reason'], ST[rt['status']['risk']], rt['why']['risk']))
        L.append('| %s | %s | 预计净收 | %s CR | %s | %s |' % (O[oid]['name'], rt['name'], fmt(Q['net']), ST[rt['status']['net']], rt['why']['net']))
L += ['', '## 规则与数据出处', '',
      '- 今天的量子段：`Starship-Unreal-Lab/%s`（SHA-256 `%s…`）。启明港 → 远望站：充能 %d 秒、巡航 %.2f 秒、退出 %d 秒，共 %.2f 秒，%d 段。F1 航线行向上取整显示「量子 %d 秒」（%s）。量子段不含离港、进近、停靠和装卸（%s）。' % (
          D['preview'], D['previewSha256'][:16], PV['chargeSeconds'], PV['cruiseSeconds'], PV['exitSeconds'], PV['quantumSeconds'], PV['quantumLegs'], D['todaySeconds'], sl('routeRow'), sl('previewScope')),
      '- 绕行耗时（设计候选）：充能和退出不变，巡航按今天的 %.1f 倍估，得 %.2f 秒，显示 %d 秒。工程有实际绕行航段后以实测为准。' % (D['detourFactor'], RT[0]['secondsExact'], RT[0]['seconds']),
      '- 今天启明港—远望站航段的暴露度为 0（%s）；无人区暴露度 2 是候选，套用同一张表。' % sl('laneHavenRelay'),
      '- 分级公式：申报货值达到 2,500 / 5,000 CR 加 1 / 2 级，等级 = 1 + min(2, 暴露度 + 货值级)，津贴 0 / 15%% / 35%%（%s）。契约原表（%s）。' % (sl('valuePoints', 'tier', 'pct', 'premiumChance'), sl('contractTable1', 'contractTable3')),
      '- 「相同货物进入无人区仍只领一次三级津贴」（%s）：所以精密仪器在穿越无人区时津贴不叠加，仍是 %s CR。' % (sl('contractOncePremium'), fmt(RT[1]['quotes']['precision']['premium'])),
      '- 巡逻航线两票货的预计净收与今天实机委托页一致（精密仪器 2,090、边境补给 1,130）：`Starship-Unreal-Lab/%s`（SHA-256 `%s…`）。契约举例同为 2,090（%s）。' % (D['offerShot'], D['offerShotSha256'][:16], sl('contractExample')),
      '- 风险格的主要成因沿用 route-risk staging-p0 的规则：只写单独就能达到本单等级的那一项，航线优先。', '',
      '## 画面元素映射', '',
      '| 画面元素 | 读什么 | 状态 |', '|---|---|---|',
      '| 「选择航路」页（委托页中栏） | 选中一份有两条航路的委托后进入；列表暂时收起，让同一屏只有一组比较 | 建议 |',
      '| 航路行（单选） | 航路 id、名称；点击或 ↑ ↓ 切换，不写盘 | 建议；需要工程提供有向航路数据 |',
      '| 耗时「量子 N 秒」 | 该航路的量子段，写法同现装 F1 航线行 | 写法现装，绕行数值候选 |',
      '| 风险（等级 + 一条成因） | 该航路的 `security.tier` 与 exposure / declared | 公式现装，穿越航路候选 |',
      '| 预计净收 | 该航路的 `invoice.net`，已含津贴 | 巡逻航路现装，穿越航路候选 |',
      '| 右栏货量、去向 | `OrderOffer.units`、`destination` | 现装 |',
      '| 接取委托 | 与条款一起锁定所选航路：`contract_terms` 里加航路 id，`security` 按该航路报价 | 建议 |', '',
      '## 没有画、也没有补数的', '',
      '- 量子段以外的时间：离港、进近、停靠、装卸。',
      '- 绕行燃料、护航费、遭遇后的损失或维修（契约第 4 步）。',
      '- 两条航路各自的遭遇点和安全脱离距离（契约第 2 步，%s）。' % sl('contractSegments'),
      '- 选择时不显示截击概率、报酬、津贴，按「只显示耗时、风险和预计净收」的要求。', '',
      '## 给 Codex 的接口与观察', '',
      '1. 需要的数据：每对港口的有向航路（id、名称、段：巡逻 / 无人区 / 进近）、每条航路的量子段秒数、每条航路的暴露度。`OrderOffer` 按所选航路给 `security` 和 `invoice`。',
      '2. 选择航路不写盘；「接取委托」时把航路 id 和该航路的报价一起锁进 `contract_terms`。',
      '3. 高值货在两条路上同为 Ⅲ、同一份津贴，玩家只会选快的那条。要不要让巡逻绕行对贵重货有好处，请在契约里定规则，再补进比较里。',
      '4. 下一项按用户要求做「选路后的驾驶投影」：让玩家从窗外参照物和仪表读出进入、离开无人区。需要航段边界距离（第 2 步）；没有时先标设计候选。', '']
open(os.path.join(W, 'route-fields.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
readme = open(os.path.join(W, 'README-package.md'), encoding='utf-8').read()
assert readme.count('@CHECKS@') == 1; readme = readme.replace('@CHECKS@', str(check['checks']))
files = {'route-choice-sample.html': os.path.join(W, 'route-choice-sample.html'), 'route-fields.md': os.path.join(W, 'route-fields.md'), 'routes.json': os.path.join(W, 'routes.json'),
         'route-check.json': os.path.join(W, 'shots', 'route-check.json'), 'route-01-状态.png': os.path.join(W, 'route-01-状态.png'), 'route-02-方案.png': os.path.join(W, 'route-02-方案.png')}
for p in glob.glob(os.path.join(W, 'player', '*.png')):
    files['player/' + os.path.basename(p)] = p
for r in ('720', '1080'):
    for p in glob.glob(os.path.join(W, 'frames', r, '*.png')):
        files['frames/%s/%s' % (r, os.path.basename(p))] = p
assert sum(k.startswith('player/') for k in files) == 4 and sum(k.startswith('frames/') for k in files) == 10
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
print('PACKAGE', PKG, 'files', len(entries) + 1, '%.1f MB' % (size / 1e6), 'checks', check['checks'], 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
for n in sorted(entries):
    if n.startswith('player/'):
        print('PLAYER', n, entries[n])
