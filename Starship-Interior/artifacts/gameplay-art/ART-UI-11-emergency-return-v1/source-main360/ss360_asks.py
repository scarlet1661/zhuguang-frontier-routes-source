# ART-UI-11 MAIN360 (Claude): the ArtRequests / receipt state this version answers, read again before freezing (exec'd by ss360_package.py with
# art, heads, UL, sha, json, os). 11-05 15:07: top = MAIN360 (BR-004 交付与作者资源 CPU 验收完成，画面待空闲) asking Claude to go straight on with
# BR-004 到港 → 拒写 → 原位重试 → 8 + 4 U 卸货 → 最后归位 → 账本 on the measured 1130 / 6073 / 1202, 离架 / 入库 / 归位 apart, F2 先船坞再账本, no
# rebuild, missing pictures kept as placeholders.
assert heads[0].startswith('## MAIN360') and 'CPU验收完成' in heads[0] and heads[1].startswith('## MAIN359'), heads[:2]
_sec = art[art.index(heads[0]):art.index(heads[1])]
assert _sec.count('**给Claude**') + _sec.count('**给 Claude**') == 1, 'MAIN360 Claude ask changed: read it first'   # the bold ask; line 21 also says 给Claude的数值
for _w in ('BR-004边境补给12U', '拒写', '原位重试', '8+4U卸货', '最后归位', '账本', '1130', '6073', '1202', '离架、入库与归位', '带伤F2先船坞再到账本', '缺图保留待补位', '不重建全套'):
    assert _w in _sec, ('MAIN360 Claude ask changed: read it first', _w)
_rv = json.load(open(os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-session-main360-review.json'), encoding='utf-8'))
assert _rv['decision'] == 'resource-review-passed' and not _rv['blockingAuthorRepairs'] and _rv['packageSha256sums'].startswith('c1b645cc') and _rv['nativeGameplay']['passed']
RECEIPT360 = {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-session-main360-review.json', 'sha256': sha(os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-session-main360-review.json')),
              'valuesSha256': _rv['nativeGameplay']['valuesSha256']}
