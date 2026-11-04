# ART-UI-11 MAIN348 r2 (Claude, MAIN349 E349-01): freezes work-main348r2 into staging-main348r2 (refuses to overwrite). Sample logic only; the
# frames are loaded from staging-main348 / staging-main348r1 and checked against their SHA256SUMS. Usage: python pf_r2_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main348r2'), os.path.join(K, 'work-main348r2'), os.path.join(K, 'staging-main348r2')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md')
top = [l for l in open(AR, encoding='utf-8').read().splitlines() if l.startswith('## ')][0]
assert top.startswith('## MAIN349'), top
FROZEN = {'staging-main348': 'f338567d68226ed9ae43d2bcc99264c197724cca0ed84828dbd3d917040fc449', 'staging-main348r1': 'cac9c2532833281500c29f96566296082a8bd0675920c7d9c7c0c96455755767'}
SUMS = {}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines():
        assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l); SUMS['../%s/%s' % (pkg, l[66:])] = l[:64]
shots = json.load(open(os.path.join(W, 'shots-pf', 'pf-shots.json'), encoding='utf-8')); probe = json.load(open(os.path.join(W, 'data', 'codex-probe-replay.json'), encoding='utf-8'))
assert shots['passed'] and not shots['pageErrors'] and all(shots['run'].get('E349-01:%s:%d' % (k, r)) for k in ('sell', 'collect', 'cancelStillWorks') for r in (720, 1080))
assert all(s['ops'] == 1 for row in probe for s in row['states']) and all(not row['states'][2]['buttons'] for row in probe) and len(probe) == 4
assert not os.path.exists(OUT), 'staging-main348r2 exists (frozen)'
html = open(os.path.join(W, 'parts-flow-sample.html'), encoding='utf-8').read(); refs = sorted(set(re.findall(r'"(\.\./staging-main348(?:r1)?/player/[\w\-]+\.png)"', html)))
assert len(refs) == 8 and all(SUMS[r] == sha(os.path.normpath(os.path.join(OUT, r))) for r in refs), refs
os.makedirs(os.path.join(OUT, 'data')); os.makedirs(os.path.join(OUT, 'source-main348r2'))
shutil.copy2(os.path.join(W, 'parts-flow-sample.html'), OUT); shutil.copy2(os.path.join(W, 'return-fix-fields.md'), OUT)
for f in ('parts-flow-states.json', 'codex-probe-replay.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'shots-pf', 'pf-shots.json'), os.path.join(OUT, 'data', 'pf-shots.json'))
for f in ('pf.template.html', 'pf_html.py', 'pf_shots.js', 'pf_r2_package.py'): shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main348r2', f))
json.dump({'artRequestsTop': top, 'repair': 'E349-01 (ArtContracts/ART-UI-11-parts-flow-main349-review.json)', 'frames': {r: SUMS[r] for r in refs}, 'frozenVerified': FROZEN,
           'checks': shots['checks'], 'codexProbe': 'Automation/Evidence/Parts349/probe-committed.js replayed: ops 1 after Enter, Esc, Enter at both tiers'},
          open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN348 r2 · E349-01 领取 / 成交后回看\n\n'
    '- `parts-flow-sample.html`：领取、成交各提交一次；Esc 回看按实际工单与持货显示（无「领取成品」/「确认卖出 4 U」），再按或按住 Enter 不增加提交；未成交的报价仍可取消。\n'
    '- 画面按 SHA 引用 staging-main348 与 staging-main348r1。说明 `return-fix-fields.md`；检查 `data/pf-shots.json`（%d 项）与 Codex 复现脚本回放 `data/codex-probe-replay.json`。\n' % shots['checks'])
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files), 'files; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
