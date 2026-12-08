# ART-UI-11 MAIN357 (Claude): freezes work-main357 into staging-main357 (refuses to overwrite). Checks first: the ArtRequests top section is
# MAIN357 without a Claude ask, the copy rules are unchanged, every earlier package is unchanged, all checks passed, the receipt, the native
# data and the captures are the ones the build read, the entry references only the eight shipped frames or staging-main356r1 frames by path.
# Usage: python tt_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main357'), os.path.join(K, 'work-main357'), os.path.join(K, 'staging-main357')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); RULES = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', '文案评审', '玩家界面文案必读.md')
art = open(AR, encoding='utf-8').read(); heads = [l for l in art.splitlines() if l.startswith('## ')]; top = heads[0]
assert top.startswith('## MAIN357'), top
sec = art[art.index(top):art.index(heads[1])]; assert '给 Claude' not in sec, 'MAIN357 has a Claude ask: read it first'
assert sha(RULES).startswith('9b9e7d27'), 'copy rules changed'
FROZEN = {'staging-main348': 'f338567d68226ed9ae43d2bcc99264c197724cca0ed84828dbd3d917040fc449', 'staging-main348r1': 'cac9c2532833281500c29f96566296082a8bd0675920c7d9c7c0c96455755767',
          'staging-main348r2': '4f95c068ed8d77bb51386d81e0a9a4dc6afd31637e1143935c5059c0560b4b0a', 'staging-main349': 'addbf370271242089311714d1c5b31b1104fcc9b9a1c922104d820d97c4faa8c',
          'staging-main349r1': 'a42f0fed8c62d905fb08d83b7577d7152abab4888937833953040f5a38aeedaf', 'staging-main350': '8239cbb37ca419962124201a1ee61482e2c250aad2e7dea37158d226e622e2d2',
          'staging-main352': 'effa30d5eef871c319e8c0db0781059ce1ea3c3fd744b755be663fa95a7c3235', 'staging-main353': 'b17360a7d1d37e15f61f59831f18f7a538bc8a8e37262a724007a00499171e88',
          'staging-main354': '09ab4dab8b4bb1f3fcbc5af8c2894595dd2da7a24df9d61a4296da1cdbd6c468', 'staging-main354r1': 'a4c91fd71f0712de1b03d985d271edfa8bb272bf09c7f4baeee825e0512b963e',
          'staging-main355': 'de026697d07ddc0d6326c19f427f9547f2b5ddc5cfb1ed02e8c7b28ed3a4f473', 'staging-main356': 'e4d2d343f68bb14ae2e35d9f4ef655ef5e449455bb7318a93511772d4c723f24',
          'staging-main356r1': '5c6484ba597a22b7092f379caab88e0dbeefb39e4f6be9a7d142798250926c68'}
sums = {}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l); sums[(pkg, l[66:])] = l[:64]
chk = json.load(open(os.path.join(W, 'tt-check.json'), encoding='utf-8')); sh = json.load(open(os.path.join(W, 'shots', 'tt-shots.json'), encoding='utf-8'))
assert chk['passed'] and sh['passed'] and not sh['pageErrors'], 'checks failed'
assert all(sh['run'].get('%s:%s' % (k, t)) for k in ('trip', 'relay', 'doubleClick', 'keyboard') for t in ('720', '1080')), 'flows not run'
B = json.load(open(os.path.join(W, 'data', 'trade-trip.json'), encoding='utf-8'))
for ref in (B['receipt'], B['native']): assert sha(os.path.join(ROOT, ref['path'])) == ref['sha256'], ('changed since the build', ref['path'])
for grp in ('captures', 'checksOnly'):
    for t, caps in B[grp].items():
        for k, v in (caps.items() if isinstance(caps, dict) and 'path' not in caps else [(t, caps)]): assert sha(os.path.join(ROOT, v['path'])) == v['sha256'], ('capture changed', t, k)
