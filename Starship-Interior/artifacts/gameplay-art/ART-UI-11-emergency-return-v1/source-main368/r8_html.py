# ART-UI-11 MAIN368 (Claude): the MAIN367 session (copied) checked against the native CPU failure matrix (Crew368 failure-matrix.json, 18 cases):
#   the copy per layer is the native one; a crew checkpoint failure also leaves the navigation notice 保存失败，航行已暂停。 (native
#   flightNotice) - kept in the side note, not on the player card; a drive checkpoint failure has no command message, only that notice;
#   failure states are labelled 原生 CPU 已验 (placement still waits for the Crew368 Shipping captures); 授权 succeeded then 退出重进 keeps the
#   reserved job (native successful-reopen), so 作业中 can be reopened (labelled 示意 like every uncaptured reload first screen);
#   a 在岗 crew page or 柜内 1 件 entered directly now implies hired (367 set it only when reached by 雇佣, so a direct-entry failure page
#   read as unhired in __state, found by the native-parallel matrix in r8_shots.js).
# MAIN367 (kept):
#   N367-01: a successful 解约 clears hired (state "clears"); a hire that was not saved, and a reload after it, stay unhired; a 解约 that was
#            not saved keeps the hire;
#   N367-02 / main task: every crew command (雇佣 / 职责 / 泵芯 / 解约) and drive command (派工 / 撤回 / 授权) has its two save-failure layers -
#            checkpoint and own commit - with the contract's copy; nothing changes, the same button retries, success counts once; F2 / F3 and
#            退出重进 after a failure do not make it succeed.
# No new picture: frames by path from staging-main363 / 364 / 366 (r7_build.py). Failure states show the unchanged frame with the copy in the sample
# box, labelled as source-derived until the Session367 captures exist.
# Usage: python r8_html.py <source dir> <work dir> <游戏 root>
import sys, os, json, re
SRC, W, ROOT = sys.argv[1:4]
X = json.load(open(os.path.join(W, 'data', 'r8.json'), encoding='utf-8'))
NATIVE = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Crew368', 'native', '20261105-195339-979123')
FM = {f['name']: f for f in json.load(open(os.path.join(NATIVE, 'failure-matrix.json'), encoding='utf-8'))['failures']}
IMG = {}
for f, m in X['images'].items():
    k, t = f[:-4].rsplit('-', 1); IMG.setdefault(k, {})[t] = m.get('ref', 'player/' + f)
assert all(set(v) == {'720', '1080'} for v in IMG.values()), IMG
TIERLAB = {'720': '工程原图（派人档 · 720 轮机员做完）', '1080': '工程原图（派人档 · 1080 玩家接手）'}
def src(img):
    out = {}
    for t in ('720', '1080'):
        m = X['images']['%s-%s.png' % (img, t)]
        if m.get('run') == 'P': out[t] = '工程原图（自修档）'
        elif m.get('run') == 'L': out[t] = '工程原图（结算档）'
        elif m.get('run') == 'C4': out[t] = TIERLAB[t]
        else: out[t] = '派生（1080 接手原图缩放）' if img == 'c-console' else '派生（接手后：改行与动作字）'
    return out if out['720'] != out['1080'] else out['720']
