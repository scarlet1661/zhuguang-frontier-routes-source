# ART-COMBAT-06 E325-01 (Claude): freezes the tool patch into staging-e325 - source-e325/ (dp_sim.py with the repaired shared-hit check,
# dp_e325_guard.py), e325-01-check.json, README, reuse.json pointing at the frozen staging-p0 by SHA (all images and data reused; the
# patched simulator reproduces staging-p0/data/sim.json exactly) and SHA256SUMS - then verifies. Never touches staging-p0.
# Usage: python dp_e325_package.py <package dir>
import sys, os, json, shutil, hashlib, time
K = sys.argv[1]; SRC = os.path.join(K, 'source-e325'); W = os.path.join(K, 'work-e325'); PKG = os.path.join(K, 'staging-e325'); P0 = os.path.join(K, 'staging-p0')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CHK = json.load(open(os.path.join(W, 'e325-01-check.json'), encoding='utf-8')); assert CHK['passed'], CHK['run']
p0sums = sha(os.path.join(P0, 'SHA256SUMS.txt')); assert p0sums == '2bf3ff566cd0cba0b22a96a83e1b068a7a63e57e6b4977b3c2dd64ff2b05f58b', 'staging-p0 moved'
p0 = dict(l.split('  ', 1)[::-1] for l in open(os.path.join(P0, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines())
reuse = {'staging-p0 SHA256SUMS': p0sums, 'reused': {rel: h for rel, h in p0.items() if not rel.startswith('source/')},
         'note': 'images, sample, data and checks of staging-p0 are unchanged; source-e325/dp_sim.py reproduces data/sim.json byte-equal in content (e325-01-check.json)'}
json.dump(reuse, open(os.path.join(W, 'reuse.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
c = CHK['counterexamples']
readme = '\n'.join(['# ART-COMBAT-06 · E325-01 共享命中检查补丁（staging-e325）', '',
    'MAIN325 回执 E325-01：`dp_sim.py` 第 280 行的共享命中断言以 `or True` 结尾，恒真。本补丁只改工具，画面、样板和数据沿用冻结的 staging-p0（`reuse.json` 按 SHA 列出）。', '',
    '## 改动', '',
    '- `source-e325/dp_sim.py`：新增 `first_hit()`（取分支日志里第一次命中的时刻、结果、受击部位和命中后左推值）与 `shared_hit_mismatches()`（逐分支与 A 比较这四项，缺失或不同即报出分支与字段）；原第 280 行改为 `bad = shared_hit_mismatches(S); assert not bad, bad`。',
    '- `source-e325/dp_e325_guard.py`：重跑补丁后的模拟、原六分支检查、三个反例。', '- 未改其他源文件；冻结源里没用到的 `dp_sheets.py`（ART-COMBAT-05 的旧副本）不再带入。', '',
    '## 核对（`e325-01-check.json`，%d 项全过）' % CHK['checks'], '',
    '- 补丁后的 `dp_sim.py` 重跑结果与 staging-p0 `data/sim.json` 完全相同（summary、全部采样、阈值）。',
    '- 原六分支 A / D / M / N / P / T：第一次命中均为 6.28 秒、`PortDrive`、左推 0.3884，全部通过。',
    '- 反例（只改 N 分支）：命中时刻 +1 秒 → 报 `N t`；受击部位改 `StarboardDrive` → 报 `N plate`；命中后左推改 0.99 → 报 `N port`。三个都被拒绝；旧断言对三个都放行。', ''])
open(os.path.join(W, 'README-e325.md'), 'w', encoding='utf-8', newline='\n').write(readme)
files = {'README.md': os.path.join(W, 'README-e325.md'), 'e325-01-check.json': os.path.join(W, 'e325-01-check.json'), 'reuse.json': os.path.join(W, 'reuse.json')}
for n in sorted(os.listdir(SRC)):
    if os.path.isfile(os.path.join(SRC, n)) and not n.endswith('.pyc'): files['source-e325/' + n] = os.path.join(SRC, n)
assert not os.path.exists(PKG), 'staging-e325 exists'
tmp = PKG + '.partial'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for rel, src in files.items():
    dst = os.path.join(tmp, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(tmp, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(tmp, *r.split('/'))), r) for r in sorted(files)))
for i in range(6):
    try: os.rename(tmp, PKG); break
    except OSError: time.sleep(3)
for line in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines():
    h, rel = line.split('  ', 1); assert sha(os.path.join(PKG, *rel.split('/'))) == h, rel
print('PACKAGE', PKG, 'files', len(files) + 1, 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
