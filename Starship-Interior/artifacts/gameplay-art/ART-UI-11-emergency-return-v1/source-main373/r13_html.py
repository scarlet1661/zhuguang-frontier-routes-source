# ART-UI-11 MAIN369 (Claude): one continuous acceptance session 招聘与职责 → 派工失败 / 原位重试 → 撤回 → 到岗授权 → 接手或完工 → 续运结算, with
#   N369-01 filled in from the Crew368 Shipping originals (Session369/originals-for-claude.json; frames by path + SHA, r9_build.py):
#   - the crew page is now its originals (空缺 / 在岗 × 职责 × 泵芯) with hot areas on the real buttons, not text cards;
#   - a failure with an original shows it as captured: checkpoint = top warning strip 保存失败 · 航行已暂停, crew commit = top toast
#     保存失败 · 这一步未生效, drive commit = top toast 保存失败，本次操作未生效。 The immediate command Message (native matrix copy) is kept in
#     the side note only - the next frame's FlightNotice replaces it;
#   - a failure without an original (解约 / 职责 / 泵芯, 已到岗撤回) keeps its unchanged frame and draws the sample box where the game puts it
#     (top strip / top toast), labelled 示意;
#   - 派工 now goes through its native stage 轮机员前往诊断台 (撤回 there, its two failures and 已撤回 are originals) before 已到诊断台; the
#     前往 cancel captures are never used for 已到岗撤回;
#   - 授权 (fresh or retried) shows 抢修包已预留 · 正在隔离 (original) before the 364 bypass frame;
#   - 退出重进 after a 雇佣 / 派工 / 授权 failure opens the captured new-process first screen (exterior, default camera); E = 进入船内 leads back
#     to the page before the failure (seat and tab change not captured, said so).
#   The 验收档 (Crew368 independent composite save: 启明港 919 CR / 柜内 1 / 石脊委托) is its own money row and label; the 派人档 frames
#   (Drive364 history, staging-main364 / 366) keep theirs. Switching between the two is shown on every state; no save is joined to another.
# MAIN367 / 368 kept: N367-01 (解约 clears hired), N367-02 (failure layers), native matrix copy (Crew368 failure-matrix.json), direct entry implies hired.
# MAIN371: the Session371 originals merged where the state matches (r11_build.py), nothing else re-made:
#   - 轮机员完工写盘失败 (c-bypass-wfail) is its original: top toast 保存失败，本次操作未生效。, 重试保存 on F3, the kit still reserved;
#   - 重试保存 → 临修完成 F3 in the 验收档 (c-done-x, original), reopen = its captured first screen, E back; F2 → 在途委托 switches to 派人档;
#   - 接手后诊断台 (c-taken) is the original at 1080; at 720 the original is not reusable (cut HUD) - the 364-derived frame stays, so the
#     state's money row is per tier (1080 验收档 / 720 派人档);
#   - 1 接通应急旁路 → 接手完成诊断台 (c-tdone, original; 无可执行操作, Esc back to the F3 page), reopen = its captured first screen;
#   - c-taken-wfail (玩家本人完工写盘失败) was not captured: still 示意, never the engineer's frame.
# MAIN372: the Session372 originals merged once (r12_build.py): 接手后诊断台 is its original at both tiers (no per-tier source / 档 row any more);
#   c-taken-wfail (玩家本人完工写盘失败) is its own original - top toast 保存失败，本次操作未生效。, 1 重试保存 - never the engineer's frame;
#   1 重试保存 → c-tretried (玩家完工重试成功后诊断台, original), reopen = its real first screen (r-tretried-first), E back to the completed F3 page.
# MAIN373: the Session373 originals merged once (r13_build.py) on the historical 派人档 chain only: 石脊落坪 (exterior) → 到港 → 交付写盘失败 /
#   重试交付 → 卸货中 → 货已离架 → 入库归位 → 卸货完成 (time steps) → 账本 (364) ↔ BR-001 结算单 ↔ 历史流水 → 真实结算后首屏 (E back to 账本).
#   839 CR before delivery, 2456 after; these frames never sit on the 919 验收档 or the 2536 自修档 rows. 离港 stays 示意 (not captured).
# Usage: python r13_html.py <source dir> <work dir> <游戏 root>
import sys, os, json, re
SRC, W, ROOT = sys.argv[1:4]
X = json.load(open(os.path.join(W, 'data', 'r13.json'), encoding='utf-8'))
NATIVE = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Crew368', 'native', '20261105-195339-979123')
FM = {f['name']: f for f in json.load(open(os.path.join(NATIVE, 'failure-matrix.json'), encoding='utf-8'))['failures']}
IMG = {}
for f, m in X['images'].items():
    k, t = f[:-4].rsplit('-', 1); IMG.setdefault(k, {})[t] = m.get('ref', 'player/' + f)
assert all(set(v) == {'720', '1080'} for v in IMG.values()), IMG
TIERLAB = {'720': '工程原图（派人档 · 720 轮机员做完）', '1080': '工程原图（派人档 · 1080 玩家接手）'}
CREWLAB = '工程原图（验收档 Crew368 · 919 CR / 柜内 1）'
CREWLAB2 = {'crew-empty': '工程原图（验收档 Crew368 · 载入后打开船员页，顶部为载入提示）',
            'crew-hire-failed-reopen-first': '工程原图（验收档 Crew368 · 新进程首屏，外视角；拍于雇佣检查点拒写后）',
            'crew-send-failed-reopen-first': '工程原图（验收档 Crew368 · 新进程首屏，外视角；拍于派工写盘拒写后）',
            'crew-authorize-failed-reopen-first': '工程原图（验收档 Crew368 · 新进程首屏，外视角；拍于授权写盘拒写后）',
            'crew-authorization-retried': '工程原图（验收档 Crew368 · 授权拒写后原位重试成功）',
            'worker-completion-failed': '工程原图（验收档 · 轮机员完工写盘失败）',
            'worker-completion-retried': '工程原图（验收档 · 完工重试成功后 F3；接手分支完工后存档相同）',
            'worker-completed-reopen-first': '工程原图（验收档 · 新进程首屏，外视角；拍于轮机员完工后）',
            'takeover-completed-console': '工程原图（验收档 · 接手完成后诊断台）',
            'takeover-completed-reopen-first': '工程原图（验收档 · 新进程首屏，外视角；拍于接手完工后）',
            'takeover-console-12': '工程原图（验收档 · 接手后诊断台）',
            'player-completion-failed': '工程原图（验收档 · 玩家本人完工写盘失败）',
            'player-completion-retried': '工程原图（验收档 · 玩家完工重试成功后诊断台）',
            'player-completed-reopen-first': '工程原图（验收档 · 新进程首屏，外视角；拍于玩家本人完工后）'}
HISTLAB = {'mine-landed': '工程原图（派人档历史链 · 石脊落坪外视）', 'mine-settled-reopen-first': '工程原图（派人档历史链 · 新进程首屏，外视角；拍于结算后）'}
def src(img):
    out = {}
    for t in ('720', '1080'):
        m = X['images']['%s-%s.png' % (img, t)]
        if m.get('run') == 'P': out[t] = '工程原图（自修档）'
        elif m.get('run') == 'L': out[t] = '工程原图（结算档）'
        elif m.get('run') == 'C4': out[t] = TIERLAB[t]
        elif m.get('run') == 'X': out[t] = CREWLAB2.get(img, CREWLAB)
        elif m.get('run') == 'H': out[t] = HISTLAB.get(img, '工程原图（派人档历史链 · Session373）')
        else: out[t] = '派生（1080 接手原图缩放）' if img == 'c-console' else '派生（接手后：改行与动作字）'
    return out if out['720'] != out['1080'] else out['720']