assert all(v['credits'] == 2456 for v in X['staging-main364']['crewSaves'].values())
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
    'c6': {'run': '派人档', 'credits': '2456 CR', 'kits': '柜内 0', 'drive': '83% · 临修', 'order': '已结算 +1617 · 已实现 1446'}}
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
# 船员 4 (Crew299, WayfarerWorkbench298.inl:688-706; commands WayfarerGameplayEngineer.cpp:4-31; rules WayfarerEngineer.cpp:24-46): 雇佣 is free (crew_hire 0),
# 职责 (轮机员负责 / 我来维修) and 泵芯 (授权泵芯 → 单次额度 120 / 撤销授权) are the cold-chain policy (crew_policy 0) - not the drive repair, which is
# dispatched and authorised on F3 (派轮机员修右推进 → 授权使用抢修包).
# MAIN367 failures (ART-UI-11-crew-entry-main367.json failureCases; source-derived, placement waits for the Session367 captures): a crew command
# fails at its checkpoint (保存失败，船员指令未生效。) or at its own commit (保存失败，本次操作未生效。); a drive command at the local navigation
# checkpoint (docked: 保存失败，航行已暂停。) or at its commit (保存失败，本次操作未生效。). Either way nothing changes and the same button retries;
# crew:retry / drive_crew_retry belong to the worker's own progress failures and are not offered here.
COPY = {'crew': {'checkpoint': '保存失败，船员指令未生效。', 'commit': '保存失败，本次操作未生效。'}, 'drive': {'checkpoint': '保存失败，航行已暂停。', 'commit': '保存失败，本次操作未生效。'}}
LAY = {'checkpoint': 'k', 'commit': 'c'}
FAILSRC = '示意（失败提示原生 CPU 已验，落点待补拍；画面为失败前同一状态）'
CREWFAILSRC = '示意（失败提示原生 CPU 已验；船员页待补拍）'
FLIGHT = '航行状态同时显示「保存失败，航行已暂停。」（原生）'
assert all(FM['%s-%s' % (c, l)]['expected'] == COPY['crew' if not c.startswith('drive') else 'drive'][l] for c in ('hire', 'dismiss', 'assist', 'standby', 'parts', 'no_parts',
           'drive_send_starboard', 'drive_cancel', 'drive_authorize') for l in ('checkpoint', 'commit')), 'copy differs from the native failure matrix'
assert all(FM['%s-checkpoint' % c]['flightNotice'] == '保存失败，航行已暂停。' for c in ('hire', 'dismiss', 'assist', 'standby', 'parts', 'no_parts'))
def two(base): return {lay: '%s-f%s' % (base, LAY[lay]) for lay in LAY}
HIRE = dict(cardActions=[['雇佣轮机员', 'act:hire']], primary='act:hire', on={'act:hire': 't-c-crew-s0'}, fails={'act:hire': two('t-c-crew')})
st('t-c-crew', None, '派人档：雇佣轮机员', '本档雇佣页未拍。雇佣不收钱；离港时预留工资 80。', 'c1', implies=['cbought'], clears=['hired'], memo='crew', cardTitle='启明港 · 船员',
   cardLines=['轮机员 · 冷链维修　空缺', '每航程工资　80 CR'], reopen='t-c-crew', **HIRE)
for lay in LAY:
    st('t-c-crew-f' + LAY[lay], None, '派人档：雇佣未保存（%s）' % ('检查点' if lay == 'checkpoint' else '指令写盘'),
       '未签约，钱货不变；再按「雇佣轮机员」。' + (FLIGHT if lay == 'checkpoint' else ''), 'c1', implies=['cbought'], srcOverride=CREWFAILSRC,
       cardTitle='启明港 · 船员', cardLines=['轮机员 · 冷链维修　空缺', '每航程工资　80 CR', COPY['crew'][lay]], reopen='t-c-crew', **HIRE)
