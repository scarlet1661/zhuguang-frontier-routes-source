# ART-UI-07-POST-DELIVERY (Claude, MAIN312): freezes staging-p0 - the sample, keyframes and reduced-motion end states (1080p / 720p),
# the sheet, the clip, business.json, the field sources business-fields.md (written here from business.json), the checks and
# SHA256SUMS.txt - and verifies it. README counts come from the check file.
# Usage: python package_business.py <ART-UI-07-post-delivery-v1 dir>
import sys, os, re, json, glob, shutil, hashlib
K = sys.argv[1]; W = os.path.join(K, 'work'); S = os.path.join(W, 'shots'); PKG = os.path.join(K, 'staging-p0')
if os.path.exists(PKG):
    sys.exit('staging-p0 already exists: a frozen package is never rewritten; open a new revision directory')
check = json.load(open(os.path.join(S, 'business-check.json'), encoding='utf-8'))
assert check['passed'] and not check['pageErrors'] and check['checks'] == len(check['run']) and all(check['run'].values()), 'business check did not pass'
D = json.load(open(os.path.join(W, 'business.json'), encoding='utf-8'))
sl = lambda *ks: '、'.join('`%s:%d`' % (D['source'][k][0].split('/')[-1], D['source'][k][1]) for k in ks)
R, RK = D['receipt'], D['risk']
L = ['# 字段出处 · 交货后的经营选择（MAIN312 结算后存档 · 远望站）', '', '本文件由 `package_business.py` 按 `business.json` 写出；`bp_prep.py` 在 MAIN312 的结算后存档上按现装源码重算每个数，下表给出处行号。', '',
     '## 起点', '', '| 项 | 值 | 出处 |', '|---|---|---|',
     '| 存档 | 远望站，阶段 settled，余额 %s CR | `Starship-Unreal-Lab/%s`（phase 3 end，SHA256 `%s`） |' % (format(D['credits'], ','), D['state'], D['stateSha256']),
     '| 账单 | BR-003：报酬 %d、服务费 %d、泵芯 %d、货损 %d、品质 %d%%、净收 %d CR | `Starship-Unreal-Lab/%s`（SHA256 `%s`），与存档 receipt 相同 |' % (R['gross'], R['service'], R['parts'], R['loss'], R['quality'], R['net'], D['bill'], D['billSha256']),
     '| 改装等级 | 货舱 %d / 隔热 %d / 可靠性 %d（账本没有 upgrade 条目） | Level %s |' % (D['levels']['hold'], D['levels']['insulation'], D['levels']['reliability'], sl('level')),
     '| 货舱 | 容量 %d U，自营 %d U（矿料 4、工程配件 %d），余舱 %d U；在船成本 %d CR | %s |' % (D['capacity'], D['occupied'], D['heldParts'], D['free'], D['inventoryCost'], sl('capacity', 'units')), '',
     '## 三种钱', '', '| | 金额 | 什么时候扣、从哪扣 | 出处 |', '|---|---|---|---|',
     '| 货损 | −%d CR（品质 %d%%） | 冷链故障时柜温上升造成；结算时从运费里扣 | receipt.loss（%s） |' % (R['loss'], R['quality'], sl('receiptText')),
     '| 材料费（泵芯） | −%d CR | 换上泵芯时记账；委托航次结算时从运费里扣 | receipt.parts |' % R['parts'],
     '| 升级价格 | 隔热 %d · 可靠性 %d · 货舱 %d CR（Mk.0 → 1） | 确认安装、写盘成功后才从余额扣；流水「隔热增强 · Mk.1 −700 CR」；账本汇总记 investment | UpgradeQuote %s；价格表 %s；投资 %s |' % (
         D['prices']['insulation'], D['prices']['reliability'], D['prices']['hold'], sl('quote', 'quoteRules'), sl('price'), sl('investment')), '',
     '## 隔热和可靠性各管什么', '', '| | 隔热增强 | 可靠性提升 |', '|---|---|---|',
     '| 作用对象 | 冷链故障时柜温上升的速度 | 冷链航次出故障的概率 |',
     '| 数值 | 升温 %.2f → %.2f °C/s；4→8 °C 缓冲 %d → %d 秒；不恢复已损品质 | 无事故之后的航次 %d%% → %d%% |' % (RK['warm']['now'], RK['warm']['withInsulation'], RK['buffer']['now'], RK['buffer']['withInsulation'], RK['after']['now'], RK['after']['withReliability']),
     '| 出处 | WarmRate %s；UpgradeGain %s | RiskSnapshot / FaultChance %s；UpgradeGain %s |' % (sl('warm'), sl('gainInsulation'), sl('risk', 'chance'), sl('gainReliability')),
     '| 下一程 | 上一程出过泵故障：引擎给下一程的冷链故障率是 %d%%（装可靠性后仍 %d%%），不会出泵故障，所以隔热下一程也用不上 | 同左；两项都从再下一程起才起作用 |' % (RK['next']['now'], RK['next']['withReliability']),
     '| 依据 | Forecast 取上一程事件 %s；查看新订单（Fresh）把它带进新航程 %s、%s | |' % (sl('forecast'), sl('next'), sl('freshCarries')), '',
     '## 接下一单（查看新订单之后的 OrderOffer）', '',
     '结算后所有委托都写「请先开始下一单。」（%s），要先「查看新订单」（%s）。刷新后去向为启明港（固定去向的除外）：' % (sl('offerSettled'), sl('settledNext')), '',
     '| 委托 | 货量 | 净收入上限 | 能否接 | 原因 |', '|---|---|---|---|---|']
