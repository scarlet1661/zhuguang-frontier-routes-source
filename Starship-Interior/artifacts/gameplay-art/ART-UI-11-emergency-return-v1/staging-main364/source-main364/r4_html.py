# ART-UI-11 MAIN364 (Claude): the continuous session with the 派人档 branch completed: 到岗 → 授权 → 作业中 → (720 轮机员做完 / 1080 玩家接手)
# → 临修 → 原合同续运 (预留船员工资 −80) → 石脊交付 (拒写不改钱货, 重试只一次) → 账本 (船员支出 80, 已实现 1446, 余额 2456) → 历史流水.
# Main line = staging-main363's one save (自修档 → 结算档, 2536), its frames by path; the two endings never meet (no state of one leads to the other).
# Usage: python r4_html.py <source dir> <work dir>
import sys, os, json
SRC, W = sys.argv[1:3]
X = json.load(open(os.path.join(W, 'data', 'r4.json'), encoding='utf-8'))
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
assert all(X['main363']['saves'][t]['P']['credits'] == 919 and X['main363']['saves'][t]['L']['credits'] == 2536 for t in ('720', '1080'))
assert all(v['credits'] == 2456 for v in X['crewSaves'].values())
MONEY = {
    'p0': {'run': '自修档', 'credits': '1010 CR', 'kits': '柜内 0', 'drive': '67%', 'order': '在船 · 交付地 石脊矿港'},
    'p1': {'run': '自修档', 'credits': '919 CR', 'kits': '柜内 1', 'drive': '67%', 'order': '在船 · 交付地 石脊矿港'},
    'p2': {'run': '自修档', 'credits': '919 CR', 'kits': '柜内 0', 'drive': '83% · 临修', 'order': '在船 · 交付地 石脊矿港'},
    'l1': {'run': '结算档（自修档续跑）', 'credits': '2536 CR', 'kits': '柜内 0', 'drive': '83% · 临修', 'order': '已结算 +1617 · 已实现 1526'},
    'c1': {'run': '派人档', 'credits': '919 CR', 'kits': '柜内 1', 'drive': '67%', 'order': '在船 · 交付地 石脊矿港'},
    'c2': {'run': '派人档', 'credits': '919 CR', 'kits': '柜内 1 · 已预留', 'drive': '0% · 正在接通旁路', 'order': '在船 · 交付地 石脊矿港'},
    'c3': {'run': '派人档', 'credits': '919 CR', 'kits': '柜内 1 · 已预留', 'drive': '0% · 已隔离', 'order': '在船 · 交付地 石脊矿港'},
    'c4': {'run': '派人档', 'credits': '919 CR', 'kits': '柜内 0', 'drive': '83% · 临修', 'order': '在船 · 交付地 石脊矿港'},
    'c5': {'run': '派人档', 'credits': '839 CR', 'kits': '柜内 0', 'drive': '83% · 临修', 'order': '在船 · 交付地 石脊矿港'},
    'c6': {'run': '派人档', 'credits': '2456 CR', 'kits': '柜内 0', 'drive': '83% · 临修', 'order': '已结算 +1617 · 已实现 1446'}}
ROWS = [['run', '档'], ['credits', '余额'], ['kits', '抢修包'], ['drive', '右推进'], ['order', 'BR-001']]
S = {}
def st(sid, img, title, note, at, **kw):
    s = {'img': img, 'title': title, 'note': note, 'at': at, 'src': src(img) if img else '示意（无此时刻画面）'}; s.update(kw)
    if not img: s['kind'] = 'text'
    S[sid] = s
# ---- main line (staging-main363, unchanged but for the delivery failure)
st('p-damaged', 'p-damaged', '航行中缺件', '右推进受损，柜内 0 件，临修缺件。', 'p0', primary='act:helm', on={'act:helm': 'p-choice'})
DEST = {'dest:shiji': 'p-choice', 'dest:haven': 'p-haven'}
st('p-choice', 'p-choice', '去向框：默认交付地', '按 C 直接去交付地；选启明港返港补件。', 'p0', on=dict(DEST, **{'act:depart': 't-direct'}))
st('p-haven', 'p-haven', '去向框：选启明港', '启明港有船坞，有抢修包。', 'p0', on=dict(DEST, **{'act:depart': 'p-resumed'}))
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
   cardLines=['交付完成 · +1617 CR'], cardActions=[['账本 5', 'nav:账本']], on={'nav:账本': 'l-settled'}, reopen='l-settled')       # N365-01: digit 5 = this button
st('l-settled', 'l-settled', '账本 · 最近结算', '委托净收 1617、维修支出 91、已实现 1526；无船员，不列船员支出。原图在重进后拍摄。', 'l1', implies=['bought', 'installed'],
   sets=['paid'], on={'hist': 'l-history'}, reopen='l-settled', labels={'hist': '展开历史流水'}, reopenCaptured=True)
st('l-history', 'l-history', '账本 · 历史流水', '抢修包 −91 CR 一行，临修 0 CR 一行，BR-001 +1617 CR 一行。', 'l1', implies=['bought', 'installed', 'paid'],
   on={'hist': 'l-settled'}, reopen='l-settled', labels={'hist': '收起历史流水'})