assert all(v['credits'] == 2456 for v in X['staging-main364']['crewSaves'].values())
XRUN = '验收档（Crew368 独立合成）'
MONEY = {
    'p0': {'run': '自修档', 'credits': '1010 CR', 'kits': '柜内 0', 'drive': '67%', 'order': '在船 · 交付地 石脊矿港'},
    'p1': {'run': '自修档', 'credits': '919 CR', 'kits': '柜内 1', 'drive': '67%', 'order': '在船 · 交付地 石脊矿港'},
    'p2': {'run': '自修档', 'credits': '919 CR', 'kits': '柜内 0', 'drive': '83% · 临修', 'order': '在船 · 交付地 石脊矿港'},
    'l1': {'run': '结算档（自修档续跑）', 'credits': '2536 CR', 'kits': '柜内 0', 'drive': '83% · 临修', 'order': '已结算 +1617 · 已实现 1526'},
    'c0': {'run': '派人档', 'credits': '1010 CR', 'kits': '柜内 0', 'drive': '67%', 'order': '在船 · 交付地 石脊矿港'},
    'c1': {'run': '派人档', 'credits': '919 CR', 'kits': '柜内 1', 'drive': '67%', 'order': '在船 · 交付地 石脊矿港'},
    'c2': {'run': '派人档', 'credits': '919 CR', 'kits': '柜内 1 · 已预留', 'drive': '0% · 正在接通旁路', 'order': '在船 · 交付地 石脊矿港'},
    'c3': {'run': '派人档', 'credits': '919 CR', 'kits': '柜内 1 · 已预留', 'drive': '0% · 已隔离', 'order': '在船 · 交付地 石脊矿港'},
    'c4': {'run': '派人档', 'credits': '919 CR', 'kits': '柜内 0', 'drive': '83% · 临修', 'order': '在船 · 交付地 石脊矿港'},
    'c5': {'run': '派人档', 'credits': '839 CR', 'kits': '柜内 0', 'drive': '83% · 临修', 'order': '在船 · 交付地 石脊矿港'},
    'c6': {'run': '派人档', 'credits': '2456 CR', 'kits': '柜内 0', 'drive': '83% · 临修', 'order': '已结算 +1617 · 已实现 1446'},
    'x1': {'run': XRUN, 'credits': '919 CR', 'kits': '柜内 1', 'drive': '67%', 'order': '在船 · 交付地 石脊矿港'},
    'x2': {'run': XRUN, 'credits': '919 CR', 'kits': '柜内 1 · 已预留', 'drive': '67% · 正在隔离', 'order': '在船 · 交付地 石脊矿港'},
    'xb': {'run': XRUN, 'credits': '919 CR', 'kits': '柜内 1 · 已预留', 'drive': '0% · 正在接通旁路', 'order': '在船 · 交付地 石脊矿港'},
    'x3': {'run': XRUN, 'credits': '919 CR', 'kits': '柜内 1 · 已预留', 'drive': '0% · 已隔离', 'order': '在船 · 交付地 石脊矿港'},
    'xd': {'run': XRUN, 'credits': '919 CR', 'kits': '柜内 0', 'drive': '83% · 临修', 'order': '在船 · 交付地 石脊矿港'}}
def ats(s): return list(s['at'].values()) if isinstance(s['at'], dict) else [s['at']]
def AT(s, t): return s['at'][t] if isinstance(s['at'], dict) else s['at']
ROWS = [['run', '档'], ['credits', '余额'], ['kits', '抢修包'], ['drive', '右推进'], ['order', 'BR-001']]
S = {}
def st(sid, img, title, note, at, **kw):
    over = kw.pop('srcOverride', None)
    s = {'img': img, 'title': title, 'note': note, 'at': at, 'src': over or (src(img) if img else '示意（无此时刻画面）')}; s.update(kw)
    if not img: s['kind'] = 'text'
    S[sid] = s
# ---- main line (staging-main364, unchanged)
st('p-damaged', 'p-damaged', '航行中缺件', '右推进受损，柜内 0 件，临修缺件。', 'p0', primary='act:helm', on={'act:helm': 'p-choice'})
st('p-choice', 'p-choice', '去向框：默认交付地', '按 C 直接去交付地；选启明港返港补件。', 'p0', on={'dest:shiji': 'p-choice', 'dest:haven': 'p-haven', 'act:depart': 't-direct'})
st('p-haven', 'p-haven', '去向框：选启明港', '启明港有船坞，有抢修包。', 'p0', on={'dest:shiji': 'p-choice', 'dest:haven': 'p-haven', 'act:depart': 'p-resumed'})
st('t-direct', None, '带伤直达（另一条路）', '带伤直达的落坪与结算见 staging-main339r1（另一档）。', 'p0', cardTitle='续航石脊矿港',
   cardLines=['右推进 67%，上限 170 m/s'], cardActions=[['返回去向框', 'p-choice']], esc='p-choice')
st('p-resumed', 'p-resumed', '续航启明港', '去向 启明港，交付地 石脊矿港。', 'p0', next='p-inspect', nextLine='到达启明港')
st('p-inspect', 'p-inspect', '启明港 · 船坞检测', '船坞只检测和报价预览。', 'p0', primary='act:quote', on={'act:quote': 'p-quote', 'nav:补给': 'p-supply', 'tab:F3': 'p-nokit'},
   redirect={'bought': 'p-equipped'})
st('p-quote', 'p-quote', '彻修报价预览', '港供件与工时待定，确认彻修不可用。', 'p0', on={'act:own': 'p-own', 'act:cancel': 'p-inspect'}, refuse={'act:yard': '港供件与工时待定'},
   toastRefuse=['act:yard'], esc='p-inspect')
st('p-own', 'p-own', '彻修报价预览（自备件）', '工时待定，确认彻修不可用。', 'p0', on={'act:port': 'p-quote', 'act:cancel': 'p-inspect'}, refuse={'act:yard': '工时待定'},
   toastRefuse=['act:yard'], esc='p-inspect')
st('p-nokit', 'p-nokit', '靠港缺件', '柜内 0 件；查看港口补给。', 'p0', primary='act:supply', on={'act:supply': 'p-supply'}, redirect={'bought': 'p-equipped'})
st('p-supply', 'p-supply', '启明港补给', '抢修包单价 91 CR（本港当期报价）。', 'p0', primary='act:buy', on={'act:buy': 'p-equipped'}, fails={'act:buy': 'p-retry'},
   redirect={'bought': 'p-equipped'}, reopen='p-supply')
st('p-retry', 'p-retry', '买包未保存：原位重试', '余额与柜内不变；再按「购买 1 件」。', 'p0', primary='act:buy', on={'act:buy': 'p-equipped'}, fails={'act:buy': 'p-retry'},
   redirect={'bought': 'p-equipped'}, reopen='p-supply')
st('p-equipped', 'p-equipped', '柜内 1 件', '抢修包入柜 · −91 CR。去诊断台。', 'p1', sets=['bought'], primary='act:self', on={'act:self': 't-self'}, redirect={'installed': 'p-patched'},
   reopen='p-equipped')
st('t-self', None, '诊断台：自己修', '「抢修右推进」开工并预留柜内这件。', 'p1', implies=['bought'], cardTitle='系统诊断台', cardLines=['右推进　67%', '抢修包　柜内 1 件'],
   cardActions=[['1 抢修右推进', 't-self2']], keys={'1': ['1 抢修右推进', 't-self2']}, esc='p-equipped', redirect={'installed': 'p-patched'})
st('t-self2', None, '诊断台：已隔离', '「接通应急旁路」站台约 4 秒，完成时扣件一次。', 'p1', implies=['bought'], cardTitle='系统诊断台',
   cardLines=['右推进　0% · 已隔离', '抢修包　柜内 · 已预留'], cardActions=[['1 接通应急旁路', 'p-patched']], keys={'1': ['1 接通应急旁路', 'p-patched']},
   redirect={'installed': 'p-patched'})
st('p-patched', 'p-patched', '临修完成', '柜内 0 件；只扣这一件，不再扣钱。', 'p2', implies=['bought'], sets=['installed'], on={'tab:F2': 'p-stopover'}, reopen='p-patched')
st('p-stopover', 'p-stopover', '在途委托：续运', '原合同不变：去向 石脊矿港，净收入上限 1617 CR。', 'p2', implies=['bought', 'installed'], primary='act:resume',
   on={'act:resume': 't-depart'}, reopen='p-stopover')
st('t-depart', None, '续运至石脊矿港', '续运走正常离港。', 'p2', implies=['bought', 'installed'], cardTitle='离港 · 去向 石脊矿港', cardLines=['右推进 83% · 临修，上限 175 m/s'],
   next='t-arrive', nextLine='到达石脊矿港')
