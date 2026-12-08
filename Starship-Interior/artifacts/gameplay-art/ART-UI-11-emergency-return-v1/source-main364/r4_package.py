# ART-UI-11 MAIN364 (Claude): freezes work-main364 into staging-main364 (refuses to overwrite). Ships the session, data, checks, notes, source and
# the 派人档 frames (MAIN364 originals byte-copied, SHA = index; three derived frames re-derived here pixel for pixel); the main line's frames stay
# in staging-main363 and are referenced by path (SHA checked against its SHA256SUMS). Checks first: ArtRequests / receipt (r4_asks.py), copy rules,
# earlier packages unchanged, originals index / values / run saves unchanged since the build, every check passed, references exact.
# Usage: python r4_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
import numpy as np
from PIL import Image
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main364'), os.path.join(K, 'work-main364'), os.path.join(K, 'staging-main364')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
UL = os.path.join(ROOT, 'Starship-Unreal-Lab')
AR = os.path.join(UL, 'Docs', 'ArtRequests.md'); RULES = os.path.join(UL, 'Docs', '文案评审', '玩家界面文案必读.md')
art = open(AR, encoding='utf-8').read(); heads = [l for l in art.splitlines() if l.startswith('## ')]
exec(open(os.path.join(SRC, 'r4_asks.py'), encoding='utf-8').read())
assert sha(RULES).startswith('9b9e7d27'), 'copy rules changed'
FROZEN = {'staging-main339r1': '87af707a80f68faf16246214bf893bc9a24bdfe5adebda03834abd59402b2f95', 'staging-main341': 'ba8eb4a918baf7e3526bd26007f480558c305e011aac137bdc39948d1846740a',
          'staging-main342': '99bbabaed3f94c5228f665e8caa769987a6fad8b8e8d02bbb830acf5dd0b940f', 'staging-main343': '524943155b407fd74ca854e42f8b1d134c99572ca4410c51a5b44c98ea4c875d',
          'staging-main344': 'a215093f6ab5eb728c5ab135e6b48ce361624b181a611057247d487f797e3614',
          'staging-main348': 'f338567d68226ed9ae43d2bcc99264c197724cca0ed84828dbd3d917040fc449', 'staging-main348r1': 'cac9c2532833281500c29f96566296082a8bd0675920c7d9c7c0c96455755767',
          'staging-main348r2': '4f95c068ed8d77bb51386d81e0a9a4dc6afd31637e1143935c5059c0560b4b0a', 'staging-main349': 'addbf370271242089311714d1c5b31b1104fcc9b9a1c922104d820d97c4faa8c',
          'staging-main349r1': 'a42f0fed8c62d905fb08d83b7577d7152abab4888937833953040f5a38aeedaf', 'staging-main350': '8239cbb37ca419962124201a1ee61482e2c250aad2e7dea37158d226e622e2d2',
          'staging-main352': 'effa30d5eef871c319e8c0db0781059ce1ea3c3fd744b755be663fa95a7c3235', 'staging-main353': 'b17360a7d1d37e15f61f59831f18f7a538bc8a8e37262a724007a00499171e88',
          'staging-main354': '09ab4dab8b4bb1f3fcbc5af8c2894595dd2da7a24df9d61a4296da1cdbd6c468', 'staging-main354r1': 'a4c91fd71f0712de1b03d985d271edfa8bb272bf09c7f4baeee825e0512b963e',
          'staging-main355': 'de026697d07ddc0d6326c19f427f9547f2b5ddc5cfb1ed02e8c7b28ed3a4f473', 'staging-main356': 'e4d2d343f68bb14ae2e35d9f4ef655ef5e449455bb7318a93511772d4c723f24',
          'staging-main356r1': '5c6484ba597a22b7092f379caab88e0dbeefb39e4f6be9a7d142798250926c68', 'staging-main357': 'e421851619dad32b7028809e7c988588dece2415b3a6180517e42c2c2ec7871b',
          'staging-main357r1': 'fe61b3a702d0df2af14f84c64e8fdc15ecc4b0e3fc7ef4d5f3dc1f244f97c3e1', 'staging-main357r2': '1f4b09dd5e443d6ba154d3d6d9da7d9ed3e5272a83ff62d693cb6d030d438cdd',
          'staging-main359': 'c1b645cc6c5202f7f840404b7ee2846b56fe8a859b465e30a182add29b89c825', 'staging-main359r1': '7a8fa3a88e8e47be2972dd92ba5709e18835727c5e93e2edc416ebf238ac8a1e',
          'staging-main360': 'c5b1715f712260c614ac8334bedc8982618736e8b3aa0696ecb328308cd3048a', 'staging-main361': 'ea41f2397515ec33c1654d9b11822bdb1879dc8d81b3ca0a08f2e463b3d50493',
          'staging-main362': 'dd993ce9814fdd0cd0de5701776ac10dee0f9b67141391127cca500d781c4b24', 'staging-main363': '7ccbf2bf5c457e792c101ba7a1a21dafc640469fc0bf35340c6d78c8d202abd0'}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l)
