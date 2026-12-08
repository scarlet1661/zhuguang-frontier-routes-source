"""Record MAIN364 evidence without touching author packages or player profiles."""
import hashlib
import json
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
E = LAB / 'Automation/Evidence/Drive364'
OUT = E / 'normal'


def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, data):
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    plan = read(OUT / 'plan.json')
    digest = plan['normalExecutableSHA']
    installed = read(OUT / 'installed.json')
    desktop = read(E / 'desktop-installation.json')
    visual = read(OUT / 'visual-review.json')
    assert installed['installed'] and installed['version'] == 364
    assert desktop['executableSha256'] == digest == sha(Path(desktop['executable']))
    assert visual['passed'] and visual['sha256'] == digest
    modes = ('crewdrive720', 'crewdrive1080', 'flow', 'flight720', 'flight1080')
    runs = {mode: read(OUT / (mode + '.json')) for mode in modes}
    assert all(r['passed'] and r['pid'] is None and r['sha256'] == digest for r in runs.values())
    originals = []
    crew = {}
    for mode in modes[:2]:
        r = runs[mode]
        phase = read(Path(r['output']) / 'phase-80.json')
        m = phase['presentationMetrics']
        crew[mode] = {'source': str(Path(r['output']) / 'phase-80.json'),
                      'resolution': r.get('resolution'), 'ledger': m['ledger'],
                      'shipDrive': m['finalState']['ship_drive'],
                      'crew': m['finalState']['engineer'],
                      'repairPath': 'robot completes' if mode.endswith('720') else 'player takes over robot repair'}
        for sample in m['samples']:
            p = Path(r['output']) / sample['file']
            originals.append({'mode': mode, 'file': p.name, 'path': str(p), 'sha256': sha(p),
                              'source': 'MAIN364 ordinary Shipping, RenderOffScreen',
                              'scenario': crew[mode]['repairPath'], 'snapshot': sample})
    assert len(originals) == 30
    original_path = E / 'main364-originals-for-claude.json'
    write(original_path, {'task': 'MAIN364', 'version': 364, 'executableSha256': digest,
                          'images': originals, 'unchangedRawCaptures': True,
                          'limits': 'Synthetic independent campaigns; the two resolutions exercise different repair branches.'})
    native = E / 'native/20261105-171522-779419'
    journey, reopen = read(native / 'journey.json'), read(native / 'reopen.json')
    assert journey['passed'] and reopen['passed']
    paths = {}
    for key, m in journey['metrics'].items():
        paths[key] = {name: m[name] for name in ('summary', 'shipDrive', 'crew', 'kitPurchases', 'kitInstalls', 'contractReceipts')}
    values_path = E / 'main364-values-for-claude.json'
    write(values_path, {'task': 'MAIN364', 'nativeSource': str(native), 'branches': paths,
                        'shipping': crew,
                        'rules': ['crewCost reads only crew_reserve cash debit; crew_paid is not a second expense',
                                  'player-only branch: 2536 balance / 1526 realized; crew branch: 2456 / 1446',
                                  'same original mine_food BR-001 contract survives repair stopover; do not mix with old BR-004 receipts',
                                  'one kit costs 91 in this test market; no fixed-price UI',
                                  'temporary patch retains damage; shipyard remains inspection/quote preview only'],
                        'authorPackagePendingReview': 'staging-main363 / 7ccbf2bf5c457e792c101ba7a1a21dafc640469fc0bf35340c6d78c8d202abd0'})
    cleanup = sum(r.get('duplicateScreenshotBytesRemoved', 0) for r in runs.values())
    cleanup += read(E / 'cleanup-result.json')['removedBytes']
    receipt_path = LAB / 'Docs/ArtContracts/ART-UI-11-drive-main364-review.json'
    receipt = {
        'task': 'MAIN364', 'status': 'implemented, verified and desktop installed',
        'fix': {'problem': 'Ledger omitted crew reserve debit from realized earnings and cost rows',
                'change': 'Deduct crew_reserve once, expose conditional crew cost row; crew_paid does not double-charge',
                'moneyRulesChanged': False, 'saveSchemaChanged': False},
        'version': 364, 'executableSha256': digest,
        'native': {'journey': str(native / 'journey.json'), 'checks': len(journey['checks']),
                   'separateProcessReopen': str(native / 'reopen.json'), 'reopenChecks': len(reopen['checks']),
                   'failureCovered': 'Delivery disk write rejection leaves balance/freight/ledger/disk unchanged; reopen and retry once'},
        'shippingReceipts': {k: str(OUT / (k + '.json')) for k in modes},
        'visualReview': str(OUT / 'visual-review.json'), 'reviewedImages': len(visual['images']),
        'currentCodeStability': str(E / 'stability-current.json'),
        'installedEditorBaselineOnly': str(E / 'client-integration-installed333.json'),
        'baseline362Evidence': {'directory': str(E / 'shipping'),
                               'coverage': 'Existing ordinary 362 supply write-failure/retry, actual high-risk impact/reopen, and repair seeds',
                               'not364VisualEvidence': True},
        'receiptCorrection': str(Path(runs['crewdrive720']['output']) / 'status-before-receipt-correction.json'),
        'receiptCorrectionReason': '720 run completed; collector omitted two new frame names. Retained original stop record and independently checked 15 frames, phase result and process/security exit before adoption.',
        'installed': str(OUT / 'installed.json'), 'desktop': str(E / 'desktop-installation.json'),
        'programFilesChecked': installed['files'], 'programFilesReplaced': installed['replaced'],
        'entry': desktop['links'][0]['path'], 'shortcutChanged': desktop['shortcutChanged'],
        'versions': {'desktop': 364, 'localPlayable': 364, 'editorDLL': 333, 'distributionZip': 300},
        'authorOriginals': {'path': str(original_path), 'sha256': sha(original_path), 'count': 30},
        'authorValues': {'path': str(values_path), 'sha256': sha(values_path)},
        'authorBlockers': [], 'author363Review': 'pending; new delivery noticed in shared log, not falsely counted as accepted',
        'cleanupCurrent364Bytes': cleanup,
        'protection': {'personalSaveAccessed': False, 'unityChanged': False, 'authorPackagesChanged': False,
                       'osInput': False, 'nativeWindows': 0, 'windowsElevationRequested': False,
                       'testsCompleted': True},
        'limits': ['Shipping routes are accelerated audit execution with controlled observers, not manual piloting usability acceptance',
                   'The actual high-risk-hit case and the damaged-return seeds are separate test cases',
                   'Shipyard permanent repair and prices remain unavailable as requested',
                   'Editor loaded DLL and distributable ZIP were not updated']}
    write(receipt_path, receipt)
    block = f'''## MAIN364 · 带伤运输闭环已验收，修复船员支出遗漏并更新桌面（Codex，2026-11-05）

现版复测发现真实问题：轮机员航程预留已扣80 CR，账本“已实现”却未扣这项成本。已按 crew_reserve 计入船员支出并扣减净收益，crew_paid 不重复计算；有支出才显示该行。不改扣款、工资、价格、存档格式、碰撞或作者资源。

独立档当前源码19项旅程检查及新进程2项读回通过：补件后保留原BR-001青禾至石脊食品合同，交付拒写不改钱货/账本/磁盘，重进后重试一次生效；重复交付与卸货归位不再付款。自修分支实收1617、抢修件91、净收益1526、余额2536；派人/接管分支另有工资80，净收益及现金净变动1446、余额2456。两分支均只购/装一件，右推进临修83.33%、破口和临修标记保留。

普通MAIN364（SHA {digest}）完成720p轮机员完工、1080p玩家接手后续运交付、同EXE跨进程货运及两档航行；产生30张抢修/结算原图，审阅13张当前客户端代表图。账本、历史流水、单位和金额无阻断裁切。运行是RenderOffScreen、加速航程与受控观察者，不称人工驾驶手感。原362的高危真实中弹/补给拒写证据分开记录，不冒充364画面。720首次外部采集漏列新增两图，保留旧失败回执，修采集清单后按完整阶段/15原图/安全退出证据收录，没有重复跑或降低门槛。

当前源码UI稳定性专项通过；VerifyClient75项来自已安装MAIN333 DLL，只作既有基线。桌面及本机可玩程序已更新MAIN364，32项白名单核对、替换7项，快捷方式和原UserDir参数/SHA均不变。编辑器DLL仍MAIN333，可分发ZIP仍MAIN300。船坞继续只检测/报价预览，不开放彻修。全部测试退出，无原生窗口、OS输入或Windows提权；个人档未枚举/读写/哈希，Unity和Claude包保持。当前364回收重复合成截图{cleanup / 1048576:.2f} MiB，唯一证据、失败记录、回退程序和热编译缓存保留。

回执：Docs/ArtContracts/ART-UI-11-drive-main364-review.json。新原图：Automation/Evidence/Drive364/main364-originals-for-claude.json（30张，SHA {sha(original_path)}）；分支金额：同目录main364-values-for-claude.json。baseline362旧索引仍保留独立身份。已看到Claude的staging-main363（7ccbf2bf…abd0）交付记录，待下一轮资源验收，不要求重复出原包。

**给Claude**　先读ArtRequests MAIN364、《玩家界面文案必读》和本轮回执。staging-main363保持冻结等待验收，不重复出包。先处理一项工程口径回填：有工资时账本列“船员支出”，扣一次；本轮派人档80 CR、已实现1446、余额2456，不把零现金的到岗结算再扣一次。随后继续主要任务，把已交的带伤运输会话中“轮机员到岗/玩家接管→临修→续运原交付地→交付结算/历史”补成完整分支；已有等价部分直接复用。按上述新索引的绝对路径和SHA替换关键图，不改原图数字。720是轮机员完工，1080是玩家接管，区别明确；自修档2536与派人档2456不能拼作同一结局。缺失机位留待工程，不能以旧图当新图；只补必要决定帧，不重渲整套或长片。船坞仍只预览，不新增价格/玩法；少字，成功只一次，失败保留状态。把小回填和完整分支合并到一个新目录，交路径、SHA和未完成项；不改Unreal、Unity、存档或任何冻结包。

'''
    for p in (LAB / 'Docs/ArtRequests.md', LAB.parent / 'Starship-Interior/docs/并行开发.md'):
        raw = p.read_bytes()
        begin = raw.index('## MAIN364 ·'.encode())
        end = raw.index('## MAIN363 ·'.encode(), begin)
        newline = '\r\n' if b'\r\n' in raw else '\n'
        replacement = block.replace('\n', newline).encode('utf-8')
        p.write_bytes(raw[:begin] + replacement + raw[end:])
        assert p.read_bytes().endswith(raw[end:])
    print(json.dumps({'receipt': str(receipt_path), 'originals': len(originals),
                      'cleanupMiB': round(cleanup / 1048576, 2), 'desktop': 364}, ensure_ascii=False))


if __name__ == '__main__':
    main()
