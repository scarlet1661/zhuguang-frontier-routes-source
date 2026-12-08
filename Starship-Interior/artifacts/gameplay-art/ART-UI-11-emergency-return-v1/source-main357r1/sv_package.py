# ART-UI-11 MAIN357 r1 (Claude): freezes work-main357r1 into staging-main357r1 (refuses to overwrite). Checks first: the ArtRequests top section is
# MAIN357 without a Claude ask, the copy rules are unchanged, every earlier package is unchanged, all checks passed, the receipt, the originals
# list and the captures are the ones the build read, the entry references only the eighteen shipped frames.
# Usage: python sv_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main357r1'), os.path.join(K, 'work-main357r1'), os.path.join(K, 'staging-main357r1')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); RULES = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', '文案评审', '玩家界面文案必读.md')
art = open(AR, encoding='utf-8').read(); heads = [l for l in art.splitlines() if l.startswith('## ')]; top = heads[0]
assert top.startswith('## MAIN357'), top
sec = art[art.index(top):art.index(heads[1])]                                                                      # the Claude ask (12:28) is this flow
assert '给 Claude（本轮先行）' in sec and '比较报价 → 部分出售或清仓 → 账本' in sec and sec.count('给 Claude') == 1, 'MAIN357 Claude ask changed: read it first'
assert sha(RULES).startswith('9b9e7d27'), 'copy rules changed'
FROZEN = {'staging-main348': 'f338567d68226ed9ae43d2bcc99264c197724cca0ed84828dbd3d917040fc449', 'staging-main348r1': 'cac9c2532833281500c29f96566296082a8bd0675920c7d9c7c0c96455755767',
          'staging-main348r2': '4f95c068ed8d77bb51386d81e0a9a4dc6afd31637e1143935c5059c0560b4b0a', 'staging-main349': 'addbf370271242089311714d1c5b31b1104fcc9b9a1c922104d820d97c4faa8c',
          'staging-main349r1': 'a42f0fed8c62d905fb08d83b7577d7152abab4888937833953040f5a38aeedaf', 'staging-main350': '8239cbb37ca419962124201a1ee61482e2c250aad2e7dea37158d226e622e2d2',
          'staging-main352': 'effa30d5eef871c319e8c0db0781059ce1ea3c3fd744b755be663fa95a7c3235', 'staging-main353': 'b17360a7d1d37e15f61f59831f18f7a538bc8a8e37262a724007a00499171e88',
          'staging-main354': '09ab4dab8b4bb1f3fcbc5af8c2894595dd2da7a24df9d61a4296da1cdbd6c468', 'staging-main354r1': 'a4c91fd71f0712de1b03d985d271edfa8bb272bf09c7f4baeee825e0512b963e',
          'staging-main355': 'de026697d07ddc0d6326c19f427f9547f2b5ddc5cfb1ed02e8c7b28ed3a4f473', 'staging-main356': 'e4d2d343f68bb14ae2e35d9f4ef655ef5e449455bb7318a93511772d4c723f24',
          'staging-main356r1': '5c6484ba597a22b7092f379caab88e0dbeefb39e4f6be9a7d142798250926c68', 'staging-main357': 'e421851619dad32b7028809e7c988588dece2415b3a6180517e42c2c2ec7871b'}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l)
chk = json.load(open(os.path.join(W, 'sv-check.json'), encoding='utf-8')); sh = json.load(open(os.path.join(W, 'shots', 'sv-shots.json'), encoding='utf-8'))
assert chk['passed'] and sh['passed'] and not sh['pageErrors'], 'checks failed'
assert all(sh['run'].get('%s:%s' % (k, t)) for k in ('part', 'all', 'doubleClick', 'keyboard') for t in ('720', '1080')), 'flows not run'
B = json.load(open(os.path.join(W, 'data', 'sale-trip.json'), encoding='utf-8'))
assert sha(os.path.join(ROOT, B['receipt357']['path'])) == B['receipt357']['sha256'], 'MAIN357 receipt changed since the build'
for t, caps in B['captures'].items():
    for k, v in caps.items(): assert sha(os.path.join(ROOT, v['path'])) == v['sha256'], ('capture changed', t, k)
