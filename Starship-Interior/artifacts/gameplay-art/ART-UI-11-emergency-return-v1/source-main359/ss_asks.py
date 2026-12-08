# ART-UI-11 MAIN359 (Claude): the ArtRequests state this version answers, read again before freezing (exec'd by ss_package.py with art, heads).
# 11-05 14:20: top = MAIN359 (Codex, 进行中, 13:43) asking for the merge then 远望清仓归位 → 比较下一份本港委托 → 接取 → 装货 → 可启航; MAIN358 accepted.
# The MAIN359 receipt (14:11, o9_build.py) adds E359-01 (greenhouse goes to 麦穗站, not acceptable in this save) and E359-02 (接单未保存 → 重试接单).
assert heads[0].startswith('## MAIN359') and heads[1].startswith('## MAIN358'), heads[:2]
_sec = art[art.index(heads[0]):art.index(heads[1])]
assert _sec.count('给 Claude') == 1 and '比较下一份本港委托' in _sec and '可启航' in _sec, 'MAIN359 Claude ask changed: read it first'
