# ART-UI-11 MAIN355 (Claude): freezes work-main354r2 into staging-main355 (refuses to overwrite). Checks first: the ArtRequests top section is
# MAIN355, the copy rules are unchanged, every earlier package is unchanged, all checks passed, both entries reference only shipped images or
# frozen frames by path (staging-main353 lg-m, staging-main354 nx-orders, staging-main354r1 nx-*). Usage: python nr_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main354r2'), os.path.join(K, 'work-main354r2'), os.path.join(K, 'staging-main355')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); RULES = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', '文案评审', '玩家界面文案必读.md')
REVP = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-next-order-r1-main355-review.json')
top = [l for l in open(AR, encoding='utf-8').read().splitlines() if l.startswith('## ')][0]
assert top.startswith('## MAIN355'), top
assert sha(RULES).startswith('9b9e7d27'), 'copy rules changed'
FROZEN = {'staging-main348': 'f338567d68226ed9ae43d2bcc99264c197724cca0ed84828dbd3d917040fc449', 'staging-main348r1': 'cac9c2532833281500c29f96566296082a8bd0675920c7d9c7c0c96455755767',
          'staging-main348r2': '4f95c068ed8d77bb51386d81e0a9a4dc6afd31637e1143935c5059c0560b4b0a', 'staging-main349': 'addbf370271242089311714d1c5b31b1104fcc9b9a1c922104d820d97c4faa8c',
          'staging-main349r1': 'a42f0fed8c62d905fb08d83b7577d7152abab4888937833953040f5a38aeedaf', 'staging-main350': '8239cbb37ca419962124201a1ee61482e2c250aad2e7dea37158d226e622e2d2',
          'staging-main352': 'effa30d5eef871c319e8c0db0781059ce1ea3c3fd744b755be663fa95a7c3235', 'staging-main353': 'b17360a7d1d37e15f61f59831f18f7a538bc8a8e37262a724007a00499171e88',
          'staging-main354': '09ab4dab8b4bb1f3fcbc5af8c2894595dd2da7a24df9d61a4296da1cdbd6c468', 'staging-main354r1': 'a4c91fd71f0712de1b03d985d271edfa8bb272bf09c7f4baeee825e0512b963e'}
sums = {}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l); sums[(pkg, l[66:])] = l[:64]
chk = json.load(open(os.path.join(W, 'hv-check.json'), encoding='utf-8'))
full = json.load(open(os.path.join(W, 'shots-nr', 'nr-shots.json'), encoding='utf-8')); short = json.load(open(os.path.join(W, 'shots-hv', 'nr-shots.json'), encoding='utf-8'))
assert chk['passed'] and full['passed'] and short['passed'] and not full['pageErrors'] and not short['pageErrors'], 'checks failed'
assert not os.path.exists(OUT), 'staging-main355 exists (frozen)'
PLAYER = sorted(f for f in os.listdir(os.path.join(W, 'player')) if f.endswith('.png'))
assert PLAYER == sorted('%s-%s.png' % (k, t) for k in ('nx-loading-why', 'hv-arrive', 'hv-unloading', 'hv-unloading-why', 'hv-unloaded', 'hv-ledger') for t in ('720', '1080')), PLAYER
REUSE = {}
for page in ('next-order.html', 'haven-settle.html'):
    html = open(os.path.join(W, page), encoding='utf-8').read(); refs = sorted(set(re.findall(r'(?:\.\./staging-main35[34](?:r1)?/)?player/[\w\-]+\.png', html)))
    own = [x for x in refs if not x.startswith('../')]
    assert set(own) <= set('player/' + f for f in PLAYER), (page, own)
    for x in refs:
        if x.startswith('../'):
            pkg, rest = x.split('/', 2)[1], x.split('/', 2)[2]; assert pkg in ('staging-main353', 'staging-main354', 'staging-main354r1'), x; REUSE[x] = sums[(pkg, rest)]
    if page == 'haven-settle.html': assert not any(x.startswith('../') for x in refs) and set(own) == set('player/' + f for f in PLAYER if f.startswith('hv-')), refs
