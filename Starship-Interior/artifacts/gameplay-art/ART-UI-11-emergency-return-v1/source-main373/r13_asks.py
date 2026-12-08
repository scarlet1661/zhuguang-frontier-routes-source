# ART-UI-11 MAIN373 (Claude): the ArtRequests / receipt state this version answers, read again before freezing (exec'd by r13_package.py with
# art, heads, UL, sha, json, os). 11-05 MAIN373 (Codex: MAIN371通过，历史维修航次两档补拍完成): staging-main371 passed, no new author block; merge the
# Session372 (接手诊断台 / 玩家完工拒写) and Session373 (历史 839 → 2456 石脊落坪 / 交付拒写与重试 / 卸货归位 / BR-001 结算单 / 真实结算后首屏) originals
# once, state / tier / SHA, never mixing the 919 验收档 or the 2536 自修档 into that chain; the rest stays 示意; one new directory; then OPT-01.
import glob as _g
# 23:20 re-read before freezing: MAIN374 (Codex, 进行中: 只读验收 staging-main372 与 OPT-01 staging-p0) is now on top. Its 给Claude（先行） says the same as
# MAIN373 for this round: merge the 22 Session373 originals once by state / SHA without mixing 919 / 839 / 2536, no rework or extra fix package, OPT-01
# stays one console-frame candidate; NEED-06 cargo-label comparison is optional prep while Codex compares. No MAIN374 receipt yet.
assert heads[0].startswith('## MAIN374') and '进行中' in heads[0] and heads[1].startswith('## MAIN373') and 'MAIN371通过' in heads[1] and heads[2].startswith('## MAIN372'), heads[:3]
assert not _g.glob(os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-*main374*')), 'a MAIN374 receipt exists: read it first'
_s4 = art[art.index(heads[0]):art.index(heads[1])]; assert _s4.count('**给Claude（先行）**') == 1, 'MAIN374 Claude ask changed: read it first'
for _w in ('两份新包正在验收，先不要重做或另出小修包', 'MAIN373历史石脊22张原图已经齐，按Session373/originals-for-claude.json与状态/SHA合并一次收口，不混919/839/2536档',
           'OPT-01保持一组诊断台边框候选，不扩全船材质'):
    assert _w in _s4, ('MAIN374 Claude ask changed: read it first', _w)
_s3 = art[art.index(heads[1]):art.index(heads[2])]; assert _s3.count('**给Claude**') == 1, 'MAIN373 Claude ask changed: read it first'
_n3 = _s3[_s3.index('**给Claude**'):]
for _w in ('本版通过，无新增阻断返修，staging-main371保持冻结', '接手诊断台与玩家完工拒写用372', '历史839→2456石脊落坪、交付拒写/重试、卸货归位、BR-001结算单及真实结算后首屏用373',
           '不得把919局部档、自修2536档与该链混合，不改原图数字，剩余缺图明确示意', '这些回填在一个新目录合并收口，不为单张图反复出包', '若已交小样只报路径和SHA，不重做'):
    assert _w in _n3, ('MAIN373 Claude ask changed: read it first', _w)
HEADS3 = heads[:3]
_rp = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-session-main373-review.json'); _rv = json.load(open(_rp, encoding='utf-8'))
assert _rv['task'] == 'MAIN373' and _rv['packageSha256sums'] == '932ef5af8d674983050949f6ab157d84523355e08064b0e2a2800248f89a93cc' and not _rv['blockingAuthorRepairs']
assert not _rv['authorFrozenPackagesChanged'] and _rv['runtimeAcceptance']['images'] == 22
_rp2 = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-session-main372-review.json'); _rv2 = json.load(open(_rp2, encoding='utf-8'))
assert _rv2['task'] == 'MAIN372' and not _rv2['authorRepairRequired']
_op3 = os.path.join(UL, 'Automation', 'Evidence', 'Session373', 'originals-for-claude.json'); _o3 = json.load(open(_op3, encoding='utf-8'))
_op2 = os.path.join(UL, 'Automation', 'Evidence', 'Session372', 'originals-for-claude.json'); _o2 = json.load(open(_op2, encoding='utf-8'))
_op1 = os.path.join(UL, 'Automation', 'Evidence', 'Session371', 'originals-for-claude.json'); _o1 = json.load(open(_op1, encoding='utf-8'))
_op = os.path.join(UL, 'Automation', 'Evidence', 'Session369', 'originals-for-claude.json'); _o = json.load(open(_op, encoding='utf-8'))
assert len(_o3['images']) == 22 and len(_o2['images']) == 12 and len(_o['images']) == 40 and sha(_op1) == 'f843c47c00d2572f29ae6b67e1dbb57505db7fb3e2b2c963f8199c340db364f8'
_pp3 = os.path.join(UL, 'Automation', 'Evidence', 'Session373', 'pending-captures.json'); _p3 = json.load(open(_pp3, encoding='utf-8'))
assert _p3['remainingRequiredForThisTask'] == []
RECEIPT373 = {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-session-main373-review.json', 'sha256': sha(_rp), 'allowedNext': _rv['allowedNext'],
              'receipt372': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-session-main372-review.json', 'sha256': sha(_rp2)},
              'originals373': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Session373/originals-for-claude.json', 'sha256': sha(_op3), 'images': 22, 'used': 20,
                               'notUsed': 'mine-settlement-ledger（与已验 364 c-ledger 同状态，只用于核对行位置）'},
              'originals372': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Session372/originals-for-claude.json', 'sha256': sha(_op2)},
              'originals371': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Session371/originals-for-claude.json', 'sha256': sha(_op1)},
              'originals369': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Session369/originals-for-claude.json', 'sha256': sha(_op)},
              'pendingCaptures373': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Session373/pending-captures.json', 'sha256': sha(_pp3), 'scopeLimits': _p3['scopeLimits']}}
