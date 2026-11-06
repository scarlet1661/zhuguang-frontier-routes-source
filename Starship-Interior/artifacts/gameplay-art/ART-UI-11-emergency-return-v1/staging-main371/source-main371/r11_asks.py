# ART-UI-11 MAIN371 (Claude): the ArtRequests / receipt state this version answers, read again before freezing (exec'd by r11_package.py with
# art, heads, UL, sha, json, os). 11-05 MAIN371 (Codex: MAIN369通过、完工补拍完成；常驻美术清单建立): staging-main369 passed and stays frozen (N369-01
# closed); merge the Session371 originals (完工拒写 / 重试, 1080 接手诊断台, real reopen first screens); 720 接手后底栏异常 and c-taken-wfail stay with
# engineering, never painted over; other uncaptured states stay 示意; 919 CR and the historical 2456 save never mixed; no new teaching round. The
# OPT-01 material sample is a separate delivery (ART-OPT-01-material-consistency-v1).
# 21:48 (before freezing) MAIN372 (Codex, in progress: 诊断台720p裁切定位与玩家完工拒写补拍) went on top; its Claude note: merge the valid completion /
# reopen pictures along the index, the 720 crop and the player completion failure wait for engineering (no small package for them), OPT-01 goes on.
import glob as _g
assert heads[0].startswith('## MAIN372') and '进行中' in heads[0], heads[:1]
assert not _g.glob(os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-*main372*')), 'a MAIN372 receipt exists: read it first'
_s2 = art[art.index(heads[0]):art.index(heads[1])]; assert _s2.count('**给Claude**') == 1, 'MAIN372 Claude note changed: read it first'
_n2 = _s2[_s2.index('**给Claude**'):]
for _w in ('MAIN371无新作者阻断', '沿原图索引合并有效完工/重进画面，720裁切与玩家完工拒写等工程新图，不为它重出小包', '继续清单OPT-01诊断台外壳/边框材质小样',
           '只做一组候选三机位静帧，保留网格/UV/屏幕/灯光/碰撞与冻结包，低并发CPU，不做长片'):
    assert _w in _n2, ('MAIN372 Claude note changed: read it first', _w)
heads = heads[1:]
assert heads[0].startswith('## MAIN371') and 'MAIN369通过' in heads[0], heads[:1]
_s1 = art[art.index(heads[0]):art.index(heads[1])]; assert _s1.count('**给Claude**') == 1, 'MAIN371 Claude ask changed: read it first'
_n1 = _s1[_s1.index('**给Claude**'):]
for _w in ('MAIN369通过，保持冻结，不重复修招聘模型或重出同包', '先按Session371索引合并完工拒写/重试、1080接手诊断台与实际重进首屏',
           '720接手后底栏异常由工程处理，c-taken-wfail仍缺，均不得改图伪造', '其余未拍状态保留示意，919CR与历史2456档不混',
           '只把本批有效原图合并收口，不再扩成新的教学轮次', '立即做清单OPT-01诊断台材质小样'):
    assert _w in _n1, ('MAIN371 Claude ask changed: read it first', _w)
assert heads[1].startswith('## MAIN370'), heads[:2]
HEADS3 = [l for l in art.splitlines() if l.startswith('## ')][:3]
_rp = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-session-main371-review.json'); _rv = json.load(open(_rp, encoding='utf-8'))
assert _rv['task'] == 'MAIN371' and _rv['packageSha256sums'] == '9b91f050161a67c876a73f352d8b6269dbef3b69da5389ad6fd3de76bf41e697' and not _rv['blockingAuthorRepairs']
assert _rv['closed'] == ['N369-01'] and _rv['shipping']['images'] == 12 and _rv['shipping']['fullFrameReusable'] == 11
_op1 = os.path.join(UL, 'Automation', 'Evidence', 'Session371', 'originals-for-claude.json'); _o1 = json.load(open(_op1, encoding='utf-8'))
assert sha(_op1) == _rv['shipping']['originalIndexSha256'] == 'f843c47c00d2572f29ae6b67e1dbb57505db7fb3e2b2c963f8199c340db364f8'
_op = os.path.join(UL, 'Automation', 'Evidence', 'Session369', 'originals-for-claude.json'); _o = json.load(open(_op, encoding='utf-8'))
assert len(_o['images']) == 40
_pp1 = os.path.join(UL, 'Automation', 'Evidence', 'Session371', 'pending-captures.json'); _p1 = json.load(open(_pp1, encoding='utf-8'))
assert _p1['status'] == 'engineering-followup' and not _p1['authorRepairRequired'] and len(_p1['items']) == 3
RECEIPT371 = {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-session-main371-review.json', 'sha256': sha(_rp), 'closed': _rv['closed'],
              'originals371': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Session371/originals-for-claude.json', 'sha256': sha(_op1), 'images': 12, 'used': 11,
                               'excluded': 'Session370/shipping/720/takeover-console-after.png（底栏裁切，整幅不通过）'},
              'originals369': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Session369/originals-for-claude.json', 'sha256': sha(_op)},
              'pendingCaptures': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Session371/pending-captures.json', 'sha256': sha(_pp1), 'items': _p1['items']}}
