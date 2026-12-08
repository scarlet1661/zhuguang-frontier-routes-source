# ART-UI-11 MAIN372 (Claude): writes frame-map.md - the continuous acceptance session (the order r12_shots.js "acceptance" walks, 1080 path) and,
# for every state, the picture it shows per tier (package or evidence path, SHA), its 档 and its kind (原图 / 派生 / 示意), the 验收档 originals
# used or left out, and the missing pictures. Generated from data/session-states.json + data/r12.json, so the map cannot drift from the session.
# Usage: python r12_map.py <work dir>
import sys, os, json
W = sys.argv[1]
D = json.load(open(os.path.join(W, 'data', 'session-states.json'), encoding='utf-8')); X = json.load(open(os.path.join(W, 'data', 'r12.json'), encoding='utf-8'))
S = D['states']
EV = {'Crew368': 'Crew368/shipping', 'Session370': 'Session370/shipping', 'Session372': 'Session372/terminal/shipping'}
def pic(sid, t='1080'):
    s = S[sid]
    if not s.get('img'): return '—', '—'
    m = X['images']['%s-%s.png' % (s['img'], t)]
    where = '%s/%s/%s' % (EV[m['package']], t, m['file']) if m['package'] in EV else '%s/player/%s' % (m['package'], m['file'])
    return where, m['sha256'][:8]
def run(sid):
    a = S[sid]['at']
    return D['money'][a]['run'] if isinstance(a, str) else '1080：%s / 720：%s' % (D['money'][a['1080']]['run'], D['money'][a['720']]['run'])
def kind(sid):
    s = S[sid]; return s['src'] if isinstance(s['src'], str) else s['src']['1080'] + ' / 720：' + s['src']['720']
ACC = [('c-damaged', 'Enter → 去向框 → 启明港 → 长按 C'), ('c-inspect', '补给 6 → 长按 Enter 购买 1 件'), ('t-c-bought', '船员 4'),
       ('t-c-crew', '检查点失败一次 → Enter'), ('t-c-crew-fk', '退出重进'), ('r-hire-first', 'E 进入船内'), ('t-c-crew', '长按 Enter 雇佣（一次）'),
       ('t-c-crew-s0', '轮机员负责 → Enter 授权泵芯'), ('t-c-crew-a1', 'F3'), ('c-equipped', '写盘失败一次 → 长按 Enter 派工'), ('c-equipped-fc', '退出重进'),
       ('r-send-first', 'E'), ('c-equipped', '长按 Enter 派工（一次）'), ('c-going', '检查点失败一次 → 撤回派工'), ('c-going-cancel-fk', '撤回派工（一次）'),
       ('c-cancelled', 'Enter 再派 → 下一时刻'), ('c-arrived', '写盘失败一次 → 长按 Enter 授权'), ('c-arrived-auth-fc', '退出重进'), ('r-auth-first', 'E'),
       ('c-arrived', '长按 Enter 授权（一次）'), ('c-isolate', '下一时刻'), ('c-bypass', '1080：离座接手（720：等待 → c-patched → F2）'),
       ('c-console', '长按 1 接手抢修（一次）'), ('c-taken', '1 接通应急旁路'), ('c-tdone', 'Esc 离开终端'), ('c-done-x', 'F2 → Enter 续运'),
       ('t-crew-depart', '下一时刻'), ('t-crew-arrive', '长按 Enter 交付'), ('t-crew-unload', '账本 5 → 退出重进'), ('c-ledger', '—')]
assert all(a in S for a, _ in ACC)
L = ['# 连续验收会话与画面映射（ART-UI-11 MAIN372）', '',
     '本文件由 `source-main372/r12_map.py` 从 `data/session-states.json` 与 `data/r12.json` 生成，与会话数据一致。',
     '- 画面一律按路径引用，不复制：',
     '  - 363 / 364 / 366 冻结包的 `player/`；',
     '  - 工程证据目录 `Starship-Unreal-Lab/Automation/Evidence/` 下的 `Crew368/shipping/<档位>/`、`Session370/shipping/<档位>/`、`Session372/terminal/shipping/<档位>/`。',
     '- SHA 均已核对：冻结包对照其 SHA256SUMS，原图对照 Session369 / 371 / 372 的 `originals-for-claude.json`。', '',
     '## 1 连续验收会话（session.html · 章节「派人档 · 返港补给」起，两档各走一遍，r12_shots.js `acceptance`；下表为 1080 路径）', '',
     '| # | 状态 | 页面 | 档 | 画面（1080） | 来源 | 下一步操作 |', '|---|---|---|---|---|---|---|']
