# ART-UI-11 MAIN359 r1 (Claude): the ArtRequests / receipt state this version answers, read again before freezing (exec'd by r1_package.py with
# art, heads, UL, sha). 11-05 14:34: MAIN359 accepted and published (14:18) asked for the two fixes (frozen in staging-main359) and then
# BR-004 边境补给 12 U, 远望 → 启明 到港 → 交付 → 卸货 → 归位 → 账本 with 实收 / 结算后余额 / 流水 blank. 14:35: MAIN360 on top (Codex, 进行中,
# running the same-save BR-004 delivery natively, Delivery360, plus the cleared-hold F3 original) asks Claude to go on with that short flow and
# fill the amounts only after this round's native receipt.
assert heads[0].startswith('## MAIN360') and '进行中' in heads[0] and heads[1].startswith('## MAIN359') and '已验收发布' in heads[1], heads[:2]
_sec = art[art.index(heads[0]):art.index(heads[1])]
assert _sec.count('给Claude') + _sec.count('给 Claude') == 1 and 'BR-004边境补给12U' in _sec and '不以净收入上限替代' in _sec and '两项小回填' in _sec, 'MAIN360 Claude ask changed: read it first'
_sec9 = art[art.index(heads[1]):art.index(heads[2])]
assert 'E359-01' in _sec9 and 'E359-02' in _sec9 and '先留空' in _sec9, 'MAIN359 Claude ask changed: read it first'
_rv = json.load(open(os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-relay-orders-main359-review.json'), encoding='utf-8'))
assert [c['id'] for c in _rv['clarifications']] == ['E359-01', 'E359-02'] and not _rv['blockingAuthorRepairs'] and _rv['packageSha256sums'].startswith('1f4b09dd')
assert any('启明交付后的实收和账本尚未' in x for x in _rv['remainingEvidence'])
RECEIPT359 = {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-relay-orders-main359-review.json', 'sha256': sha(os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-relay-orders-main359-review.json'))}
