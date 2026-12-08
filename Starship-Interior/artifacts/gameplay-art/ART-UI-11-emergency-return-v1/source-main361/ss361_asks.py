# ART-UI-11 MAIN361 (Claude): the ArtRequests / receipt state this version answers, read again before freezing (exec'd by ss361_package.py with
# art, heads, UL, sha, json, os). 11-05 15:44: top = MAIN361 (359/r1 会话资源复核通过，原生画面仍排队) asking for N361-01 / N361-02 merged with the
# main flow BR-004 交付拒写 → 原位重试一次 → 8 + 4 U 卸货 → 最后归位 → 船坞 → 最近结算 / 结算单 / 历史流水 → 退出重进 on the Delivery360 values,
# pending pictures kept as placeholders per Delivery361/pending-captures.json.
assert heads[0].startswith('## MAIN361') and heads[1].startswith('## MAIN360'), heads[:2]
_sec = art[art.index(heads[0]):art.index(heads[1])]
assert _sec.count('**给Claude**') + _sec.count('**给 Claude**') == 1, 'MAIN361 Claude ask changed: read it first'
_ask = _sec[_sec.index('给Claude**') if '给Claude**' in _sec else _sec.index('给 Claude**'):]
for _w in ('两处小补全', '已归位卡的F2', '按C只显示当前原因', 'BR-004到启明', '原位重试一次', '8+4U卸货', '最后归位', '船坞', '结算单', '历史流水', '退出重进',
           '1130', '6073', '1202', '离架不算入库', '待卸0不等于车已归位', '重进不重付', 'pending-captures.json', '不改旧实拍数字'):
    assert _w in _ask, ('MAIN361 Claude ask changed: read it first', _w)
_rv = json.load(open(os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-session-main361-review.json'), encoding='utf-8'))
assert _rv['decision'] == 'resource-review-passed' and not _rv['blockingAuthorRepairs'] and _rv['packageSha256sums'].startswith('7a8fa3a8')
assert [x['id'] for x in _rv['nonblockingFollowups']] == ['N361-01', 'N361-02'] and _rv['nativeValues']['sha256'].startswith('ff1d05d6')
RECEIPT361 = {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-session-main361-review.json', 'sha256': sha(os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-session-main361-review.json')),
              'followups': ['N361-01', 'N361-02'], 'valuesSha256': _rv['nativeValues']['sha256']}