DELIVER = dict(cardActions=[['交付并卸货', 'act:deliver']], primary='act:deliver')
st('t-arrive', None, '石脊矿港 · 已着陆', '交付只提交一次。', 'p2', implies=['bought', 'installed'], cardTitle='石脊矿港 · 已着陆', cardLines=['BR-001 · 货舱 8 U'],
   on={'act:deliver': 't-unload'}, fails={'act:deliver': 't-fail'}, redirect={'paid': 'l-settled'}, reopen='t-arrive', **DELIVER)
st('t-fail', None, '交付未保存', '货物、余额、账本不变；重进仍在着陆。', 'p2', implies=['bought', 'installed'], cardTitle='石脊矿港 · 保存暂停',
   cardLines=['交付保存失败，货物和余额未变。'], cardActions=[['重试交付', 'act:deliver']], primary='act:deliver', labels={'act:deliver': '重试交付'},
   on={'act:deliver': 't-unload'}, fails={'act:deliver': 't-fail'}, redirect={'paid': 'l-settled'}, reopen='t-arrive')
st('t-unload', None, '交付完成 · 卸货', '回执 1687 − 70 = 1617 CR。', 'l1', implies=['bought', 'installed'], sets=['paid'], cardTitle='石脊矿港 · 卸货',
   cardLines=['交付完成 · +1617 CR'], cardActions=[['账本 5', 'nav:账本']], on={'nav:账本': 'l-settled'}, reopen='l-settled')
st('l-settled', 'l-settled', '账本 · 最近结算', '委托净收 1617、维修支出 91、已实现 1526；无船员，不列船员支出。原图在重进后拍摄。', 'l1', implies=['bought', 'installed'],
   sets=['paid'], on={'hist': 'l-history'}, reopen='l-settled', labels={'hist': '展开历史流水'}, reopenCaptured=True)
st('l-history', 'l-history', '账本 · 历史流水', '抢修包 −91 CR 一行，临修 0 CR 一行，BR-001 +1617 CR 一行。', 'l1', implies=['bought', 'installed', 'paid'],
   on={'hist': 'l-settled'}, reopen='l-settled', labels={'hist': '收起历史流水'})
# ---- 派人档 (MAIN364 runs: 720 = 轮机员做完, 1080 = 玩家接手; same money) - one whole transport
st('c-damaged', 'c-damaged', '派人档：航行中缺件', '右推进受损，柜内 0 件。', 'c0', primary='act:helm', on={'act:helm': 'c-choice'})
st('c-choice', 'c-choice', '派人档：去向框', '默认交付地；选启明港返港。', 'c0', on={'dest:shiji': 'c-choice', 'dest:haven': 'c-haven', 'act:depart': 't-c-direct'})
st('c-haven', 'c-haven', '派人档：选启明港', '启明港有船坞，有抢修包。', 'c0', on={'dest:shiji': 'c-choice', 'dest:haven': 'c-haven', 'act:depart': 'c-resumed'})
st('t-c-direct', None, '派人档：带伤直达', '本档未走这条路。', 'c0', cardTitle='续航石脊矿港', cardLines=['右推进 67%，上限 170 m/s'], cardActions=[['返回去向框', 'c-choice']],
   esc='c-choice')
st('c-resumed', 'c-resumed', '派人档：续航启明港', '去向 启明港，交付地 石脊矿港。', 'c0', next='c-inspect', nextLine='到达启明港')
st('c-inspect', 'c-inspect', '派人档：船坞检测', '船坞只检测和报价预览。', 'c0', primary='act:quote', on={'act:quote': 'c-quote', 'nav:补给': 't-c-supply'}, redirect={'cbought': 't-c-bought'})
st('c-quote', 'c-quote', '派人档：彻修报价预览', '港供件与工时待定，确认彻修不可用。', 'c0', on={'act:own': 'c-own', 'act:cancel': 'c-inspect'}, refuse={'act:yard': '港供件与工时待定'},
   toastRefuse=['act:yard'], esc='c-inspect')
st('c-own', 'c-own', '派人档：报价预览（自备件）', '自备件缺件，工时待定，确认彻修不可用。', 'c0', on={'act:port': 'c-quote', 'act:cancel': 'c-inspect'}, refuse={'act:yard': '工时待定'},
   toastRefuse=['act:yard'], esc='c-inspect')
BUY = dict(cardActions=[['购买 1 件', 'act:buy']], primary='act:buy', on={'act:buy': 't-c-bought'}, fails={'act:buy': 't-c-supply-fail'}, redirect={'cbought': 't-c-bought'},
           reopen='t-c-supply')
st('t-c-supply', None, '派人档：启明港补给', '本档补给页未拍。单价取本港当期报价（91 CR）。', 'c0', cardTitle='启明港 · 补给', cardLines=['备件柜　0 / 2', '抢修包　单价 91 CR'], **BUY)
st('t-c-supply-fail', None, '派人档：买包未保存', '余额与柜内不变；再按「购买 1 件」。', 'c0', cardTitle='启明港 · 补给',
   cardLines=['抢修包　单价 91 CR', '保存失败，本次操作未生效。'], **BUY)
st('t-c-bought', None, '派人档：已买 1 件', '只扣这一次。', 'c1', sets=['cbought'], cardTitle='启明港 · 补给', cardLines=['备件柜　1 / 2', '抢修包入柜 · −91 CR'],
   cardActions=[['船员 4', 'nav:船员']], on={'nav:船员': 't-c-crew'}, reopen='t-c-bought')
# 船员 4 (Crew299): 雇佣 is free (crew_hire 0); 职责 / 泵芯 are the cold-chain policy (crew_policy 0), not the drive repair (F3 派工 → 授权使用抢修包).
# Copy: COPY = the immediate command Message (native failure matrix); STABLE = what stays on screen (Crew368 originals: alert / toast).
COPY = {'crew': {'checkpoint': '保存失败，船员指令未生效。', 'commit': '保存失败，本次操作未生效。'}, 'drive': {'checkpoint': '保存失败，航行已暂停。', 'commit': '保存失败，本次操作未生效。'}}
STABLE = {'crew': {'checkpoint': ('alert', '保存失败 · 航行已暂停'), 'commit': ('notice', '保存失败 · 这一步未生效')},
          'drive': {'checkpoint': ('alert', '保存失败 · 航行已暂停'), 'commit': ('notice', '保存失败，本次操作未生效。')}}
LAY = {'checkpoint': 'k', 'commit': 'c'}; LAYN = {'checkpoint': '检查点', 'commit': '指令写盘'}
assert all(FM['%s-%s' % (c, l)]['expected'] == COPY['crew' if not c.startswith('drive') else 'drive'][l] for c in ('hire', 'dismiss', 'assist', 'standby', 'parts', 'no_parts',
           'drive_send_starboard', 'drive_cancel', 'drive_authorize') for l in ('checkpoint', 'commit')), 'copy differs from the native failure matrix'
assert all(FM['%s-checkpoint' % c]['flightNotice'] == '保存失败，航行已暂停。' for c in ('hire', 'dismiss', 'assist', 'standby', 'parts', 'no_parts'))
def two(base): return {lay: '%s-f%s' % (base, LAY[lay]) for lay in LAY}
def shown(grp, lay): k, c = STABLE[grp][lay]; return '顶部%s「%s」' % ('警示' if k == 'alert' else '通知', c)
def said(grp, lay): return '即时返回「%s」%s。' % (COPY[grp][lay], '被航行提示刷新，不留在画面上' if lay == 'checkpoint' else '，画面以顶部通知为准')
HIRE = dict(primary='act:hire', on={'act:hire': 't-c-crew-s0'}, fails={'act:hire': two('t-c-crew')})
st('t-c-crew', 'crew-empty', '派人档：雇佣轮机员', '画面换验收档（Crew368 独立档，同为 919 CR、柜内 1）。雇佣不收钱；离港时预留工资 80。', 'x1', implies=['cbought'], clears=['hired'],
   memo='crew', reopen='t-c-crew', **HIRE)