for duty in ('s', 'a'):
    for parts in (0, 1):
        sid = 't-c-crew-%s%d' % (duty, parts); on = {'tab:F3': 'c-equipped', 'act:dismiss': 't-c-crew'}; acts = [['授权泵芯', 'act:parts'] if not parts else ['撤销授权', 'act:noparts']]
        on['act:parts' if not parts else 'act:noparts'] = 't-c-crew-%s%d' % (duty, 1 - parts)
        if duty == 's': acts.append(['轮机员负责', 'act:assist']); on['act:assist'] = 't-c-crew-a%d' % parts
        else: acts.append(['我来维修', 'act:standby']); on['act:standby'] = 't-c-crew-s%d' % parts
        acts += [['解约', 'act:dismiss'], ['作业 F3', 'tab:F3']]
        fails = {a: two(sid) for a in on if a != 'tab:F3'}
        lines = ['轮机员 · 冷链维修　在岗', '每航程工资　80 CR', '本航程已预留　0 CR', '维修　%s' % ('由你接管' if duty == 's' else '轮机员负责'),
                 '材料　%s' % ('已授权' if parts else '未授权'), '单次额度　%d CR' % (120 if parts else 0)]
        kw = dict(implies=['cbought', 'hired'], sets=['hired'], memo='crew', cardTitle='启明港 · 船员', primary='act:parts' if not parts else 'act:noparts', cardActions=acts, on=on, fails=fails, reopen=sid)
        st(sid, None, '派人档：轮机员在岗（%s · %s）' % ('由你接管' if duty == 's' else '轮机员负责', '泵芯已授权' if parts else '泵芯未授权'),
           '职责与泵芯只管冷链维修；推进抢修在 F3 派工、授权使用抢修包。' + ('' if sid != 't-c-crew-s0' else ' 签约：轮机员已签约 · 每航程80 CR，当前待命。'), 'c1', cardLines=lines, **kw)
        for lay in LAY:
            st('%s-f%s' % (sid, LAY[lay]), None, '派人档：船员指令未保存（%s）' % ('检查点' if lay == 'checkpoint' else '指令写盘'),
               '仍在岗，职责与授权不变；原按钮再按一次。' + (FLIGHT if lay == 'checkpoint' else ''), 'c1', srcOverride=CREWFAILSRC, cardLines=lines + [COPY['crew'][lay]], **kw)
DRV = {'checkpoint': 'k', 'commit': 'c'}
st('c-equipped', 'c-equipped', '派人档：柜内 1 件', '轮机员在岗；离座检修见主线。', 'c1', implies=['cbought', 'hired'], sets=['hired'], clears=['requested'], primary='act:dispatch',
   on={'act:dispatch': 'c-arrived', 'tab:F2': 'last:crew'}, fails={'act:dispatch': two('c-equipped')}, redirect={'cinstalled': 'c-patched'}, reopen='c-equipped')
for lay in LAY:
    st('c-equipped-f' + LAY[lay], 'c-equipped', '派工未保存（%s）' % ('检查点' if lay == 'checkpoint' else '指令写盘'), '没有派工请求，柜内这件未预留；原按钮再按一次。', 'c1',
       implies=['cbought', 'hired'], primary='act:dispatch', on={'act:dispatch': 'c-arrived', 'tab:F2': 'last:crew'}, fails={'act:dispatch': two('c-equipped')}, reopen='c-equipped',
       notice=COPY['drive'][lay], srcOverride=FAILSRC)
ARR = dict(implies=['cbought', 'hired', 'requested'], primary='act:authorize', on={'act:authorize': 'c-bypass', 'act:cancel': 'c-equipped'},
           fails={'act:authorize': two('c-arrived-auth'), 'act:cancel': two('c-arrived-cancel')}, labels={'act:cancel': '撤回派工'}, reopen='c-arrived')
st('c-arrived', 'c-arrived', '轮机员已到诊断台', '授权才预留这件；撤回派工不扣。', 'c1', sets=['requested'], redirect={'cinstalled': 'c-patched'}, **ARR)
for cmd, what in (('auth', '授权未保存：没有工单，柜内这件未预留'), ('cancel', '撤回未保存：派工请求仍在')):
    for lay in LAY:
        st('c-arrived-%s-f%s' % (cmd, LAY[lay]), 'c-arrived', '%s（%s）' % (what.split('：')[0], '检查点' if lay == 'checkpoint' else '指令写盘'), what.split('：')[1] + '；原按钮再按一次。', 'c1',
           notice=COPY['drive'][lay], srcOverride=FAILSRC, **ARR)
st('c-bypass', 'c-bypass', '轮机员作业中', '等待：轮机员做完（720 实拍）；离座接手：去诊断台（1080 实拍）。', 'c2', implies=['cbought', 'hired'], sets=['authorized'], clears=['requested'],
   on={'act:takeover': 'c-console'}, next='c-patched', nextLine='轮机员接通旁路', nextFails='c-bypass-wfail', redirect={'cinstalled': 'c-patched'}, reopen='c-bypass')
