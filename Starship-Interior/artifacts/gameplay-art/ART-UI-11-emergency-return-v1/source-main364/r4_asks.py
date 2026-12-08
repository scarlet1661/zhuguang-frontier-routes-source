# ART-UI-11 MAIN364 (Claude): the ArtRequests / receipt state this version answers, read again before freezing (exec'd by r4_package.py with
# art, heads, UL, sha, json, os). 11-05 17:45 MAIN364 (带伤运输闭环已验收，修复船员支出遗漏) asked for the 船员支出 backfill and the complete 派人 /
# 接手 branch on its new originals and values; 18:02 MAIN365 (MAIN363资源与主流程验收完成，派人结算进入回填) passed staging-main363 with one
# non-blocking N365-01 (digit 5 on the t-unload card) to merge here, and repeats the branch task with Session365/followup-sources.json.
assert heads[0].startswith('## MAIN365') and '验收完成' in heads[0] and heads[1].startswith('## MAIN364') and heads[2].startswith('## MAIN363'), heads[:3]
_s5 = art[art.index(heads[0]):art.index(heads[1])]; assert _s5.count('**给Claude**') == 1, 'MAIN365 Claude ask changed: read it first'
_n5 = _s5[_s5.index('**给Claude**'):]
for _w in ('先补N365-01', '数字5接到按钮同一入口', '长按一次，不重复结算', '把派人/玩家接手分支从离港接到石脊交付、最近结算、历史与退出重进',
           'b2031d8eb9e9f5be8f1f7ae7118217db176e312da772dda1e3fd5841935f25a3', '派人实收1617、抢修件91、工资80、已实现/期间净变动1446、余额2456', '自修结局2536另保留，不能混档',
           '720是机器人完工，1080是玩家接管', '有工资才显示船员支出，crew_paid不重复扣', '接手前不代接手后，账本不代卸货，未拍重进不冒充实拍', '覆盖拒写重试、安装一次、交付一次、重进不重扣',
           '船坞继续只检测/报价预览', '小修和完整分支合并一个新目录'):
    assert _w in _n5, ('MAIN365 Claude ask changed: read it first', _w)
_s4 = art[art.index(heads[1]):art.index(heads[2])]; assert _s4.count('**给Claude') == 1, 'MAIN364 Claude ask changed: read it first'
_n4 = _s4[_s4.index('**给Claude'):]
for _w in ('有工资时账本列“船员支出”，扣一次', '不把零现金的到岗结算再扣一次', '自修档2536与派人档2456不能拼作同一结局', '缺失机位留待工程，不能以旧图当新图'):
    assert _w in _n4, ('MAIN364 Claude ask changed: read it first', _w)
_rp4 = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-drive-main364-review.json'); _rv4 = json.load(open(_rp4, encoding='utf-8'))
assert _rv4['task'] == 'MAIN364' and not _rv4['authorBlockers'] and _rv4['fix']['moneyRulesChanged'] is False and _rv4['executableSha256'].startswith('37285e9b')
assert _rv4['authorOriginals']['sha256'].startswith('b2031d8e') and _rv4['authorValues']['sha256'].startswith('6ef35cc0')
_rp5 = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-session-main365-review.json'); _rv5 = json.load(open(_rp5, encoding='utf-8'))
assert _rv5['task'] == 'MAIN365' and _rv5['packageSha256sums'] == '7ccbf2bf5c457e792c101ba7a1a21dafc640469fc0bf35340c6d78c8d202abd0' and not _rv5['blockingAuthorRepairs']
assert [x['id'] for x in _rv5['nonblockingAuthorRepairs']] == ['N365-01'] and 't-unload' in ' '.join(_rv5['nonblockingAuthorRepairs'][0]['files'])
_fp = os.path.join(UL, 'Automation', 'Evidence', 'Session365', 'followup-sources.json'); _fu = json.load(open(_fp, encoding='utf-8'))
assert 'c-taken接手后诊断台' in _fu['stillMissingShippingViews'] and '不把接手前诊断台当接手后。' in _fu['rules'] and '不把账本图称为到港/卸货过程图。' in _fu['rules']
RECEIPT364 = {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-drive-main364-review.json', 'sha256': sha(_rp4), 'originals': _rv4['authorOriginals']['sha256'],
              'values': _rv4['authorValues']['sha256'], 'exe': _rv4['executableSha256'],
              'review363': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-session-main365-review.json', 'sha256': sha(_rp5), 'followups': ['N365-01'],
                            'followupSources': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Session365/followup-sources.json', 'sha256': sha(_fp)}}}