for lay in LAY:
    st('t-c-crew-f' + LAY[lay], 'crew-hire-%s-failed' % lay, '雇佣未保存（%s）' % LAYN[lay], '%s；未签约，钱货不变；再按「雇佣轮机员」。%s' % (shown('crew', lay), said('crew', lay)),
       'x1', implies=['cbought'], reopen='r-hire-first', **HIRE)
st('r-hire-first', 'crew-hire-failed-reopen-first', '重进首屏：雇佣未保存后', '新进程默认外视角，读回仍未雇。进入船内后打开靠港 F2 · 船员 4（入座与切页画面未拍）。', 'x1',
   implies=['cbought'], clears=['hired'], on={'act:enter': 't-c-crew'}, reopen='r-hire-first', reopenCaptured=True)
CREWIMG = {'s0': 'crew-hired-standby', 'a0': 'crew-assist', 'a1': 'crew-pump-authorized', 's1': 'crew-player-duty'}
for duty in ('s', 'a'):
    for parts in (0, 1):
        sid = 't-c-crew-%s%d' % (duty, parts); on = {'tab:F3': 'c-equipped', 'act:dismiss': 't-c-crew'}
        on['act:parts' if not parts else 'act:noparts'] = 't-c-crew-%s%d' % (duty, 1 - parts)
        if duty == 's': on['act:assist'] = 't-c-crew-a%d' % parts
        else: on['act:standby'] = 't-c-crew-s%d' % parts
        fails = {a: two(sid) for a in on if a != 'tab:F3'}; img = CREWIMG['%s%d' % (duty, parts)]
        kw = dict(implies=['cbought', 'hired'], sets=['hired'], memo='crew', primary='act:parts' if not parts else 'act:noparts', on=on, fails=fails, reopen=sid)
        st(sid, img, '派人档：轮机员在岗（%s · %s）' % ('由你接管' if duty == 's' else '轮机员负责', '泵芯已授权' if parts else '泵芯未授权'),
           '职责与泵芯只管冷链维修；推进抢修在 F3 派工、授权使用抢修包。' + ('' if sid != 't-c-crew-s0' else ' 即时返回「轮机员已签约 · 每航程80 CR，当前待命。」不留在画面上。'), 'x1', **kw)
        for lay in LAY:
            k_, c_ = STABLE['crew'][lay]
            st('%s-f%s' % (sid, LAY[lay]), img, '船员指令未保存（%s）' % LAYN[lay], '仍在岗，职责与授权不变；原按钮再按一次。' + said('crew', lay), 'x1', notice=c_, noticeKind=k_,
               srcOverride='示意（指令前同一页原图；提示按雇佣%s拒写实拍的位置与文字）' % LAYN[lay], **kw)
# ---- 派工 → 前往诊断台 → 已到诊断台 → 授权 (Crew368 originals where the state matches; 364 frames for 柜内 1 件 / 已到诊断台 / 作业中 on)
DISP = dict(implies=['cbought', 'hired'], primary='act:dispatch', on={'act:dispatch': 'c-going', 'tab:F2': 'last:crew'}, fails={'act:dispatch': two('c-equipped')},
            redirect={'cinstalled': 'c-patched'})
st('c-equipped', 'c-equipped', '派人档：柜内 1 件', '画面回派人档（364）。轮机员在岗；离座检修见主线。', 'c1', sets=['hired'], clears=['requested'], reopen='c-equipped', **DISP)
for lay in LAY:
    st('c-equipped-f' + LAY[lay], 'crew-send-%s-failed' % lay, '派工未保存（%s）' % LAYN[lay], '%s；没有派工请求，柜内这件未预留；原按钮再按一次。' % shown('drive', lay), 'x1',
       reopen='r-send-first', **DISP)
st('r-send-first', 'crew-send-failed-reopen-first', '重进首屏：派工未保存后', '新进程默认外视角，读回仍无派工请求。进入船内后打开作业 F3（入座与切页画面未拍）。', 'x1',
   implies=['cbought', 'hired'], clears=['requested'], on={'act:enter': 'c-equipped'}, reopen='r-send-first', reopenCaptured=True)
GO = dict(implies=['cbought', 'hired', 'requested'], on={'act:cancel': 'c-cancelled', 'tab:F2': 'last:crew'}, fails={'act:cancel': two('c-going-cancel')}, labels={'act:cancel': '撤回派工'},
          next='c-arrived', nextLine='轮机员到达诊断台', redirect={'cinstalled': 'c-patched'}, reopen='c-going')
st('c-going', 'crew-dispatched', '轮机员前往诊断台', '派工已存：请求在，柜内这件未预留；到岗前不能授权，可以撤回。', 'x1', sets=['requested'], **GO)
for lay in LAY:
    st('c-going-cancel-f' + LAY[lay], 'crew-cancel-%s-failed' % lay, '撤回未保存（%s · 前往诊断台）' % LAYN[lay],
       '%s；派工请求仍在，轮机员继续前往；原按钮再按一次。' % shown('drive', lay), 'x1', **GO)
st('c-cancelled', 'crew-cancelled', '已撤回派工', '请求已撤回，柜内这件未动、不扣；可再派。', 'x1', clears=['requested'], reopen='c-equipped', **DISP)
ARR = dict(implies=['cbought', 'hired', 'requested'], primary='act:authorize', on={'act:authorize': 'c-isolate', 'act:cancel': 'c-cancelled'},
           fails={'act:authorize': two('c-arrived-auth'), 'act:cancel': two('c-arrived-cancel')}, labels={'act:cancel': '撤回派工'}, redirect={'cinstalled': 'c-patched'})
st('c-arrived', 'c-arrived', '轮机员已到诊断台', '画面回派人档（364）。授权才预留这件；撤回派工不扣。', 'c1', sets=['requested'], reopen='c-arrived', **ARR)
for lay in LAY:
    st('c-arrived-auth-f' + LAY[lay], 'crew-authorize-%s-failed' % lay, '授权未保存（%s）' % LAYN[lay], '%s；没有工单，柜内这件未预留；原按钮再按一次。' % shown('drive', lay), 'x1',
       reopen='r-auth-first', **ARR)
    k_, c_ = STABLE['drive'][lay]
    st('c-arrived-cancel-f' + LAY[lay], 'c-arrived', '撤回未保存（%s · 已到岗）' % LAYN[lay], '派工请求仍在；原按钮再按一次。', 'c1', notice=c_, noticeKind=k_,
       srcOverride='示意（已到岗撤回失败未拍；画面为失败前同一状态，提示按派工%s拒写实拍的位置与文字）' % LAYN[lay], reopen='c-arrived', **ARR)
st('r-auth-first', 'crew-authorize-failed-reopen-first', '重进首屏：授权未保存后', '新进程默认外视角，读回仍有派工请求、没有工单。进入船内后打开作业 F3（入座与切页画面未拍）。', 'x1',
   implies=['cbought', 'hired', 'requested'], on={'act:enter': 'c-arrived'}, reopen='r-auth-first', reopenCaptured=True)
st('c-isolate', 'crew-authorization-retried', '授权已存：轮机员隔离右推进', '柜内这件已预留，未扣。隔离后轮机员接通旁路；此刻离座接手的画面未拍，按「下一时刻」。', 'x2',
   implies=['cbought', 'hired'], sets=['authorized'], clears=['requested'], next='c-bypass', nextLine='轮机员完成隔离', redirect={'cinstalled': 'c-patched'}, reopen='c-isolate')
st('c-bypass', 'c-bypass', '轮机员作业中', '画面回派人档（364）。等待：轮机员做完（720 实拍）；离座接手：去诊断台（1080 实拍）。', 'c2', implies=['cbought', 'hired'], sets=['authorized'],
   clears=['requested'], on={'act:takeover': 'c-console'}, next='c-patched', nextLine='轮机员接通旁路', nextFails='c-bypass-wfail', redirect={'cinstalled': 'c-patched'}, reopen='c-bypass')
# MAIN368 worker-completion layer (the only place the worker retries are used): the engineer's completing save fails - F3 shows 轮机员 保存失败 and
# 重试保存 (drive_crew_retry); after 接手 the player's completing save fails - the console offers 1 重试保存 (drive_retry). The kit stays reserved.
st('c-bypass-wfail', 'worker-completion-failed', '轮机员完工未保存', '画面换验收档。顶部通知「保存失败，本次操作未生效。」；这件仍预留、未扣，右推进仍带伤；按「重试保存」完成一次。'
   '此刻离座接手未接入会话。', 'xb', implies=['cbought', 'hired', 'authorized'], primary='act:crewretry', on={'act:crewretry': 'c-done-x'}, labels={'act:crewretry': '重试保存'})
