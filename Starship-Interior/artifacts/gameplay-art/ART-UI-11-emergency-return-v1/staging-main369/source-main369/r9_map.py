# ART-UI-11 MAIN369 (Claude): writes frame-map.md - the continuous acceptance session (the order r9_shots.js "acceptance" walks) and, for every
# state, the picture it shows (package or Crew368 evidence path, SHA), its 档 and its kind (原图 / 派生 / 示意), the Crew368 originals used or
# left out, and the missing pictures. Generated from data/session-states.json + data/r9.json, so the map cannot drift from the session.
# Usage: python r9_map.py <work dir>
import sys, os, json
W = sys.argv[1]
D = json.load(open(os.path.join(W, 'data', 'session-states.json'), encoding='utf-8')); X = json.load(open(os.path.join(W, 'data', 'r9.json'), encoding='utf-8'))
S = D['states']
def pic(sid, t='1080'):
    s = S[sid]
    if not s.get('img'): return '—', '—'
    m = X['images']['%s-%s.png' % (s['img'], t)]
    where = 'Crew368/shipping/%s/%s.png' % (t, s['img']) if m['package'] == 'Crew368' else '%s/player/%s-%s.png' % (m['package'], s['img'], t)
    return where, m['sha256'][:8]
def kind(sid):
    s = S[sid]; src = s['src'] if isinstance(s['src'], str) else s['src']['1080'] + ' / 720：' + s['src']['720']
    return src
ACC = [('c-damaged', 'Enter → 去向框 → 启明港 → 长按 C'), ('c-inspect', '补给 6 → 长按 Enter 购买 1 件'), ('t-c-bought', '船员 4'),
       ('t-c-crew', '检查点失败一次 → Enter'), ('t-c-crew-fk', '退出重进'), ('r-hire-first', 'E 进入船内'), ('t-c-crew', '长按 Enter 雇佣（一次）'),
       ('t-c-crew-s0', '轮机员负责 → Enter 授权泵芯'), ('t-c-crew-a1', 'F3'), ('c-equipped', '写盘失败一次 → 长按 Enter 派工'), ('c-equipped-fc', '退出重进'),
       ('r-send-first', 'E'), ('c-equipped', '长按 Enter 派工（一次）'), ('c-going', '检查点失败一次 → 撤回派工'), ('c-going-cancel-fk', '撤回派工（一次）'),
       ('c-cancelled', 'Enter 再派 → 下一时刻'), ('c-arrived', '写盘失败一次 → 长按 Enter 授权'), ('c-arrived-auth-fc', '退出重进'), ('r-auth-first', 'E'),
       ('c-arrived', '长按 Enter 授权（一次）'), ('c-isolate', '下一时刻'), ('c-bypass', '720：等待；1080：离座接手 → 1 接手抢修 → 1 接通应急旁路'),
       ('c-patched', 'F2 → Enter 续运'), ('t-crew-depart', '下一时刻'), ('t-crew-arrive', '长按 Enter 交付'), ('t-crew-unload', '账本 5 → 退出重进'), ('c-ledger', '—')]
assert all(a in S for a, _ in ACC)
L = ['# 连续验收会话与画面映射（ART-UI-11 MAIN369）', '',
     '本文件由 `source-main369/r9_map.py` 从 `data/session-states.json` 与 `data/r9.json` 生成，与会话数据一致。',
     '- 画面一律按路径引用，不复制：',
     '  - 363 / 364 / 366 冻结包的 `player/`；',
     '  - Crew368 证据目录 `Starship-Unreal-Lab/Automation/Evidence/Crew368/shipping/<档位>/`。',
     '- SHA 均已核对：冻结包对照其 SHA256SUMS，Crew368 对照 `originals-for-claude.json`。', '',
     '## 1 连续验收会话（session.html · 章节「派人档 · 返港补给」起，两档各走一遍，r9_shots.js `acceptance`）', '',
     '| # | 状态 | 页面 | 档 | 画面（1080） | 来源 | 下一步操作 |', '|---|---|---|---|---|---|---|']
