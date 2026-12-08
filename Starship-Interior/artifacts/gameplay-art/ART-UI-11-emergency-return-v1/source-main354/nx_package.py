# ART-UI-11 MAIN354 (Claude): freezes work-main354 into staging-main354 (refuses to overwrite). Checks first: the ArtRequests top section is
# still MAIN353, the copy rules file is present, every earlier package is unchanged, all checks passed, the entry references only shipped
# images or staging-main353's lg-m / mw-sold by path. Usage: python nx_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main354'), os.path.join(K, 'work-main354'), os.path.join(K, 'staging-main354')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); RULES = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', '文案评审', '玩家界面文案必读.md')
top = [l for l in open(AR, encoding='utf-8').read().splitlines() if l.startswith('## ')][0]
assert top.startswith('## MAIN353'), top
assert sha(RULES).startswith('9b9e7d27'), 'copy rules changed'
FROZEN = {'staging-main348': 'f338567d68226ed9ae43d2bcc99264c197724cca0ed84828dbd3d917040fc449', 'staging-main348r1': 'cac9c2532833281500c29f96566296082a8bd0675920c7d9c7c0c96455755767',
          'staging-main348r2': '4f95c068ed8d77bb51386d81e0a9a4dc6afd31637e1143935c5059c0560b4b0a', 'staging-main349': 'addbf370271242089311714d1c5b31b1104fcc9b9a1c922104d820d97c4faa8c',
          'staging-main349r1': 'a42f0fed8c62d905fb08d83b7577d7152abab4888937833953040f5a38aeedaf', 'staging-main350': '8239cbb37ca419962124201a1ee61482e2c250aad2e7dea37158d226e622e2d2',
          'staging-main352': 'effa30d5eef871c319e8c0db0781059ce1ea3c3fd744b755be663fa95a7c3235', 'staging-main353': 'b17360a7d1d37e15f61f59831f18f7a538bc8a8e37262a724007a00499171e88'}
sums = {}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l); sums[(pkg, l[66:])] = l[:64]
chk = json.load(open(os.path.join(W, 'nx-check.json'), encoding='utf-8')); shots = json.load(open(os.path.join(W, 'shots-nx', 'nx-shots.json'), encoding='utf-8'))
assert chk['passed'] and shots['passed'] and not shots['pageErrors'], 'checks failed'
assert not os.path.exists(OUT), 'staging-main354 exists (frozen)'
html = open(os.path.join(W, 'next-order.html'), encoding='utf-8').read(); refs = sorted(set(re.findall(r'(?:\.\./staging-main353/)?player/[\w\-]+\.png', html)))
PLAYER = sorted(f for f in os.listdir(os.path.join(W, 'player')) if f.endswith('.png'))
own = [x for x in refs if not x.startswith('../')]; reuse = [x for x in refs if x.startswith('../')]
assert own == ['player/' + f for f in PLAYER], (own, PLAYER)
assert reuse == sorted('../staging-main353/player/%s-%s.png' % (k, t) for k in ('lg-m', 'mw-sold') for t in ('1080', '720')), reuse
REUSE = {x: sums[('staging-main353', x[len('../staging-main353/'):])] for x in reuse}
FIX = {t: 'Starship-Unreal-Lab/Automation/Evidence/Meadow353/shipping/%s/post-sale-test-fixture.json' % t for t in ('720', '1080')}
FIXSHA = {t: sha(os.path.join(ROOT, p)) for t, p in FIX.items()}
for d_ in ('player', 'data', 'source-main354'): os.makedirs(os.path.join(OUT, d_))
for f in PLAYER: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in ('next-order.json', 'next-order-states.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'nx-check.json'), os.path.join(OUT, 'data', 'nx-check.json')); shutil.copy2(os.path.join(W, 'shots-nx', 'nx-shots.json'), os.path.join(OUT, 'data', 'nx-shots.json'))
for f in ('nx_build.py', 'nx_html.py', 'nx.template.html', 'nx_shots.js', 'nx_sheets.py', 'nx_package.py', 'ps1_build.py', 'fitkit.py', 'yr_build.py'):
    shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main354', f))
for f in ('next-order.html', 'next-order-fields.md', 'm354-01-清仓后接下一单.png'): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
B = json.load(open(os.path.join(W, 'data', 'next-order.json'), encoding='utf-8'))
json.dump({'artRequestsTop': top, 'artRequests': sha(AR), 'copyRules': sha(RULES), 'captures': B['captures'],
           'startState': {'fixture': FIX, 'fixtureSha256': FIXSHA, 'stage': 'available', 'dock': 'meadow', 'cycle': 8, 'credits': 3961, 'hold': '0 U',
                          'meadowReturn': {'destination': 'haven（启明港，目录固定）', 'cold': False, 'catalogUnits': 8, 'foodStock': 24, 'frontier': 'recovered'}},
           'blank': ['货量', '等级标记', '航线风险', '风险说明行', '报酬', '服务费', '净收入上限', '列表货量 / 上限'],
           'reusedFrames': REUSE, 'ledgerFixes': '无：staging-main353 尚无验收回执', 'frozenVerified': FROZEN,
           'checks': {'build': chk['checks'], 'shots': shots['checks']}}, open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN354 · 麦穗清仓后接下一单（F2 委托页，候选）\n\n'
    '- `next-order.html`：可点入口。账本 → 委托 → 接取委托 → 已接单；账本和成交页按路径复用 `../staging-main353/player/lg-m-*`、`mw-sold-*`。\n'
    '- `player/nx-orders-720.png`、`nx-orders-1080.png`：麦穗委托页（本港委托，合作社收成回运 → 启明港），运行时报价的数值留空，无标注。\n'
    '- `next-order-fields.md`：数据出处、字段表、待实拍回填清单和开发日志。\n'
    '- `m354-01-清仓后接下一单.png`：对照板。\n'
    '- `data/`：出帧 %d 项、浏览器 %d 项全过。\n'
    '- `source-main354/`：可复现脚本。\n' % (chk['checks'], shots['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files), 'files; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
