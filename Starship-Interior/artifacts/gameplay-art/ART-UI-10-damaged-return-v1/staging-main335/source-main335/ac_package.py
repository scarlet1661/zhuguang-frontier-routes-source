# ART-UI-10 MAIN335 (Claude): freezes staging-main335 - the E335-01..03 errata handoff for staging-main334 and the end-to-end
# 带伤返港至船坞 acceptance table that chains ART-UI-10 staging-p0 / staging-e325 (plus the staging-yardquote frames and Shipping
# captures). Everything lives in acceptance.json (hand-written); this script checks it, renders e335-handoff.md and dock-acceptance.md,
# records input SHA and freezes. No images: existing frames are cited by original path. Refuses if a check fails or staging-main335 exists.
# Checks: cited source lines still carry their token; errata ids match the receipt and each quoted "was" text is in staging-main334;
# every frame key resolves (package frames match their SHA256SUMS, captures exist); every used key is registered and vice versa; only
# known balances appear as CR figures (pending prices stay blank); the four ART-UI-10 packages it relies on are byte-intact.
# Usage: python ac_package.py <游戏 root> <package dir>
import sys, os, re, json, shutil, hashlib, time
ROOT, K = sys.argv[1:3]; SRC = os.path.join(K, 'source-main335'); W = os.path.join(K, 'work-main335'); PKG = os.path.join(K, 'staging-main335')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'; UI10 = 'Starship-Interior/artifacts/gameplay-art/ART-UI-10-damaged-return-v1/'
DOC = 'Starship-Unreal-Lab/Docs/'; RECEIPT = DOC + 'ArtContracts/ART-UI-10-dock-gaps-main335-review.json'
L = json.load(open(os.path.join(SRC, 'acceptance.json'), encoding='utf-8'))
run = {}
# 1. cited lines (receipt sources + facts the table leans on)
# Source files are being edited by engineering (WayfarerDriveDamage landed 18:37 and shifted lines), so each fact is pinned by a token that
# must occur exactly where it is searched; the line found at freeze time goes into inputs.json next to the file SHA.
P = RT + 'Private/'
CITES = [(P + 'WayfarerSession.cpp', 'bool FWayfarerSession::FreeFlight() const {return In(Stage(),{"available","settled"})'),
         (P + 'WayfarerSession.cpp', 'FWayfarerActionResult FWayfarerSession::Commit('), (P + 'WayfarerSession.cpp', 'return Failure(TEXT("保存失败，本次操作未生效。"));'),
         (P + 'WayfarerSession.cpp', 'FWayfarerActionResult FWayfarerSession::ChooseDestination('), (P + 'WayfarerSession.cpp', 'return Failure(TEXT("停靠后选择航线。"))'),
         (P + 'WayfarerSession.cpp', 'FWayfarerSession::Map FWayfarerSession::RepairKitQuote() const'), (P + 'WayfarerSession.cpp', 'Reject("随船抢修包已备齐")'),
         (P + 'WayfarerSession.cpp', '{"revision",A(E,"ledger").Num()}'), (P + 'WayfarerSession.cpp', 'FWayfarerActionResult FWayfarerSession::BuyRepairKit('),
         (P + 'WayfarerSession.cpp', 'return Failure(TEXT("报价已变化"));'), (P + 'WayfarerSession.cpp', 'FWayfarerActionResult FWayfarerSession::MoveRepairKit('),
         (P + 'WayfarerFreightSecurity.cpp', 'bool ValidVoyage(const Map& D){'), (P + 'WayfarerFreightSecurity.cpp', 'Plan.Route.Destination!=S(Terms,"destination"))return false;'),
         (P + 'WayfarerEconomy.cpp', 'bool ApplyKitEntry(const Map& E,const Map& Entry)'), (P + 'WayfarerEconomy.cpp', 'if(Kind==TEXT("kit_buy")){'),
         (P + 'WayfarerEconomy.cpp', 'if((!Take&&Kind!=TEXT("kit_return"))'), (P + 'WayfarerEconomy.cpp', 'else if(Kind.StartsWith(TEXT("kit_"))){if(!ApplyKitEntry(Replay,Entry))return false;}'),
         (P + 'WayfarerViewTrade.cpp', 'else if(In(Kind,{"maintenance","kit_buy"}))Upkeep-=I(Row,"delta");'), (P + 'WayfarerViewTrade.cpp', 'else if(Kind==TEXT("kit_buy"))Line='),
         (P + 'WayfarerWorkbench298.inl', 'Row298(Mid,TEXT("备件柜")'), (P + 'WayfarerWorkbench298.inl', 'if(B(E,"kit_issued"))Line(Mid,TEXT("已领用 1 件"));'),
         (P + 'WayfarerWorkbench298.inl', 'TEXT("购买 1 件")'),
         (P + 'WayfarerInteraction.cpp', 'if(WFData::B(E,"kit_issued"))Consider(TEXT("kit_return"));'), (P + 'WayfarerInteraction.cpp', 'Consider(TEXT("kit_issue"));'),
         (RT + 'Public/WayfarerEngineer.h', 'Wage=80'), (P + 'WayfarerEngineer.cpp', '离港需预留轮机员工资80 CR'),
         (P + 'WayfarerDriveDamage.cpp', 'return Make({{"port_drive",Side()},{"starboard_drive",Side()}});'), (P + 'WayfarerDriveDamage.cpp', 'I(Risk,"tier")!=3'),
         (P + 'WayfarerDriveDamage.cpp', 'Centre of the exposed starboard shoulder'),
         (P + 'WayfarerFreightSecurity.cpp', 'const int Tier=1+FMath::Min(2,L.Exposure+ValuePoints);'), (P + 'WayfarerFreightSecurity.cpp', '{TEXT("haven"),TEXT("relay"),0}'),
         (DOC + '舰载武器与防护.md', '成功安装才消耗'), (DOC + '舰载武器与防护.md', '自备件抵扣材料行'), (DOC + '舰载武器与防护.md', '最近的安全港'),
         (DOC + '舰载武器与防护.md', '「就近返港」'), (DOC + '舰载武器与防护.md', '启明先提供一次彻修'), (DOC + '舰载武器与防护.md', '独立档验收底线')]