assert sorted({x.split('/')[3].rsplit('-', 1)[0] for x in REUSE}) == ['lg-m', 'nx-loading', 'nx-orders', 'nx-orders-b', 'nx-ready', 'nx-taken-a', 'nx-taken-b'], REUSE
for d_ in ('player', 'data', 'source-main355'): os.makedirs(os.path.join(OUT, d_))
for f in PLAYER: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in ('haven-arrival.json', 'next-order-states.json', 'haven-settle-states.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'hv-check.json'), os.path.join(OUT, 'data', 'hv-check.json'))
shutil.copy2(os.path.join(W, 'shots-nr', 'nr-shots.json'), os.path.join(OUT, 'data', 'nr-shots.json')); shutil.copy2(os.path.join(W, 'shots-hv', 'nr-shots.json'), os.path.join(OUT, 'data', 'hv-shots.json'))
for f in ('hv_build.py', 'nr_html.py', 'nr.template.html', 'nr_shots.js', 'nr_repro.js', 'nr_sheets.py', 'nr_package.py', 'fitkit.py', 'yr_build.py'):
    shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main355', f))
for f in ('next-order.html', 'haven-settle.html', 'haven-fields.md', 'm355-01-启明港卸货结算.png'): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
B = json.load(open(os.path.join(W, 'data', 'haven-arrival.json'), encoding='utf-8'))
json.dump({'artRequestsTop': top, 'artRequests': sha(AR), 'copyRules': sha(RULES), 'review355': os.path.relpath(REVP, ROOT).replace('\\', '/'), 'review355Sha256': sha(REVP),
           'captures': B['captures'], 'toast': B['toast'],
           'main355Values': {'order': 'meadow_return 合作社收成回运', 'units': 8, 'bays': [8, 0, 0], 'netMax': 910, 'contract': 'BR-003 (test save serial 3)'},
           'blank': ['结算 / 交付完成通知金额（实收）', '委托净收', '售货损益', '维修支出', '已实现', '期间净变动', '当前余额（结算后余额）'],
           'expectForReview': {'售货损益': '按测试档流水，最近结算窗口（BR-002 之后到 BR-003）含配件两笔卖出：-402，待同档核对'},
           'returnPathFixes': {'R1': '双击接取委托的第二下落到一键装货 -> 双击第二下不触发', 'R11': '双击一键装货的第二下落到启航 -> 同上',
                               'R5': '原因多带规则 -> 只显示 DepartureCause', 'R5b': '原因只进侧栏且叠加 -> 画面下方提示框，2.6 秒或原因变化消失，再按重新计时'},
           'reusedFrames': REUSE, 'frozenVerified': FROZEN, 'checks': {'build': chk['checks'], 'fullEntry': full['checks'], 'shortEntry': short['checks']}},
          open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN355 · 合作社收成回运 → 启明港 → 卸货 → 归位 → 结算（候选），含样板返回路径修正\n\n'
    '- `haven-settle.html`：短流程，到港 → 交付并卸货 → 卸货中（按启航只给原因）→ 已归位 → 结算（账本）→ 下一步经营。\n'
    '- `next-order.html`：从麦穗账本起的整条链，含返回路径修正；冻结帧按路径引用 staging-main353 / 354 / 354r1。\n'
    '- `player/`，720p / 1080p 各一套，无标注：`hv-arrive`、`hv-unloading`、`hv-unloading-why`、`hv-unloaded`、`hv-ledger`、`nx-loading-why`。\n'
    '- `haven-fields.md`：返回路径核对表、每步的决定与数、数据出处、待实拍清单和开发日志。\n'
    '- `m355-01-启明港卸货结算.png`：对照板。\n'
    '- `data/`：出帧 %d 项，浏览器整链 %d 项、短流程 %d 项，全过。\n'
    '- `source-main355/`：可复现脚本；`nr_repro.js` 在冻结的 354r1 上复现四处不符。\n' % (chk['checks'], full['checks'], short['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files) + 1, 'files incl. SHA256SUMS; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
