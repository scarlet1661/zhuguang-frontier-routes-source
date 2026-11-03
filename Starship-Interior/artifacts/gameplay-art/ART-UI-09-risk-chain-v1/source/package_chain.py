# ART-UI-09-RISK-CHAIN (Claude): freezes staging-p0 from work/ - the sample with its eleven 720p frames, the three player images, the two
# review sheets, chain.json, the checks, the field mapping chain-fields.md (written here from chain.json) and SHA256SUMS.txt - and verifies
# it. Refuses to freeze when a reused package, the run's files or any engine source has changed since chain_prep.py ran.
# Usage: python package_chain.py <ART-UI-09-risk-chain-v1 dir> <游戏 root>
import sys, os, re, json, glob, shutil, hashlib, time
K, ROOT = sys.argv[1:3]; W = os.path.join(K, 'work'); PKG = os.path.join(K, 'staging-p0')
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab')
if os.path.exists(PKG):
    sys.exit('staging-p0 already exists: a frozen package is never rewritten; open a new revision directory')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
lab = lambda rel: os.path.join(LAB, *rel.split('/'))
check = json.load(open(os.path.join(W, 'shots', 'chain-check.json'), encoding='utf-8'))
assert check['passed'] and not check['pageErrors'] and all(check['run'].values()), 'chain check did not pass'
D = json.load(open(os.path.join(W, 'chain.json'), encoding='utf-8'))
moved = [rel for rel, h in D['sourceSha256'].items() if sha(lab(rel)) != h]
moved += [r for r, h in ((D['start'], D['startSha256']), (D['offerShot'], D['offerShotSha256']), (D['approach'], D['approachSha256'])) if sha(lab(r)) != h]
moved += [k for k, v in D['packages'].items() if sha(os.path.join(ROOT, *v['dir'].split('/'), 'SHA256SUMS.txt')) != v['sums']]
if moved:
    sys.exit('sources changed since chain_prep.py: %s - run the whole pipeline again' % moved)