FOUND, bad = [], []
for r, t in CITES:
    lines = open(rp(r), encoding='utf-8').read().split('\n'); hits = [i + 1 for i, l in enumerate(lines) if t in l]
    (FOUND.append((r, hits[0], t)) if hits else bad.append((r, t)))
run['citedLines'] = not bad
# 2. errata vs receipt and staging-main334
R = json.load(open(rp(RECEIPT), encoding='utf-8'))
run['errataIdsMatchReceipt'] = [c['id'] for c in R['clarifications']] == [e['id'] for e in L['errata']] == ['E335-01', 'E335-02', 'E335-03']
GAPS = open(rp(UI10 + 'staging-main334/dock-gaps.md'), encoding='utf-8').read()
run['errataQuotesInMain334'] = all(part in GAPS for e in L['errata'] for part in e['was'].split('；'))
CASEIDS = [c['id'] for c in L['cases']]
run['errataCasesExist'] = all(any(ref.startswith(cid) for cid in CASEIDS) for e in L['errata'] for ref in e['cases'])
run['eachErratumCovered'] = all(any(e['id'] in c['covers'] for c in L['cases']) for e in L['errata'])
# 3. frames
SUMS = {}
for pkg in ('staging-p0', 'staging-e325', 'staging-main334', 'staging-yardquote'):
    lines = open(rp(UI10 + pkg + '/SHA256SUMS.txt'), encoding='utf-8').read().splitlines()
    SUMS[pkg] = dict(reversed(l.split('  ', 1)) for l in lines)
EXPECT = {'staging-p0': '1218a744408bc0323fe0bba5f0516ea19978f259733ba7862cccb88428e7fcb1', 'staging-e325': '6efd3add3f25d016be231b788e96168bf28ed17ef548db85a6e28b14fcfed67d',
          'staging-main334': '3ea3d9c3dd38e04fbcc31208743614bf3401c3910c95f48ba14d7bea379b1fda', 'staging-yardquote': '8c521b0f6b6d15a7888b99e12cf36ed397386e8dbe73aeac9631adc983b0f39d'}