for k, (sid, op) in enumerate(ACC, 1):
    w, h = pic(sid); L.append('| %d | `%s` | %s | %s | %s `%s` | %s | %s |' % (k, sid, S[sid]['title'], run(sid), w, h, kind(sid), op))
L += ['', '档切换都在同一数值处发生，图上数字未改：',
      '- 验收档（Crew368 独立合成，919 CR）只在其原图状态上；派人档（Drive364 整趟，839 → 2456）在 364 / 366 画面上。',
      '- 切换点：',
      '  - 船员 4（919、柜内 1）；',
      '  - F3 / 到岗（919、柜内 1）；',
      '  - 完工失败（919、已预留）；',
      '  - 完工后续运（919、柜内 0、83% · 临修）。',
      '- 接手后诊断台两档都用 Session372 原图（替代旧 720 裁切图），玩家本人完工拒写、重试与首屏也是 Session372 原图，与轮机员完工拒写分开。', '',
      '## 2 全部状态的画面', '', '| 状态 | 页面 | 档 | 画面（1080） | 画面（720） | 来源（标注） | 示意提示框 |', '|---|---|---|---|---|---|---|']
for sid in S:
    w, h = pic(sid); w7, h7 = pic(sid, '720'); s = S[sid]
    nb = '%s「%s」' % ('顶部警示' if s.get('noticeKind') == 'alert' else '顶部通知', s['notice']) if s.get('notice') else ''
    L.append('| `%s` | %s | %s | %s `%s` | %s `%s` | %s | %s |' % (sid, s['title'], run(sid), w, h, w7, h7, kind(sid), nb))
used = {}
for sid, s in S.items():
    if not s.get('img'): continue
    for t in ('1080', '720'):
        m = X['images']['%s-%s.png' % (s['img'], t)]
        if m['package'] in EV: used.setdefault((m['package'], m['file']), {}).setdefault(t, set()).add(sid)
L += ['', '## 3 工程原图（验收档）', '', '| 原图 | 档位 | 阶段 | 顶部警示 / 通知 | 用于状态 |', '|---|---|---|---|---|']
for (pkg, f), tiers in sorted(used.items()):
    for t in ('1080', '720'):
        if t not in tiers: continue
        m = next(m for m in X['images'].values() if m['package'] == pkg and m['file'] == f and m['ref'].split('/')[-2] == t)
        L.append('| `%s/%s` | %s | %d%s | %s | %s |' % (EV[pkg], f, t, m['phase'], ' · 新进程首屏' if m['firstScreen'] else '', m['alert'] or m['toast'] or '—', '、'.join('`%s`' % x for x in sorted(tiers[t]))))
for i, why in X['crew368']['unused'].items(): L.append('| `Crew368/shipping/%s.png` | 两档 | — | — | 未用：%s |' % (i, why))
for i, why in X['session371']['excluded'].items():
    nm, tier = i.rsplit('-', 1); L.append('| `Session370/shipping/%s/%s.png` | %s | — | — | 未用：%s |' % (tier, nm, tier, why))
for i, why in X['session372']['notUsed'].items(): L.append('| `Session372/terminal/shipping/…/%s` | 两档 | — | — | 未用：%s |' % (i, why))
miss = [sid for sid, s in S.items() if (s['src'] if isinstance(s['src'], str) else s['src']['1080']).startswith('示意')]
L += ['', '## 4 缺图（仍为示意，待工程补拍；不伪造实拍）', '', '| 状态 | 页面 | 现在显示 |', '|---|---|---|']
for sid in miss: L.append('| `%s` | %s | %s |' % (sid, S[sid]['title'], kind(sid)))
L += ['', '另缺（MAIN372 回执 remaining；Session372 已补齐 720 接手后诊断台与玩家本人完工拒写 / 重试 / 首屏）：',
      '- 历史派人档石脊落坪卸货、BR-001 结算单、整趟结算后的重进首屏，以及同一历史派人档的部分前段；',
      '- 「正在隔离」与完工拒写时的离座接手；',
      '- 首屏进入船内到入座、切页的过程。']
open(os.path.join(W, 'frame-map.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
print('FRAME_MAP acceptance', len(ACC), 'states', len(S), 'originals used', len(used), 'missing', len(miss))
