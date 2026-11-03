# ART-UI-09-ROUTE-RISK (Claude): freezes staging-p0 from work/ - the sample, the three 720p player images, the seven 720p frames, the two
# review sheets, risk.json, the checks, the field mapping risk-fields.md (written here from risk.json) and SHA256SUMS.txt - and verifies
# it. Refuses to freeze when any engine source the numbers were read from has changed since rr_prep.py ran.
# Usage: python package_risk.py <ART-UI-09-route-risk-v1 dir> <游戏 root>
import sys, os, re, json, glob, shutil, hashlib, time
K, ROOT = sys.argv[1:3]; W = os.path.join(K, 'work'); PKG = os.path.join(K, 'staging-p0')
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab')
if os.path.exists(PKG):
    sys.exit('staging-p0 already exists: a frozen package is never rewritten; open a new revision directory')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
check = json.load(open(os.path.join(W, 'shots', 'risk-check.json'), encoding='utf-8'))
assert check['passed'] and not check['pageErrors'] and all(check['run'].values()), 'route risk check did not pass'
D = json.load(open(os.path.join(W, 'risk.json'), encoding='utf-8'))
moved = [rel for rel, h in D['sourceSha256'].items() if sha(os.path.join(LAB, *rel.split('/'))) != h]
if moved:
    sys.exit('engine sources changed since rr_prep.py: %s - run the whole pipeline again' % moved)
P = D['places']; O = {o['id']: o for o in D['offers']}
sl = lambda *ks: '、'.join('`%s:%d`' % (D['source'][k][0].split('/')[-1], D['source'][k][1]) for k in ks)
fmt = lambda n: '{:,}'.format(n)
lane = lambda to: D['lanes']['-'.join(sorted((D['dock'], to)))]
EXPO = {0: '沿线有巡逻', 1: '沿线巡逻稀疏', 2: '航线经过无人区'}
L = ['# 字段映射 · 接单前选择风险（远望站委托页）', '',
     '本文件由 `source/package_risk.py` 按 `risk.json` 写出。取数见 `source/rr_prep.py`，样板见 `route-risk-sample.html`。', '',
     '## 起点', '',
     '- 存档：MAIN312 的实际终态 `Starship-Unreal-Lab/%s`（SHA-256 `%s`），与 E313 的起点相同。' % (D['state'], D['stateSha256']),
     '- 远望站，余额 %s CR。货舱 %d U，占 %d U，余 %d U。' % (fmt(D['credits']), D['capacity'], D['occupied'], D['free']),
     '- 上一程是泵故障，所以下一程的冷链故障率为 0。医疗专送此刻只剩截击这一项风险。',
     '- 按「查看新订单」之后的委托页：去向默认是 %s（`Other(远望)`，%s），先预览边境补给。' % (P[D['defaultRoute']], sl('defaultDestination', 'other')), '',
     '## 报价规则（工程契约）', '',
     '- 契约：`Starship-Unreal-Lab/%s`（MAIN317，SHA-256 `%s`）。首版规则表、契约举例（启明港 → 远望站，8 U 精密仪器申报 7,200 CR，到站实际可收 %s CR）和「每对港口只有一条实际航线，UI 只展示这条」都在取数脚本里按原文断言（%s）。' % (D['contract'], D['sourceSha256'][D['contract']], fmt(D['contractExample']['net']), sl('contractI', 'contractII', 'contractIII', 'contractExample', 'contractOneRoute')),
     '- 出处：`Starship-Unreal-Lab/%s`。这是 Codex 的工作副本，取数时尚未提交（SHA-256 `%s`，修改时间 %s）。下列每条规则都在取数脚本里按原文断言；规则一变，脚本即停。' % (D['tariffFile'], D['sourceSha256'][D['tariffFile']], D['tariffMtime']),
     '- 航线暴露度按港口对查表（%s），往返相同。从远望站出发：%s。' % (sl('lanes', 'reverse'), '、'.join('%s %d' % (P[t], lane(t)) for t in D['routes'])),
     '- 申报货值 = 每 U 货值 × 货量（%s）。达到 2,500 CR 加 1 级，达到 5,000 CR 加 2 级（%s）。' % (sl('declared'), sl('valuePoints')),
     '- 等级 = 1 + min(2, 暴露度 + 货值级)（%s），显示为 Ⅰ 常规 / Ⅱ 警戒 / Ⅲ 高危（%s）。' % (sl('tier'), sl('grade')),
     '- 风险津贴 = 委托报酬 × 0 / 15%% / 35%%，按整数取整（%s）。截击概率依次为 0 / 35%% / 100%%（%s）。' % (sl('pct'), sl('premiumChance')),
     '- 预览：`OrderOffer` 按当前去向报价，津贴同时加进报酬和净收入上限（%s）。' % sl('offerDestination', 'offerQuote', 'offerPremium'),
     '- 接单：报价锁进 `contract_terms.security`，并按截击概率抽签一次（%s）。航线没有勘定时拒绝接单，提示「%s」（%s）。' % (sl('acceptLocks', 'acceptRoll'), D['messages']['unsurveyed'], sl('acceptUnsurveyed')),
     '- 结算：`Invoice` 把津贴加进报酬和净收入，只加这一次（%s）。' % sl('invoicePremium'), '',
     '## 本样板的全部报价（从远望站出发）', '',
     '| 委托 | 货量 | 申报货值 | 去向 | 暴露度 | 等级 | 截击概率 | 风险津贴 | 报酬（含津贴） | 服务费 | 净收入上限 | 玩家看到的风险来源 |', '|---|---|---|---|---|---|---|---|---|---|---|---|']
