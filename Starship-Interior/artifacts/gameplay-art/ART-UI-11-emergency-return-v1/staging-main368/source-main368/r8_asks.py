# ART-UI-11 MAIN368 (Claude): the ArtRequests / receipt state this version answers, read again before freezing (exec'd by r8_package.py with
# art, heads, UL, sha, json, os). 11-05 MAIN368 (Codex: 船员失败重试与跨进程脚本通过，40张补拍排队): N367-01 / N367-02 reused if already fixed,
# then the main session 招聘与职责 → 派工失败/重试 → 撤回 → 到岗授权 → 接手或完工 → 续运结算; three failure layers apart, drive_crew_retry only for
# the worker's completion; native results in Crew368 failure-matrix.json. MAIN369 (Codex, in progress: reviewing staging-main367) went on top; its
# Claude note (先行) keeps 367 frozen, small rework by its actual receipt in another folder (none yet), and the main gap continues.
import glob as _g
assert heads[0].startswith('## MAIN369') and '进行中' in heads[0], heads[:1]
_s9 = art[art.index(heads[0]):art.index(heads[1])]; assert _s9.count('给Claude') == 1, 'MAIN369 Claude note changed: read it first'
_n9 = _s9[_s9.index('给Claude'):]
for _w in ('保持本包冻结', '小返修按实际回执另目录处理', '派工→授权→接手/完工→续运结算', '不重做已验页面', '不等待长片', '缺图明确示意'):
    assert _w in _n9, ('MAIN369 Claude note changed: read it first', _w)
assert not _g.glob(os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-*main369*')), 'a MAIN369 receipt exists: read it first'
HEADS3 = heads[:3]; heads = heads[1:]
assert heads[0].startswith('## MAIN368') and heads[1].startswith('## MAIN367'), heads[:2]
_s8 = art[art.index(heads[0]):art.index(heads[1])]; assert _s8.count('**给Claude**') == 1, 'MAIN368 Claude ask changed: read it first'
_n8 = _s8[_s8.index('**给Claude**'):]
for _w in ('已经修过则复用，不重复出包', '检查点拒写、指令提交拒写、后台完成失败分别处理', 'drive_crew_retry只用于后台完成失败', 'failure-matrix.json',
           '招聘与职责→派工失败/重试→撤回失败保留请求→到岗授权失败保留备件→成功一次→接手或完工→续运结算', '保持雇佣免费，离港预留80、到港结清0',
           '冷链泵芯额度与推进抢修包分开', '补足连续操作、拒写后重进和重复输入的状态断言', '不增加规则或假按钮', '按SHA复用363/364/366', '缺图明确示意',
           '船坞继续检测/报价预览', '小修与主要分支合并一个新目录'):
    assert _w in _n8, ('MAIN368 Claude ask changed: read it first', _w)
_rp = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-crew-entry-main368-review.json'); _rv = json.load(open(_rp, encoding='utf-8'))
assert _rv['task'] == 'MAIN368' and _rv['native']['passed'] and _rv['native']['journeyChecks'] == 119 and _rv['native']['reopenChecks'] == 39
assert not _rv['shipping']['launched'] and not _rv['shipping']['gpuVerified'], 'Shipping captures arrived: reuse them by SHA'
assert all(_rv['protection']['frozenPackages'][p]['sha256sums'] == s for p, s in (('staging-main363', '7ccbf2bf5c457e792c101ba7a1a21dafc640469fc0bf35340c6d78c8d202abd0'),
           ('staging-main364', '31fb21772b678c10e772bc2e096ae26e1c3861f5f503dfcbe43151367a1b440a'), ('staging-main366', 'f174a20339288eb09ca9859a3bdd1ea22b6bf674d52e36f71b2db393e7f8218c')))
_nc = json.load(open(os.path.join(UL, 'Automation', 'Evidence', 'Crew368', 'native-current.json'), encoding='utf-8'))
assert _nc['folder'] == _rv['native']['folder'] and _nc['folder'].endswith('20261105-195339-979123'), 'native-current moved: re-check the matrix'
_fm = os.path.join(_nc['folder'], 'failure-matrix.json'); _ro = os.path.join(_nc['folder'], 'reopen.json')
assert sha(_fm) == '46bac9840c2a2f9c735be65e7c0c512934970a9631383fd83a99c6fb70ab933b' and len(json.load(open(_fm, encoding='utf-8'))['failures']) == 18
_pp = os.path.join(UL, 'Automation', 'Evidence', 'Crew368', 'pending-captures.json'); _pc = json.load(open(_pp, encoding='utf-8'))
assert _pc['status'] == 'queued' and [j['id'] for j in _pc['jobs']] == [91, 92] and all(j['status'] == 'pending' for j in _pc['jobs']), 'captures moved: reuse them by SHA'
_ev = 'Starship-Unreal-Lab/Automation/Evidence/Crew368/'
RECEIPT368 = {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-crew-entry-main368-review.json', 'sha256': sha(_rp),
              'failureMatrix': {'path': _ev + 'native/20261105-195339-979123/failure-matrix.json', 'sha256': sha(_fm), 'cases': 18},
              'reopen': {'path': _ev + 'native/20261105-195339-979123/reopen.json', 'sha256': sha(_ro)},
              'pendingCaptures': {'path': _ev + 'pending-captures.json', 'sha256': sha(_pp), 'jobs': [91, 92]},
              'main369': 'Codex 正在验收 staging-main367，尚无回执；本包不改 367'}
