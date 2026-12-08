# ART-UI-11 MAIN357 r2 (Claude): freezes work-main357r2 into staging-main357r2 (refuses to overwrite). Checks first: the ArtRequests top section
# is MAIN358 with this Claude ask, the copy rules are unchanged, every earlier package is unchanged, all checks passed (both builds, the
# browser chains at both tiers), the receipts, originals lists and captures are the ones the builds read, every native frame is its listed
# original byte for byte, and the five entries reference exactly the shipped frames.
# Usage: python mg_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main357r2'), os.path.join(K, 'work-main357r2'), os.path.join(K, 'staging-main357r2')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); RULES = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', '文案评审', '玩家界面文案必读.md')
art = open(AR, encoding='utf-8').read(); heads = [l for l in art.splitlines() if l.startswith('## ')]; top = heads[0]
assert top.startswith('## MAIN359') and heads[1].startswith('## MAIN358'), heads[:2]                     # MAIN359 (in progress) on top, MAIN358 accepted
sec = art[art.index(top):art.index(heads[1])]; sec8 = art[art.index(heads[1]):art.index(heads[2])]
assert sec.count('给 Claude') == 1 and '合并 MAIN358' in sec and '比较下一份本港委托' in sec and '可启航' in sec, 'MAIN359 Claude ask changed: read it first'
assert sec8.count('给 Claude') == 1 and 'E357-01' in sec8 and 'E358-01' in sec8 and '远望清仓卸货归位 → 比较下一份委托 → 接单 → 装货' in sec8, 'MAIN358 Claude ask changed: read it first'
assert sha(RULES).startswith('9b9e7d27'), 'copy rules changed'
FROZEN = {'staging-main348': 'f338567d68226ed9ae43d2bcc99264c197724cca0ed84828dbd3d917040fc449', 'staging-main348r1': 'cac9c2532833281500c29f96566296082a8bd0675920c7d9c7c0c96455755767',
          'staging-main348r2': '4f95c068ed8d77bb51386d81e0a9a4dc6afd31637e1143935c5059c0560b4b0a', 'staging-main349': 'addbf370271242089311714d1c5b31b1104fcc9b9a1c922104d820d97c4faa8c',
          'staging-main349r1': 'a42f0fed8c62d905fb08d83b7577d7152abab4888937833953040f5a38aeedaf', 'staging-main350': '8239cbb37ca419962124201a1ee61482e2c250aad2e7dea37158d226e622e2d2',
          'staging-main352': 'effa30d5eef871c319e8c0db0781059ce1ea3c3fd744b755be663fa95a7c3235', 'staging-main353': 'b17360a7d1d37e15f61f59831f18f7a538bc8a8e37262a724007a00499171e88',
          'staging-main354': '09ab4dab8b4bb1f3fcbc5af8c2894595dd2da7a24df9d61a4296da1cdbd6c468', 'staging-main354r1': 'a4c91fd71f0712de1b03d985d271edfa8bb272bf09c7f4baeee825e0512b963e',
          'staging-main355': 'de026697d07ddc0d6326c19f427f9547f2b5ddc5cfb1ed02e8c7b28ed3a4f473', 'staging-main356': 'e4d2d343f68bb14ae2e35d9f4ef655ef5e449455bb7318a93511772d4c723f24',
          'staging-main356r1': '5c6484ba597a22b7092f379caab88e0dbeefb39e4f6be9a7d142798250926c68', 'staging-main357': 'e421851619dad32b7028809e7c988588dece2415b3a6180517e42c2c2ec7871b',
          'staging-main357r1': 'fe61b3a702d0df2af14f84c64e8fdc15ecc4b0e3fc7ef4d5f3dc1f244f97c3e1'}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l)
c1 = json.load(open(os.path.join(W, 'mg-check.json'), encoding='utf-8')); c2 = json.load(open(os.path.join(W, 'rl-check.json'), encoding='utf-8'))
sh = json.load(open(os.path.join(W, 'shots-merge', 'mg-shots.json'), encoding='utf-8'))
assert c1['passed'] and c2['passed'] and sh['passed'] and not sh['pageErrors'], 'checks failed'
FLOWS = ('chain', 'f2path', 'settled', 'relief', 'trade', 'doubleClick', 'keyboard', 'saleWhole', 'saleSplit', 'relayNext', 'doubleClick358')
assert all(sh['run'].get('%s:%s' % (k, t)) for k in FLOWS for t in ('720', '1080')), 'flows not run'
B1 = json.load(open(os.path.join(W, 'data', 'merge.json'), encoding='utf-8')); B2 = json.load(open(os.path.join(W, 'data', 'relay-next.json'), encoding='utf-8'))
for B in (B1, B2):
    for k in ('review', 'originalsList'): assert sha(os.path.join(ROOT, B[k]['path'])) == B[k]['sha256'], (k, 'changed since the build')
for t, caps in B2['captures'].items():
    for k, v in caps.items(): assert sha(os.path.join(ROOT, v['path'])) == v['sha256'], ('capture changed', t, k)
