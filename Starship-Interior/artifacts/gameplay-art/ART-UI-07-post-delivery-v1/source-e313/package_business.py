# ART-UI-07-POST-DELIVERY E313-01 (Claude): freezes staging-e313 from work-e313 - the sample, the 720p / 1080p player images
# (keyframes) and reduced-motion end states, the sheet, the old / new / Shipping comparison sheet, the clip, business.json, the MAIN314
# comparison, the field sources business-fields.md (written here from business.json), the checks and SHA256SUMS.txt - and verifies it.
# staging-p0 (2d77b58e) and staging-main313 (df4aa09e) stay as frozen.
# Usage: python package_business.py <ART-UI-07-post-delivery-v1 dir>
import sys, os, re, json, glob, shutil, hashlib
K = sys.argv[1]; W = os.path.join(K, 'work-e313'); S = os.path.join(W, 'shots'); PKG = os.path.join(K, 'staging-e313')
if os.path.exists(PKG):
    sys.exit('staging-e313 already exists: a frozen package is never rewritten; open a new revision directory')
CMP = json.load(open(os.path.join(S, 'main314-compare.json'), encoding='utf-8'))
check = json.load(open(os.path.join(S, 'business-check.json'), encoding='utf-8'))
assert check['passed'] and not check['pageErrors'] and check['checks'] == len(check['run']) and all(check['run'].values()), 'business check did not pass'
D = json.load(open(os.path.join(W, 'business.json'), encoding='utf-8'))
sl = lambda *ks: '、'.join('`%s:%d`' % (D['source'][k][0].split('/')[-1], D['source'][k][1]) for k in ks)
R, RK = D['receipt'], D['risk']
EV = {'ledger': '结算后账本', 'settled-order': '已结算委托', 'quote': '报价', 'cancelled': '取消报价', 'failed': '写盘失败', 'installed': '装好',
      'investment': '改装后账本', 'reopened': '重开后账本', 'offers': '查看新订单', 'accepted': '接单'}
def diff(x):
    if not x['missing'] and not x['extra']: return '逐字一致'
    return '；'.join(p for p in (('实拍有、样板不画：' + '、'.join('「%s」' % t for t in x['missing'])) if x['missing'] else '',
                                 ('样板多出：' + '、'.join(x['extra'])) if x['extra'] else '') if p)
L0 = ['# 字段出处 · 交货后的经营选择 E313-01（远望站 · MAIN312 结算后存档）', '',
      'E313-01 小修，在 staging-main313（`df4aa09e`）上做。按 MAIN314，用 Flight314 的经营页实拍（`Starship-Unreal-Lab/%s`，程序 `%s`）逐事件重放比对：' % (CMP['review'], CMP['program']), '',
      '- 去掉左栏的「委托加工」。这份存档没有这一项，实拍也没有。',
      '- 已结算的医疗专送在列表行显示结算净收入 625，查看新订单后才回到 830。和实拍一致。',
      '- 三栏宽度按实拍工作台比例调整（左 15%、中 46%、右 34%）。', '',
      '新旧对照另见 `post-02-新旧对照.png`：原稿 / 本增量 / MAIN314 实拍；它带说明，不是玩家图。', '',
      '## 与 MAIN314 实拍逐事件比对', '', '720p 是隔热增强，1080p 是可靠性提升，与实拍所用改装一致。余额与等级两边都相同。', '',
      '| 事件 | 720p（隔热） | 1080p（可靠性） |', '|---|---|---|']
for ev, name in EV.items():
    L0.append('| %s | %s | %s |' % (name, diff(CMP['rows']['720:' + ev]), diff(CMP['rows']['1080:' + ev])))
