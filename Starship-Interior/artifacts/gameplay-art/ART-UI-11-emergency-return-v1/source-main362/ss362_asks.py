# ART-UI-11 MAIN362 (Claude): the ArtRequests / receipt state this version answers, read again before freezing (exec'd by ss362_package.py with
# art, heads, UL, sha, json, os). 11-05 16:35: top = MAIN362 (361会话验收通过，BR-004双档实拍补齐) asking for N362-01 merged with the whole BR-004
# chapter on the same-version Shipping originals (Delivery362/originals-for-claude.json, index SHA 06dabd9b…), s8-done and BR-003 hv-settled included.
assert heads[0].startswith('## MAIN362') and heads[1].startswith('## MAIN361'), heads[:2]
_sec = art[art.index(heads[0]):art.index(heads[1])]
assert _sec.count('**给Claude**') + _sec.count('**给 Claude**') == 1, 'MAIN362 Claude ask changed: read it first'
_ask = _sec[_sec.index('给Claude**') if '给Claude**' in _sec else _sec.index('给 Claude**'):]
for _w in ('N362-01', '数字5', '账本5', '同一入口', '拒写', '重试', '离架', '首车入库', '全数入库归位中', '已归位', '船坞', '展开收起结算单', '退出重进',
           'Delivery362/originals-for-claude.json', '36条绝对路径和SHA', '06dabd9b0557735ee7422f7f5e59ebe2c58e8f4c2df9e1c9cafd3174de4db510', 's8-done',
           'hv-settled', '不把两趟委托混用', '不得改原图数字', '待卸12→4→0与归位分开', '首车入库C原因标为规则推导', '720p/1080p点击、长按、失败重试、结算单往返及重进不重复付款',
           '合并一版'):
    assert _w in _ask, ('MAIN362 Claude ask changed: read it first', _w)
_rp = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-session-main362-review.json'); _rv = json.load(open(_rp, encoding='utf-8'))
assert _rv['task'] == 'MAIN362' and not _rv['blockingAuthorRepairs'] and _rv['packageSha256sums'].startswith('ea41f239')
assert [x['id'] for x in _rv['minorAuthorFollowups']] == ['N362-01'] and _rv['minorAuthorFollowups'][0]['state'] == 'b4-yard'
assert _rv['runtime']['version'] == 362 and _rv['runtime']['actualShipping'] and _rv['runtime']['sourceCaptureCount'] == 36
assert _rv['runtime']['imagesIndexSHA256'] == '06dabd9b0557735ee7422f7f5e59ebe2c58e8f4c2df9e1c9cafd3174de4db510'
assert _rv['values'] == {'arrivalBalance': 4943, 'settlementNet': 1130, 'balance': 6073, 'freight': 1130, 'tradeProfit': 72, 'maintenance': 0, 'realized': 1202,
                         'cashDelta': 1202, 'inventoryCost': 0}, _rv['values']
RECEIPT362 = {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-session-main362-review.json', 'sha256': sha(_rp), 'followups': ['N362-01'],
              'imagesIndexSha256': _rv['runtime']['imagesIndexSHA256'], 'executableSha256': _rv['runtime']['normalExecutableSHA']}