sl = lambda *ks: '、'.join('`%s:%d`' % (D['source'][k][0].split('/')[-1], D['source'][k][1]) for k in ks)
fmt = lambda n: '{:,}'.format(n)
P, Lg, Pk = D['precision'], D['ledger'], D['packages']
pk = lambda k: '`%s`（SHA256SUMS `%s…`）' % (Pk[k]['dir'], Pk[k]['sums'][:8])
L = ['# 字段映射 · 签约风险 → 遇敌脱离 → 交货账本（短链）', '',
     '本文件由 `source/package_chain.py` 按 `chain.json` 写出。取数见 `source/chain_prep.py`，样板见 `risk-chain-sample.html`。', '',
     '## 这一趟：MAIN317 实机运行', '',
     '- 运行：`Starship-Unreal-Lab/%s/`。' % D['run'],
     '- 开局存档：`Starship-Unreal-Lab/%s`（SHA-256 `%s`）。启明港，余额 %s CR，货舱空，航线启明港 → 远望站。这是自动化夹具，不是个人存档。' % (D['start'], D['startSha256'], fmt(D['credits'])),
     '- 委托：精密仪器转运，%s，申报货值 %s CR，风险津贴 %s CR，截击概率 %d%%，报酬 %s CR，净收入上限 %s CR。签约时锁定，交货时结算一次（实收 %s CR，余额 %s → %s CR）。' % (
         P['grade'], fmt(P['declared']), fmt(P['premium']), P['chance'], fmt(P['gross']), fmt(P['net']), fmt(Lg['receipt']['net']), fmt(Lg['before']['credits']), fmt(Lg['after']['credits'])),
     '- 遭遇在远望站进近航段（%s）。脱离结束由玩家按 C 恢复航路（%s）。' % (sl('contactBoundary'), sl('playerResumes')), '',
     '## 三段从哪来', '',
     '| 段 | 帧 | 来源 | 状态 |', '|---|---|---|---|',
     '| ① 签约风险 | c01 选中精密仪器、c02 已接单 | 新截图。画法同 %s；数据为开局存档加报价规则（%s） | 委托页的等级、风险来源、津贴行是建议，数据已在引擎 |' % (pk('route-risk'), sl('offerOrigin', 'offerQuote', 'offerPremium', 'tier', 'pct', 'premiumChance')),
     '| ② 进近 | c03 | 实拍 `Starship-Unreal-Lab/%s`（SHA-256 `%s…`），远望站轨道进近 | 现装 |' % (D['approach'], D['approachSha256'][:16]),
     '| ② 遇敌脱离 | c04–c08 | %s 的五帧，逐像素相同 | 遭遇提示是作者提案（见下文与实机的差别） |' % pk('first-interception-p0r1'),
     '| ③ 交货账本 | c09–c11 | 画法与数据同 %s，三帧与它的 d0 / d1 / d2 逐像素相同 | 账本现装；结算单「含风险津贴」一行是建议 |' % pk('risk-ledger'), '',
     '启明港委托页的 12 行（名称、货量、净收入上限、Ⅱ / Ⅲ 标记）与实机这一趟的委托页截图 `%s`（SHA-256 `%s…`）逐行一致。样板按 route-risk p0 的画法：可接的 8 行带等级，其他港口才能接的 4 行折叠。' % (D['offerShot'].split('/')[-1], D['offerShotSha256'][:16]), '',
     '## 每一步的输入', '',
     '| 步 | 玩家做什么 | 画面 |', '|---|---|---|',
     '| 1 | 在委托列表点「精密仪器转运」 | c01：风险来源「%s」、截击概率 %d%%、报酬 %s CR、含风险津贴 %s CR |' % (P['reason'], P['chance'], fmt(P['gross']), fmt(P['premium'])),
     '| 2 | 回车或点「接取委托」 | c02：已接单，按钮换成「一键装货」 |',
     '| 3 | 回车或点「一键装货」 | 装货队列与按 C 启航略过，直接到 c03 远望站进近 |',
     '| 4 | 卡外「下一时刻」 | c04：发现来船。此时按 C 无效 |',
     '| 5 | 点「脱离」热区，或 Tab 再回车 | c05：脱离中。卡外「存档退出再进入」后仍是这一刻，同一次截击，不重抽 |',
     '| 6 | 卡外「下一时刻」两次 | c06 已脱离 → c07 追尾视角，等玩家按 C |',
     '| 7 | 按 C | c08：导航接管，正常航行 |',
     '| 8 | 卡外「下一时刻」 | c09：到达远望站，账本还没有这一单，余额 %s CR |' % fmt(Lg['before']['credits']),
     '| 9 | 卡外「航行台：交付并卸货」 | c10：最近结算，委托净收 %s CR，余额 %s CR；再按一次被拒 |' % (fmt(Lg['receipt']['net']), fmt(Lg['after']['credits'])),
     '| 10 | 展开结算单和历史流水 | c11：报酬 %s CR，其下含风险津贴 %s CR；%s 流水一行 |' % (fmt(Lg['receipt']['gross']), fmt(P['premium']), Lg['receipt']['id']), '',
     '短链只走这一趟：接取其他委托在侧栏说明后不动；「自卫」在侧栏说明后不动（契约：自卫另设里程碑，%s）。' % sl('selfDefenceLater'),
     '卡外按钮代替的是卡里不重画的步骤：装货队列与 C 启航、模拟时间、航行台交付并卸货、读档。', '',
     '## 与实机的差别', '',
     '实机这一趟（MAIN317 r3）已经画出了现装的遭遇提示。按 MAIN317「首次拦截 P0r1 先复用」，短链仍用 p0r1 的五帧。差别如下，对照见 `chain-02-实拍对照.png`。', '',
     '- **船的状态**：实机遇敌时船停下，航行台写「手动待命 0 m/s」，脱离中「手动 120 m/s」。p0r1 的底图取自 MAIN314 的进近实拍，航行台仍写「轨道进近」「导航接管」。',
     '- **提示位置**：实机在航行台上方一个框里写「敌对目标　截击艇」，下面只有「脱离」；脱离中写「脱离中 33%」；解除后写「已脱离截击艇」和「导航接管 C」。p0r1 用顶部威胁条、目标框和意图坞。',
     '- **自卫**：实机只有「脱离」，与契约一致。p0r1 的意图坞有「自卫」位。',
     '- **截击艇**：实机这几帧看不到截击艇，也没有目标框。p0r1 按 12 m 实际尺寸画了截击艇和目标框。', '',
     '## 给 Codex 的接口与观察', '',
     '1. 实机遇敌时，航行台仍写「C 接管」，但导航不能越过威胁（%s）。同一时刻两个提示互相矛盾：建议在「已脱离」之前不显示「C 接管」，脱离后由框里的「导航接管 C」一处说。' % sl('noOverride'),
     '2. 实机解除后的追尾画面里，读档通知「已载入 · 手动驾驶 · 远望站」与「已脱离截击艇」框同时出现。建议遭遇框在场时不弹载入通知；若保留，改成整句。',
     '3. 如果希望短链与实机完全对上，可以另出 p0r2：在 r3 的遇敌、脱离中、解除三张实拍上按 p0r1 的规则重画（停船读数、只有脱离、每刻一个主提示）。本包不改 p0r1。',
     '4. 委托页与账本页的建议分别见 route-risk staging-p0 和 risk-ledger staging-p0 的字段映射，这里不重复。', '']
