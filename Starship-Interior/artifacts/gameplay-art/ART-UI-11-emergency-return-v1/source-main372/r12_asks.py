# ART-UI-11 MAIN372 (Claude): the ArtRequests / receipt state this version answers, read again before freezing (exec'd by r12_package.py with
# art, heads, UL, sha, json, os). 11-05 MAIN372 (Codex: 诊断台布局修复、完工拒写补拍通过，桌面已更新): no new author block; the receipt's claude.first =
# merge the Session372 index once (玩家完工失败与轮机员失败分开, 919 与 2456 档分开), then OPT-01. Session372 originals: 接手后诊断台 both tiers (replaces
# the cut 720 frame), 玩家本人完工拒写 / 重试, real first screen. Still missing (pending-captures.json remaining): the historical 石脊 unload / BR-001
# settlement sheet / first screen after the whole settlement.
# 22:38 (before freezing) MAIN373 (Codex, in progress: MAIN371合并包验收与石脊续运补拍) went on top; its Claude note: the MAIN372 originals are complete,
# merge them with the existing backfill once, uncaptured history stays 示意, the new 石脊 pictures are wired in by path + SHA when they arrive; OPT-01 goes on.
import glob as _g
assert heads[0].startswith('## MAIN373') and '进行中' in heads[0], heads[:1]
assert not _g.glob(os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-*main373*')), 'a MAIN373 receipt exists: read it first'
_s3 = art[art.index(heads[0]):art.index(heads[1])]; assert _s3.count('**给Claude**') == 1, 'MAIN373 Claude note changed: read it first'
_n3 = _s3[_s3.index('**给Claude**'):]
for _w in ('MAIN372原图已齐，可与现有合并回填一次收口，未拍历史段继续标示意', '本轮新增石脊图到后按路径和SHA接入，不改冻结包、不新扩教学', '继续清单OPT-01诊断台材质一组候选三机位'):
    assert _w in _n3, ('MAIN373 Claude note changed: read it first', _w)
HEADS3 = heads[:3]; heads = heads[1:]
assert heads[0].startswith('## MAIN372') and '诊断台布局修复' in heads[0] and heads[1].startswith('## MAIN371'), heads[:2]
_s2 = art[art.index(heads[0]):art.index(heads[1])]
for _w in ('两档接手诊断台替换旧720裁切图', 'c-taken-wfail用本批玩家本人完工拒写，不能用轮机员拒写图代替', '实际重进首屏为外视', '不把局部验收写成全会话完成', '不与Drive364的839→2456历史链混档'):
    assert _w in _s2, ('MAIN372 changed: read it first', _w)
_rp = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-session-main372-review.json'); _rv = json.load(open(_rp, encoding='utf-8'))
assert _rv['task'] == 'MAIN372' and not _rv['authorRepairRequired'] and _rv['claude']['nextItem'] == 'OPT-01' and '玩家完工失败和轮机员失败分开' in _rv['claude']['first']
assert _rv['testState']['credits'] == 919 and not _rv['testState']['historicalDrive364Campaign'] and not _rv['authorFrozenPackagesChanged']
_op2 = os.path.join(UL, 'Automation', 'Evidence', 'Session372', 'originals-for-claude.json'); _o2 = json.load(open(_op2, encoding='utf-8'))
_op1 = os.path.join(UL, 'Automation', 'Evidence', 'Session371', 'originals-for-claude.json'); _o1 = json.load(open(_op1, encoding='utf-8'))
_op = os.path.join(UL, 'Automation', 'Evidence', 'Session369', 'originals-for-claude.json'); _o = json.load(open(_op, encoding='utf-8'))
assert sha(_op1) == 'f843c47c00d2572f29ae6b67e1dbb57505db7fb3e2b2c963f8199c340db364f8' and len(_o['images']) == 40 and len(_o2['images']) == 12
_pp2 = os.path.join(UL, 'Automation', 'Evidence', 'Session372', 'pending-captures.json'); _p2 = json.load(open(_pp2, encoding='utf-8'))
assert len(_p2['completed']) == 3 and len(_p2['remaining']) == 1
RECEIPT372 = {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-session-main372-review.json', 'sha256': sha(_rp), 'claude': _rv['claude'],
              'originals372': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Session372/originals-for-claude.json', 'sha256': sha(_op2), 'images': 12, 'used': 8,
                               'notUsed': 'takeover-console-followup / settled（布局重复取帧证据）'},
              'originals371': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Session371/originals-for-claude.json', 'sha256': sha(_op1)},
              'originals369': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Session369/originals-for-claude.json', 'sha256': sha(_op)},
              'pendingCaptures': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Session372/pending-captures.json', 'sha256': sha(_pp2), 'remaining': _p2['remaining']}}
