# ART-UI-11 MAIN367 (Claude): the ArtRequests / receipt state this version answers, read again before freezing (exec'd by r7_package.py with
# art, heads, UL, sha, json, os). 11-05 19:28 MAIN367 (MAIN366资源通过，招聘模型与失败映射小修已定位): N367-01 (hired flag after 解约),
# N367-02 (failure layers), then the 派工 / 撤回 / 授权 not-saved and recovery branches; contract ART-UI-11-crew-entry-main367.json.
# 19:42 MAIN368 (Codex, in progress: 船员指令与重进补拍脚本) went on top; its Claude note keeps this task and separates the three failure layers,
# drive_crew_retry only for the worker's completion.
assert heads[0].startswith('## MAIN368') and '进行中' in heads[0], heads[:1]
_s8 = art[art.index(heads[0]):art.index(heads[1])]; assert _s8.count('**给Claude') == 1, 'MAIN368 Claude note changed: read it first'
_n8 = _s8[_s8.index('**给Claude'):]
for _w in ('沿用MAIN367两项小修后立即补主要会话', '派工失败原位重试→撤回失败保留请求→到岗授权失败保留备件→成功一次', '检查点、事务提交、后台完成三种失败分开',
           '只有后台完成失败使用drive_crew_retry', '小修与主分支合并新目录', '船员页、拒写与重进首屏由Codex补拍', '工时/港供件仍未定价，船坞只检测预览'):
    assert _w in _n8, ('MAIN368 Claude note changed: read it first', _w)
HEADS3 = heads[:3]; heads = heads[1:]
assert heads[0].startswith('## MAIN367') and heads[1].startswith('## MAIN366'), heads[:2]
_s7 = art[art.index(heads[0]):art.index(heads[1])]; assert _s7.count('**给Claude**') == 1, 'MAIN367 Claude ask changed: read it first'
_n7 = _s7[_s7.index('**给Claude**'):]
for _w in ('N367-01', '成功解约须清除，重雇拒写及重进保持未雇佣，重试成功才设true；失败解约保留原雇佣', '增加720/1080连续操作断言', 'N367-02',
           'crew检查点失败用“保存失败，船员指令未生效。”', 'Session.Commit拒写用“保存失败，本次操作未生效。”', '推进检查点按当地/星系航行Notice',
           '不借drive_crew_retry替代派工/撤回/授权的原位重试', '明确标为源码推导', '派工失败不出现请求；撤回失败保留请求；授权失败不建工单不预留件；成功重试仅一次',
           '键盘、鼠标、长按与双击走同一命令，切页/重进不能偷偷成功', '雇佣0CR，不增加确认弹窗', '泵芯120额度不等于抢修包', '船坞只检测/报价预览', '小修和主要分支合并一个新目录'):
    assert _w in _n7, ('MAIN367 Claude ask changed: read it first', _w)
_rp = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-session-main367-review.json'); _rv = json.load(open(_rp, encoding='utf-8'))
assert _rv['task'] == 'MAIN367' and _rv['packageSha256sums'] == 'f174a20339288eb09ca9859a3bdd1ea22b6bf674d52e36f71b2db393e7f8218c' and _rv['resourcePassed']
assert [x['id'] for x in _rv['repairs']] == ['N367-01', 'N367-02'] and not _rv['blockingGameOrMoneyDefectsFound']
_cp = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-crew-entry-main367.json'); _c = json.load(open(_cp, encoding='utf-8'))
assert sha(_cp) == _rv['interfaceContract']['sha256'] == '600fb67906fe56d3b9a41b4c79f9e7929e8c1244de7b880657e1e7d51ccf2f92'
_copy = {f['id']: f['copy'] for f in _c['failureCases']}
assert _copy['crew.navigation_checkpoint'] == '保存失败，船员指令未生效。' and _copy['crew.command_commit'] == '保存失败，本次操作未生效。'
assert _copy['drive.navigation_checkpoint.local'] == '保存失败，航行已暂停。' and _copy['drive.action_commit'] == '保存失败，本次操作未生效。'
_pp = os.path.join(UL, 'Automation', 'Evidence', 'Session367', 'pending-captures.json')
RECEIPT367 = {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-session-main367-review.json', 'sha256': sha(_rp), 'repairs': ['N367-01', 'N367-02'],
              'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-crew-entry-main367.json', 'sha256': sha(_cp)},
              'pendingCaptures': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Session367/pending-captures.json', 'sha256': sha(_pp)}}