L0 += ['', '差别只有两类，都是样板建议：账本「最近结算」下列 BR-003 拆分；列表、详情已经显示的变化不再弹通知（刷新订单、接单、换页后的安装通知）。', '']
L = L0 + ['## 以下沿用 MAIN313 增量的字段出处', '',
     '本文件由 `source-e313/package_business.py` 按 `business.json` 写出。`bp_prep.py` 在 MAIN312 的结算后存档上，按 Codex 为 MAIN313 改过的现装源码重算每个数；下表给出处行号。'
     '玩家图（`keyframes/`、`reduced/`）不带任何标注，说明都在这里和 README。', '',
     '## 起点与源码', '', '| 项 | 值 | 出处 |', '|---|---|---|',
     '| 存档 | 远望站，阶段 settled，余额 %s CR | `Starship-Unreal-Lab/%s`（phase 3 end，SHA256 `%s`） |' % (format(D['credits'], ','), D['state'], D['stateSha256']),
     '| 账单 | %s：报酬 %d、服务费 %d、泵芯 %d、货损 %d、品质 %d%%、净收 %d CR | `Starship-Unreal-Lab/%s`（SHA256 `%s`），与存档 receipt 相同 |' % (R['id'], R['gross'], R['service'], R['parts'], R['loss'], R['quality'], R['net'], D['bill'], D['billSha256']),
     '| 改装等级 | 货舱 %d / 隔热 %d / 可靠性 %d（账本没有 upgrade 条目） | Level %s |' % (D['levels']['hold'], D['levels']['insulation'], D['levels']['reliability'], sl('level')),
     '| 货舱 | 容量 %d U，自营 %d U（矿料 4、工程配件 %d），余舱 %d U；在船成本 %d CR | %s |' % (D['capacity'], D['occupied'], D['heldParts'], D['free'], D['inventoryCost'], sl('capacity', 'units')), '',
     '取数时的源码 SHA256（Codex 在 17:40 改过工作台；之后再改，行号可能移动）：', '']