# MAIN368 worker-completion layer (the only place the worker retries are used): the engineer's completing save fails - F3 shows 轮机员 保存失败 and
# 重试保存 (drive_crew_retry, WayfarerWorkbench298.inl:744-749); after 接手 the player's completing save fails - the console offers 1 重试保存
# (drive_retry, WayfarerView.cpp:17/21). The kit stays reserved and is not consumed until the retried save succeeds.
st('c-bypass-wfail', None, '轮机员完工未保存', '这件仍预留，未扣；按「重试保存」完成一次。本状态未拍。', 'c2', implies=['cbought', 'hired', 'authorized'], cardTitle='作业 · 推进检修',
   cardLines=['右推进　0% · 正在接通旁路', '抢修包　柜内 1 件 · 已预留', '轮机员　保存失败'], cardActions=[['重试保存', 'act:crewretry']], primary='act:crewretry',
   on={'act:crewretry': 'c-patched'})
st('c-console', 'c-console', '诊断台：接手抢修', '接手不再预留第二件。', 'c2', implies=['cbought', 'hired', 'authorized'], on={'dev:1': 'c-taken'}, keys={'1': 'dev:1'},
   labels={'dev:1': '1 接手抢修'}, esc='c-bypass', redirect={'cinstalled': 'c-patched'})
st('c-taken', 'c-taken', '已接手：旁路由你重接', '同一件仍预留；完成时扣一次。', 'c3', implies=['cbought', 'hired', 'authorized'], sets=['takenover'], on={'dev:1': 'c-patched'},
   fails={'dev:1': {'worker': 'c-taken-wfail'}}, keys={'1': 'dev:1'}, labels={'dev:1': '1 接通应急旁路'}, redirect={'cinstalled': 'c-patched'})
st('c-taken-wfail', None, '旁路完成未保存', '这件仍预留，未扣；按「1 重试保存」完成一次。本状态未拍。', 'c3', implies=['cbought', 'hired', 'authorized', 'takenover'], cardTitle='系统诊断台',
   cardLines=['右推进　0% · 正在接通旁路', '抢修包　柜内 · 已预留'], cardActions=[['1 重试保存', 'act:retry']], primary='act:retry', keys={'1': 'act:retry'}, on={'act:retry': 'c-patched'})
st('c-patched', 'c-patched', '派人档：临修完成', '柜内 0 件。720 原图为轮机员做完，1080 原图为玩家接手后完成。', 'c4', implies=['cbought', 'hired', 'authorized'], sets=['cinstalled'],
   on={'tab:F2': 'c-stopover'}, reopen='c-patched')
st('c-stopover', 'c-stopover', '派人档：在途委托', '原合同不变（委托页在补件前拍摄，页内不含船况）。', 'c4', implies=['cbought', 'hired', 'authorized', 'cinstalled'], primary='act:resume',
   on={'act:resume': 't-crew-depart'}, reopen='c-stopover')
CI = ['cbought', 'hired', 'authorized', 'cinstalled']
st('t-crew-depart', None, '派人档：离港', '离港预留工资，记一次船员支出。', 'c5', implies=CI, cardTitle='离港 · 去向 石脊矿港', cardLines=['预留船员工资 −80 CR'], next='t-crew-arrive',
   nextLine='到达石脊矿港')
st('t-crew-arrive', None, '派人档：石脊已着陆', '到岗结清工资不再扣钱；交付只提交一次。', 'c5', implies=CI, cardTitle='石脊矿港 · 已着陆', cardLines=['BR-001 · 货舱 8 U'],
   on={'act:deliver': 't-crew-unload'}, fails={'act:deliver': 't-crew-fail'}, redirect={'cpaid': 'c-ledger'}, reopen='t-crew-arrive', **DELIVER)