# ---- 派人档 (MAIN364): 720 = 轮机员做完, 1080 = 玩家接手; same money
st('c-equipped', 'c-equipped', '派人档：柜内 1 件', '已雇轮机员；离座检修见主线。', 'c1', primary='act:dispatch', on={'act:dispatch': 'c-arrived'},
   redirect={'cinstalled': 'c-patched'}, reopen='c-equipped')
st('c-arrived', 'c-arrived', '轮机员已到诊断台', '授权才预留这件；撤回派工不扣。', 'c1', primary='act:authorize', on={'act:authorize': 'c-bypass', 'act:cancel': 'c-equipped'},
   redirect={'cinstalled': 'c-patched'}, labels={'act:cancel': '撤回派工'})
st('c-bypass', 'c-bypass', '轮机员作业中', '等待：轮机员做完（720 实拍）；离座接手：去诊断台（1080 实拍）。', 'c2', sets=['authorized'], on={'act:takeover': 'c-console'},
   next='c-patched', nextLine='轮机员接通旁路', redirect={'cinstalled': 'c-patched'})
st('c-console', 'c-console', '诊断台：接手抢修', '接手不再预留第二件。', 'c2', implies=['authorized'], on={'dev:1': 'c-taken'}, keys={'1': ['1 接手抢修', 'c-taken']},
   labels={'dev:1': '1 接手抢修'}, esc='c-bypass', redirect={'cinstalled': 'c-patched'})
st('c-taken', 'c-taken', '已接手：旁路由你重接', '同一件仍预留；完成时扣一次。', 'c3', implies=['authorized'], sets=['takenover'], on={'dev:1': 'c-patched'},
   keys={'1': ['1 接通应急旁路', 'c-patched']}, labels={'dev:1': '1 接通应急旁路'}, redirect={'cinstalled': 'c-patched'})
st('c-patched', 'c-patched', '派人档：临修完成', '柜内 0 件。720 原图为轮机员做完，1080 原图为玩家接手后完成。', 'c4', implies=['authorized'], sets=['cinstalled'],
   on={'tab:F2': 'c-stopover'}, reopen='c-patched')
st('c-stopover', 'c-stopover', '派人档：在途委托', '原合同不变（委托页在补件前拍摄，页内不含船况）。', 'c4', implies=['authorized', 'cinstalled'], primary='act:resume',
   on={'act:resume': 't-crew-depart'}, reopen='c-stopover')
st('t-crew-depart', None, '派人档：离港', '离港预留工资，记一次船员支出。', 'c5', implies=['authorized', 'cinstalled'], cardTitle='离港 · 去向 石脊矿港',
   cardLines=['预留船员工资 −80 CR'], next='t-crew-arrive', nextLine='到达石脊矿港')
st('t-crew-arrive', None, '派人档：石脊已着陆', '到岗结清工资不再扣钱；交付只提交一次。', 'c5', implies=['authorized', 'cinstalled'], cardTitle='石脊矿港 · 已着陆',
   cardLines=['BR-001 · 货舱 8 U'], on={'act:deliver': 't-crew-unload'}, fails={'act:deliver': 't-crew-fail'}, redirect={'cpaid': 'c-ledger'}, reopen='t-crew-arrive', **DELIVER)
st('t-crew-fail', None, '派人档：交付未保存', '货物、余额、账本不变；重进仍在着陆。', 'c5', implies=['authorized', 'cinstalled'], cardTitle='石脊矿港 · 保存暂停',
   cardLines=['交付保存失败，货物和余额未变。'], cardActions=[['重试交付', 'act:deliver']], primary='act:deliver', labels={'act:deliver': '重试交付'},
   on={'act:deliver': 't-crew-unload'}, fails={'act:deliver': 't-crew-fail'}, redirect={'cpaid': 'c-ledger'}, reopen='t-crew-arrive')
st('t-crew-unload', None, '派人档：交付完成', '回执 1687 − 70 = 1617 CR。', 'c6', implies=['authorized', 'cinstalled'], sets=['cpaid'], cardTitle='石脊矿港 · 卸货',
   cardLines=['交付完成 · +1617 CR'], cardActions=[['账本 5', 'nav:账本']], on={'nav:账本': 'c-ledger'}, reopen='c-ledger')
st('c-ledger', 'c-ledger', '派人档：账本', '委托净收 1617、维修支出 91、船员支出 80、已实现 1446；余额 2456。', 'c6', implies=['authorized', 'cinstalled'], sets=['cpaid'],
   on={'hist': 'c-history'}, reopen='c-ledger', labels={'hist': '展开历史流水'})
st('c-history', 'c-history', '派人档：历史流水', '预留船员工资 −80 CR 一行；结清船员工资不列金额。', 'c6', implies=['authorized', 'cinstalled', 'cpaid'], on={'hist': 'c-ledger'},
   reopen='c-ledger', labels={'hist': '收起历史流水'})