for o in D['offers']:
    for to, q in o['quotes'].items():
        L.append('| %s | %d U | %s CR | %s | %d | %s | %d%% | %s CR | %s CR | %d CR | %s CR | %s |' % (o['name'], o['units'], fmt(q['declared']), P[to], q['exposure'], q['grade'], q['chance'],
                 fmt(q['premium']), fmt(q['gross']), o['service'], fmt(q['net']), q['reason']))
far = [o for o in D['offers'] if not o['selectable']]
L += ['', '另有 %d 份委托只能在其他港口接取，在远望站不能接：%s。引擎现在按它们各自的始发港报价（%s），样板把它们折叠，不画等级和收入。' % (len(far), '、'.join('%s（%s）' % (o['name'], o['reason'].rstrip('。')) for o in far), sl('offerOriginQuote')), '',
      '## 两组对比', '',
      '| 对比 | 玩家图 | 等级 | 风险来源 | 截击概率 | 报酬 | 其中风险津贴 | 净收入上限 |', '|---|---|---|---|---|---|---|---|']
for cap, img, oid, to in (('同一批货 · 巡逻航线', '远望站-边境补给-去启明港-720.png', 'relief', 'haven'), ('同一批货 · 经过无人区', '远望站-边境补给-去石脊矿港-720.png', 'relief', 'mine_surface'),
                          ('同一航线 · 高值货', '远望站-医疗专送-去启明港-720.png', 'medical', 'haven')):
    q = O[oid]['quotes'][to]
    L.append('| %s | `player/%s` | %s | %s | %s | %s CR | %s | %s CR |' % (cap, img, q['grade'], q['reason'], '%d%%' % q['chance'] if q['chance'] else '不显示（0%）',
             fmt(q['gross']), '%s CR' % fmt(q['premium']) if q['premium'] else '不显示（0）', fmt(q['net'])))
L += ['', '同一航线的普通货就是第一行的边境补给（申报货值 720 CR）。医疗专送只有 4 U，但申报货值 2,600 CR，所以在有巡逻的航线上也升到 Ⅱ。', '',
      '## 逐元素映射', '',
      '「工作副本」指上面的报价规则：数据已在引擎里，现装委托页还没画。「建议」是本样板对委托页的改动。', '',
      '| 画面元素 | 读什么 | 出处 | 状态 |', '|---|---|---|---|',
      '| 「航线　远望站 → 目的地」（只读） | 当前停靠港与 `OrderOffer.destination`；目的地在 F1 航线页用现装 `port:` 命令选（`ChooseDestination`） | %s | 现装数据；委托页显示这一行是建议 |' % sl('offerDestination', 'chooseDestination'),
      '| 列表行的等级 | `OrderOffer.security.tier`，文字同 `WFSecurity::Grade` | %s | 工作副本 |' % sl('offerSecurity', 'grade'),
      '| 列表行的「上限 CR」 | `OrderOffer.invoice.net`，已含风险津贴 | %s | 工作副本 |' % sl('offerPremium'),
      '| 列表行的货量 | `OrderOffer.units` | %s | 现装 |' % sl('units'),
      '| 行内小字「麦穗站」 | 自带目的地的委托，且与当前航线的目的地不同时 | %s | 建议 |' % sl('selectFixed'),
      '| 详情的风险来源（一行） | `security.exposure` 与 `security.declared`，文字同 `WFSecurity::Reason`，两种组合改写 | %s | 工作副本 + 文案建议 |' % sl('reason2', 'reason1', 'reason0'),
      '| 截击概率 | `security.chance`，大于 0 才显示 | %s | 工作副本 |' % sl('premiumChance'),
      '| 储运 | `OrderOffer.cold` | 现装 Orders299 | 现装 |',
      '| 报酬 | `OrderOffer.invoice.gross`，已含津贴 | %s | 工作副本 |' % sl('offerPremium'),
      '| 含风险津贴 | `security.premium`，大于 0 才显示 | %s | 工作副本 |' % sl('premiumChance'),
      '| 服务费 | `OrderOffer.invoice.service` | %s | 现装 |' % sl('preview'),
      '| 余舱还缺 | `OrderOffer.shortfall` | %s | 现装 |' % sl('shortRow'),
      '| 接取委托 / 一键装货 | `accept` / `load` | %s | 现装 |' % sl('acceptLocks'),
      '| 「其他港口的委托（7）」折叠行 | `selectable = false` 的委托；展开后选中显示 `selectionReason` | %s | 建议 |' % sl('offerOrigin'),
      '| 详情不再写货量和净收入上限 | 列表里已有，按《玩家界面文案必读》「比较表和右侧详情也算同一画面」各留一处 | %s | 建议 |' % sl('settledLabel'), '',
      '## 契约没有给的数，样板留空', '',
      '- 截击之后的货损、维修费或报酬扣减。',
      '- 脱离或自卫的成功率。',
      '- 扣除上面两项后的期望收入。列表里的数字是引擎的净收入上限，已含津贴，不是期望值。',
      '- 冷链故障与截击同时存在时，哪一项算「最重要」。本存档下一程冷链故障率是 0，所以医疗专送只写截击；换成没有前次故障的存档，需要工程给出取舍规则。',
      '- 上面这些都不画进玩家图，也不写成「—」。', '',
      '## 文案建议', '']
