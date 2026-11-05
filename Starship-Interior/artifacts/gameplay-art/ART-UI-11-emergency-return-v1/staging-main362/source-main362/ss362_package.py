# ART-UI-11 MAIN362 (Claude): freezes work-main362 into staging-main362 (refuses to overwrite). The package ships the session entry, its data,
# checks, notes, source and the Delivery362 frames it shows (byte copies of the originals, SHA = originals-for-claude.json, plus three toast-free
# derivations re-verified pixel by pixel); every other frame is a file of the frozen staging-main359 package referenced by path (../staging-main359/...).
# Checks first: ArtRequests / receipt (ss362_asks.py), copy rules, every earlier package unchanged, native values / originals list unchanged since
# the build, all checks passed, every reference resolves (359 files against its SHA256SUMS, local files against the originals list).
# Usage: python ss362_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
import numpy as np
from PIL import Image
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main362'), os.path.join(K, 'work-main362'), os.path.join(K, 'staging-main362')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
UL = os.path.join(ROOT, 'Starship-Unreal-Lab')
AR = os.path.join(UL, 'Docs', 'ArtRequests.md'); RULES = os.path.join(UL, 'Docs', '文案评审', '玩家界面文案必读.md')
art = open(AR, encoding='utf-8').read(); heads = [l for l in art.splitlines() if l.startswith('## ')]
exec(open(os.path.join(SRC, 'ss362_asks.py'), encoding='utf-8').read())
assert sha(RULES).startswith('9b9e7d27'), 'copy rules changed'
FROZEN = {'staging-main348': 'f338567d68226ed9ae43d2bcc99264c197724cca0ed84828dbd3d917040fc449', 'staging-main348r1': 'cac9c2532833281500c29f96566296082a8bd0675920c7d9c7c0c96455755767',
          'staging-main348r2': '4f95c068ed8d77bb51386d81e0a9a4dc6afd31637e1143935c5059c0560b4b0a', 'staging-main349': 'addbf370271242089311714d1c5b31b1104fcc9b9a1c922104d820d97c4faa8c',
          'staging-main349r1': 'a42f0fed8c62d905fb08d83b7577d7152abab4888937833953040f5a38aeedaf', 'staging-main350': '8239cbb37ca419962124201a1ee61482e2c250aad2e7dea37158d226e622e2d2',
          'staging-main352': 'effa30d5eef871c319e8c0db0781059ce1ea3c3fd744b755be663fa95a7c3235', 'staging-main353': 'b17360a7d1d37e15f61f59831f18f7a538bc8a8e37262a724007a00499171e88',
          'staging-main354': '09ab4dab8b4bb1f3fcbc5af8c2894595dd2da7a24df9d61a4296da1cdbd6c468', 'staging-main354r1': 'a4c91fd71f0712de1b03d985d271edfa8bb272bf09c7f4baeee825e0512b963e',
          'staging-main355': 'de026697d07ddc0d6326c19f427f9547f2b5ddc5cfb1ed02e8c7b28ed3a4f473', 'staging-main356': 'e4d2d343f68bb14ae2e35d9f4ef655ef5e449455bb7318a93511772d4c723f24',
          'staging-main356r1': '5c6484ba597a22b7092f379caab88e0dbeefb39e4f6be9a7d142798250926c68', 'staging-main357': 'e421851619dad32b7028809e7c988588dece2415b3a6180517e42c2c2ec7871b',
          'staging-main357r1': 'fe61b3a702d0df2af14f84c64e8fdc15ecc4b0e3fc7ef4d5f3dc1f244f97c3e1', 'staging-main357r2': '1f4b09dd5e443d6ba154d3d6d9da7d9ed3e5272a83ff62d693cb6d030d438cdd',
          'staging-main359': 'c1b645cc6c5202f7f840404b7ee2846b56fe8a859b465e30a182add29b89c825', 'staging-main359r1': '7a8fa3a88e8e47be2972dd92ba5709e18835727c5e93e2edc416ebf238ac8a1e',
          'staging-main360': 'c5b1715f712260c614ac8334bedc8982618736e8b3aa0696ecb328308cd3048a', 'staging-main361': 'ea41f2397515ec33c1654d9b11822bdb1879dc8d81b3ca0a08f2e463b3d50493'}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l)