assert not os.path.exists(OUT), 'staging-main357r1 exists (frozen)'
KEYS = ('sv-arrive', 'sv-quote-all', 'sv-quote-part', 'sv-sold-part', 'sv-quote-rest', 'sv-sold-all', 'sv-sold-all8', 'sv-ledger', 'sv-ledger8')
PLAYER = sorted(f for f in os.listdir(os.path.join(W, 'player')) if f.endswith('.png'))
assert PLAYER == sorted('%s-%s.png' % (k, t) for k in KEYS for t in ('720', '1080')), PLAYER
html = open(os.path.join(W, 'sale-trip.html'), encoding='utf-8').read(); refs = sorted(set(re.findall(r'(?:\.\./[\w\-]+/)?player/[\w\-]+\.png', html)))
assert set(refs) == set('player/' + f for f in PLAYER), refs
for d_ in ('player', 'data', 'source-main357r1'): os.makedirs(os.path.join(OUT, d_))
for f in PLAYER: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in ('sale-trip.json', 'sale-trip-states.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'sv-check.json'), os.path.join(OUT, 'data', 'sv-check.json')); shutil.copy2(os.path.join(W, 'shots', 'sv-shots.json'), os.path.join(OUT, 'data', 'sv-shots.json'))
for f in ('sv_build.py', 'sv_html.py', 'sv.template.html', 'sv_shots.js', 'sv_sheets.py', 'sv_package.py', 'fitkit.py', 'yr_build.py'):
    shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main357r1', f))
for f in ('sale-trip.html', 'sale-trip-fields.md', 'm357r1-01-到港出售与账本.png'): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
json.dump({'artRequestsTop': top, 'artRequests': sha(AR), 'copyRules': sha(RULES), 'receipt357': B['receipt357'], 'captures': B['captures'], 'values': B['values'],
           'blank': ['远望站报价', '另两港估价', '应收', '实收', '损益（含盈亏行标签）', '当前余额 / 成交后余额'],
           'forEngineering': ['after a settlement, any later trade turns the ledger back to 首趟工业运输 (WFBusiness::FirstIndustrialRun always found); this trip shows only in 历史流水',
                              'cockpit display behind the panels is the captures\' (远望站); MAIN357 review: a capture-only refresh miss, replace with the re-shot originals'],
           'mergeLater': 'MAIN357 receipt items (E357-01, 4274, 72, bay 4, 70 originals) wait for the user to hand the receipt over',
           'frozenVerified': FROZEN, 'checks': {'build': chk['checks'], 'browser': sh['checks']}},
          open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN357 r1 · 自营配件到港：比较报价 → 部分出售／清仓 → 账本（候选）\n\n'
    '- `sale-trip.html`：远望站交易（比较港口）→ 卖出报价 8 U（清仓）→ 成交 → 账本；或「−」到 4 U → 成交（剩 4 U）→ 卖出剩下 → 成交 → 账本。\n'
    '- `player/`，720p / 1080p 各一套，无标注：`sv-arrive`、`sv-quote-all`、`sv-quote-part`、`sv-sold-part`、`sv-quote-rest`、`sv-sold-all`、`sv-sold-all8`、`sv-ledger`、`sv-ledger8`。\n'
    '- `sale-trip-fields.md`：现装依据、底图、留空项、待原图清单与开发日志。\n'
    '- `m357r1-01-到港出售与账本.png`：对照板。\n'
    '- `data/`：出帧 %d 项，浏览器 %d 项，全过。\n'
    '- `source-main357r1/`：可复现脚本。\n' % (chk['checks'], sh['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files) + 1, 'files incl. SHA256SUMS; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