DONE = ['cbought', 'hired', 'authorized']
st('c-done-x', 'worker-completion-retried', '临修完成（验收档）', '只扣这一件，不扣钱；右推进 83% · 临修。接手分支完工后的存档与此相同。F2 续运时画面回派人档。', 'xd', implies=DONE,
   sets=['cinstalled'], on={'tab:F2': 'c-stopover'}, reopen='r-wdone-first')
st('r-wdone-first', 'worker-completed-reopen-first', '重进首屏：轮机员完工后', '新进程默认外视角，读回已临修、柜内 0、919 CR。进入船内后打开作业 F3（入座与切页画面未拍）。', 'xd',
   implies=DONE + ['cinstalled'], on={'act:enter': 'c-done-x'}, reopen='r-wdone-first', reopenCaptured=True)
st('c-console', 'c-console', '诊断台：接手抢修', '接手不再预留第二件。', 'c2', implies=['cbought', 'hired', 'authorized'], on={'dev:1': 'c-taken'}, keys={'1': 'dev:1'},
   labels={'dev:1': '1 接手抢修'}, esc='c-bypass', redirect={'cinstalled': 'c-patched'})
st('c-taken', 'takeover-console-12', '已接手：旁路由你重接', '画面换验收档。同一件仍预留；完成时扣一次。', 'x3',
   implies=['cbought', 'hired', 'authorized'], sets=['takenover'], on={'dev:1': 'c-tdone'}, fails={'dev:1': {'worker': 'c-taken-wfail'}}, keys={'1': 'dev:1'},
   labels={'dev:1': '1 接通应急旁路'}, redirect={'cinstalled': 'c-patched'})
st('c-taken-wfail', 'player-completion-failed', '玩家完工未保存', '顶部通知「保存失败，本次操作未生效。」；这件仍预留、未扣，右推进仍带伤；按「1 重试保存」完成一次。这是玩家本人完工拒写，与轮机员完工拒写分开。', 'xb',
   implies=['cbought', 'hired', 'authorized', 'takenover'], primary='act:retry', keys={'1': 'act:retry'}, on={'act:retry': 'c-tretried'}, labels={'act:retry': '1 重试保存'})
st('c-tretried', 'player-completion-retried', '玩家完工重试成功：诊断台', '这一件只扣一次；右推进 83% · 临修；无可执行操作，Esc 离开终端。', 'xd', implies=DONE + ['takenover'],
   sets=['cinstalled'], esc='c-done-x', reopen='r-tretried-first')
st('r-tretried-first', 'player-completed-reopen-first', '重进首屏：玩家完工后', '新进程默认外视角，读回已临修、柜内 0、919 CR。进入船内后打开作业 F3（入座与切页画面未拍）。', 'xd',
   implies=DONE + ['takenover', 'cinstalled'], on={'act:enter': 'c-done-x'}, reopen='r-tretried-first', reopenCaptured=True)
st('c-tdone', 'takeover-completed-console', '接手完成：诊断台', '画面换验收档。右推进 83% · 临修，这一件已扣；无可执行操作，Esc 离开终端。', 'xd', implies=DONE + ['takenover'],
   sets=['cinstalled'], esc='c-done-x', reopen='r-tdone-first')
st('r-tdone-first', 'takeover-completed-reopen-first', '重进首屏：接手完工后', '新进程默认外视角，读回已临修、柜内 0、919 CR。进入船内后打开作业 F3（入座与切页画面未拍）。', 'xd',
   implies=DONE + ['takenover', 'cinstalled'], on={'act:enter': 'c-done-x'}, reopen='r-tdone-first', reopenCaptured=True)
st('c-patched', 'c-patched', '派人档：临修完成', '柜内 0 件。720 原图为轮机员做完，1080 原图为玩家接手后完成。', 'c4', implies=['cbought', 'hired', 'authorized'], sets=['cinstalled'],
   on={'tab:F2': 'c-stopover'}, reopen='c-patched')
st('c-stopover', 'c-stopover', '派人档：在途委托', '原合同不变（委托页在补件前拍摄，页内不含船况）。', 'c4', implies=['cbought', 'hired', 'authorized', 'cinstalled'], primary='act:resume',
   on={'act:resume': 't-crew-depart'}, reopen='c-stopover')
CI = ['cbought', 'hired', 'authorized', 'cinstalled']
st('t-crew-depart', None, '派人档：离港', '离港预留工资，记一次船员支出。', 'c5', implies=CI, cardTitle='离港 · 去向 石脊矿港', cardLines=['预留船员工资 −80 CR'], next='t-crew-landed',
   nextLine='到达石脊矿港')
# MAIN373: the historical chain at 石脊 is now its own Session373 originals (839 CR before delivery, 2456 CR after; never the 919 or 2536 saves)
DLV = dict(primary='act:deliver', on={'act:deliver': 't-crew-unload'}, fails={'act:deliver': 't-crew-fail'}, redirect={'cpaid': 'c-ledger'})
st('t-crew-landed', 'mine-landed', '派人档：石脊落坪', '外视。货舱 8 U，可直接交付并卸货；进入船内 · E 到座舱到港页。', 'c5', implies=CI, reopen='t-crew-arrive',
   **dict(DLV, on={'act:deliver': 't-crew-unload', 'act:enter': 't-crew-arrive'}))
st('t-crew-arrive', 'mine-arrived', '派人档：石脊已着陆', '到岗结清工资不再扣钱；交付只提交一次。', 'c5', implies=CI, reopen='t-crew-arrive', **DLV)
st('t-crew-fail', 'mine-delivery-failed', '派人档：交付未保存', '顶部警示「交付保存失败，货物和余额未变。」；货物、余额、账本不变；按「重试交付」。', 'c5', implies=CI, labels={'act:deliver': '重试交付'},
   reopen='t-crew-arrive', **DLV)
UNL = dict(on={'tab:F2': 'c-ledger'}, keys={'5': ['账本 5', 'c-ledger']}, reopen='c-ledger')
st('t-crew-unload', 'mine-unloading', '派人档：交付完成 · 卸货中', '结算已保存 +1617 CR（回执 1687 − 70）；空车取货，还要卸 8 U。F2 · 账本 5 可看结算。', 'c6', implies=CI, sets=['cpaid'],
   next='t-crew-transit', nextLine='货已离架', **UNL)
st('t-crew-transit', 'mine-cargo-in-transit', '派人档：货已离架', '在船 0 U，但还没入库，待卸仍 8 U；启航不可用。', 'c6', implies=CI + ['cpaid'], next='t-crew-returning', nextLine='货物入库', **UNL)
st('t-crew-returning', 'mine-cargo-returning', '派人档：已入库，搬运车归位中', '收货区 8 U；搬运车归位后才能启航，按 C 只给这一条原因。', 'c6', implies=CI + ['cpaid'], next='t-crew-ready',
   nextLine='搬运车归位', **UNL)
st('t-crew-ready', 'mine-unloaded-ready', '派人档：卸货完成', '已归位，收货 8 U；启航解锁。归位不新增流水。', 'c6', implies=CI + ['cpaid'], **dict(UNL, reopen='r-settled-first'))
REC = dict(labels={'act:receipt': '展开BR-001 结算单', 'hist': '展开历史流水'})
st('c-ledger', 'c-ledger', '派人档：账本', '委托净收 1617、维修支出 91、船员支出 80、已实现 1446；余额 2456。', 'c6', implies=CI, sets=['cpaid'], on={'hist': 'c-history', 'act:receipt': 'c-receipt'},
   reopen='r-settled-first', **REC)
st('c-history', 'c-history', '派人档：历史流水', '预留船员工资 −80 CR 一行；结清船员工资不列金额。', 'c6', implies=CI + ['cpaid'], on={'hist': 'c-ledger', 'act:receipt': 'c-receipt-history'},
   reopen='r-settled-first', labels={'hist': '收起历史流水', 'act:receipt': '展开BR-001 结算单'})
