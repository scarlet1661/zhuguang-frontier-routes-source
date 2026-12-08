# ART-UI-11 MAIN356 r1 (Claude): freezes work-main356r1 into staging-main356r1 (refuses to overwrite). Checks first: the ArtRequests top section is
# MAIN356 or MAIN357 without a Claude ask, the copy rules are unchanged, every earlier package is unchanged, all checks passed, the receipt and the
# captures are the ones the build read, both entries reference only the two shipped frames or frozen frames by path.
# Usage: python tq_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main356r1'), os.path.join(K, 'work-main356r1'), os.path.join(K, 'staging-main356r1')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); RULES = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', '文案评审', '玩家界面文案必读.md')
art = open(AR, encoding='utf-8').read(); heads = [l for l in art.splitlines() if l.startswith('## ')]; top = heads[0]
assert top.startswith('## MAIN356') or top.startswith('## MAIN357'), top
if top.startswith('## MAIN357'): sec = art[art.index(top):art.index(heads[1])]; assert '给 Claude' not in sec, 'MAIN357 has a Claude ask: read it first'
assert sha(RULES).startswith('9b9e7d27'), 'copy rules changed'
FROZEN = {'staging-main348': 'f338567d68226ed9ae43d2bcc99264c197724cca0ed84828dbd3d917040fc449', 'staging-main348r1': 'cac9c2532833281500c29f96566296082a8bd0675920c7d9c7c0c96455755767',
          'staging-main348r2': '4f95c068ed8d77bb51386d81e0a9a4dc6afd31637e1143935c5059c0560b4b0a', 'staging-main349': 'addbf370271242089311714d1c5b31b1104fcc9b9a1c922104d820d97c4faa8c',
          'staging-main349r1': 'a42f0fed8c62d905fb08d83b7577d7152abab4888937833953040f5a38aeedaf', 'staging-main350': '8239cbb37ca419962124201a1ee61482e2c250aad2e7dea37158d226e622e2d2',
          'staging-main352': 'effa30d5eef871c319e8c0db0781059ce1ea3c3fd744b755be663fa95a7c3235', 'staging-main353': 'b17360a7d1d37e15f61f59831f18f7a538bc8a8e37262a724007a00499171e88',
          'staging-main354': '09ab4dab8b4bb1f3fcbc5af8c2894595dd2da7a24df9d61a4296da1cdbd6c468', 'staging-main354r1': 'a4c91fd71f0712de1b03d985d271edfa8bb272bf09c7f4baeee825e0512b963e',
          'staging-main355': 'de026697d07ddc0d6326c19f427f9547f2b5ddc5cfb1ed02e8c7b28ed3a4f473', 'staging-main356': 'e4d2d343f68bb14ae2e35d9f4ef655ef5e449455bb7318a93511772d4c723f24'}
sums = {}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l); sums[(pkg, l[66:])] = l[:64]
chk = json.load(open(os.path.join(W, 'tq-check.json'), encoding='utf-8'))
chain = json.load(open(os.path.join(W, 'shots-chain', 'tq-shots.json'), encoding='utf-8')); short = json.load(open(os.path.join(W, 'shots-short', 'tq-shots.json'), encoding='utf-8'))
assert chk['passed'] and chain['passed'] and short['passed'] and not chain['pageErrors'] and not short['pageErrors'], 'checks failed'
assert all(chain['run'].get('trade:%s' % t) and short['run'].get('trade:%s' % t) and short['run'].get('tradeDouble:%s' % t) for t in ('720', '1080')), 'trade flow not run'
B = json.load(open(os.path.join(W, 'data', 'haven-trade.json'), encoding='utf-8'))
assert sha(os.path.join(ROOT, B['receipt']['path'])) == B['receipt']['sha256'], 'receipt changed since the build'
RJ = json.load(open(os.path.join(ROOT, B['receipt']['path']), encoding='utf-8'))
assert RJ['sameSaveValues']['creditsAfter'] == B['receipt']['balance'] == 4871 and RJ['sameSaveValues']['defaultF2'] == 'yard'
for t in B['captures']:
    for k, v in B['captures'][t].items(): assert sha(os.path.join(ROOT, v['path'])) == v['sha256'], ('capture changed', t, k)