LABELS = {'act:helm': '返回航行台', 'dest:shiji': '石脊矿港', 'dest:haven': '启明港', 'act:depart': '确认航向 C', 'act:quote': '查看报价', 'nav:补给': '补给 6', 'tab:F3': '作业 F3',
          'act:own': '改用自备件', 'act:port': '改用港供件', 'act:yard': '确认彻修', 'act:cancel': '取消报价', 'act:supply': '查看港口补给', 'act:buy': '购买 1 件', 'act:self': '离座检修',
          'tab:F2': '靠港 F2', 'act:resume': '续运至石脊矿港', 'act:deliver': '交付并卸货', 'act:dispatch': '派轮机员修右推进', 'act:authorize': '授权使用抢修包',
          'act:takeover': '离座接手', 'hist': '历史流水', 'dev:1': '1', 'nav:账本': '账本 5'}
CHAPTERS = [['受损返港', 'p-damaged'], ['启明港补给', 'p-inspect'], ['临修续运', 'p-equipped'], ['石脊交付结算', 't-arrive'], ['派人档 · 到岗接手', 'c-equipped'],
            ['派人档 · 交付结算', 't-crew-arrive']]
CH = {}
for sid in S:
    CH[sid] = ('派人档 · 交付结算' if sid in ('t-crew-depart', 't-crew-arrive', 't-crew-fail', 't-crew-unload', 'c-ledger', 'c-history') else
               '派人档 · 到岗接手' if sid.startswith('c-') else '石脊交付结算' if sid in ('t-arrive', 't-fail', 't-unload', 'l-settled', 'l-history')
               else '临修续运' if sid in ('p-equipped', 't-self', 't-self2', 'p-patched', 'p-stopover', 't-depart')
               else '启明港补给' if sid in ('p-inspect', 'p-quote', 'p-own', 'p-nokit', 'p-supply', 'p-retry') else '受损返港')
run = {}
def ck(k, v): run[k] = bool(v)
targets = lambda s: [*s.get('on', {}).values(), *s.get('fails', {}).values(), *s.get('redirect', {}).values(), *[v[1] for v in s.get('keys', {}).values()],
                     *[a[1] for a in s.get('cardActions', []) if a[1] in S], *[s[k] for k in ('next', 'esc', 'reopen') if s.get(k)]]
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
ck('the two endings never meet: no 派人档 state leads into the 自修档 / 结算档 states or back (%d crew states)' % len(CREW),
   not any(t in MAIN for sid in CREW for t in targets(S[sid])) and not any(t in CREW for sid in MAIN for t in targets(S[sid])))
ck('money: 自修 1010 → 919 → 2536 (已实现 1526); 派人 919 → 839 → 2456 (已实现 1446), each row named by its run',
   (MONEY['p0']['credits'], MONEY['p1']['credits'], MONEY['l1']['credits']) == ('1010 CR', '919 CR', '2536 CR') and (MONEY['c1']['credits'], MONEY['c5']['credits'], MONEY['c6']['credits']) == ('919 CR', '839 CR', '2456 CR')
   and all(MONEY[k]['run'] == '派人档' for k in MONEY if k.startswith('c')) and not any(MONEY[k]['run'] == '派人档' for k in MONEY if not k.startswith('c')))
ck('N365-01: every card button 账本 5 is the nav:账本 entry (digit 5 = the button)', all(a[1] == 'nav:账本' and s['on'].get('nav:账本') for s in S.values() for a in s.get('cardActions', []) if a[0] == '账本 5'))
ck('only the 结算档 ledger capture is a reload capture', [k for k, s in S.items() if s.get('reopenCaptured')] == ['l-settled'])
ck('crew frames: 720 = 轮机员做完, 1080 = 玩家接手 (labels per tier)', S['c-patched']['src'] == {'720': TIERLAB['720'], '1080': TIERLAB['1080']}
   and S['c-console']['src'] == {'720': '派生（1080 接手原图缩放）', '1080': TIERLAB['1080']})
D = {'start': 'p-damaged', 'states': S, 'img': IMG, 'hot': X['hot'], 'labels': LABELS, 'money': MONEY, 'moneyRows': ROWS, 'chapters': CHAPTERS, 'chapterOf': CH}
html = open(os.path.join(SRC, 'rr.template.html'), encoding='utf-8').read()
assert html.count('/*@TITLE@*/') == 2 and html.count('/*@DATA@*/{}') == 1
html = html.replace('/*@TITLE@*/', 'ART-UI-11 MAIN364 · 受损返港补件到交付（含派人档）').replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False))
open(os.path.join(W, 'session.html'), 'w', encoding='utf-8', newline='\n').write(html)
json.dump(D, open(os.path.join(W, 'data', 'session-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'checks': len(run), 'passed': all(run.values()), 'run': run}, open(os.path.join(W, 'data', 'html-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('R4_HTML states', len(S), 'images', len(IMG), 'checks', len(run), 'passed', all(run.values())); [print('  FAIL', k) for k, v in run.items() if not v]
