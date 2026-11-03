# ART-UI-09-RISK-LEDGER (Claude): freezes staging-p0 from work/ - the sample, the three 720p player images, the four 720p frames, the two
# review sheets, ledger.json, the checks, the field mapping ledger-fields.md (written here from ledger.json) and SHA256SUMS.txt - and
# verifies it. Refuses to freeze when the save, the Shipping frame or any engine source has changed since lg_prep.py ran.
# Usage: python package_ledger.py <ART-UI-09-risk-ledger-v1 dir> <游戏 root>
import sys, os, re, json, glob, shutil, hashlib, time
K, ROOT = sys.argv[1:3]; W = os.path.join(K, 'work'); PKG = os.path.join(K, 'staging-p0')
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab')
if os.path.exists(PKG):
    sys.exit('staging-p0 already exists: a frozen package is never rewritten; open a new revision directory')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
lab = lambda rel: os.path.join(LAB, *rel.split('/'))
check = json.load(open(os.path.join(W, 'shots', 'ledger-check.json'), encoding='utf-8'))
assert check['passed'] and not check['pageErrors'] and all(check['run'].values()), 'ledger check did not pass'
D = json.load(open(os.path.join(W, 'ledger.json'), encoding='utf-8'))
moved = [rel for rel, h in D['sourceSha256'].items() if sha(lab(rel)) != h] + [r for r, h in ((D['save'], D['saveSha256']), (D['shot'], D['shotSha256'])) if sha(lab(r)) != h]
if moved:
    sys.exit('sources changed since lg_prep.py: %s - run the whole pipeline again' % moved)
sl = lambda *ks: '、'.join('`%s:%d`' % (D['source'][k][0].split('/')[-1], D['source'][k][1]) for k in ks)
fmt = lambda n: '{:,}'.format(n)
R, S, Fr = D['receipt'], D['security'], D['frames']
EV = {'offer': '启明港委托页，选中精密仪器转运', 'contact': '进近航段发现截击艇', 'escaping': '下令脱离，脱离中', 'reopened': '脱离中存档退出再进入',
      'clear': '截击解除，等玩家按 C', 'delivered': '到远望站交付并卸货'}
L = ['# 字段映射 · 脱离后交货账本（远望站）', '',
     '本文件由 `source/package_ledger.py` 按 `ledger.json` 写出。取数见 `source/lg_prep.py`，样板见 `risk-ledger-sample.html`。', '',
     '## 来源：MAIN317 实机运行', '',
     '- 运行记录：`Starship-Unreal-Lab/%s`（通过，未读个人存档）。截图与阶段记录在 `Starship-Unreal-Lab/%s/`。' % (D['evidence'], D['run']),
     '- 委托：%s %s，%d U，在%s签约，Ⅲ 高危。申报货值 %s CR，风险津贴 %s CR，截击概率 %d%%。' % (D['contract']['name'], R['id'], D['contract']['units'], D['origin'], fmt(S['declared']), fmt(S['premium']), S['chance']),
     '- 运行写下的存档：`Starship-Unreal-Lab/%s`（SHA-256 `%s`）。这是自动化夹具，不是个人存档。' % (D['save'], D['saveSha256']),
     '- 交付后的实拍：`Starship-Unreal-Lab/%s`（SHA-256 `%s`），放在 `ledger-02-实拍对照.png` 左栏。' % (D['shot'], D['shotSha256']), '',
     '| 事件 | 发生了什么 | 遭遇阶段 | 余额 |', '|---|---|---|---|']