open(os.path.join(W, 'chain-fields.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
readme = open(os.path.join(W, 'README-package.md'), encoding='utf-8').read()
assert readme.count('@CHECKS@') == 1; readme = readme.replace('@CHECKS@', str(check['checks']))
files = {'risk-chain-sample.html': os.path.join(W, 'risk-chain-sample.html'), 'chain-fields.md': os.path.join(W, 'chain-fields.md'), 'chain.json': os.path.join(W, 'chain.json'),
         'chain-check.json': os.path.join(W, 'shots', 'chain-check.json'), 'chain-01-一趟.png': os.path.join(W, 'chain-01-一趟.png'), 'chain-02-实拍对照.png': os.path.join(W, 'chain-02-实拍对照.png')}
for sub in ('player', 'frames'):
    for p in glob.glob(os.path.join(W, sub, '*.png')):
        files['%s/%s' % (sub, os.path.basename(p))] = p
assert sum(k.startswith('player/') for k in files) == 3 and sum(k.startswith('frames/') for k in files) == 11
assert all(sha(os.path.join(W, *f['file'].split('/'))) == f['sha256'] for f in D['flight'])
tmp = PKG + '.partial'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for rel, src in files.items():
    dst = os.path.join(tmp, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(tmp, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); files['README.md'] = None
open(os.path.join(tmp, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(tmp, *rel.split('/'))), rel) for rel in sorted(files)))
for i in range(6):   # the rename once hit WinError 5 (ART-UI-04 P1); retry a few seconds later
    try: os.rename(tmp, PKG); break
    except PermissionError:
        if i == 5: raise
        time.sleep(3)
entries = {}
for line in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines():
    m = re.fullmatch(r'([0-9a-fA-F]{64})\s+\*?(.+)', line); assert m, line; entries[m[2]] = m[1]
actual = {os.path.relpath(os.path.join(a, n), PKG).replace('\\', '/') for a, _, ns in os.walk(PKG) for n in ns}
assert actual == set(entries) | {'SHA256SUMS.txt'}, actual ^ (set(entries) | {'SHA256SUMS.txt'})
assert all(sha(os.path.join(PKG, *n.split('/'))) == d for n, d in entries.items())
size = sum(os.path.getsize(os.path.join(PKG, *n.split('/'))) for n in entries)
print('PACKAGE', PKG, 'files', len(entries) + 1, '%.1f MB' % (size / 1e6), 'checks', check['checks'], 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
for n in sorted(entries):
    if n.startswith('player/'):
        print('PLAYER', n, entries[n])