assert not os.path.exists(OUT), 'staging-main356r1 exists (frozen)'
PLAYER = sorted(f for f in os.listdir(os.path.join(W, 'player')) if f.endswith('.png'))
assert PLAYER == sorted('%s-%s.png' % (k, t) for k in ('hv-trade', 'hv-trade-buy') for t in ('720', '1080')), PLAYER
REUSE = {}
for page in ('next-order.html', 'haven-next.html'):
    html = open(os.path.join(W, page), encoding='utf-8').read(); refs = sorted(set(re.findall(r'(?:\.\./staging-main35[3-6](?:r1)?/)?player/[\w\-]+\.png', html)))
    own = [x for x in refs if not x.startswith('../')]; assert set(own) == set('player/' + f for f in PLAYER), (page, own)
    for x in refs:
        if x.startswith('../'): pkg, rest = x.split('/', 2)[1], x.split('/', 2)[2]; REUSE[x] = sums[(pkg, rest)]
names = lambda pkg: sorted({x.split('/')[3].rsplit('-', 1)[0] for x in REUSE if x.split('/')[1] == pkg})
assert names('staging-main356') == sorted(['hv-unloading', 'hv-unloading-why', 'hv-unloaded', 'hv-ledger', 'hv-orders-a', 'hv-orders-b', 'hv-taken-b']), names('staging-main356')
for d_ in ('player', 'data', 'source-main356r1'): os.makedirs(os.path.join(OUT, d_))
for f in PLAYER: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in ('haven-trade.json', 'next-order-states.json', 'haven-next-states.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'tq-check.json'), os.path.join(OUT, 'data', 'tq-check.json'))
shutil.copy2(os.path.join(W, 'shots-chain', 'tq-shots.json'), os.path.join(OUT, 'data', 'chain-shots.json')); shutil.copy2(os.path.join(W, 'shots-short', 'tq-shots.json'), os.path.join(OUT, 'data', 'short-shots.json'))
for f in ('tq_build.py', 'tq_html.py', 'nn.template.html', 'tq_shots.js', 'tq_sheets.py', 'tq_package.py', 'fitkit.py', 'yr_build.py'):
    shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main356r1', f))
for f in ('next-order.html', 'haven-next.html', 'next-trade-fields.md', 'm356r1-01-委托与自营交易.png'): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
json.dump({'artRequestsTop': top, 'artRequests': sha(AR), 'copyRules': sha(RULES), 'receipt': B['receipt'], 'captures': B['captures'],
           'alreadyIn356': {'E356-01': 'F2 and 查看新订单 land on 船坞 (card), then 账本 5', 'values': '910 / -402 / 0 / 508 / 508 / 4871 / 0',
                            'no-recredit': 'hv-unloaded / hv-ledger carry no notice', 'package': 'staging-main356 e4d2d343'},
           'trade': {'good': '工程配件', 'quantity': B['quantity'], 'freeAfter': B['freeAfter'], 'balance': 4871, 'blank': ['应付', '交易后余额'],
                     'omitted': '预计收益 / 亏损 row (label follows the unknown sign)', 'cards': ['hv-trade-done']},
           'code': {'file': 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerWorkbench298.inl', 'Goods298': 303, 'Trade298': 316, 'defaultQuantity': 332, 'freeAfter': 353, 'profitRow': 356},
           'reusedFrames': REUSE, 'frozenVerified': FROZEN, 'checks': {'build': chk['checks'], 'chainEntry': chain['checks'], 'shortEntry': short['checks']}},
          open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN356 r1 · 启明港结算后的下一趟：委托与自营交易（候选）\n\n'
    '- `haven-next.html`：短流程，到港 → 卸货 → 已归位 → F2（船坞）→ 账本 → 查看新订单 → 委托 / 交易 比较 → 接取并装货，或买入 → 报价 → 确认 → 装货。\n'
    '- `next-order.html`：从麦穗账本起的整条链；其余帧按路径引用 353 / 354 / 354r1 / 355 / 356。\n'
    '- `player/`，720p / 1080p 各一套，无标注：`hv-trade`、`hv-trade-buy`。\n'
    '- `next-trade-fields.md`：交易这条路的依据、留空项、待原图清单与开发日志；E356-01 等修正已在 staging-main356。\n'
    '- `m356r1-01-委托与自营交易.png`：对照板。\n'
    '- `data/`：出帧 %d 项，浏览器整链 %d 项、短流程 %d 项，全过。\n'
    '- `source-main356r1/`：可复现脚本。\n' % (chk['checks'], chain['checks'], short['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files) + 1, 'files incl. SHA256SUMS; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