st('c-receipt', 'mine-BR001-receipt', '派人档：BR-001 结算单', '报酬 1687、服务费 −70；与委托净收 1617 一致，不重复列实收。', 'c6', implies=CI + ['cpaid'], on={'act:receipt': 'c-ledger', 'hist': 'c-receipt-history'},
   reopen='r-settled-first', labels={'act:receipt': '收起BR-001 结算单', 'hist': '展开历史流水'})
st('c-receipt-history', 'mine-settlement-history', '派人档：结算单与历史流水', '预留工资 −80 只扣一次，结清不再扣；临修 0 CR 单列。', 'c6', implies=CI + ['cpaid'],
   on={'act:receipt': 'c-history', 'hist': 'c-receipt'}, reopen='r-settled-first', labels={'act:receipt': '收起BR-001 结算单', 'hist': '收起历史流水'})
st('r-settled-first', 'mine-settled-reopen-first', '重进首屏：结算后', '新进程外视角，读回已结算、0 / 24 U、下一目的地启明港，不重复结算。进入船内后打开账本（入座与切页画面未拍）。', 'c6',
   implies=CI + ['cpaid'], on={'act:enter': 'c-ledger'}, reopen='r-settled-first', reopenCaptured=True)
LABELS = {'act:helm': '返回航行台', 'dest:shiji': '石脊矿港', 'dest:haven': '启明港', 'act:depart': '确认航向 C', 'act:quote': '查看报价', 'nav:补给': '补给 6', 'tab:F3': '作业 F3',
          'act:own': '改用自备件', 'act:port': '改用港供件', 'act:yard': '确认彻修', 'act:cancel': '取消报价', 'act:supply': '查看港口补给', 'act:buy': '购买 1 件', 'act:self': '离座检修',
          'tab:F2': '靠港 F2', 'act:resume': '续运至石脊矿港', 'act:deliver': '交付并卸货', 'act:dispatch': '派轮机员修右推进', 'act:authorize': '授权使用抢修包',
          'act:takeover': '离座接手', 'hist': '历史流水', 'dev:1': '1', 'nav:账本': '账本 5', 'nav:船员': '船员 4', 'act:hire': '雇佣轮机员',
          'act:parts': '授权泵芯', 'act:noparts': '撤销授权', 'act:assist': '轮机员负责', 'act:standby': '我来维修', 'act:dismiss': '解约',
          'act:crewretry': '重试保存', 'act:retry': '1 重试保存', 'act:enter': '进入船内 · E'}
CHAPTERS = [['受损返港', 'p-damaged'], ['启明港补给', 'p-inspect'], ['临修续运', 'p-equipped'], ['石脊交付结算', 't-arrive'], ['派人档 · 返港补给', 'c-damaged'],
            ['派人档 · 雇佣与职责', 't-c-crew'], ['派人档 · 到岗接手', 'c-equipped'], ['派人档 · 交付结算', 't-crew-arrive']]
CH = {}
for sid in S:
    CH[sid] = ('派人档 · 交付结算' if sid in ('t-crew-depart', 't-crew-landed', 't-crew-arrive', 't-crew-fail', 't-crew-unload', 't-crew-transit', 't-crew-returning', 't-crew-ready',
                                          'c-ledger', 'c-history', 'c-receipt', 'c-receipt-history', 'r-settled-first') else
               '派人档 · 雇佣与职责' if sid.startswith('t-c-crew') or sid == 'r-hire-first' else
               '派人档 · 返港补给' if sid in ('c-damaged', 'c-choice', 'c-haven', 't-c-direct', 'c-resumed', 'c-inspect', 'c-quote', 'c-own', 't-c-supply', 't-c-supply-fail', 't-c-bought')
               else '派人档 · 到岗接手' if sid.startswith('c-') or sid in ('r-send-first', 'r-auth-first', 'r-wdone-first', 'r-tdone-first', 'r-tretried-first') else '石脊交付结算' if sid in ('t-arrive', 't-fail', 't-unload', 'l-settled', 'l-history')
               else '临修续运' if sid in ('p-equipped', 't-self', 't-self2', 'p-patched', 'p-stopover', 't-depart')
               else '启明港补给' if sid in ('p-inspect', 'p-quote', 'p-own', 'p-nokit', 'p-supply', 'p-retry') else '受损返港')
run = {}
def ck(k, v): run[k] = bool(v)
LASTDEFAULT = {'crew': 't-c-crew-s0'}
HIRED = [k for k in S if re.fullmatch(r't-c-crew-[sa][01]', k)]
def flat(v): return [x for x in (v.values() if isinstance(v, dict) else [v])]
def tgt(t): return HIRED if t == 'last:crew' else [t]                                   # F2 back to the crew page = whichever of its states was last seen
targets = lambda s: [x for t in [*s.get('on', {}).values(), *[y for v in s.get('fails', {}).values() for y in flat(v)], *s.get('redirect', {}).values(),
                                 *[v[1] for v in s.get('keys', {}).values() if not isinstance(v, str)], *[a[1] for a in s.get('cardActions', []) if a[1] in S],
                                 *[s[k] for k in ('next', 'esc', 'reopen', 'nextFails') if s.get(k)]]
                     for x in tgt(t)]
for sid, s in S.items():
    ck('%s: targets exist' % sid, all(t in S for t in targets(s)))
    ck('%s: money row %s' % (sid, s['at']), all(a in MONEY for a in ats(s)))
    if s.get('kind') == 'text':
        ck('%s: card actions are states or listed actions' % sid, all(a[1] in S or a[1] in s.get('on', {}) for a in s.get('cardActions', [])))
    else:
        for t in ('720', '1080'):
            ck('%s %s: a hot area for every action' % (sid, t), all(a in X['hot'][t][s['img']] for a in [*s.get('on', {}), *s.get('refuse', {})]))
seen, todo = set(), [c[1] for c in CHAPTERS]
while todo:
    x = todo.pop()
    if x in seen: continue
    seen.add(x); todo += targets(S[x])
ck('every state reachable (%d)' % len(S), seen == set(S))
CREW = {sid for sid in S if any(a.startswith(('c', 'x')) for a in ats(S[sid]))}; MAIN = set(S) - CREW
ck('the two runs never meet: no 派人档 / 验收档 state leads into the 自修档 / 结算档 states or back (%d crew states)' % len(CREW),
   not any(t in MAIN for sid in CREW for t in targets(S[sid])) and not any(t in CREW for sid in MAIN for t in targets(S[sid])))
ck('派人档 pictures: MAIN364 originals or their derivations on 派人档 rows, 验收档 originals only on 验收档 rows (per tier); never a 自修档 frame',
   all(X['images']['%s-%s.png' % (S[sid]['img'], t)].get('run') in ('C4', None, 'H') for sid in CREW if S[sid].get('img') for t in ('720', '1080') if AT(S[sid], t).startswith('c'))
   and all(X['images']['%s-%s.png' % (S[sid]['img'], t)].get('run') == 'X' for sid in CREW if S[sid].get('img') for t in ('720', '1080') if AT(S[sid], t).startswith('x')))
ck('money: 自修 1010 → 919 → 2536 (已实现 1526); 派人 1010 → 919 → 839 → 2456 (已实现 1446); 验收档 919 / 柜内 1, its own name - each row named by its run',
   (MONEY['p0']['credits'], MONEY['p1']['credits'], MONEY['l1']['credits']) == ('1010 CR', '919 CR', '2536 CR')
   and (MONEY['c0']['credits'], MONEY['c1']['credits'], MONEY['c5']['credits'], MONEY['c6']['credits']) == ('1010 CR', '919 CR', '839 CR', '2456 CR')
   and all(MONEY[k]['run'] == '派人档' for k in MONEY if k.startswith('c')) and all(MONEY[k]['run'] == XRUN for k in MONEY if k.startswith('x'))
   and not any(MONEY[k]['run'] in ('派人档', XRUN) for k in MONEY if not k.startswith(('c', 'x'))))
