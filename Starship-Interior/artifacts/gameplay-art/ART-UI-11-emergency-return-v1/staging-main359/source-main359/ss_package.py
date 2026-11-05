# ART-UI-11 MAIN359 (Claude): freezes work-main359 into staging-main359 (refuses to overwrite). Checks first: the ArtRequests top sections
# carry the Claude asks this version answers, the copy rules are unchanged, every earlier package is unchanged, all checks passed (the three
# frame builds, the session browser run at both tiers), the receipts, originals lists and captures are the ones the builds read, every native
# frame is its listed original byte for byte, and session.html references exactly the shipped frames.
# Usage: python ss_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main359'), os.path.join(K, 'work-main359'), os.path.join(K, 'staging-main359')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
UL = os.path.join(ROOT, 'Starship-Unreal-Lab')
AR = os.path.join(UL, 'Docs', 'ArtRequests.md'); RULES = os.path.join(UL, 'Docs', '文案评审', '玩家界面文案必读.md')
art = open(AR, encoding='utf-8').read(); heads = [l for l in art.splitlines() if l.startswith('## ')]
exec(open(os.path.join(SRC, 'ss_asks.py'), encoding='utf-8').read())                                    # ASKS: the ArtRequests checks read before freezing
assert sha(RULES).startswith('9b9e7d27'), 'copy rules changed'
FROZEN = {'staging-main348': 'f338567d68226ed9ae43d2bcc99264c197724cca0ed84828dbd3d917040fc449', 'staging-main348r1': 'cac9c2532833281500c29f96566296082a8bd0675920c7d9c7c0c96455755767',
          'staging-main348r2': '4f95c068ed8d77bb51386d81e0a9a4dc6afd31637e1143935c5059c0560b4b0a', 'staging-main349': 'addbf370271242089311714d1c5b31b1104fcc9b9a1c922104d820d97c4faa8c',
          'staging-main349r1': 'a42f0fed8c62d905fb08d83b7577d7152abab4888937833953040f5a38aeedaf', 'staging-main350': '8239cbb37ca419962124201a1ee61482e2c250aad2e7dea37158d226e622e2d2',
          'staging-main352': 'effa30d5eef871c319e8c0db0781059ce1ea3c3fd744b755be663fa95a7c3235', 'staging-main353': 'b17360a7d1d37e15f61f59831f18f7a538bc8a8e37262a724007a00499171e88',
          'staging-main354': '09ab4dab8b4bb1f3fcbc5af8c2894595dd2da7a24df9d61a4296da1cdbd6c468', 'staging-main354r1': 'a4c91fd71f0712de1b03d985d271edfa8bb272bf09c7f4baeee825e0512b963e',
          'staging-main355': 'de026697d07ddc0d6326c19f427f9547f2b5ddc5cfb1ed02e8c7b28ed3a4f473', 'staging-main356': 'e4d2d343f68bb14ae2e35d9f4ef655ef5e449455bb7318a93511772d4c723f24',
          'staging-main356r1': '5c6484ba597a22b7092f379caab88e0dbeefb39e4f6be9a7d142798250926c68', 'staging-main357': 'e421851619dad32b7028809e7c988588dece2415b3a6180517e42c2c2ec7871b',
          'staging-main357r1': 'fe61b3a702d0df2af14f84c64e8fdc15ecc4b0e3fc7ef4d5f3dc1f244f97c3e1', 'staging-main357r2': '1f4b09dd5e443d6ba154d3d6d9da7d9ed3e5272a83ff62d693cb6d030d438cdd'}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l)
