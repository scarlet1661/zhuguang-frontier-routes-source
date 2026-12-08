# ART-UI-11 MAIN366 (Claude): the ArtRequests / receipt state this version answers, read again before freezing (exec'd by r6_package.py with
# art, heads, UL, sha, json, os). 11-05 18:51 MAIN366 (MAIN364会话验收通过，关闭账本键位缺项) passed staging-main364, no repairs, engineering
# correction N366-01 (720 console = after the engineer finished), and asks for the 招聘与职责 onboarding with a command / field map first.
assert heads[0].startswith('## MAIN366') and '验收通过' in heads[0] and heads[1].startswith('## MAIN365'), heads[:2]
_s6 = art[art.index(heads[0]):art.index(heads[1])]; assert _s6.count('**给Claude**') == 1, 'MAIN366 Claude ask changed: read it first'
_n6 = _s6[_s6.index('**给Claude**'):]
for _w in ('保持冻结，不再重复出这一段', '以Session366/followup-sources.json为准', '启明港首次雇佣轮机员→安排职责→派工/撤回→到岗授权→本人接手或等待完工→续运后工资结算',
           '只做未覆盖的招聘与职责选择入口', '当前雇佣本身不扣钱，每航程离港预留80 CR，到港结清0', '冷链的授权泵芯/单次额度与推进抢修的授权使用抢修包是两套现有入口',
           '覆盖取消、未保存原位重试、长按/双击只提交一次', '金额没有同档证据就留空', '未有现装支持的状态列为接口缺口，不制作假按钮', '船坞仍只检测/报价预览',
           '先交新增入口与命令/字段映射'):
    assert _w in _n6, ('MAIN366 Claude ask changed: read it first', _w)
_rp = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-session-main366-review.json'); _rv = json.load(open(_rp, encoding='utf-8'))
assert _rv['task'] == 'MAIN366' and _rv['packageSha256sums'] == '31fb21772b678c10e772bc2e096ae26e1c3861f5f503dfcbe43151367a1b440a'
assert not _rv['blockingAuthorRepairs'] and not _rv['nonblockingAuthorRepairs'] and [c['id'] for c in _rv['engineeringCorrections']] == ['N366-01']
assert not _rv['engineeringCorrections'][0]['authorChangeNeeded'] and _rv['engineeringCorrections'][0]['imageSha256'].startswith('cd491782')
_fp = os.path.join(UL, 'Automation', 'Evidence', 'Session366', 'followup-sources.json')
RECEIPT366 = {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-session-main366-review.json', 'sha256': sha(_rp), 'corrections': ['N366-01'],
              'followupSources': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Session366/followup-sources.json', 'sha256': sha(_fp)}}