st('t-crew-fail', None, '派人档：交付未保存', '货物、余额、账本不变；重进仍在着陆。', 'c5', implies=CI, cardTitle='石脊矿港 · 保存暂停', cardLines=['交付保存失败，货物和余额未变。'],
   cardActions=[['重试交付', 'act:deliver']], primary='act:deliver', labels={'act:deliver': '重试交付'}, on={'act:deliver': 't-crew-unload'}, fails={'act:deliver': 't-crew-fail'},
   redirect={'cpaid': 'c-ledger'}, reopen='t-crew-arrive')
st('t-crew-unload', None, '派人档：交付完成', '回执 1687 − 70 = 1617 CR。', 'c6', implies=CI, sets=['cpaid'], cardTitle='石脊矿港 · 卸货', cardLines=['交付完成 · +1617 CR'],
   cardActions=[['账本 5', 'nav:账本']], on={'nav:账本': 'c-ledger'}, reopen='c-ledger')
st('c-ledger', 'c-ledger', '派人档：账本', '委托净收 1617、维修支出 91、船员支出 80、已实现 1446；余额 2456。', 'c6', implies=CI, sets=['cpaid'], on={'hist': 'c-history'}, reopen='c-ledger',
   labels={'hist': '展开历史流水'})
st('c-history', 'c-history', '派人档：历史流水', '预留船员工资 −80 CR 一行；结清船员工资不列金额。', 'c6', implies=CI + ['cpaid'], on={'hist': 'c-ledger'}, reopen='c-ledger',
   labels={'hist': '收起历史流水'})
LABELS = {'act:helm': '返回航行台', 'dest:shiji': '石脊矿港', 'dest:haven': '启明港', 'act:depart': '确认航向 C', 'act:quote': '查看报价', 'nav:补给': '补给 6', 'tab:F3': '作业 F3',
          'act:own': '改用自备件', 'act:port': '改用港供件', 'act:yard': '确认彻修', 'act:cancel': '取消报价', 'act:supply': '查看港口补给', 'act:buy': '购买 1 件', 'act:self': '离座检修',
          'tab:F2': '靠港 F2', 'act:resume': '续运至石脊矿港', 'act:deliver': '交付并卸货', 'act:dispatch': '派轮机员修右推进', 'act:authorize': '授权使用抢修包',
          'act:takeover': '离座接手', 'hist': '历史流水', 'dev:1': '1', 'nav:账本': '账本 5', 'nav:船员': '船员 4', 'act:hire': '雇佣轮机员',
          'act:parts': '授权泵芯', 'act:noparts': '撤销授权', 'act:assist': '轮机员负责', 'act:standby': '我来维修', 'act:dismiss': '解约',
          'act:crewretry': '重试保存', 'act:retry': '1 重试保存'}
CHAPTERS = [['受损返港', 'p-damaged'], ['启明港补给', 'p-inspect'], ['临修续运', 'p-equipped'], ['石脊交付结算', 't-arrive'], ['派人档 · 返港补给', 'c-damaged'],
            ['派人档 · 雇佣与职责', 't-c-crew'], ['派人档 · 到岗接手', 'c-equipped'], ['派人档 · 交付结算', 't-crew-arrive']]
