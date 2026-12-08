# ART-UI-11 MAIN347 r1 (Claude, MAIN348 E348-01): freezes work-main347r1 into staging-main347r1 (refuses to overwrite). Only the sample's
# return logic changes; the frames stay in staging-main347 (SHA checked against its SHA256SUMS) and the in-progress page is the installed
# MAIN348 r3 capture (SHA recorded). Usage: python qm_r1_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main347r1'), os.path.join(K, 'work-main347r1'), os.path.join(K, 'staging-main347r1')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md')
top = [l for l in open(AR, encoding='utf-8').read().splitlines() if l.startswith('## ')][0]
assert top.startswith('## MAIN348'), top
P347 = os.path.join(K, 'staging-main347'); SUMS = {}
assert sha(os.path.join(P347, 'SHA256SUMS.txt')) == '277017c99866d85b611d02af172a46ffd4eff8b93569d571348df33c41940195'
for l in open(os.path.join(P347, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): SUMS[l[66:]] = l[:64]; assert sha(os.path.join(P347, l[66:])) == l[:64], l
shots = json.load(open(os.path.join(W, 'shots-qm', 'qm-shots.json'), encoding='utf-8'))
assert shots['passed'] and not shots['pageErrors'] and shots['run'].get('E348-01:720') and shots['run'].get('E348-01:1080'), 'checks failed'
assert not os.path.exists(OUT), 'staging-main347r1 exists (frozen)'
html = open(os.path.join(W, 'next-business-sample.html'), encoding='utf-8').read(); refs = {}
for ref in sorted(set(re.findall(r'"(\.\./[^"]+\.png)"', html))):
    p = os.path.normpath(os.path.join(OUT, ref)); assert os.path.exists(p), ref
    if ref.startswith('../staging-main347/'): assert SUMS[ref[len('../staging-main347/'):]] == sha(p), ref
    refs[ref] = sha(p)
assert len(refs) == 10, refs
os.makedirs(os.path.join(OUT, 'data')); os.makedirs(os.path.join(OUT, 'source-main347r1'))
shutil.copy2(os.path.join(W, 'next-business-sample.html'), os.path.join(OUT, 'next-business-sample.html'))
shutil.copy2(os.path.join(W, 'data', 'next-business-states.json'), os.path.join(OUT, 'data', 'next-business-states.json'))
shutil.copy2(os.path.join(W, 'shots-qm', 'qm-shots.json'), os.path.join(OUT, 'data', 'qm-shots.json'))
for f in ('qm.template.html', 'qm_html.py', 'qm_shots.js', 'qm_r1_package.py'): shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main347r1', f))
json.dump({'artRequestsTop': top, 'repair': 'E348-01 (ArtContracts/ART-UI-11-next-business-main348-review.json)', 'frames': refs,
           'staging347': 'unchanged, SHA256SUMS 277017c9… verified file by file', 'checks': shots['checks']},
          open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN347 r1 · E348-01 可点样板回退修正\n\n'
    '- 只改 `next-business-sample.html` 的返回逻辑：买入与受理各提交一次；受理后 Esc 回到「委托加工 · 加工中」（现装 MAIN348 r3 实拍 ore-processing），'
    '持矿 0 U、工单保留，再按 Enter 不受理、操作数不变；买入后进交易显示已持货，不再重复同一报价。\n'
    '- 画面不重画：`../staging-main347/player/` 四帧按其 SHA256SUMS 核对后引用；加工中页引用 Evidence 实拍（`inputs.json` 记 SHA）。侧栏回填 MAIN348 实测金额。\n'
    '- `data/qm-shots.json`：两档浏览器检查 %d 项全过，含 `E348-01:720` / `E348-01:1080`。\n' % shots['checks'])
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files), 'files; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
