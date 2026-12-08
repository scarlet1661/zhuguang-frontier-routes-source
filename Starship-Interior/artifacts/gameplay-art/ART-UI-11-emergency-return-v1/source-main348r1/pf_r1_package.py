# ART-UI-11 MAIN348 r1 (Claude): freezes work-main348r1 into staging-main348r1 (refuses to overwrite): the corrected pf-sell pair, the sample
# that loads the other three frames from staging-main348 (SHA checked), checks and source. Usage: python pf_r1_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main348r1'), os.path.join(K, 'work-main348r1'), os.path.join(K, 'staging-main348r1')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); RULES = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', '文案评审', '玩家界面文案必读.md')
top = [l for l in open(AR, encoding='utf-8').read().splitlines() if l.startswith('## ')][0]
assert top.startswith('## MAIN348'), top
assert os.path.exists(RULES)
FROZEN = {'staging-main347': '277017c99866d85b611d02af172a46ffd4eff8b93569d571348df33c41940195', 'staging-main347r1': '20b70869358b95e878add382c68d9b05429297967be3b491c1edd759e47353e5',
          'staging-main348': 'f338567d68226ed9ae43d2bcc99264c197724cca0ed84828dbd3d917040fc449'}
S348 = {}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines():
        assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l)
        if pkg == 'staging-main348': S348[l[66:]] = l[:64]
chk = json.load(open(os.path.join(W, 'ps-check.json'), encoding='utf-8')); shots = json.load(open(os.path.join(W, 'shots-pf', 'pf-shots.json'), encoding='utf-8'))
assert chk['passed'] and shots['passed'] and not shots['pageErrors'], 'checks failed'
assert not os.path.exists(OUT), 'staging-main348r1 exists (frozen)'
html = open(os.path.join(W, 'parts-flow-sample.html'), encoding='utf-8').read(); refs = sorted(set(re.findall(r'"((?:\.\./staging-main348/)?player/[\w\-]+\.png)"', html)))
assert len(refs) == 8, refs
for ref in refs:
    if ref.startswith('../staging-main348/'): assert S348[ref[len('../staging-main348/'):]] == sha(os.path.normpath(os.path.join(OUT, ref))), ref
    else: assert ref in ('player/pf-sell-720.png', 'player/pf-sell-1080.png'), ref
os.makedirs(os.path.join(OUT, 'player')); os.makedirs(os.path.join(OUT, 'data')); os.makedirs(os.path.join(OUT, 'source-main348r1'))
for f in ('pf-sell-720.png', 'pf-sell-1080.png'): shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
shutil.copy2(os.path.join(W, 'data', 'sell-fix.json'), os.path.join(OUT, 'data', 'sell-fix.json')); shutil.copy2(os.path.join(W, 'data', 'parts-flow-states.json'), os.path.join(OUT, 'data', 'parts-flow-states.json'))
shutil.copy2(os.path.join(W, 'ps-check.json'), os.path.join(OUT, 'data', 'ps-check.json')); shutil.copy2(os.path.join(W, 'shots-pf', 'pf-shots.json'), os.path.join(OUT, 'data', 'pf-shots.json'))
for f in ('ps_fix.py', 'pf_html.py', 'pf.template.html', 'pf_shots.js', 'pf_r1_package.py', 'fitkit.py'): shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main348r1', f))
for f in ('parts-flow-sample.html', 'sell-fix-fields.md'): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
json.dump({'artRequestsTop': top, 'artRequests': sha(AR), 'copyRules': sha(RULES), 'frozenVerified': FROZEN,
           'reused': {r: sha(os.path.normpath(os.path.join(OUT, r))) for r in refs if r.startswith('../')}, 'checks': {'fix': chk['checks'], 'shots': shots['checks']}},
          open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN348 r1 · 选出售港：成本只写一次\n\n'
    '- `player/pf-sell-720.png`、`pf-sell-1080.png`：比较表末行「成本 808 CR · 直达估价，运费另计」→「直达估价，运费另计」，成本只留在本港报价「本批成本 808 CR」。其他像素与 staging-main348 相同。\n'
    '- `parts-flow-sample.html`：其余三帧按 SHA 引用 `../staging-main348/player/`。`sell-fix-fields.md`：理由、各帧显示的成本与价格、给 Codex 的口径。\n'
    '- E348-01 修正与主流程见 staging-main347r1、staging-main348（冻结，未改）。检查：修正 %d 项、截图 %d 项全过。\n' % (chk['checks'], shots['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files), 'files; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