CH = {}
for sid in S:
    CH[sid] = ('派人档 · 交付结算' if sid in ('t-crew-depart', 't-crew-arrive', 't-crew-fail', 't-crew-unload', 'c-ledger', 'c-history') else
               '派人档 · 雇佣与职责' if sid.startswith('t-c-crew') else
               '派人档 · 返港补给' if sid in ('c-damaged', 'c-choice', 'c-haven', 't-c-direct', 'c-resumed', 'c-inspect', 'c-quote', 'c-own', 't-c-supply', 't-c-supply-fail', 't-c-bought')
               else '派人档 · 到岗接手' if sid.startswith('c-') else '石脊交付结算' if sid in ('t-arrive', 't-fail', 't-unload', 'l-settled', 'l-history')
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
    ck('%s: money row %s' % (sid, s['at']), s['at'] in MONEY)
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
CREW = {sid for sid in S if S[sid]['at'].startswith('c')}; MAIN = set(S) - CREW
ck('the two runs never meet: no 派人档 state leads into the 自修档 / 结算档 states or back (%d crew states)' % len(CREW),
   not any(t in MAIN for sid in CREW for t in targets(S[sid])) and not any(t in CREW for sid in MAIN for t in targets(S[sid])))
ck('派人档 starts at 受损 on its own run: every 派人档 picture is a MAIN364 original or a derivation of one, never a 自修档 frame',
   all(X['images']['%s-%s.png' % (S[sid]['img'], t)].get('run') in ('C4', None) for sid in CREW if S[sid].get('img') for t in ('720', '1080')))
ck('money: 自修 1010 → 919 → 2536 (已实现 1526); 派人 1010 → 919 → 839 → 2456 (已实现 1446), each row named by its run',
   (MONEY['p0']['credits'], MONEY['p1']['credits'], MONEY['l1']['credits']) == ('1010 CR', '919 CR', '2536 CR')
   and (MONEY['c0']['credits'], MONEY['c1']['credits'], MONEY['c5']['credits'], MONEY['c6']['credits']) == ('1010 CR', '919 CR', '839 CR', '2456 CR')
   and all(MONEY[k]['run'] == '派人档' for k in MONEY if k.startswith('c')) and not any(MONEY[k]['run'] == '派人档' for k in MONEY if not k.startswith('c')))
ck('N365-01: every card button 账本 5 is the nav:账本 entry; 船员 4 is nav:船员', all(a[1] == 'nav:账本' and s['on'].get('nav:账本') for s in S.values() for a in s.get('cardActions', []) if a[0] == '账本 5')
   and all(a[1] == 'nav:船员' and s['on'].get('nav:船员') for s in S.values() for a in s.get('cardActions', []) if a[0] == '船员 4'))
CREWPAGE = HIRED
ck('船员页: 4 states (职责 × 泵芯), each can toggle 职责 and 泵芯, 解约 back to 空缺, F3 to 派工; no drive command on the crew page',
   len(CREWPAGE) == 4 and all({'tab:F3', 'act:dismiss'} <= set(S[k]['on']) and (('act:parts' in S[k]['on']) != ('act:noparts' in S[k]['on']))
                              and (('act:assist' in S[k]['on']) != ('act:standby' in S[k]['on'])) and not any(a.startswith(('act:dispatch', 'act:authorize')) for a in S[k]['on']) for k in CREWPAGE))
# MAIN367 failure model
FAILERS = {k: s for k, s in S.items() if any(isinstance(v, dict) and 'commit' in v for v in s.get('fails', {}).values())}
ck('every crew command on the crew page (雇佣 / 职责 / 泵芯 / 解约) and every drive command (派工 / 撤回 / 授权) has both failure layers',
   all(set(S[k]['fails']) == set(S[k]['on']) - {'tab:F3'} for k in HIRED) and set(S['t-c-crew']['fails']) == {'act:hire'}
   and set(S['c-equipped']['fails']) == {'act:dispatch'} and set(S['c-arrived']['fails']) == {'act:authorize', 'act:cancel'}
   and all(set(v) == {'checkpoint', 'commit'} for s in FAILERS.values() for v in s['fails'].values() if isinstance(v, dict)))
def fstates(): return {y for s in FAILERS.values() for v in s['fails'].values() if isinstance(v, dict) for y in v.values()}
WF = ['c-bypass-wfail', 'c-taken-wfail']
ck('MAIN368: only the worker-completion failures use the worker retries (重试保存 = drive_crew_retry on F3, 1 重试保存 = drive_retry on the console); '
   'the kit stays reserved (no money / kit change), the retry completes once',
   S['c-bypass']['nextFails'] == 'c-bypass-wfail' and S['c-taken']['fails']['dev:1'] == {'worker': 'c-taken-wfail'}
   and [a[0] for a in S['c-bypass-wfail']['cardActions']] == ['重试保存'] and [a[0] for a in S['c-taken-wfail']['cardActions']] == ['1 重试保存']
   and all(S[w]['on'] in ({'act:crewretry': 'c-patched'}, {'act:retry': 'c-patched'}) and S[w]['at'] in ('c2', 'c3') for w in WF)
   and MONEY['c2']['kits'] == MONEY['c3']['kits'] == '柜内 1 · 已预留')
FS = fstates()
ck('a failure state keeps everything: same money row, same buttons and targets as its origin, sets nothing new, retries with the same button',
   all(S[f]['at'] in ('c1',) and not (set(S[f].get('sets', [])) - {'hired'}) for f in FS)
   and all(S[f]['on'] == S[o]['on'] for o, s in FAILERS.items() for v in s['fails'].values() if isinstance(v, dict) for f in v.values()))
ck('copy by layer (contract): crew checkpoint 保存失败，船员指令未生效。 / commit 保存失败，本次操作未生效。; drive checkpoint 保存失败，航行已暂停。 / commit 保存失败，本次操作未生效。',
   all((S[f].get('notice') or S[f]['cardLines'][-1]) == COPY['crew' if f.startswith('t-c-crew') else 'drive']['checkpoint' if f.endswith('-fk') else 'commit'] for f in FS))
ck('no worker-progress retry (重试维修 / 重试保存) offered in place of a command retry', not any(lab in ('重试维修', '重试保存') for f in FS for lab, _ in S[f].get('cardActions', []))
   and not any(S[f].get('labels', {}).get(a) in ('重试维修', '重试保存') for f in FS for a in S[f]['on']))
ck('N367-01: 空缺 clears hired; a hire failure sets nothing; a 解约 failure keeps hired; requested only while the dispatch request exists',
   S['t-c-crew'].get('clears') == ['hired'] and not S['t-c-crew-fk'].get('sets') and not S['t-c-crew-fc'].get('sets') and all('hired' in S[k + '-fk']['sets'] for k in HIRED)
   and S['c-arrived']['sets'] == ['requested'] and 'requested' in S['c-equipped']['clears'] and 'requested' in S['c-bypass']['clears'] and not any('requested' in S[f].get('sets', []) for f in FS))
ck('drive failure states reuse the unchanged frame with a source-derived label', all(S[f]['img'] in ('c-equipped', 'c-arrived') and S[f]['src'] == FAILSRC for f in FS if f.startswith('c-')))
ck('雇佣 free and once: hire / 职责 / 泵芯 states keep the 919 row (crew_hire / crew_policy are 0 CR rows); 工资 −80 only at 离港',
   all(S[k]['at'] == 'c1' for k in S if k.startswith('t-c-crew')) and S['t-crew-depart']['at'] == 'c5')
ck('MAIN368: a 在岗 page entered directly (?step= / chapter) is hired - every 在岗 crew state, its failures and c-equipped imply hired',
   all('hired' in S[k].get('implies', []) for k in S if k.startswith('t-c-crew-') and k[9:10] in 'sa') and 'hired' in S['c-equipped']['implies'])
ck('only the 结算档 ledger capture is a reload capture', [k for k, s in S.items() if s.get('reopenCaptured')] == ['l-settled'])
D = {'start': 'p-damaged', 'states': S, 'img': IMG, 'hot': X['hot'], 'labels': LABELS, 'money': MONEY, 'moneyRows': ROWS, 'chapters': CHAPTERS, 'chapterOf': CH,
     'lastDefault': LASTDEFAULT}
html = open(os.path.join(SRC, 'rr.template.html'), encoding='utf-8').read()
assert html.count('/*@TITLE@*/') == 2 and html.count('/*@DATA@*/{}') == 1
html = html.replace('/*@TITLE@*/', 'ART-UI-11 MAIN368 · 受损返港补件到交付（派工拒写恢复 · 原生对照）').replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False))
open(os.path.join(W, 'session.html'), 'w', encoding='utf-8', newline='\n').write(html)
json.dump(D, open(os.path.join(W, 'data', 'session-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'checks': len(run), 'passed': all(run.values()), 'run': run}, open(os.path.join(W, 'data', 'html-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('R8_HTML states', len(S), 'images', len(IMG), 'checks', len(run), 'passed', all(run.values())); [print('  FAIL', k) for k, v in run.items() if not v]