SUMS9 = {l[66:]: l[:64] for l in open(os.path.join(K, 'staging-main359', 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()}
sh = json.load(open(os.path.join(W, 'shots', 'ss-shots.json'), encoding='utf-8'))
assert sh['passed'] and not sh['pageErrors'], 'checks failed'
FLOWS = ('session', 'split', 'acceptFailed', 'retryDouble', 'deliveryReopen', 'deliveryFailed', 'deliveryRetryDouble', 'f2path', 'chapters', 'doubleClick', 'keyboard', 'digits')
assert all(sh['run'].get('%s:%s' % (k, t)) for k in FLOWS for t in ('720', '1080')) and sh['run'].get('money:oneTable'), 'flows not run'
oc = json.load(open(os.path.join(W, 'o362-check.json'), encoding='utf-8')); assert oc['passed'], 'o362 checks failed'
D = json.load(open(os.path.join(W, 'data', 'session-states.json'), encoding='utf-8')); X = json.load(open(os.path.join(W, 'data', 'o362.json'), encoding='utf-8'))
NV, OL = D['native360'], D['originals362']
assert sha(os.path.join(ROOT, NV['path'])) == NV['sha256'] and NV['sha256'].startswith('ff1d05d6'), 'native values changed since the build'
assert sha(os.path.join(ROOT, OL['path'])) == OL['sha256'] == X['originalsList']['sha256'] == RECEIPT362['imagesIndexSha256'], 'originals list differs'
LIST = json.load(open(os.path.join(ROOT, OL['path']), encoding='utf-8')); LS = {m['sha256'] for t in ('720', '1080') for m in LIST['images'][t].values()}
assert not os.path.exists(OUT), 'staging-main362 exists (frozen)'
REFS = sorted({p for v in D['img'].values() for p in v.values()}); R9 = [p for p in REFS if p.startswith('../staging-main359/player/')]; RL = [p for p in REFS if p not in R9]
for p in R9: rel = p[len('../staging-main359/'):]; assert sha(os.path.join(K, 'staging-main359', rel)) == SUMS9[rel], p
assert set(RL) == {'player/' + f for f in X['images']} == {'player/' + f for f in os.listdir(os.path.join(W, 'player'))}, 'local frames differ from o362.json'
L = lambda p: np.asarray(Image.open(p).convert('RGB'))
for f, m in X['images'].items():
    P = os.path.join(W, 'player', f)
    if 'native' in m: assert sha(P) == m['sha256'] == sha(os.path.join(ROOT, m['native'])) and m['sha256'] in LS, f; continue
    t = f.rsplit('-', 1)[1][:-4]; b = m['box']; A = L(P); B = L(os.path.join(W, 'player', '%s-%s.png' % (m['base'], t))); C = L(os.path.join(W, 'player', '%s-%s.png' % (m['from'], t)))
    inside = np.zeros(A.shape[:2], bool); inside[b[1]:b[3], b[0]:b[2]] = True
    assert (A[~inside] == B[~inside]).all() and (A[inside] == C[inside]).all(), ('derived frame is not base outside / source inside the box', f)
html = open(os.path.join(W, 'session.html'), encoding='utf-8').read(); refs = set(re.findall(r'(?:\.\./staging-main359/)?player/[\w\-]+\.png', html))
assert refs == set(REFS), refs ^ set(REFS)
for d_ in ('data', 'player', 'source-main362'): os.makedirs(os.path.join(OUT, d_))
for f in ('session-states.json', 'o362.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'o362-check.json'), os.path.join(OUT, 'data', 'o362-check.json'))
shutil.copy2(os.path.join(W, 'shots', 'ss-shots.json'), os.path.join(OUT, 'data', 'ss-shots.json'))
for f in X['images']: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in sorted(os.listdir(SRC)):
    if f.endswith(('.py', '.js', '.html')): shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main362', f))
BOARD = 'm362-01-BR004原图会话.png'
for f in ('session.html', 'session-fields.md', BOARD): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
B4 = [k for k in D['states'] if k.startswith('b4-')]
json.dump({'artRequests': sha(AR), 'artRequestsHeads': heads[:2], 'copyRules': sha(RULES), 'receipt362': RECEIPT362, 'nativeValues': NV,
           'originals362': {'path': OL['path'], 'sha256': OL['sha256'], 'byState': OL['byState'], 'replacementMap': OL['replacementMap'],
                            'shipped': len(X['images']), 'derived': sorted(f for f, m in X['images'].items() if 'derived' in m)},
           'reuses': {'package': 'staging-main359', 'sha256sums': FROZEN['staging-main359'], 'frames': len(R9), 'note': 'referenced by path, SHA checked against its SHA256SUMS'},
           'entry': 'session.html', 'chapters': D['chapters'], 'br004States': B4, 'textCards': [k for k, v in D['states'].items() if v.get('kind') == 'text'],
           'followupsDone': {'N362-01': 'digits 1-7 = the F2 nav rows on every F2 page (b4-yard: 5 = 账本 5, held once); no nav on the work page'},
           'supersedes': {'staging-main361': 'chapter six text cards replaced by the Delivery362 originals; s8-done and hv-settled too; 361 stays frozen'},
           'frozenVerified': FROZEN, 'checks': {'originals': oc['checks'], 'browser': sh['checks']}},
          open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN362 · BR-004 原图会话（候选）\n\n'
    '- `session.html`：连续会话；第六章「BR-004 到启明港」及 s8-done、hv-settled 用 Delivery362 同版 Shipping 原图。须与 `staging-main359` 放在同一目录（其余 %d 个画面按路径引用该包，SHA 已核对）。\n'
    '- `player/`：%d 张原图（字节复制）+ %d 张去 C 提示框；路径与 SHA 见 `data/o362.json`。\n'
    '- `session-fields.md`：依据、N362-01、原图对照、检查与开发日志。\n'
    '- `%s`：对照板。\n'
    '- `data/`：会话数据、原图检查 %d 项、浏览器检查 %d 项，全过。\n'
    '- `source-main362/`：可复现脚本。\n' % (len(R9), sum('native' in m for m in X['images'].values()), sum('derived' in m for m in X['images'].values()), BOARD, oc['checks'], sh['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files) + 1, 'files incl. SHA256SUMS; local frames', len(X['images']), '; reused frames', len(R9), '; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