L += ['- `%s`：`%s`' % (rel.split('/')[-1], h) for rel, h in D['sourceSha256'].items()]
L += ['', '## 每屏留什么', '',
      '按《玩家界面文案必读》：浏览看选项，选中看差异，确认看代价和动作，完成看结果。每屏只留眼下这个决定要的数，同一个数只出现一次。', '',
      '| 状态 | 玩家此刻要决定 | 屏上的数 | 按钮 |', '|---|---|---|---|',
      '| k01 结算到账 | 接下一单还是改装 | 账本「最近结算」：委托净收 625、已实现 625；BR-003 结算：报酬 +900、服务费 −70、泵芯 −120、货损（品质 81%）−85；现金：期间净变动 545、当前余额 2,933、在船成本 572 | 展开历史流水 |',
      '| k02 委托（已结算） | 刷新订单 | 医疗专送：已结算净收入 625 | 查看新订单 |',
      '| k03 / k13 选单 | 接不接 | 去向、货量、储运、报酬、服务费、净收入上限 | 接取委托 |',
      '| k04 工程物资 | 卖配件还是扩容 | 红色「余舱还缺 4 U」 | 接取委托（灰）、卖配件、扩容 |',
      '| k05 扩容报价 | 装不装 | 容量 24 → 28 U、价格 900、安装后余额 2,033 | 确认安装、取消报价、返回委托 |',
      '| k06 扩容后返回 | 接这单 | 工程物资：净收入上限 1,630 | 接取委托 |',
      '| k07 浏览升级 | 看哪一项 | 隔热增强：故障升温 0.18 → 0.12 °C/s、下一航次故障率 0%、价格 700、安装后余额 2,233 | 查看价格 |',
      '| k08 隔热报价 | 确认还是取消 | 同上，各一处 | 确认安装、取消报价 |',
      '| k09 装好 | — | 列表 1 / 2；通知「冷藏隔热 Mk.1 已安装。」；详情换成下一档 0.12 → 0.08、1,400、833 | 查看价格 |',
      '| k10 写盘失败 | 重试还是取消 | 警示「改装未保存，余额和等级未变。」；报价保留 700、2,233 | 重试安装、取消报价 |',
      '| k11 可靠性报价 | 确认还是取消 | 常规故障率 40% → 25%、下一航次故障率 0%、价格 800、安装后余额 2,133 | 确认安装、取消报价 |',
      '| k12 账本（改装后） | — | 本期账本：委托净收、售货损益、维修支出、已实现都是 0；现金：期间净变动 −700、改装投入 −700、当前余额 2,233 | 展开历史流水 |',
      '| k14 卸货中 | 等卸完 | 详情照常；按钮旁「搬运车卸货中，卸完才能安装。」 | 查看价格（灰） |', '',
      '## 三种钱在哪里看', '', '| | 金额 | 在哪里看 | 什么时候扣 | 出处 |', '|---|---|---|---|---|',
      '| 货损 | −%d CR（品质 %d%%） | 账本「最近结算」下的 BR-003 结算 | 结算时从运费里扣 | Summary.latest / receipt.loss |' % (R['loss'], R['quality']),
      '| 泵芯（材料费） | −%d CR | 同上 | 换上泵芯时记账，结算时从运费里扣 | receipt.parts |' % R['parts'],
      '| 升级价格 | 隔热 %d、可靠性 %d、货舱 %d CR（Mk.0 → 1） | 升级页详情「价格」「安装后余额」；装好后账本「改装投入」 | 确认安装、写盘成功后才从余额扣 | UpgradeQuote %s；价格表 %s；改装投入 %s |' % (
          D['prices']['insulation'], D['prices']['reliability'], D['prices']['hold'], sl('quote', 'quoteRules'), sl('price'), sl('ledgerInvestment')), '',
      '升级页不出现货损、泵芯和运单收入；账本页不出现报价。', '',
      '## 隔热和可靠性', '', '| | 隔热增强 | 可靠性提升 |', '|---|---|---|',
      '| 详情行 | 故障升温 %.2f → %.2f °C/s（%s） | 常规故障率 %d%% → %d%%（%s） |' % (RK['warm']['now'], RK['warm']['withInsulation'], sl('refitWarm'), RK['after']['now'], RK['after']['withReliability'], sl('refitFault')),
      '| 规则 | WarmRate %s | FaultChance %s（上一程出过事故时为 0） |' % (sl('warm'), sl('chance')),
      '| 下一航次 | 上一程出过泵故障，Forecast 给下一航次 %d%%：两项详情都多一行「下一航次故障率 0%%」（%s；Forecast %s；Fresh 带入上一程事件 %s） | 同左 |' % (RK['next']['now'], sl('refitNextZero'), sl('forecast'), sl('freshCarries')), '',
      '## 报价、取消、确认、失败', '',
      '- 「查看价格」（%s）后，主按钮为「确认安装」，下面是「取消报价」（%s）。点别的改装、换页或按 Esc 也会关掉报价（%s、%s）；从委托「扩容」进来时 Esc 先回委托（%s），并有「返回委托」（%s）。' % (
          sl('refitQuote'), sl('refitCancel'), sl('refitRowResets'), sl('escQuote'), sl('escOrder'), sl('returnOrder')),
      '- **写盘成功**：通知「冷藏隔热 Mk.1 已安装。」（%s），余额减价格，账本多一行「隔热增强 · Mk.1 −700 CR」，报价关闭。' % sl('upgradeDone'),
      '- **写盘失败**：报价保留（%s），警示「改装未保存，余额和等级未变。」（%s，显示在 %s），主按钮变「重试安装」（%s）；不扣款、不升级，再点只装一次。' % (sl('refitKeepOnFail'), sl('refitUnsaved'), sl('alert'), sl('refitConfirm')), '',
      '## 账本', '',
      '- 刚结算、之后还没有新流水时，账本显示「最近结算」（%s、%s、%s）：委托净收 %d、已实现 %d，期间净变动 %+d（期初 %s → 期末 %s）。' % (
          sl('ledgerJustPaid'), sl('ledgerWindow'), sl('ledgerTitle'), D['completed']['freightNet'], D['completed']['realized'], D['completed']['cashDelta'], format(D['completed']['opening'], ','), format(D['completed']['closing'], ',')),
      '- 装了改装后有新流水，回到「本期账本」（%s），右栏多「改装投入」（%s）。' % (sl('ongoingWindow'), sl('ledgerInvestment')),
      '- 历史流水默认收起，点「展开历史流水」才列出（%s；最近 20 条 %s，去掉无标题后 %d 条）。' % (sl('ledgerFolded'), sl('ledgerMax'), len(D['history'])), '',
      '## 接下一单（查看新订单之后）', '',
      '结算后所有委托都写「请先开始下一单。」（%s），要先「查看新订单」（%s）。刷新后去向为启明港（固定去向的除外）：' % (sl('offerSettled'), sl('settledNext')), '',
      '| 委托 | 货量 | 净收入上限 | 能否接 | 原因 |', '|---|---|---|---|---|']
for o in D['offers']:
    L.append('| %s | %d U | %s CR | %s | %s |' % (o['name'], o['units'], format(o['net'], ','), '能' if o['acceptable'] else '否', o['acceptReason'] or '—'))