CHK = {n: json.load(open(os.path.join(W, n), encoding='utf-8')) for n in ('mg-check.json', 'rl-check.json', 'o9-check.json')}
sh = json.load(open(os.path.join(W, 'shots', 'ss-shots.json'), encoding='utf-8'))
assert all(c['passed'] for c in CHK.values()) and sh['passed'] and not sh['pageErrors'], 'checks failed'
FLOWS = ('session', 'split', 'f2path', 'chapters', 'doubleClick', 'keyboard')
assert all(sh['run'].get('%s:%s' % (k, t)) for k in FLOWS for t in ('720', '1080')) and sh['run'].get('money:oneTable'), 'flows not run'
BS = [json.load(open(os.path.join(W, 'data', n), encoding='utf-8')) for n in ('merge.json', 'relay-next.json', 'o9.json')]
for B in BS:
    for k in ('review', 'originalsList'): assert sha(os.path.join(ROOT, B[k]['path'])) == B[k]['sha256'], (k, B[k]['path'], 'changed since the build')
    for t, caps in B.get('captures', {}).items():
        for k, v in caps.items(): assert sha(os.path.join(ROOT, v['path'])) == v['sha256'], ('capture changed', t, k)
IMGS = {}
for B in BS: IMGS.update(B['images'])
assert not os.path.exists(OUT), 'staging-main359 exists (frozen)'
D = json.load(open(os.path.join(W, 'data', 'session-states.json'), encoding='utf-8'))
PLAYER = sorted({p.split('/', 1)[1] for v in D['img'].values() for p in v.values()})
nat = 0
for f in PLAYER:
    meta = IMGS[f]
    if 'native' in meta:                                                                                # mg_build records paths from 游戏, the others from Starship-Unreal-Lab
        src_ = os.path.join(ROOT, meta['native']) if meta['native'].startswith('Starship-Unreal-Lab/') else os.path.join(UL, meta['native'])
        assert sha(os.path.join(W, 'player', f)) == meta['sha256'] == sha(src_), f; nat += 1
html = open(os.path.join(W, 'session.html'), encoding='utf-8').read(); refs = sorted(set(re.findall(r'player/[\w\-]+\.png', html)))
assert set(refs) == set('player/' + f for f in PLAYER), set(refs) ^ set('player/' + f for f in PLAYER)
for d_ in ('player', 'data', 'source-main359'): os.makedirs(os.path.join(OUT, d_))
for f in PLAYER: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in ('merge.json', 'relay-next.json', 'o9.json', 'session-states.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
for f in CHK: shutil.copy2(os.path.join(W, f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'shots', 'ss-shots.json'), os.path.join(OUT, 'data', 'ss-shots.json'))
for f in sorted(os.listdir(SRC)):
    if f.endswith(('.py', '.js', '.html')): shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main359', f))
BOARD = 'm359-01-一次连续经营.png'
for f in ('session.html', 'session-fields.md', BOARD): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
json.dump({'artRequests': sha(AR), 'artRequestsHeads': heads[:3], 'copyRules': sha(RULES), 'receipts': {B['generator']: B['review'] for B in BS},
           'originalsLists': {B['generator']: B['originalsList'] for B in BS}, 'entry': 'session.html', 'chapters': D['chapters'],
           'money': 'data/session-states.json "money" (one table; states name a row with "at")', 'unusedOriginals': D['unusedOriginals'],
           'frames': {'shipped': len(PLAYER), 'native': nat}, 'frozenVerified': FROZEN,
           'checks': dict({n: c['checks'] for n, c in CHK.items()}, browser=sh['checks'])},
          open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN359 · 一次连续经营（原图会话，候选）\n\n'
    '- `session.html`：一个入口、一个会话。麦穗续单 → 启明港交付卸货 → 自营采购装货 → 远望站出售卸货归位 → 远望站选单装货启航；顶栏章节可直接跳到各段开头。\n'
    '- 金额只在 `data/session-states.json` 的 money 表里出现一次；各状态用 at 指向其中一行，侧栏照表显示。\n'
    '- `player/`：%d 张（其中原图 %d 张，按 SHA 逐字节复制），720p / 1080p，无标注。\n'
    '- `session-fields.md`：依据、画面来源、金额表、远望站委托规则（含温室循环泵补给）、留空项与开发日志。\n'
    '- `%s`：对照板。\n'
    '- `data/`：出帧检查与浏览器 %d 项，全过。\n'
    '- `source-main359/`：可复现脚本。\n' % (len(PLAYER), nat, BOARD, sh['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files) + 1, 'files incl. SHA256SUMS; frames', len(PLAYER), 'native', nat, '; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