assert not os.path.exists(OUT), 'staging-main357 exists (frozen)'
KEYS = ('tr-bought', 'tr-bought-why', 'tr-compare', 'tr-compare-why', 'tr-helm-wait', 'tr-helm-wait-why', 'tr-helm', 'tr-helm-meadow')
PLAYER = sorted(f for f in os.listdir(os.path.join(W, 'player')) if f.endswith('.png'))
assert PLAYER == sorted('%s-%s.png' % (k, t) for k in KEYS for t in ('720', '1080')), PLAYER
html = open(os.path.join(W, 'trade-trip.html'), encoding='utf-8').read(); refs = sorted(set(re.findall(r'(?:\.\./staging-main356r1/)?player/[\w\-]+\.png', html)))
own = [x for x in refs if not x.startswith('../')]; assert set(own) == set('player/' + f for f in PLAYER), own
REUSE = {x: sums[('staging-main356r1', x.split('/', 2)[2])] for x in refs if x.startswith('../')}
assert sorted(REUSE) == sorted('../staging-main356r1/player/%s-%s.png' % (k, t) for k in ('hv-trade', 'hv-trade-buy') for t in ('720', '1080')), REUSE
for d_ in ('player', 'data', 'source-main357'): os.makedirs(os.path.join(OUT, d_))
for f in PLAYER: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in ('trade-trip.json', 'trade-trip-states.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'tt-check.json'), os.path.join(OUT, 'data', 'tt-check.json')); shutil.copy2(os.path.join(W, 'shots', 'tt-shots.json'), os.path.join(OUT, 'data', 'tt-shots.json'))
for f in ('tt_build.py', 'tt_html.py', 'tt.template.html', 'tt_shots.js', 'tt_sheets.py', 'tt_package.py', 'fitkit.py', 'yr_build.py'):
    shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main357', f))
for f in ('trade-trip.html', 'trade-trip-fields.md', 'm357-01-自营采购到启航.png'): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
json.dump({'artRequestsTop': top, 'artRequests': sha(AR), 'copyRules': sha(RULES), 'receipt356': B['receipt'], 'native356': B['native'],
           'captures': B['captures'], 'checksOnly': B['checksOnly'], 'display': B['display'], 'plate': B['plate'],
           'values': {'held': '8 U 工程配件', 'capacity': 24, 'defaultDestination': '远望站 (settled, native)', 'blank': ['实付', '余额', '比较港口 报价 / 损益', '成本', '量子秒数']},
           'cards': ['tr-route (航线与船务 · 航行: no capture)', 'tr-departed-relay', 'tr-departed-meadow'],
           'forEngineering': ['after a settlement in the same session the Shipping cockpit display still reads 启明港 while the native destination is 远望站',
                              'MAIN357 interim: 查看新订单 now opens 委托; staging-main356 hv-yard-next card to be replaced with the receipt'],
           'reusedFrames': REUSE, 'frozenVerified': FROZEN, 'checks': {'build': chk['checks'], 'browser': sh['checks']}},
          open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN357 · 启明港自营采购 → 装货 → 选择出售地 → 启航（候选）\n\n'
    '- `trade-trip.html`：交易 → 买入报价 → 确认买入（随即装货）→ 比较港口 → F1 等装完 → 启航去远望站，或经航线与船务改去麦穗站再启航。\n'
    '- `player/`，720p / 1080p 各一套，无标注：`tr-bought`、`tr-bought-why`、`tr-compare`、`tr-compare-why`、`tr-helm-wait`、`tr-helm-wait-why`、`tr-helm`、`tr-helm-meadow`。\n'
    '- 交易页与报价按路径引用 staging-main356r1。\n'
    '- `trade-trip-fields.md`：现装依据、底图、留空项、待原图清单与开发日志。\n'
    '- `m357-01-自营采购到启航.png`：对照板。\n'
    '- `data/`：出帧 %d 项，浏览器 %d 项，全过。\n'
    '- `source-main357/`：可复现脚本。\n' % (chk['checks'], sh['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files) + 1, 'files incl. SHA256SUMS; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