run['frozenPackagesIntact'] = all(sha(rp(UI10 + p + '/SHA256SUMS.txt')) == h and all(sha(rp(UI10 + p + '/' + f)) == s for f, s in SUMS[p].items()) for p, h in EXPECT.items())
FRAMES = {}
for key, fr in L['frames'].items():
    if 'pkg' in fr:
        FRAMES[key] = [(UI10 + fr['pkg'] + '/' + f, SUMS[fr['pkg']][f]) for f in fr['files']]
    else:
        FRAMES[key] = [(c, sha(rp(c))) for c in fr['capture']]
used = [k for c in L['cases'] for k in c.get('initFrames', []) + [k for s in c['steps'] for k in s.get('frames', [])]]
run['framesResolve'] = all(k in FRAMES for k in used)
run['noUnusedFrames'] = set(used) == set(FRAMES)
# 4. structure and figures
run['caseShape'] = all(c['init'] and len(c['steps']) >= 3 and all(s['op'] and s['result'] for s in c['steps']) for c in L['cases'])
TEXT = json.dumps(L['cases'], ensure_ascii=False)
CR = sorted(set(re.findall(r'([\d,]+)\s*CR', TEXT)))
run['onlyKnownFigures'] = set(CR) <= {'80', '830', '2,233', '2,153', '2,983'}
run['pendingStayBlank'] = '＿' in TEXT and all(w not in TEXT for w in ('待定价', 'TBD'))
need = {'最近的安全港没有船坞': '例 1', '柜里没件，手里有件': '例 2', '港供件缺价': '例 3', '报价后另一侧新增损伤': '例 4', '写盘失败 → 重试 → 重进': '例 5'}
run['userFocusCovered'] = all(any(c['id'] == cid and c['title'] == t for c in L['cases']) for t, cid in need.items())
assert all(run.values()), ([k for k, v in run.items() if not v], bad)
# render
esc = lambda s: s.replace('|', '\\|')
fk = lambda keys: '　画面：' + '、'.join('`%s`' % k for k in keys) if keys else ''
md = ['# %s（ART-UI-10 · staging-main335）' % L['title'], '', L['basis'], ''] + ['- %s' % s for s in L['scope']] + [
      '', '## 观察项', '', '| 简写 | 玩家在哪看到 | 存档字段（供工程核对） |', '|---|---|---|'] + ['| %s | %s | %s |' % tuple(map(esc, r)) for r in L['legend']] + [
      '', '## 前提', ''] + ['- %s' % s for s in L['assumptions']] + ['', '## 用例', '']
for c in L['cases']:
    md += ['### %s · %s · %s' % (c['id'], c['title'], c['covers']), '', '**初始状态**', ''] + ['- %s' % s for s in c['init']]
    if c.get('initFrames'): md += ['- 画面：' + '、'.join('`%s`' % k for k in c['initFrames'])]
    md += ['', '| 步 | 玩家操作 | 可观察结果 |', '|---|---|---|']
    md += ['| %d | %s | %s |' % (i + 1, esc(s['op']), esc('<br>'.join(s['result'])) + fk(s.get('frames', []))) for i, s in enumerate(c['steps'])] + ['']
md += ['## 画面索引（原路径引用，不重画）', '', '| 简称 | 画面 | 原路径 | SHA256 |', '|---|---|---|---|']
for key, fr in L['frames'].items():
    md += ['| `%s` | %s | %s | %s |' % (key, fr['what'], '<br>'.join('`%s`' % p for p, _ in FRAMES[key]), '<br>'.join('`%s…`' % h[:16] for _, h in FRAMES[key]))]
md += ['', '`e325-a5p`、`e325-b4c` 是 staging-e325 可点样板里的状态，没有单张玩家图；在 `dr-sample.html` 里从起点点到该状态即可。完整 SHA256 见 `inputs.json`。', '',
       '## 待定（留空）', '', '、'.join(L['undecided']) + '。抢修包单价取停靠港补给页现价。', '', '## 工程验收备注（回执）', ''] + ['- %s' % s for s in L['engineeringNotes']]