for k, (sid, op) in enumerate(ACC, 1):
    w, h = pic(sid); L.append('| %d | `%s` | %s | %s | %s `%s` | %s | %s |' % (k, sid, S[sid]['title'], D['money'][S[sid]['at']]['run'], w, h, kind(sid), op))
L += ['', '档切换都在同一数值处发生（919 CR、柜内 1）。侧栏「档」一行随状态变化：',
      '- 船员页与 Crew368 原图为「验收档（Crew368 独立合成）」；',
      '- 柜内 1 件、已到诊断台、作业中及以后为「派人档」（Drive364 整趟）。',
      '两档不拼成同一存档，图上数字未改。', '',
      '## 2 全部状态的画面', '', '| 状态 | 页面 | 档 | 画面（1080） | SHA | 来源（标注） | 示意提示框 |', '|---|---|---|---|---|---|---|']
for sid in S:
    w, h = pic(sid); s = S[sid]
    nb = '%s「%s」' % ('顶部警示' if s.get('noticeKind') == 'alert' else '顶部通知', s['notice']) if s.get('notice') else ''
    L.append('| `%s` | %s | %s | %s | `%s` | %s | %s |' % (sid, s['title'], D['money'][s['at']]['run'], w, h, kind(sid), nb))
used = {}
for sid, s in S.items():
    if s.get('img') and X['images']['%s-1080.png' % s['img']]['package'] == 'Crew368': used.setdefault(s['img'], []).append(sid)
L += ['', '## 3 Crew368 原图（每档 20 张）', '', '| 原图 | 阶段 | 顶部警示 / 通知 | 用于状态 | SHA 1080 / 720 |', '|---|---|---|---|---|']
for i, sids in used.items():
    a, b = X['images'][i + '-1080.png'], X['images'][i + '-720.png']
    L.append('| `%s` | %d%s | %s | %s | `%s` / `%s` |' % (i, a['phase'], ' · 新进程首屏' if a['firstScreen'] else '', a['alert'] or a['toast'] or '—', '、'.join('`%s`' % x for x in sids), a['sha256'][:8], b['sha256'][:8]))
for i, why in X['crew368']['unused'].items(): L.append('| `%s` | — | — | 未用：%s | — |' % (i, why))
miss = [sid for sid, s in S.items() if (s['src'] if isinstance(s['src'], str) else s['src']['1080']).startswith('示意')]
L += ['', '## 4 缺图（仍为示意，待工程补拍；不伪造实拍）', '', '| 状态 | 页面 | 现在显示 |', '|---|---|---|']
for sid in miss: L.append('| `%s` | %s | %s |' % (sid, S[sid]['title'], kind(sid)))
L += ['', '另缺（回执 limits）：',
      '- 后台作业完成拒写的实机画面；',
      '- 接手后的诊断台；',
      '- 石脊卸货 / BR-001 结算单；',
      '- 任务结算后的重进首屏；',
      '- 「正在隔离」时离座接手；',
      '- 首屏进入船内到入座、切页的过程。',
      '以上实机画面都不在本批 40 张里。', '',
      'MAIN370 已排队、尚未拍出的 12 张见 `Automation/Evidence/Session370/pending-captures.json`（队列 93 / 94，同一 919 CR 验收档）：',
      '- 轮机员完工拒写 / 原位重试；',
      '- 完工后重进首屏；',
      '- 接手后诊断台、接手完成；',
      '- 接手完成后重进首屏。',
      '收到原图索引后，按状态与 SHA 替换对应示意：`c-bypass-wfail`、`c-taken-wfail` 等。']
open(os.path.join(W, 'frame-map.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
print('FRAME_MAP acceptance', len(ACC), 'states', len(S), 'crew368 used', len(used), 'missing', len(miss))
