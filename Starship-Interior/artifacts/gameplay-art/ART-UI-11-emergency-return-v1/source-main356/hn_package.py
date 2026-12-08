# ART-UI-11 MAIN356 (Claude): freezes work-main356 into staging-main356 (refuses to overwrite). Checks first: the ArtRequests top section is
# MAIN356, the copy rules are unchanged, every earlier package is unchanged, all checks passed, the native data file is the one the build read,
# both entries reference only shipped images or frozen frames by path. Usage: python hn_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main356'), os.path.join(K, 'work-main356'), os.path.join(K, 'staging-main356')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); RULES = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', '文案评审', '玩家界面文案必读.md')
EV6 = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Orders356')
top = [l for l in open(AR, encoding='utf-8').read().splitlines() if l.startswith('## ')][0]
assert top.startswith('## MAIN356'), top
assert sha(RULES).startswith('9b9e7d27'), 'copy rules changed'
FROZEN = {'staging-main348': 'f338567d68226ed9ae43d2bcc99264c197724cca0ed84828dbd3d917040fc449', 'staging-main348r1': 'cac9c2532833281500c29f96566296082a8bd0675920c7d9c7c0c96455755767',
          'staging-main348r2': '4f95c068ed8d77bb51386d81e0a9a4dc6afd31637e1143935c5059c0560b4b0a', 'staging-main349': 'addbf370271242089311714d1c5b31b1104fcc9b9a1c922104d820d97c4faa8c',
          'staging-main349r1': 'a42f0fed8c62d905fb08d83b7577d7152abab4888937833953040f5a38aeedaf', 'staging-main350': '8239cbb37ca419962124201a1ee61482e2c250aad2e7dea37158d226e622e2d2',
          'staging-main352': 'effa30d5eef871c319e8c0db0781059ce1ea3c3fd744b755be663fa95a7c3235', 'staging-main353': 'b17360a7d1d37e15f61f59831f18f7a538bc8a8e37262a724007a00499171e88',
          'staging-main354': '09ab4dab8b4bb1f3fcbc5af8c2894595dd2da7a24df9d61a4296da1cdbd6c468', 'staging-main354r1': 'a4c91fd71f0712de1b03d985d271edfa8bb272bf09c7f4baeee825e0512b963e',
          'staging-main355': 'de026697d07ddc0d6326c19f427f9547f2b5ddc5cfb1ed02e8c7b28ed3a4f473'}
sums = {}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l); sums[(pkg, l[66:])] = l[:64]
chk = json.load(open(os.path.join(W, 'hn-check.json'), encoding='utf-8'))
chain = json.load(open(os.path.join(W, 'shots-chain', 'hn-shots.json'), encoding='utf-8')); short = json.load(open(os.path.join(W, 'shots-short', 'hn-shots.json'), encoding='utf-8'))
assert chk['passed'] and chain['passed'] and short['passed'] and not chain['pageErrors'] and not short['pageErrors'], 'checks failed'
B = json.load(open(os.path.join(W, 'data', 'haven-next.json'), encoding='utf-8'))
assert sha(os.path.join(ROOT, B['native']['path'])) == B['native']['sha256'], 'native data changed since the build'
assert not os.path.exists(OUT), 'staging-main356 exists (frozen)'
PLAYER = sorted(f for f in os.listdir(os.path.join(W, 'player')) if f.endswith('.png'))
assert PLAYER == sorted('%s-%s.png' % (k, t) for k in ('hv-unloading', 'hv-unloading-why', 'hv-unloaded', 'hv-ledger', 'hv-orders-a', 'hv-orders-b', 'hv-taken-b') for t in ('720', '1080')), PLAYER
REUSE = {}
for page in ('next-order.html', 'haven-next.html'):
    html = open(os.path.join(W, page), encoding='utf-8').read(); refs = sorted(set(re.findall(r'(?:\.\./staging-main35[3-5](?:r1)?/)?player/[\w\-]+\.png', html)))
    own = [x for x in refs if not x.startswith('../')]; assert set(own) <= set('player/' + f for f in PLAYER), (page, own)
    for x in refs:
        if x.startswith('../'): pkg, rest = x.split('/', 2)[1], x.split('/', 2)[2]; REUSE[x] = sums[(pkg, rest)]
    if page == 'haven-next.html': assert {x for x in refs if x.startswith('../')} == {'../staging-main355/player/hv-arrive-%s.png' % t for t in ('720', '1080')}, refs