SUMS3 = {l[66:]: l[:64] for l in open(os.path.join(K, 'staging-main363', 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()}
rc = json.load(open(os.path.join(W, 'r4-check.json'), encoding='utf-8')); hc = json.load(open(os.path.join(W, 'data', 'html-check.json'), encoding='utf-8'))
sh = json.load(open(os.path.join(W, 'shots', 'r4-shots.json'), encoding='utf-8'))
assert rc['passed'] and hc['passed'] and sh['passed'] and not sh['pageErrors'], 'checks failed'
FLOWS = ('side', 'main', 'mainFailReopen', 'supplyFailReopen', 'buyDouble', 'crew', 'crewRetry', 'reopenLabel', 'crewNoTakeover', 'consoleClicks', 'consoleEsc', 'direct',
         'digit6', 'keyboard', 'labels', 'digit5:{t}:t-unload', 'digit5:{t}:t-crew-unload')
assert all(sh['run'].get(k.format(t=t) if '{t}' in k else '%s:%s' % (k, t)) for k in FLOWS for t in ('720', '1080')), 'flows not run'
X = json.load(open(os.path.join(W, 'data', 'r4.json'), encoding='utf-8')); D = json.load(open(os.path.join(W, 'data', 'session-states.json'), encoding='utf-8'))
for k in ('index', 'values', 'receipt'): assert sha(os.path.join(ROOT, X[k]['path'])) == X[k]['sha256'], (k, 'changed since the build')
assert X['index']['sha256'] == RECEIPT364['originals'] and X['values']['sha256'] == RECEIPT364['values']
for t, s in X['crewSaves'].items(): assert sha(os.path.join(ROOT, s['fixture'], 'campaign-unreal.json')) == s['sha256'], ('crew save changed', t)
assert not os.path.exists(OUT), 'staging-main364 exists (frozen)'
IDX = json.load(open(os.path.join(ROOT, X['index']['path']), encoding='utf-8')); ISHA = {i['sha256'] for i in IDX['images']}
L_ = lambda p: np.asarray(Image.open(p).convert('RGB'))
def scaled(p): return np.asarray(Image.open(p).convert('RGB').resize((1280, 720), Image.LANCZOS))
local, refs3 = [], []
for f, m in X['images'].items():
    if 'ref' in m:
        assert m['ref'] == '../staging-main363/player/' + f and SUMS3['player/' + f] == m['sha256'] == sha(os.path.join(K, 'staging-main363', 'player', f)), f; refs3.append(m['ref']); continue
    P = os.path.join(W, 'player', f); local.append(f)
    if 'native' in m: assert sha(P) == m['sha256'] == sha(os.path.join(ROOT, m['native'])) and m['sha256'] in ISHA, f
    elif f.endswith('-720.png'): assert (L_(P) == scaled(os.path.join(W, 'player', m['from']))).all(), ('720 derivation is not the 1080 frame scaled', f)
    else:
        assert f == 'c-taken-1080.png'; A = L_(os.path.join(W, 'player', m['from'])).astype(int); B = L_(P).astype(int); E = np.zeros(A.shape[:2], bool)
        for b in m['changed']: E[b[1]:b[3], b[0]:b[2]] = True
        assert not (np.abs(A - B).max(axis=2) > 0)[~E].any(), 'c-taken changed outside its edit boxes'
html = open(os.path.join(W, 'session.html'), encoding='utf-8').read(); found = set(re.findall(r'(?:\.\./staging-main363/)?player/[\w\-]+\.png', html))
assert found == set(refs3) | {'player/' + f for f in local} and set(local) == set(os.listdir(os.path.join(W, 'player'))), found ^ (set(refs3) | {'player/' + f for f in local})
for d_ in ('data', 'player', 'source-main364'): os.makedirs(os.path.join(OUT, d_))
for f in ('session-states.json', 'r4.json', 'html-check.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'r4-check.json'), os.path.join(OUT, 'data', 'r4-check.json')); shutil.copy2(os.path.join(W, 'shots', 'r4-shots.json'), os.path.join(OUT, 'data', 'r4-shots.json'))
for f in local: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in sorted(os.listdir(SRC)):
    if f.endswith(('.py', '.js', '.html')): shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main364', f))
BOARD = 'm364-01-派人档到结算.png'
for f in ('session.html', 'r4-fields.md', BOARD): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
nat = sorted(f for f in local if 'native' in X['images'][f]); der = sorted(f for f in local if 'native' not in X['images'][f])
json.dump({'artRequests': sha(AR), 'artRequestsHeads': heads[:3], 'copyRules': sha(RULES), 'receipt364': RECEIPT364, 'index': X['index'], 'values': X['values'],
           'crewSaves': X['crewSaves'], 'main363': X['main363'], 'frames': {'native364': nat, 'derived': der, 'byPath363': len(refs3)}, 'unusedOriginals': X['unused'],
           'entry': 'session.html', 'chapters': D['chapters'], 'textCards': [k for k, v in D['states'].items() if v.get('kind') == 'text'], 'frozenVerified': FROZEN,
           'checks': {'frames': rc['checks'], 'session': hc['checks'], 'browser': sh['checks']}},
          open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN364 · 受损返港补件到交付（含派人档，候选）\n\n'
    '- `session.html`：主线同 staging-main363（自修档 → 结算档，2536）；派人档补到石脊交付、账本（船员支出 80，已实现 1446，余额 2456）与历史流水。须与 `staging-main363` 放在同一目录（%d 个主线画面按路径引用该包，SHA 已核对）。\n'
    '- `player/`：%d 张 MAIN364 原图（字节复制，路径与 SHA 见 `data/r4.json`）和 %d 张派生图；720 为轮机员做完，1080 为玩家接手。\n'
    '- `r4-fields.md`：依据、画面来源、两个结局、未完成项、开发日志。\n'
    '- `%s`：对照板。\n'
    '- `data/`：会话数据；画面检查 %d 项、会话检查 %d 项、浏览器检查 %d 项，全过。\n'
    '- `source-main364/`：可复现脚本。\n' % (len(refs3), len(nat), len(der), BOARD, rc['checks'], hc['checks'], sh['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files) + 1, 'files incl. SHA256SUMS; frames', len(nat), 'native +', len(der), 'derived +', len(refs3), 'by path; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