ho = ['# MAIN335 回执勘误 E335-01～03 · 交接（ART-UI-10 · staging-main335）', '',
      '工程回执 `%s` 通过了 staging-main334 缺项清单，并在正式船坞接入前补了三处规则。以下逐条记下原写法与改后的规则，接入和验收按这里执行。' % RECEIPT,
      'staging-main334（SHA256SUMS `%s`）、staging-p0、staging-e325、staging-yardquote 保持冻结，未改任何文件。' % EXPECT['staging-main334'],
      '「依据」里的行号照回执原文。工程从 18:37 起在接正式伤情（新增 `WayfarerDriveDamage`），`WayfarerSession.cpp`、`WayfarerFreightSecurity.cpp` 行号已后移；冻结时按原文片段重新定位的行号见 `inputs.json`。', '']
for e in L['errata']:
    ho += ['## %s' % e['id'], '', '- **位置**：%s' % e['where'], '- **原写**：「%s」' % e['was'], '- **改为**：'] + ['  - %s' % s for s in e['now']] + [
           '- **对已交画面**：%s' % e['frames'], '- **依据**：%s' % '；'.join('`%s`' % s for s in e['source']), '- **验收见**：`dock-acceptance.md` %s' % '、'.join(e['cases']), '']
os.makedirs(W, exist_ok=True)
open(os.path.join(W, 'dock-acceptance.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
open(os.path.join(W, 'e335-handoff.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(ho))
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join([
    '# ART-UI-10 · MAIN335 勘误交接与船坞验收表（staging-main335）', '',
    '- `e335-handoff.md`：回执 E335-01～03 三处勘误，逐条写原写法、改后规则、对已交画面的影响与依据。staging-main334 等原包保持冻结。',
    '- `dock-acceptance.md`：带伤返港至船坞端到端验收表。主线 A（柜内件）、主线 B（港供件）串起 P0 与 E325，例 1–6 覆盖最近安全港无船坞、手中件、港供缺价、报价后另一侧新伤、写盘失败重试重进、余额不足。每例只列初始状态、玩家操作和可观察结果；已有画面按原路径引用，待定价格留空。',
    '- `acceptance.json`：两份文档的同一来源；`ac-check.json`；`inputs.json`（引用源码行、画面与原包的 SHA256）。', '', '没有改 Unreal、存档或任何冻结包；本包没有新图。']))
INPUTS = sorted({r for r, _ in CITES} | {RECEIPT, DOC + 'ArtRequests.md', DOC + '文案评审/玩家界面文案必读.md'} | {UI10 + p + '/SHA256SUMS.txt' for p in EXPECT} | {UI10 + 'staging-main334/dock-gaps.md'})
json.dump({'inputs': {r: sha(rp(r)) for r in INPUTS}, 'citedLines': [{'file': r, 'line': n, 'token': t} for r, n, t in FOUND],
           'frames': {k: [{'path': p, 'sha256': h} for p, h in v] for k, v in FRAMES.items()}, 'generator': 'ac_package.py'},
          open(os.path.join(W, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'checks': len(run), 'passed': all(run.values()), 'run': run, 'crFigures': CR, 'cases': CASEIDS, 'steps': sum(len(c['steps']) for c in L['cases']), 'framesUsed': len(set(used))},
          open(os.path.join(W, 'ac-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
files = {'README.md': os.path.join(W, 'README-package.md'), 'e335-handoff.md': os.path.join(W, 'e335-handoff.md'), 'dock-acceptance.md': os.path.join(W, 'dock-acceptance.md'),
         'acceptance.json': os.path.join(SRC, 'acceptance.json'), 'ac-check.json': os.path.join(W, 'ac-check.json'), 'inputs.json': os.path.join(W, 'inputs.json'),
         'source-main335/acceptance.json': os.path.join(SRC, 'acceptance.json'), 'source-main335/ac_package.py': os.path.join(SRC, 'ac_package.py')}
if '--dry' in sys.argv: print('DRY', run, CR); sys.exit(0)
assert not os.path.exists(PKG), 'staging-main335 exists'
tmp = PKG + '.partial'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for rel, src in files.items():
    dst = os.path.join(tmp, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(tmp, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(tmp, *r.split('/'))), r) for r in sorted(files)))
for i in range(6):
    try: os.rename(tmp, PKG); break
    except OSError: time.sleep(3)
for line in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines():
    hh, rel = line.split('  ', 1); assert sha(os.path.join(PKG, *rel.split('/'))) == hh, rel
print('PACKAGE', PKG, 'files', len(files) + 1, 'checks', len(run), 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