ck('档 switch (验收档 ↔ 派人档) at the same numbers: x1 = c1 but for the 档 row; no 验收档 state carries a 派人档 amount after 919',
   all({k: v for k, v in MONEY[x].items() if k != 'run'} == {k: v for k, v in MONEY[c].items() if k != 'run'} for x, c in (('x1', 'c1'), ('xb', 'c2'), ('x3', 'c3'), ('xd', 'c4')))
   and all(MONEY[k]['credits'] == '919 CR' for k in MONEY if k.startswith('x')))
ck('N365-01: every card button 账本 5 is the nav:账本 entry; 船员 4 is nav:船员', all(a[1] == 'nav:账本' and s['on'].get('nav:账本') for s in S.values() for a in s.get('cardActions', []) if a[0] == '账本 5')
   and all(a[1] == 'nav:船员' and s['on'].get('nav:船员') for s in S.values() for a in s.get('cardActions', []) if a[0] == '船员 4'))
CREWPAGE = HIRED
ck('船员页: 4 states (职责 × 泵芯), each can toggle 职责 and 泵芯, 解约 back to 空缺, F3 to 派工; no drive command on the crew page',
   len(CREWPAGE) == 4 and all({'tab:F3', 'act:dismiss'} <= set(S[k]['on']) and (('act:parts' in S[k]['on']) != ('act:noparts' in S[k]['on']))
                              and (('act:assist' in S[k]['on']) != ('act:standby' in S[k]['on'])) and not any(a.startswith(('act:dispatch', 'act:authorize')) for a in S[k]['on']) for k in CREWPAGE))
# failure model
FAILERS = {k: s for k, s in S.items() if any(isinstance(v, dict) and 'commit' in v for v in s.get('fails', {}).values())}
ck('every crew command (雇佣 / 职责 / 泵芯 / 解约) and every drive command (派工 / 撤回 at both stages / 授权) has both failure layers',
   all(set(S[k]['fails']) == set(S[k]['on']) - {'tab:F3'} for k in HIRED) and set(S['t-c-crew']['fails']) == {'act:hire'}
   and set(S['c-equipped']['fails']) == set(S['c-cancelled']['fails']) == {'act:dispatch'} and set(S['c-going']['fails']) == {'act:cancel'}
   and set(S['c-arrived']['fails']) == {'act:authorize', 'act:cancel'}
   and all(set(v) == {'checkpoint', 'commit'} for s in FAILERS.values() for v in s['fails'].values() if isinstance(v, dict)))
def fstates(): return {y for s in FAILERS.values() for v in s['fails'].values() if isinstance(v, dict) for y in v.values()}
WF = ['c-bypass-wfail', 'c-taken-wfail']
ck('MAIN368 / 371: only the worker-completion failures use the worker retries (重试保存 = drive_crew_retry on F3, 1 重试保存 = drive_retry on the console); '
   'the kit stays reserved (no money / kit change), the retry completes once into the completed state',
   S['c-bypass']['nextFails'] == 'c-bypass-wfail' and S['c-taken']['fails']['dev:1'] == {'worker': 'c-taken-wfail'}
   and S['c-bypass-wfail']['on'] == {'act:crewretry': 'c-done-x'} and S['c-bypass-wfail']['labels']['act:crewretry'] == '重试保存'
   and S['c-taken-wfail']['labels']['act:retry'] == '1 重试保存' and S['c-taken-wfail']['on'] == {'act:retry': 'c-tretried'} and S['c-taken-wfail']['keys'] == {'1': 'act:retry'}
   and all(MONEY[a]['kits'] == '柜内 1 · 已预留' for w in WF for a in ats(S[w])) and MONEY['xd']['kits'] == '柜内 0')
ck('MAIN371 / 372: Session371 + Session372 merged where the state matches - 轮机员完工写盘失败 / 重试后 F3 / 完工首屏, 接手后诊断台 (both tiers), 接手完成 / 首屏, '
   '玩家本人完工写盘失败 / 重试后 / 首屏 are originals; the engineer and the player failures are different frames; the rejected 720 Session371 frame is never referenced',
   S['c-bypass-wfail']['img'] == 'worker-completion-failed' and S['c-done-x']['img'] == 'worker-completion-retried' and S['c-tdone']['img'] == 'takeover-completed-console'
   and S['c-taken']['img'] == 'takeover-console-12' and S['c-taken-wfail']['img'] == 'player-completion-failed' and S['c-tretried']['img'] == 'player-completion-retried'
   and S['r-tretried-first']['img'] == 'player-completed-reopen-first' and all('Session372/terminal/shipping/%s/' % t in IMG['takeover-console-12'][t] for t in ('720', '1080'))
   and not any('takeover-console-after' in v for i in IMG.values() for v in i.values()) and S['c-taken']['at'] == 'x3' and S['c-taken-wfail']['at'] == 'xb')
ck('MAIN371: completion leads on - 重试保存 / 1 接通应急旁路 → completed; 接手完成 Esc → the completed F3 page; each completed state reopens to its own captured '
   'first screen and E goes back to the completed F3 page; F2 → 在途委托 switches to 派人档 at the same numbers (xd = c4)',
   S['c-taken']['on'] == {'dev:1': 'c-tdone'} and S['c-tdone']['esc'] == 'c-done-x' and not S['c-tdone'].get('on') and S['c-done-x']['on'] == {'tab:F2': 'c-stopover'}
   and S['c-done-x']['reopen'] == 'r-wdone-first' and S['c-tdone']['reopen'] == 'r-tdone-first'
   and S['r-wdone-first']['on'] == S['r-tdone-first']['on'] == S['r-tretried-first']['on'] == {'act:enter': 'c-done-x'} and S['c-tretried']['esc'] == 'c-done-x'
   and S['c-tretried']['reopen'] == 'r-tretried-first' and not S['c-tretried'].get('on') and S['c-stopover']['at'] == 'c4' and S['c-done-x']['at'] == 'xd')
FS = fstates()
nr = lambda k: {a: b for a, b in MONEY[k].items() if a != 'run'}
ck('a failure state keeps everything: same amounts as its origin (the 档 row may switch), same buttons and targets, sets nothing new, retries with the same button',
   all(nr(S[f]['at']) == nr(S[o]['at']) and not (set(S[f].get('sets', [])) - {'hired'}) and S[f]['on'] == S[o]['on']
       for o, s in FAILERS.items() for v in s['fails'].values() if isinstance(v, dict) for f in v.values()))
grp = lambda f: 'crew' if f.startswith('t-c-crew') else 'drive'
lay_ = lambda f: 'checkpoint' if f.endswith('-fk') else 'commit'
def onscreen(f):
    if S[f].get('notice'): return (S[f]['noticeKind'], S[f]['notice'])
    m = X['images']['%s-1080.png' % S[f]['img']]; return ('alert', m['alert']) if m['alert'] else ('notice', m['toast'])
ck('N369-01: what stays on screen per layer - checkpoint = top warning 保存失败 · 航行已暂停; crew commit = top toast 保存失败 · 这一步未生效; '
   'drive commit = top toast 保存失败，本次操作未生效。 - from the original, or drawn there (示意) where no original exists',
   all(onscreen(f) == STABLE[grp(f)][lay_(f)] for f in FS) and all(S[f].get('noticeKind') in ('alert', 'notice') for f in FS if S[f].get('notice')))
ck('N369-01: the immediate Message (native matrix copy) is in the side note only; the crew checkpoint Message is replaced by the FlightNotice on the original',
   all(COPY['crew'][lay_(f)] in S[f]['note'] and COPY['crew'][lay_(f)] != (S[f].get('notice') or '') for f in FS if grp(f) == 'crew')
   and X['images']['crew-hire-checkpoint-failed-1080.png']['commandMessage'] == X['images']['crew-hire-checkpoint-failed-1080.png']['flightNotice'] == '保存失败，航行已暂停。')
ck('no worker-progress retry (重试维修 / 重试保存) offered in place of a command retry', not any(lab in ('重试维修', '重试保存') for f in FS for lab, _ in S[f].get('cardActions', []))
   and not any(S[f].get('labels', {}).get(a) in ('重试维修', '重试保存') for f in FS for a in S[f]['on']))
