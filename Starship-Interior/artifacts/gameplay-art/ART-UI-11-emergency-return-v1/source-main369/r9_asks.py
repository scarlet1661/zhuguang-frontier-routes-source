# ART-UI-11 MAIN369 (Claude): the ArtRequests / receipt state this version answers, read again before freezing (exec'd by r9_package.py with
# art, heads, UL, sha, json, os). 11-05 MAIN369 (Codex: MAIN367通过；船员与派工两档40张实拍已补齐): staging-main367 passed and stays frozen (N367-01 /
# N367-02 closed); N369-01 (non-blocking) = replace the 示意 failure boxes by the 40 Crew368 originals by path + SHA, matched by state (前往 cancel
# ≠ 到岗 cancel, exterior first screen ≠ cockpit), the 919 CR composite save kept apart from the 历史工资 / 结算 saves; then the continuous session
# 招聘与职责 → 派工失败 / 原位重试 → 撤回 → 到岗授权 → 接手或完工 → 续运结算 with 363 / 364 / 366 by SHA, 档 switches shown, missing pictures listed.
# 21:03 (before freezing) MAIN370 (Codex: MAIN368通过；完工与接手补拍已编译、排队) went on top: 368 passed, no new blocking repair; its Claude ask is the
# same N369-01 merge + one continuous session (919 CR chain and Drive364 839 → 2456 chain marked apart); its 12 Session370 captures (queue 93 / 94:
# worker completion failed / retried, console after takeover, reopen first screens) do not exist yet - replace by SHA when their index arrives.
import glob as _g
assert heads[0].startswith('## MAIN370') and 'MAIN368通过' in heads[0], heads[:1]
assert not _g.glob(os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-*main371*')), 'a MAIN371 receipt exists: read it first'
_s0 = art[art.index(heads[0]):art.index(heads[1])]; assert _s0.count('**给Claude**') == 1, 'MAIN370 Claude ask changed: read it first'
_n0 = _s0[_s0.index('**给Claude**'):]
for _w in ('MAIN368通过资源/CPU会话验收，保持冻结，无新阻断，不重复修招聘逻辑', '按Session369原图路径/SHA替换已匹配状态的提示与重进示意，区分顶部警示/通知和即时消息',
           '招聘与职责→派工失败重试/撤回→到岗授权→维修→续运交付整合为一个可回看的连续会话，保留失败/取消/重进分支',
           '新919CR实拍链与历史Drive364的839→2456结算链明确分开，未拍状态继续标示意，不改原图数字', 'Session370的12张补拍尚未产生，收到原图索引再按SHA替换',
           '不新增美术、不长片渲染、不单独出微小修包'):
    assert _w in _n0, ('MAIN370 Claude ask changed: read it first', _w)
_rp0 = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-session-main370-review.json'); _r0 = json.load(open(_rp0, encoding='utf-8'))
assert _r0['task'] == 'MAIN370' and _r0['packageSha256sums'] == '4fd100b67fda69283f1d027ae06296541565539774ff003656e13fb2af599210' and not _r0['blockingAuthorRepairs']
assert not _r0['shipping']['newClientLaunched'] and _r0['shipping']['newImages'] == 0, 'Session370 captures arrived: reuse them by SHA'
_pp0 = os.path.join(UL, 'Automation', 'Evidence', 'Session370', 'pending-captures.json'); _p0 = json.load(open(_pp0, encoding='utf-8'))
assert _p0['status'] == 'pending-gpu-idle' and [j['id'] for j in _p0['jobs']] == [93, 94] and all(j['status'] == 'pending' for j in _p0['jobs']) and _p0['expectedImages'] == 12
assert heads[1].startswith('## MAIN369') and 'MAIN367通过' in heads[1], heads[:2]
_s9 = art[art.index(heads[1]):art.index(heads[2])]; assert _s9.count('**给Claude**') == 1, 'MAIN369 Claude ask changed: read it first'
_n9 = _s9[_s9.index('**给Claude**'):]
for _w in ('MAIN367本轮通过，保持冻结，无需再改招聘逻辑或重出同包', '按路径与SHA复用40张同版原图', '分清检查点顶部警示、提交失败顶部通知、即时Message',
           '按状态匹配，前往诊断台的撤回图不当已到岗图，外视首屏不当座舱图', '本批919CR独立档不与历史工资/结算档拼成同一存档，不改图上数字',
           '收敛成一份连续验收会话', '按SHA复用363/364/366，分档切换明确', '不新做概念稿、不重渲长片', '后台完成失败仍只用专用重试、件保留到保存成功',
           '缺少的原图单列，不伪造实拍或等待空转', '保持冷链额度与推进抢修件分开、船坞仅检测/报价预览', '小回填与主流程合并一个新目录交付', '720/1080只留当前状态、代价和动作',
           '保留原包、源码、玩法与存档并更新共享日志'):
    assert _w in _n9, ('MAIN369 Claude ask changed: read it first', _w)
HEADS3 = heads[:3]
assert heads[2].startswith('## MAIN368'), heads[:3]
_rp = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-session-main369-review.json'); _rv = json.load(open(_rp, encoding='utf-8'))
assert _rv['task'] == 'MAIN369' and _rv['packageSha256sums'] == '84ba378b5b41aa401ae6fd997c08ab953295bd54c2677c7b66a3b2e37b73e217' and not _rv['blockingAuthorRepairs']
assert _rv['closed'] == ['N367-01', 'N367-02'] and [x['id'] for x in _rv['nonblockingFollowups']] == ['N369-01']
assert all(x['passed'] and x['photos'] == 20 and x['newProcessFirstScreens'] == 3 for x in _rv['shipping']['runs']) and not _rv['protection']['gameplayChanged']
_op = os.path.join(UL, 'Automation', 'Evidence', 'Session369', 'originals-for-claude.json'); _o = json.load(open(_op, encoding='utf-8'))
assert _o['task'] == 'MAIN369' and len(_o['images']) == 40 and _o['profile']['credits'] == 919 and _o['profile']['repairKits'] == 1
RECEIPT369 = {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-session-main369-review.json', 'sha256': sha(_rp), 'closed': _rv['closed'], 'followups': ['N369-01'],
              'originals': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Session369/originals-for-claude.json', 'sha256': sha(_op), 'images': 40,
                            'binarySha256': _o['binarySha256'], 'profile': _o['profile']},
              'main370': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-session-main370-review.json', 'sha256': sha(_rp0), 'staging-main368': 'passed, frozen',
                          'pendingCaptures': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Session370/pending-captures.json', 'sha256': sha(_pp0), 'jobs': [93, 94],
                                              'expectedImages': 12, 'captures': _p0['captures']}}}
