# ART-UI-11 MAIN363 (Claude): the ArtRequests / receipt state this version answers, read again before freezing (exec'd by rr_package.py with
# art, heads, UL, sha, json, os). 11-05 16:53: top = MAIN363 (MAIN362 作者会话验收通过，N362-01关闭) asking for one continuous session
# 「同一趟Ⅲ级货运受损→缺件选择返港→购买一件→船上临修→续运原交付地→交付结算」 reusing staging-main342 / 343 and the existing captures.
# 11-05 16:58: MAIN364 (Codex, in progress: 现版带伤运输闭环复测, Drive364) went on top; its Claude note keeps the MAIN363 task, asks to list the
# missing machine data and wait for its same-save results, and to merge small backfills with the main flow into the next directory.
assert heads[0].startswith('## MAIN364') and heads[1].startswith('## MAIN363') and heads[2].startswith('## MAIN362'), heads[:3]
_s4 = art[art.index(heads[0]):art.index(heads[1])]
assert _s4.count('**给Claude') == 1, 'MAIN364 Claude note changed: read it first'
_n4 = _s4[_s4.index('**给Claude'):]
for _w in ('沿用MAIN363已写任务', '复用342/343资源补齐带伤运输连续会话', '已有等价完整交付直接给路径与SHA', '缺实机数据单列', '等本轮同档结果', '不改变价格、操作和存档',
           '不重画整套或长渲染', '小回填与主要流程合并下一目录'):
    assert _w in _n4, ('MAIN364 Claude note changed: read it first', _w)
assert '进行中' in heads[0] and '船坞仍仅检测和报价预览' in _s4
heads = heads[1:]                                                                              # the task itself is MAIN363
_sec = art[art.index(heads[0]):art.index(heads[1])]
assert _sec.count('**给Claude**') + _sec.count('**给 Claude**') == 1, 'MAIN363 Claude ask changed: read it first'
_ask = _sec[_sec.index('给Claude**') if '给Claude**' in _sec else _sec.index('给 Claude**'):]
for _w in ('staging-main342', 'staging-main343', '同一趟Ⅲ级货运受损→缺件选择返港→购买一件→船上临修→续运原交付地→交付结算', '先查是否已有等价完整交付', '补给拒写原位重试',
           '领用/安装只耗一件', '机器人作业时玩家接管', '临修后保留原合同', '退出重进不重扣', '未有数据的状态单列等待工程', '不自定价格或规则', '船坞仍只检测和报价预览',
           '明确原图/派生图/示意', '旧原图不改数字', '不把不同测试档的余额拼成同档', '只补720p/1080p关键决定帧', '说明未完成项'):
    assert _w in _ask, ('MAIN363 Claude ask changed: read it first', _w)
_rp = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-session-main363-review.json'); _rv = json.load(open(_rp, encoding='utf-8'))
assert _rv['task'] == 'MAIN363' and _rv['packageSha256sums'] == 'dd993ce9814fdd0cd0de5701776ac10dee0f9b67141391127cca500d781c4b24'
assert not _rv['blockingAuthorRepairs'] and not _rv['nonblockingAuthorRepairs'] and any('N362-01' in x for x in _rv['resolved'])
RECEIPT363 = {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-session-main363-review.json', 'sha256': sha(_rp), 'resolved': ['N362-01'], 'repairs': []}
