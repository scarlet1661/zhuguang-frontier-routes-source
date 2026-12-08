# ART-UI-11 MAIN363 (Claude): freezes work-main363 into staging-main363 (refuses to overwrite). The package ships the session, its data, checks,
# notes, source and its frames: byte copies of the engineering Shipping captures (SHA = the capture file = its visual review) and three derived
# frames re-derived here and compared pixel for pixel. Checks first: ArtRequests / receipt (rr_asks.py), copy rules, earlier packages unchanged,
# the three saves unchanged since the build, every check passed, the page references exactly the shipped frames.
# Usage: python rr_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
import numpy as np
from PIL import Image
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main363'), os.path.join(K, 'work-main363'), os.path.join(K, 'staging-main363')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
UL = os.path.join(ROOT, 'Starship-Unreal-Lab')
AR = os.path.join(UL, 'Docs', 'ArtRequests.md'); RULES = os.path.join(UL, 'Docs', '文案评审', '玩家界面文案必读.md')
art = open(AR, encoding='utf-8').read(); heads = [l for l in art.splitlines() if l.startswith('## ')]; HEADS = heads[:3]
exec(open(os.path.join(SRC, 'rr_asks.py'), encoding='utf-8').read())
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
          'staging-main362': 'dd993ce9814fdd0cd0de5701776ac10dee0f9b67141391127cca500d781c4b24'}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l)
rc = json.load(open(os.path.join(W, 'rr-check.json'), encoding='utf-8')); hc = json.load(open(os.path.join(W, 'data', 'html-check.json'), encoding='utf-8'))
sh = json.load(open(os.path.join(W, 'shots', 'rr-shots.json'), encoding='utf-8'))
assert rc['passed'] and hc['passed'] and sh['passed'] and not sh['pageErrors'], 'checks failed'
FLOWS = ('side', 'main', 'failReopen', 'failReopenBuy', 'buyDouble', 'crew', 'crewNoTakeover', 'consoleClicks', 'consoleEsc', 'direct', 'digit6', 'keyboard', 'labels')
assert all(sh['run'].get('%s:%s' % (k, t)) for k in FLOWS for t in ('720', '1080')), 'flows not run'
X = json.load(open(os.path.join(W, 'data', 'rr.json'), encoding='utf-8')); D = json.load(open(os.path.join(W, 'data', 'session-states.json'), encoding='utf-8'))
for t, sv in X['saves'].items():
    for k, s in sv.items():
        f = os.path.join(ROOT, s['fixture'], 'settled-mine.json' if k == 'L' else 'campaign-unreal.json'); assert sha(f) == s['sha256'], ('save changed since the build', t, k)
assert not os.path.exists(OUT), 'staging-main363 exists (frozen)'
L_ = lambda p: np.asarray(Image.open(p).convert('RGB'))
def scaled(p): return np.asarray(Image.open(p).convert('RGB').resize((1280, 720), Image.LANCZOS))
for f, m in X['images'].items():
    P = os.path.join(W, 'player', f)
    if 'native' in m:
        assert sha(P) == m['sha256'] == sha(os.path.join(ROOT, m['native'])), f
        rv = json.load(open(os.path.join(ROOT, X['runs'][m['run']]['review']), encoding='utf-8')); mode = {'P': 'portkit', 'C': 'crewdrive', 'L': 'ledger'}[m['run']]
        assert rv[mode + f[:-4].rsplit('-', 1)[1]][os.path.basename(m['native'])] == m['sha256'], ('not the reviewed capture', f)
    elif f.endswith('-720.png'):
        assert (L_(P) == scaled(os.path.join(W, 'player', m['from']))).all(), ('720 derivation is not the 1080 frame scaled', f)
    else:
        assert f == 'c-taken-1080.png'; A = L_(os.path.join(W, 'player', m['from'])).astype(int); B = L_(P).astype(int); E = np.zeros(A.shape[:2], bool)
        for b in m['changed']: E[b[1]:b[3], b[0]:b[2]] = True
        assert not (np.abs(A - B).max(axis=2) > 0)[~E].any(), 'c-taken changed outside its edit boxes'
html = open(os.path.join(W, 'session.html'), encoding='utf-8').read(); refs = set(re.findall(r'(?:\.\./[\w\-]+/)?player/[\w\-]+\.png', html))
assert refs == {'player/' + f for f in X['images']} == {'player/' + f for f in os.listdir(os.path.join(W, 'player'))}, refs ^ {'player/' + f for f in X['images']}
for d_ in ('data', 'player', 'source-main363'): os.makedirs(os.path.join(OUT, d_))
for f in ('session-states.json', 'rr.json', 'html-check.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'rr-check.json'), os.path.join(OUT, 'data', 'rr-check.json')); shutil.copy2(os.path.join(W, 'shots', 'rr-shots.json'), os.path.join(OUT, 'data', 'rr-shots.json'))
for f in X['images']: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in sorted(os.listdir(SRC)):
    if f.endswith(('.py', '.js', '.html')): shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main363', f))
BOARD = 'm363-01-返港补件到交付.png'
for f in ('session.html', 'rr-fields.md', BOARD): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
nat = sorted(f for f, m in X['images'].items() if 'native' in m); der = sorted(f for f, m in X['images'].items() if 'native' not in m)
json.dump({'artRequests': sha(AR), 'artRequestsHeads': HEADS, 'copyRules': sha(RULES), 'receipt363': RECEIPT363,
           'existingDeliveries': {k: FROZEN[k] for k in ('staging-main342', 'staging-main343', 'staging-main344')},
           'runs': X['runs'], 'saves': X['saves'], 'frames': {'native': nat, 'derived': der}, 'entry': 'session.html', 'chapters': D['chapters'],
           'textCards': [k for k, v in D['states'].items() if v.get('kind') == 'text'], 'frozenVerified': FROZEN,
           'checks': {'frames': rc['checks'], 'session': hc['checks'], 'browser': sh['checks']}},
          open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN363 · 受损返港补件到交付（候选）\n\n'
    '- `session.html`：一条连续会话，主线为同一存档（缺件 → 返港 → 补给 → 临修 → 续运 → 石脊交付结算），另有派人档分支（派轮机员 → 接手）。顶栏「写盘失败一次」「退出重进」为会话控制。\n'
    '- `player/`：%d 张工程 Shipping 原图（字节复制，路径与 SHA 见 `data/rr.json`）和 %d 张派生图。\n'
    '- `rr-fields.md`：依据、画面来源、档与余额、未完成项、开发日志。\n'
    '- `%s`：对照板。\n'
    '- `data/`：会话数据；画面检查 %d 项、会话检查 %d 项、浏览器检查 %d 项，全过。\n'
    '- `source-main363/`：可复现脚本。\n' % (len(nat), len(der), BOARD, rc['checks'], hc['checks'], sh['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files) + 1, 'files incl. SHA256SUMS; frames', len(nat), 'native +', len(der), 'derived; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