L += ['- 「%s」改为「%s」。' % (c['from'], c['to']) + ('暴露度一项就到了 Ⅲ，只说最主要的来源。' if c['to'] == '航线经过无人区' else '两项合起来才到 Ⅲ，用一句话说清，不用逗号串碎句。') for c in D['copyChanges']]
L += ['- 规则：只写单独就能达到本单等级的那一项，航线优先；两项都不够时，合成一句。其余四条原文保留：「沿线有巡逻」「沿线巡逻稀疏」「航线经过无人区」「货物价值高」。', '',
      '## 给 Codex 的接口与观察', '',
      '1. `OrderOffer` 已带 `security`，委托页可以直接读 tier、premium、chance、exposure、declared。现装 Orders299 还没画等级和津贴。',
      '2. 按 MAIN317，委托页只显示实际选定的航线，不放改航线的按钮；航线仍在 F1 航线页选。样板卡外的「F1 航线页选去向」只代替那一步。每对港口只有一条实际航线；同一港口对的绕行巡逻区 / 穿越无人区两条备选航路尚未实施，本样板没有画，以后也只在设计比较图里标「方案」。',
      '3. 选中自带目的地的委托（温室循环泵补给）会把航线改为远望站 → 麦穗站；再在 F1 选别的目的地时，选中回到边境补给。这是现装 `SelectOrder` / `ChooseDestination` 的行为，样板照做。',
      '4. 接单后条款锁定，列表和航线不再变；样板只做到「已接单」。截击是否发生，接单时已抽签决定，玩家此时看不到结果。',
      '5. 等级颜色：Ⅰ 青、Ⅱ 琥珀、Ⅲ 红。文字一直在，颜色只是重复，色弱玩家也能读。',
      '6. 报价表现在是 Codex 未提交的工作副本。若比例、阈值或航线表改动，重跑 `source/rr_prep.py` 起的整条流程，旧包保持冻结。', '']
open(os.path.join(W, 'risk-fields.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
readme = open(os.path.join(W, 'README-package.md'), encoding='utf-8').read()
assert readme.count('@CHECKS@') == 1; readme = readme.replace('@CHECKS@', str(check['checks']))
files = {'route-risk-sample.html': os.path.join(W, 'route-risk-sample.html'), 'risk-fields.md': os.path.join(W, 'risk-fields.md'), 'risk.json': os.path.join(W, 'risk.json'),
         'risk-check.json': os.path.join(W, 'shots', 'risk-check.json'), 'risk-01-对比.png': os.path.join(W, 'risk-01-对比.png'), 'risk-02-状态.png': os.path.join(W, 'risk-02-状态.png')}
for sub in ('player', 'frames'):
    for p in glob.glob(os.path.join(W, sub, '*.png')):
        files['%s/%s' % (sub, os.path.basename(p))] = p
assert sum(k.startswith('player/') for k in files) == 3 and sum(k.startswith('frames/') for k in files) == 7
tmp = PKG + '.partial'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for rel, src in files.items():
    dst = os.path.join(tmp, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(tmp, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); files['README.md'] = None
sums = os.path.join(tmp, 'SHA256SUMS.txt')
open(sums, 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(tmp, *rel.split('/'))), rel) for rel in sorted(files)))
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