for o in D['offers']:
    L.append('| %s | %d U | %s CR | %s | %s |' % (o['name'], o['units'], format(o['net'], ','), '能' if o['acceptable'] else '否', o['acceptReason'] or '—'))
L += ['', '规则：固定起点 %s；余舱 %s；温室补给 %s。工程物资还缺 4 U 时，现装给「卖配件」「扩容」（%s）；点扩容进升级页并带出货舱报价，页内有「返回委托」（%s）。' % (
      sl('offerOrigin'), sl('offerShort'), sl('greenhouse'), sl('sellParts', 'toRefit', 'shortRow'), sl('returnOrder')), '',
      '## 查看价格、返回、确认安装', '',
      '- 「查看价格」后主按钮变「确认安装」（%s）。' % sl('refitQuote', 'refitConfirm'),
      '- **返回**：现装在这里没有单独按钮。点另一项改装或换页就会取消报价（%s）；从委托「扩容」进来时有「返回委托」，Esc 也回委托。样板在确认安装下加了一个虚线「返回」，标为建议。' % sl('refitRowResets'),
      '- **成功**：通知「冷藏隔热 Mk.1 已安装。」（%s），余额减价格，流水多一行。' % sl('upgradeDone'),
      '- **写盘失败**：「保存失败，本次操作未生效。」（%s），不扣款、不安装；报价被清掉，按钮回到「查看价格」，再看价格、再确认才装一次。' % sl('saveFailed'), '',
      '## 账本页', '',
      '现装账本页显示「本期」窗口（%s）。这份存档没有「首趟工业运输」窗口：加工出的配件还没卖完（%s）。刚结算完的「本期」为空：' % (sl('ledgerWindow'), sl('industrial')),
      '- 委托净收、售货损益、维修支出、已实现、期间净变动都是 0；',
      '- 当前余额 %s CR，当前在船成本 %d CR。' % (format(D['credits'], ','), D['inventoryCost']), '',
      '上一段（completed）是：委托净收 %d、期间净变动 %+d、期初 %s → 期末 %s。历史流水按 ReadLedgerRows 取最近 20 条（%s），去掉无标题的条目后 %d 条，最新一条「BR-003 · 运输 +625 CR」。' % (
          D['completed']['freightNet'], D['completed']['cashDelta'], format(D['completed']['opening'], ','), format(D['completed']['closing'], ','), sl('ledgerMax'), len(D['history'])), '',
      '## 接口与观察（给 Codex）', '',
      '1. **结算后账本页是空的**：上一单的泵芯费和货损只在经营明细里。建议结算后先显示上一单（Summary.latest，字段已有）。',
      '2. **改装费在账本页没有一行**：记在 investment，不进维修支出、不进已实现，只体现在期间净变动和余额。建议加「改装投入」。',
      '3. **已结算的医疗单详情仍写「净收入上限」**（%s），显示的却是实收 625；OrderDetail 在同一情况下写「已结算净收入」。' % sl('netCapLabel'),
      '4. **查看价格后没有「返回」**：要靠点别项、换页或 Esc，而 Esc 在没有来源委托时直接回航行台。MAIN312 要求能返回，建议在「确认安装」下加「返回」。',
      '5. **两项改装都要从再下一程起才起作用**：上一程出过事故，下一程故障率为 0%。现装文案「事故后下一航次仍无事故」只写在可靠性里；隔热下一程同样用不上。建议对比时统一说明。',
      '6. **缺的数**：只有画面。F2 三页在这份存档上没有 Shipping 实拍，样板为重绘；需要时请录账本、委托（刷新前后）、升级三页的两档原图。', '']
open(os.path.join(W, 'business-fields.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
readme = open(os.path.join(W, 'README-package.md'), encoding='utf-8').read()
assert readme.count('@CHECKS@') == 1; readme = readme.replace('@CHECKS@', str(check['checks']))
files = {'business-sample.html': os.path.join(W, 'business-sample.html'), 'business-fields.md': os.path.join(W, 'business-fields.md'), 'business.json': os.path.join(W, 'business.json'),
         'business-check.json': os.path.join(S, 'business-check.json'), 'post-01-两种选择.png': os.path.join(W, 'post-01-两种选择.png'),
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