IMGS = dict(B1['images'], **B2['images'])
assert not os.path.exists(OUT), 'staging-main357r2 exists (frozen)'
D = json.load(open(os.path.join(W, 'data', 'merge-states.json'), encoding='utf-8'))
PLAYER = sorted({p.split('/', 1)[1] for v in D['img'].values() for p in v.values()})
assert sum(1 for s_ in D['states'].values() if s_.get('img')) and all(os.path.exists(os.path.join(W, 'player', f)) for f in PLAYER)
nat = 0
for f in PLAYER:
    meta = IMGS[f]
    if 'native' in meta:                                                                                # mg_build records paths from 游戏, rl_build from Starship-Unreal-Lab
        src_ = os.path.join(ROOT, meta['native']) if meta['native'].startswith('Starship-Unreal-Lab/') else os.path.join(ROOT, 'Starship-Unreal-Lab', meta['native'])
        assert sha(os.path.join(W, 'player', f)) == meta['sha256'] == sha(src_), f; nat += 1
ENTRIES = sorted(D['starts'])
for e in ENTRIES:
    html = open(os.path.join(W, e), encoding='utf-8').read(); refs = sorted(set(re.findall(r'player/[\w\-]+\.png', html)))
    assert set(refs) == set('player/' + f for f in PLAYER), (e, set(refs) ^ set('player/' + f for f in PLAYER))
for d_ in ('player', 'data', 'source-main357r2'): os.makedirs(os.path.join(OUT, d_))
for f in PLAYER: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in ('merge.json', 'relay-next.json', 'merge-states.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
for f in ('mg-check.json', 'rl-check.json'): shutil.copy2(os.path.join(W, f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'shots-merge', 'mg-shots.json'), os.path.join(OUT, 'data', 'mg-shots.json'))
for f in ('mg_build.py', 'rl_build.py', 'mg_html.py', 'mg.template.html', 'mg_shots.js', 'mg_sheets.py', 'mg_package.py', 'fitkit.py', 'yr_build.py'):
    shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main357r2', f))
for f in ENTRIES + ['merge-fields.md', 'm357r2-01-原图合并与远望下一单.png']: shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
json.dump({'artRequestsTop': top, 'artRequestsMAIN358': heads[1], 'artRequests': sha(AR), 'copyRules': sha(RULES), 'receipts': {'MAIN357': B1['review'], 'MAIN358': B2['review']},
           'originalsLists': {'Orders357': B1['originalsList'], 'Sale358': B2['originalsList']}, 'captures': B2['captures'], 'entries': D['starts'],
           'revisions': {'E357-01': '查看新订单 opens 委托 directly; plain F2 with the damaged ship still opens 船坞', 'E357-02': 'Orders357 originals replace composites, old helm plates and cards',
                         'E358-01': '本期账本 0 / 72 / 0 / 72 · 72 / 4943 / 0 (native)', 'E358-02': 'Sale358 originals; busy receipt vs returned receipt; sold out: 买入 primary, 卖出 disabled'},
           'blank': ['远望站委托：报酬、净收入上限、航线风险等级（列表上限与等级标记）', '远望站已接单：报酬、净收入上限'],
           'textCards': ['hv-settled', 'hv-taken', 's8-done (远望站作业页已归位)', 'rl-departed (远望站出发)'],
           'waitingOriginals': ['远望站本港委托页与已接单页', '远望站作业页已归位', '远望站出发后的航行页'],
           'frames': {'shipped': len(PLAYER), 'native': nat}, 'frozenVerified': FROZEN,
           'checks': {'merge': c1['checks'], 'saleAndRelay': c2['checks'], 'browser': sh['checks']}},
          open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN357 r2 · 原图合并与远望站下一单（候选）\n\n'
    '- `next-order.html` / `haven-next.html` / `trade-trip.html`：E357-01、E357-02，麦穗续单 → 启明港交付 → 查看新订单直达委托 → 自营采购 → 选港启航，全部 Orders357 原图。\n'
    '- `sale-trip.html`：E358-01、E358-02，远望站整批或 4 + 4 U 出售；成交后卸货中与已归位分开；本期账本。Sale358 原图。\n'
    '- `relay-next.html`：远望站清仓卸货 → 归位 → 比较下一份委托 → 接单 → 装货 → 启航。\n'
    '- `player/`：%d 张（其中原图 %d 张，按 SHA 逐字节复制），720p / 1080p，无标注。\n'
    '- `merge-fields.md`：依据、画面来源、数值、远望站委托规则、留空项与开发日志。\n'
    '- `m357r2-01-原图合并与远望下一单.png`：对照板。\n'
    '- `data/`：合并 %d 项、远望站 %d 项、浏览器 %d 项，全过。\n'
    '- `source-main357r2/`：可复现脚本。\n' % (len(PLAYER), nat, c1['checks'], c2['checks'], sh['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files) + 1, 'files incl. SHA256SUMS; frames', len(PLAYER), 'native', nat, '; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