assert sorted({x.split('/')[3].rsplit('-', 1)[0] for x in REUSE}) == ['hv-arrive', 'lg-m', 'nx-loading', 'nx-loading-why', 'nx-orders', 'nx-orders-b', 'nx-ready', 'nx-taken-a', 'nx-taken-b'], REUSE
for d_ in ('player', 'data', 'source-main356'): os.makedirs(os.path.join(OUT, d_))
for f in PLAYER: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in ('haven-next.json', 'next-order-states.json', 'haven-next-states.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'hn-check.json'), os.path.join(OUT, 'data', 'hn-check.json'))
shutil.copy2(os.path.join(W, 'shots-chain', 'hn-shots.json'), os.path.join(OUT, 'data', 'chain-shots.json')); shutil.copy2(os.path.join(W, 'shots-short', 'hn-shots.json'), os.path.join(OUT, 'data', 'short-shots.json'))
for f in ('hn_build.py', 'hn_html.py', 'nn.template.html', 'hn_shots.js', 'hn_sheets.py', 'hn_package.py', 'fitkit.py', 'yr_build.py'):
    shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main356', f))
for f in ('next-order.html', 'haven-next.html', 'haven-next-fields.md', 'm356-01-启明港结算后接下一单.png'): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
REV = os.path.join(EV6, 'author355', 'visual-design-review.json')
R356 = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-haven-main356-review.json'); RJ = json.load(open(R356, encoding='utf-8'))
assert RJ['sameSaveValues']['net'] == 910 and RJ['sameSaveValues']['creditsAfter'] == 4871 and RJ['sameSaveValues']['saleProfit'] == -402 and RJ['sameSaveValues']['defaultF2'] == 'yard'
json.dump({'artRequestsTop': top, 'artRequests': sha(AR), 'copyRules': sha(RULES),
           'review356': os.path.relpath(R356, ROOT).replace('\\', '/'), 'review356Sha256': sha(R356),
           'engineeringData': {'native': B['native'], 'verified': os.path.relpath(os.path.join(EV6, 'native', 'verified.json'), ROOT).replace('\\', '/'),
                               'verifiedSha256': sha(os.path.join(EV6, 'native', 'verified.json')), 'review': os.path.relpath(REV, ROOT).replace('\\', '/'), 'reviewSha256': sha(REV),
                               'settledFixture': os.path.relpath(os.path.join(EV6, 'settled-test-fixture.json'), ROOT).replace('\\', '/'), 'settledFixtureSha256': sha(os.path.join(EV6, 'settled-test-fixture.json'))},
           'captures': B['captures'],
           'fixes': {'no-recredit': 'hv-unloaded / hv-ledger: no notice after the cart returned (native unload-complete / ledger)', 'E356-01': 'F2 and 查看新订单 from 作业 land on 船坞 (card until a capture), then 账本 5 / 委托 2'},
           'forEngineering': ['查看新订单 from the 作业 page also lands on 船坞 (Switch298:205-210) - should it open 委托?', 'completed bay row now uses the status.completed icon: row layout as in the next capture'],
           'nextOrder': {'local': ['精密仪器转运', '青禾地表补给', '石脊矿场备件补给', '边境补给', '工程物资', '医疗专送', '整批冷链', '温室循环泵补给'], 'blank': ['货量', '等级', '航线风险', '报酬', '服务费', '净收入上限', '不固定去向']},
           'cardsAwaitingCaptures': ['hv-yard', 'hv-yard-next', 'hv-settled', 'hv-taken-a', 'hv-trade'], 'reusedFrames': REUSE, 'frozenVerified': FROZEN,
           'checks': {'build': chk['checks'], 'chainEntry': chain['checks'], 'shortEntry': short['checks']}},
          open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN356 · 启明港：阻断修正、结算数据回填、结算后选择下一单（候选）\n\n'
    '- `haven-next.html`：短流程，到港 → 交付并卸货 → 卸货中 → 已归位 → F2（船坞）→ 账本 → 查看新订单 →（船坞）→ 委托 → 比较 → 接取 → 一键装货。\n'
    '- `next-order.html`：从麦穗账本起的整条链；冻结帧按路径引用 353 / 354 / 354r1 / 355。\n'
    '- `player/`，720p / 1080p 各一套，无标注：`hv-unloading`、`hv-unloading-why`、`hv-unloaded`、`hv-ledger`、`hv-orders-a`、`hv-orders-b`、`hv-taken-b`。\n'
    '- `haven-next-fields.md`：阻断修正、原生数据、下一单列表依据、待原图清单与开发日志。\n'
    '- `m356-01-启明港结算后接下一单.png`：对照板。\n'
    '- `data/`：出帧 %d 项，浏览器整链 %d 项、短流程 %d 项，全过。\n'
    '- `source-main356/`：可复现脚本。\n' % (chk['checks'], chain['checks'], short['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files) + 1, 'files incl. SHA256SUMS; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