ck('N367-01: 空缺 clears hired; a hire failure sets nothing; a 解约 failure keeps hired; requested only while the dispatch request exists',
   S['t-c-crew'].get('clears') == ['hired'] and not S['t-c-crew-fk'].get('sets') and not S['t-c-crew-fc'].get('sets') and all('hired' in S[k + '-fk']['sets'] for k in HIRED)
   and S['c-going']['sets'] == ['requested'] and S['c-arrived']['sets'] == ['requested'] and all('requested' in S[k]['clears'] for k in ('c-equipped', 'c-cancelled', 'c-isolate', 'c-bypass'))
   and not any('requested' in S[f].get('sets', []) for f in FS))
# N369-01: an original is used only where its own state record matches the session state
XI = {sid: X['images']['%s-1080.png' % s['img']] for sid, s in S.items() if s.get('img') and X['images']['%s-1080.png' % s['img']].get('run') == 'X'}
def flag(s, f): return f in (s.get('implies', []) + s.get('sets', [])) and f not in s.get('clears', [])
ck('N369-01 / MAIN371: every 验收档 original matches its state - employed = hired, crew_request = requested, field_job = authorized and not installed, '
   'patched = installed, job actor player = taken over (%d states)' % len(XI),
   all(m['state']['employed'] == flag(S[sid], 'hired') and bool(m['state']['crewRequest']) == flag(S[sid], 'requested')
       and bool(m['state']['fieldJob']) == (flag(S[sid], 'authorized') and not flag(S[sid], 'cinstalled')) and m['state']['patched'] == flag(S[sid], 'cinstalled')
       and ((m['state']['fieldJob'] or {}).get('actor') == 'player') == (flag(S[sid], 'takenover') and not flag(S[sid], 'cinstalled'))
       for sid, m in XI.items()))
ck('N369-01: 职责 / 泵芯 per crew page from the original (assist, budget)', all((XI[k]['state']['assist'], XI[k]['state']['budget']) == ((k[9] == 'a'), 120 if k[10] == '1' else 0) for k in HIRED))
ck('N369-01: the 前往诊断台 cancel originals only on 前往 states; 已到岗撤回 failures stay 示意 on the 364 frame',
   all(S[f]['img'].startswith('crew-cancel-') for f in ('c-going-cancel-fk', 'c-going-cancel-fc')) and all(S[f]['img'] == 'c-arrived' and S[f]['src'].startswith('示意') for f in ('c-arrived-cancel-fk', 'c-arrived-cancel-fc'))
   and S['c-going']['next'] == 'c-arrived' and 'act:authorize' not in S['c-going']['on'])
ck('N369-01: each first screen is the reload of the failures it belongs to and leads back with E (进入船内) to the page before the command',
   all(S[a]['reopen'] == S[b]['reopen'] == r and S[r]['on'] == {'act:enter': back} and S[r]['reopenCaptured']
       for a, b, r, back in (('t-c-crew-fk', 't-c-crew-fc', 'r-hire-first', 't-c-crew'), ('c-equipped-fk', 'c-equipped-fc', 'r-send-first', 'c-equipped'),
                             ('c-arrived-auth-fk', 'c-arrived-auth-fc', 'r-auth-first', 'c-arrived'))))
ck('N369-01: 授权 (fresh or retried) shows 抢修包已预留 · 正在隔离 then the 364 作业中; no takeover offered on the 正在隔离 frame (not captured)',
   S['c-arrived']['on']['act:authorize'] == 'c-isolate' and S['c-isolate']['next'] == 'c-bypass' and not S['c-isolate'].get('on') and MONEY['x2']['kits'] == '柜内 1 · 已预留')
ck('雇佣 free and once: hire / 职责 / 泵芯 states keep the 919 row (crew_hire / crew_policy are 0 CR rows); 工资 −80 only at 离港',
   all(S[k]['at'] == 'x1' for k in S if k.startswith('t-c-crew')) and S['t-crew-depart']['at'] == 'c5')
ck('MAIN368: a 在岗 page entered directly (?step= / chapter) is hired - every 在岗 crew state, its failures and c-equipped imply hired',
   all('hired' in S[k].get('implies', []) for k in S if k.startswith('t-c-crew-') and k[9:10] in 'sa') and 'hired' in S['c-equipped']['implies'])
ck('reload captures: the 结算档 ledger, the three Crew368 first screens and the two Session371 completion first screens only',
   sorted(k for k, s in S.items() if s.get('reopenCaptured')) == ['l-settled', 'r-auth-first', 'r-hire-first', 'r-send-first', 'r-settled-first', 'r-tdone-first', 'r-tretried-first', 'r-wdone-first'])
# MAIN373: the historical chain's own originals carry the amounts of their 派人档 rows (839 before delivery, 2456 after), at both tiers
HI = {sid: s for sid, s in S.items() if s.get('img') and X['images']['%s-1080.png' % s['img']].get('run') == 'H'}
ck('MAIN373: every Session373 original sits on a 派人档 row with its own amount (839 CR before delivery, 2456 CR after) - never on a 919 验收档 / 2536 自修档 row (%d states)' % len(HI),
   len(HI) == 10 and all(MONEY[s['at']]['run'] == '派人档' and MONEY[s['at']]['credits'] == '%d CR' % X['images']['%s-%s.png' % (s['img'], t)]['credits'] for s in HI.values() for t in ('720', '1080')))
ck('MAIN373: the delivery chain - 离港 → 落坪 → (E) 到港; 交付 fails at both images to 交付未保存 and retries with the same button once; 卸货中 → 离架 → 入库归位 → 卸完 are time steps; '
   '账本 / 结算单 / 历史流水 open and close each other; every settled page reloads to the real settled first screen and E goes back to 账本',
   S['t-crew-depart']['next'] == 't-crew-landed' and S['t-crew-landed']['on'] == {'act:deliver': 't-crew-unload', 'act:enter': 't-crew-arrive'}
   and all(S[k]['fails'] == {'act:deliver': 't-crew-fail'} for k in ('t-crew-landed', 't-crew-arrive', 't-crew-fail')) and S['t-crew-fail']['labels']['act:deliver'] == '重试交付'
   and [S[k].get('next') for k in ('t-crew-unload', 't-crew-transit', 't-crew-returning', 't-crew-ready')] == ['t-crew-transit', 't-crew-returning', 't-crew-ready', None]
   and S['c-ledger']['on'] == {'hist': 'c-history', 'act:receipt': 'c-receipt'} and S['c-receipt']['on'] == {'act:receipt': 'c-ledger', 'hist': 'c-receipt-history'}
   and S['c-receipt-history']['on'] == {'act:receipt': 'c-history', 'hist': 'c-receipt'} and S['c-history']['on'] == {'hist': 'c-ledger', 'act:receipt': 'c-receipt-history'}
   and all(S[k]['reopen'] == 'r-settled-first' for k in ('t-crew-ready', 'c-ledger', 'c-history', 'c-receipt', 'c-receipt-history')) and S['r-settled-first']['on'] == {'act:enter': 'c-ledger'}
   and all(S[k]['keys'] == {'5': ['账本 5', 'c-ledger']} for k in ('t-crew-unload', 't-crew-transit', 't-crew-returning', 't-crew-ready')))
D = {'start': 'p-damaged', 'states': S, 'img': IMG, 'hot': X['hot'], 'labels': LABELS, 'money': MONEY, 'moneyRows': ROWS, 'chapters': CHAPTERS, 'chapterOf': CH,
     'lastDefault': LASTDEFAULT, 'noticeBox': X['noticeBox']}
html = open(os.path.join(SRC, 'rr.template.html'), encoding='utf-8').read()
assert html.count('/*@TITLE@*/') == 2 and html.count('/*@DATA@*/{}') == 1
html = html.replace('/*@TITLE@*/', 'ART-UI-11 MAIN373 · 招聘到续运结算连续验收会话（Session372 / 373 原图收口）').replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False))
open(os.path.join(W, 'session.html'), 'w', encoding='utf-8', newline='\n').write(html)
json.dump(D, open(os.path.join(W, 'data', 'session-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'checks': len(run), 'passed': all(run.values()), 'run': run}, open(os.path.join(W, 'data', 'html-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('R13_HTML states', len(S), 'images', len(IMG), 'checks', len(run), 'passed', all(run.values())); [print('  FAIL', k) for k, v in run.items() if not v]