L += ['| %s | %s | %s | %s CR |' % (e, EV[e], f['state'] or '—', fmt(f['balance'])) for e, f in Fr.items()]
L += ['', '六个事件是同一次截击（epoch `%s`），签约时抽到 %d，小于概率 %d，所以必遇。存档重开后从脱离中的同一秒继续，没有重抽（%s）。交付前余额一直是 %s CR，交付时只变一次。' % (D['epoch'], D['roll'], S['chance'], sl('auditEpoch'), fmt(Fr['offer']['balance'])), '',
      '## 为什么只结算一次', '',
      '- 契约：「津贴已经包含在合同总报酬里，仅在交货时结算一次」（%s）。签约锁定条款和抽签，读档不能重抽（%s）。' % (sl('contractOnce'), sl('contractLock')),
      '- 结算单金额由 `Invoice` 算出，津贴只加这一次（%s）。' % sl('invoicePremium', 'invoiceOnce'),
      '- `Settle` 把净收入加进余额，把委托号记入已结算名单，并写一行带锁定条款的账（%s）。' % sl('settle', 'ledgerTerms'),
      '- 已结算的委托不能再交付（%s）。实机审计断言交付后余额 8,150 CR 且不能再交付（%s）。' % (sl('deliverOnce'), sl('auditOnce')),
      '- 算式：基础运费 %s + 风险津贴 %s = 报酬 %s；减服务费 %s，净收入 %s。余额 %s + %s = %s CR，与存档一致。' % (fmt(D['contract']['base']), fmt(S['premium']), fmt(R['gross']), fmt(R['service']), fmt(R['net']), fmt(D['before']['credits']), fmt(R['net']), fmt(D['after']['credits'])),
      '- 账本里只有一行委托收入（%s · 运输 +%s CR）。已结算名单里 %s 只出现一次。' % (R['id'], fmt(R['net']), R['id']), '',
      '## 逐屏', '',
      '| 屏 | 玩家看到 | 来源 |', '|---|---|---|',
      '| d0 到港未交付 | 本期账本：委托净收、售货损益、维修支出、已实现都是 0 CR；余额 %s CR；流水只有「抵达 远望站」 | 推出：同一存档去掉 %s 那一行，余额与实机 reopened / clear 两帧相同 |' % (fmt(D['before']['credits']), R['id']),
      '| d1 交付后 | 最近结算：委托净收、已实现、期间净变动都是 %s CR；余额 %s CR；结算单和流水折叠 | 实机存档 |' % (fmt(R['net']), fmt(D['after']['credits'])),
      '| d2 结算单与流水 | 报酬 %s CR，其下「含风险津贴 %s CR」，服务费 −%s CR；流水「%s · 运输 +%s CR」一行 | 实机存档；「含风险津贴」一行是建议 |' % (fmt(R['gross']), fmt(S['premium']), fmt(R['service']), R['id'], fmt(R['net'])),
      '| d3 存档重开 | 与 d1 逐像素相同，展开的部分收起 | 实机存档；折叠状态不随存档保存（现装界面状态） |', '',
      '玩家图：d0、d1、d2 的 720p 截图，在 `player/`。四帧都在 `frames/`。', '',
      '## 逐元素映射', '',
      '| 画面元素 | 读什么 | 出处 | 状态 |', '|---|---|---|---|',
      '| 标题「本期账本」/「最近结算」 | 刚结算（stage settled 且本期窗口为空）时显示最近结算 | %s | 现装 |' % sl('justPaid', 'ledgerTitle'),
      '| 委托净收、售货损益、维修支出、已实现 | `WFBusiness::Summary` 的窗口 | %s | 现装 |' % sl('window', 'realized', 'summary', 'ledgerRows'),
      '| 期间净变动、当前余额、当前在船成本 | 同一窗口、`credits`、在船货物成本 | %s | 现装 |' % sl('cashRows', 'inventory'),
      '| 「展开 %s 结算单」 | 有结算且结算单与最近一行同号时显示，默认折叠 | %s | 现装 |' % (R['id'], sl('billShown', 'billFold')),
      '| 报酬 | `receipt.gross`，已含津贴（基础运费 + 锁定的 premium） | %s | 现装 |' % sl('billGross'),
      '| 含风险津贴 | 这行账锁定的 `terms.security.premium`，大于 0 才显示 | %s | 建议，新增一行 |' % sl('premium', 'ledgerTerms'),
      '| 服务费 | `receipt.service`；泵芯、燃料、货损为 0 时不列 | %s | 现装 |' % sl('billLines'),
      '| 不写「实收」 | 刚结算时委托净收已经是这个数 | %s | 现装 |' % sl('billNetHidden'),
      '| 历史流水 | 最新在上，最多 20 行；无标题的行跳过；金额带正负号 | %s | 现装；样板金额加千分位 |' % sl('newestFirst', 'captionContract', 'captionTick', 'historySkip', 'historyAmount'),
      '| 交付后的通知 | 不弹 | 现装会弹「%s」（%s） | 建议 |' % (D['messages']['delivered'], sl('deliverMessage')), '',
      '## 没有画的', '',
      '- 结算单里不写「途中截击：已脱离」。这行账只记了锁定的条款，没有记遭遇结果；契约要求纯历史账单不补写风险（%s）。若要显示，结算行需要带遭遇结果字段。' % sl('contractHistory'),
      '- 交付前一屏不是实拍，是由同一存档推出的；它的余额与实机脱离中重开、截击解除两帧一致。',
      '- 没有损失、维修或脱离费用可画：这次脱离品质 %d%%，货损、泵芯、燃料都是 0。' % R['quality'], '',
      '## 文案建议', '',
      '- 日志「%s」改为「%s 已交付，实收 %s CR。」。必读要求不用间隔号串碎句。' % (D['messages']['delivered'], R['id'], fmt(R['net'])), '',
      '## 给 Codex 的接口与观察', '',
      '1. 结算单在「报酬」下加一行「含风险津贴」：读 `WFBusiness::Summary(D).latest.terms.security.premium`（`Bill` 已带 terms），大于 0 才显示。未签风险条款的旧账没有这行，不补写。',
      '2. 交付后不弹带金额的通知，账本本身就是结果。实拍 720p 里这条通知折成两行，「J 日志」压在金额后面（见对照图左栏顶部）。如果保留通知，用整句且不带金额。',
      '3. 金额千分位：样板写 2,090，现装 `CR298` 写 2090。《必读》的例子用千分位，建议统一。',
      '4. 历史流水的「抵达 远望站 +0 CR」保留现装写法；零额行是否省略金额，请按全局流水规则定。',
      '5. MAIN317 的短链（签约风险 → 遇敌脱离 → 交货账本）可以接上：委托页用 ART-UI-09 route-risk staging-p0，遭遇用首次拦截 p0r1，交货后用本包。', '']
open(os.path.join(W, 'ledger-fields.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
readme = open(os.path.join(W, 'README-package.md'), encoding='utf-8').read()
assert readme.count('@CHECKS@') == 1; readme = readme.replace('@CHECKS@', str(check['checks']))
files = {'risk-ledger-sample.html': os.path.join(W, 'risk-ledger-sample.html'), 'ledger-fields.md': os.path.join(W, 'ledger-fields.md'), 'ledger.json': os.path.join(W, 'ledger.json'),
         'ledger-check.json': os.path.join(W, 'shots', 'ledger-check.json'), 'ledger-01-链路.png': os.path.join(W, 'ledger-01-链路.png'), 'ledger-02-实拍对照.png': os.path.join(W, 'ledger-02-实拍对照.png')}
for sub in ('player', 'frames'):
    for p in glob.glob(os.path.join(W, sub, '*.png')):
        files['%s/%s' % (sub, os.path.basename(p))] = p
assert sum(k.startswith('player/') for k in files) == 3 and sum(k.startswith('frames/') for k in files) == 4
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