L += ['', '规则：固定起点 %s；余舱 %s；温室补给 %s。已结算的单详情写「已结算净收入」（%s）。' % (sl('offerOrigin'), sl('offerShort'), sl('greenhouse'), sl('settledLabel')), '',
      '## 样板建议（画进玩家图，但现装还没有）', '',
      '1. **账本「最近结算」下列出 BR-003 结算**：报酬、服务费、泵芯、货损（品质）。字段在 Summary.latest 里已有。MAIN313 要求货损和泵芯在账本查；现装账本只有委托净收 625，看不到拆分。',
      '2. **缺舱只说一次**：现装同时画红色「余舱还缺 4 U」（%s）和整句「还缺 4 U 货位，请出售自营货物或扩容。」（%s），同一事实两处。样板只留红色一行，出口是旁边的「卖配件」「扩容」。' % (sl('shortRow'), sl('offerShort')),
      '3. **卸货中写原因**：现装按钮变灰，旁边没有原因。样板在按钮上方写「搬运车卸货中，卸完才能安装。」（委托页同理）。',
      '4. **不播报看得见的变化**：查看新订单后的「本站订单已刷新。」（%s）和接单通知与列表、详情的变化重复，样板不画；换页、再看价格、取消报价时清掉通知。' % sl('next'), '',
      '## 给 Codex 的观察', '',
      '1. **装好后看不到扣了多少**：报价关闭后，详情的价格和安装后余额已换成下一档（1,400、833），通知只写「冷藏隔热 Mk.1 已安装。」。扣费在账本「改装投入」能查到；如果要在当场看清，可以在通知里带上金额。',
      '2. **失败时别再弹第二条**：如果「保存失败，本次操作未生效。」也作为通知出现，就和警示「改装未保存，余额和等级未变。」重复。样板只画警示。',
      '3. **可对照实拍**：PostDelivery313 的拍图事件 ledger / settled-order / quote / cancelled / failed / installed / investment，分别对应本包的 k01、k02、k08、k07、k10、k09、k12。',
      '4. **还缺的**：F2 三页在这份存档上没有 Shipping 实拍，本包为重绘；重开存档时 Cargo.Busy 没有记录，样板按空闲处理。', '']
open(os.path.join(W, 'business-fields.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
readme = open(os.path.join(W, 'README-package.md'), encoding='utf-8').read()
assert readme.count('@CHECKS@') == 1; readme = readme.replace('@CHECKS@', str(check['checks']))
files = {'business-sample.html': os.path.join(W, 'business-sample.html'), 'business-fields.md': os.path.join(W, 'business-fields.md'), 'business.json': os.path.join(W, 'business.json'),
         'business-check.json': os.path.join(S, 'business-check.json'), 'post-01-两种选择.png': os.path.join(W, 'post-01-两种选择.png'),
         'post-02-新旧对照.png': os.path.join(W, 'post-02-新旧对照.png'), 'main314-compare.json': os.path.join(S, 'main314-compare.json'),
         'clips/13-post-delivery.mp4': os.path.join(W, 'clips', '13-post-delivery.mp4'), 'clips/steps.json': os.path.join(S, 'clip', 'steps.json')}
for sub in ('keyframes/1080', 'keyframes/720', 'reduced/1080', 'reduced/720'):
    for p in glob.glob(os.path.join(S, *sub.split('/'), '*.png')):
        files['%s/%s' % (sub, os.path.basename(p))] = p
assert sum(k.startswith('keyframes/') for k in files) == 28 and sum(k.startswith('reduced/') for k in files) == 28
os.makedirs(PKG)
for rel, src in files.items():
    dst = os.path.join(PKG, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(PKG, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); files['README.md'] = None
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
sums = os.path.join(PKG, 'SHA256SUMS.txt')
open(sums, 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(PKG, *rel.split('/'))), rel) for rel in sorted(files)))
entries = {}
for line in open(sums, encoding='utf-8-sig').read().splitlines():
    m = re.fullmatch(r'([0-9a-fA-F]{64})\s+\*?(.+)', line); assert m, line; entries[m[2]] = m[1]
actual = {os.path.relpath(os.path.join(a, n), PKG).replace('\\', '/') for a, _, ns in os.walk(PKG) for n in ns}
assert actual == set(entries) | {'SHA256SUMS.txt'}, actual ^ (set(entries) | {'SHA256SUMS.txt'})
assert all(sha(os.path.join(PKG, *n.split('/'))) == d for n, d in entries.items())
size = sum(os.path.getsize(os.path.join(PKG, *n.split('/'))) for n in entries)
print('PACKAGE', PKG, 'files', len(entries) + 1, '%.1f MB' % (size / 1e6), 'checks', check['checks'], 'SHA256SUMS', sha(sums))
print('SAMPLE', sha(os.path.join(PKG, 'business-sample.html')))
