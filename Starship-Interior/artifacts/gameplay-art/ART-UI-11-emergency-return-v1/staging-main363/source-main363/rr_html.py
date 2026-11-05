# ART-UI-11 MAIN363 (Claude): the continuous session 受损 → 缺件返港 → 购买一件 → 船上临修 → 续运原交付地 → 交付结算 on rr_build.py's frames.
# Main line = one save: 自修档 (portkit capture run) → 结算档 (its final save continued to 石脊, ledger prefix asserted in rr_build.py):
#   1010 → 919 (kit_buy −91) → install 0 → +1617 = 2536. Branch = 派人档 (another run of the same voyage seed, an engineer hired):
#   派轮机员 → 授权 (reserves the one kit) → 正在接通旁路 → 离座接手 → 1 接手抢修 → 1 接通应急旁路 → install once → 续运 (wage −80 = 839);
#   its 石脊 settlement is not measured, so the branch ends at departure and no balance of one run is shown on the other.
# Pictures: 工程原图 (by path + SHA, rr.json), 派生 (c-console 720, c-taken), 示意 (text cards where no capture exists). Money rows name the run.
# Usage: python rr_html.py <source dir> <work dir>
import sys, os, json
SRC, W = sys.argv[1:3]
X = json.load(open(os.path.join(W, 'data', 'rr.json'), encoding='utf-8'))
SV = X['saves']
assert all(SV[t]['P']['credits'] == 919 and SV[t]['L']['credits'] == 2536 and SV[t]['C']['credits'] == 839 for t in ('720', '1080'))
IMG = {}
for f in X['images']:
    k, t = f[:-4].rsplit('-', 1); IMG.setdefault(k, {})[t] = 'player/' + f
assert all(set(v) == {'720', '1080'} for v in IMG.values()), IMG
RUNLAB = {'P': '工程原图（自修档）', 'C': '工程原图（派人档）', 'L': '工程原图（结算档）'}
def src(img):
    out = {}
    for t in ('720', '1080'):
        m = X['images']['%s-%s.png' % (img, t)]
        out[t] = RUNLAB[m['run']] if 'native' in m else ('派生（1080 原图缩放）' if 'scaled' in m['how'] and img == 'c-console' else '派生（接手后：改行与动作字）')
    return out if out['720'] != out['1080'] else out['720']
MONEY = {
    'p0': {'run': '自修档', 'credits': '1010 CR', 'kits': '柜内 0', 'drive': '67%', 'order': '在船 · 交付地 石脊矿港'},
    'p1': {'run': '自修档', 'credits': '919 CR', 'kits': '柜内 1', 'drive': '67%', 'order': '在船 · 交付地 石脊矿港'},
    'p2': {'run': '自修档', 'credits': '919 CR', 'kits': '柜内 0', 'drive': '83% · 临修', 'order': '在船 · 交付地 石脊矿港'},
    'l1': {'run': '结算档（自修档续跑）', 'credits': '2536 CR', 'kits': '柜内 0', 'drive': '83% · 临修', 'order': '已结算 +1617 CR'},
    'c1': {'run': '派人档', 'credits': '919 CR', 'kits': '柜内 1', 'drive': '67%', 'order': '在船 · 交付地 石脊矿港'},
    'c2': {'run': '派人档', 'credits': '919 CR', 'kits': '柜内 1 · 已预留', 'drive': '0% · 正在接通旁路', 'order': '在船 · 交付地 石脊矿港'},
    'c3': {'run': '派人档', 'credits': '919 CR', 'kits': '柜内 1 · 已预留', 'drive': '0% · 已隔离', 'order': '在船 · 交付地 石脊矿港'},
    'c4': {'run': '派人档', 'credits': '919 CR', 'kits': '柜内 0', 'drive': '83% · 临修', 'order': '在船 · 交付地 石脊矿港'},
    'c5': {'run': '派人档', 'credits': '839 CR', 'kits': '柜内 0', 'drive': '83% · 临修', 'order': '在途 · 石脊结算未实测'}}
ROWS = [['run', '档'], ['credits', '余额'], ['kits', '抢修包'], ['drive', '右推进'], ['order', 'BR-001']]
S = {}
def st(sid, img, title, note, at, **kw):
    s = {'img': img, 'title': title, 'note': note, 'at': at, 'src': src(img) if img else '示意（无此时刻画面）'}; s.update(kw)
    if not img: s['kind'] = 'text'
    S[sid] = s
# ---- 自修档 → 结算档 (main line)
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
st('t-arrive', None, '石脊矿港 · 已着陆', '交付只提交一次。', 'p2', implies=['bought', 'installed'], cardTitle='石脊矿港 · 已着陆', cardLines=['BR-001 · 货舱 8 U'],
   cardActions=[['交付并卸货', 'act:deliver']], primary='act:deliver', on={'act:deliver': 't-unload'}, redirect={'paid': 'l-settled'}, reopen='t-arrive')
st('t-unload', None, '交付完成 · 卸货', '回执 1687 − 70 = 1617 CR。', 'l1', implies=['bought', 'installed'], sets=['paid'], cardTitle='石脊矿港 · 卸货',
   cardLines=['交付完成 · +1617 CR'], cardActions=[['账本 5', 'l-settled']], reopen='l-settled')
st('l-settled', 'l-settled', '账本 · 最近结算', '委托净收 1617、维修支出 91、已实现 1526；余额 2536。原图在重进后拍摄。', 'l1', implies=['bought', 'installed'], sets=['paid'],
   on={'hist': 'l-history'}, reopen='l-settled', labels={'hist': '展开历史流水'})
st('l-history', 'l-history', '账本 · 历史流水', '抢修包 −91 CR 一行，临修 0 CR 一行，BR-001 +1617 CR 一行。', 'l1', implies=['bought', 'installed', 'paid'],
   on={'hist': 'l-settled'}, reopen='l-settled', labels={'hist': '收起历史流水'})
# ---- 派人档 (branch: engineer hired at 启明港 after buying the kit)
st('c-equipped', 'c-equipped', '派人档：柜内 1 件', '雇佣轮机员后可派人；离座检修见主线。', 'c1', primary='act:dispatch', on={'act:dispatch': 'c-arrived'},
   redirect={'cinstalled': 'c-patched'}, reopen='c-equipped')
st('c-arrived', 'c-arrived', '轮机员已到诊断台', '授权才预留这件；撤回派工不扣。', 'c1', primary='act:authorize', on={'act:authorize': 'c-bypass', 'act:cancel': 'c-equipped'},
   redirect={'cinstalled': 'c-patched'})
st('c-bypass', 'c-bypass', '轮机员作业中', '不接手：轮机员做完；接手：去诊断台。', 'c2', sets=['authorized'], on={'act:takeover': 'c-console'}, next='c-patched',
   nextLine='轮机员接通旁路', redirect={'cinstalled': 'c-patched'})
st('c-console', 'c-console', '诊断台：接手抢修', '接手不再预留第二件。', 'c2', implies=['authorized'], on={'dev:1': 'c-taken'}, keys={'1': ['1 接手抢修', 'c-taken']},
   labels={'dev:1': '1 接手抢修'}, esc='c-bypass', redirect={'cinstalled': 'c-patched'})
st('c-taken', 'c-taken', '已接手：旁路由你重接', '同一件仍预留；完成时扣一次。', 'c3', implies=['authorized'], sets=['takenover'], on={'dev:1': 'c-patched'},
   keys={'1': ['1 接通应急旁路', 'c-patched']}, labels={'dev:1': '1 接通应急旁路'}, redirect={'cinstalled': 'c-patched'})
st('c-patched', 'c-patched', '派人档：临修完成', '柜内 0 件。', 'c4', implies=['authorized'], sets=['cinstalled'], on={'tab:F2': 'c-stopover'}, reopen='c-patched')
st('c-stopover', 'c-stopover', '派人档：续运', '原合同不变。', 'c4', implies=['authorized', 'cinstalled'], primary='act:resume', on={'act:resume': 't-crew-depart'}, reopen='c-stopover')
st('t-crew-depart', None, '派人档：离港', '本档石脊交付与结算未实测，待工程。', 'c5', implies=['authorized', 'cinstalled'], cardTitle='离港 · 去向 石脊矿港',
   cardLines=['预留船员工资 −80 CR'])
LABELS = {'act:helm': '返回航行台', 'dest:shiji': '石脊矿港', 'dest:haven': '启明港', 'act:depart': '确认航向 C', 'act:quote': '查看报价', 'nav:补给': '补给 6', 'tab:F3': '作业 F3',
          'act:own': '改用自备件', 'act:port': '改用港供件', 'act:yard': '确认彻修', 'act:cancel': '取消报价', 'act:supply': '查看港口补给', 'act:buy': '购买 1 件', 'act:self': '离座检修',
          'tab:F2': '靠港 F2', 'act:resume': '续运至石脊矿港', 'act:deliver': '交付并卸货', 'act:dispatch': '派轮机员修右推进', 'act:authorize': '授权使用抢修包',
          'act:takeover': '离座接手', 'hist': '历史流水', 'dev:1': '1'}
S['c-arrived']['labels'] = {'act:cancel': '撤回派工'}
CHAPTERS = [['受损返港', 'p-damaged'], ['启明港补给', 'p-inspect'], ['临修续运', 'p-equipped'], ['派轮机员 · 接手', 'c-equipped'], ['石脊交付结算', 't-arrive']]
CH = {}
for sid in S:
    CH[sid] = ('派轮机员 · 接手' if sid.startswith('c-') or sid == 't-crew-depart' else '石脊交付结算' if sid in ('t-arrive', 't-unload', 'l-settled', 'l-history')
               else '临修续运' if sid in ('p-equipped', 't-self', 't-self2', 'p-patched', 'p-stopover', 't-depart')
               else '启明港补给' if sid in ('p-inspect', 'p-quote', 'p-own', 'p-nokit', 'p-supply', 'p-retry') else '受损返港')
# ---- checks: every target, every hot area, reachability, money rows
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
    for k, v in s.get('keys', {}).items(): ck('%s: key %s = its hot area target' % (sid, k), s.get('on', {}).get('dev:1', v[1]) == v[1])
seen, todo = set(), ['p-damaged'] + [c[1] for c in CHAPTERS]
while todo:
    x = todo.pop()
    if x in seen: continue
    seen.add(x); todo += targets(S[x])
ck('every state reachable (%d)' % len(S), seen == set(S))
ck('main line money: 1010 → 919 → 2536 on one save; branch 919 → 839 named 派人档', MONEY['p0']['credits'] == '1010 CR' and MONEY['p1']['credits'] == '919 CR' and MONEY['l1']['credits'] == '2536 CR'
   and MONEY['c5']['credits'] == '839 CR' and all(MONEY[k]['run'] == '派人档' for k in MONEY if k.startswith('c')))
CREW = {sid for sid in S if S[sid]['at'].startswith('c')}; MAIN = set(S) - CREW
ck('no 派人档 state leads into the 自修档 / 结算档 states and back (%d crew states)' % len(CREW), not any(t in MAIN for sid in CREW for t in targets(S[sid]))
   and not any(t in CREW for sid in MAIN for t in targets(S[sid])))
D = {'start': 'p-damaged', 'states': S, 'img': IMG, 'hot': X['hot'], 'labels': LABELS, 'money': MONEY, 'moneyRows': ROWS, 'chapters': CHAPTERS, 'chapterOf': CH}
html = open(os.path.join(SRC, 'rr.template.html'), encoding='utf-8').read()
assert html.count('/*@TITLE@*/') == 2 and html.count('/*@DATA@*/{}') == 1
html = html.replace('/*@TITLE@*/', 'ART-UI-11 MAIN363 · 受损返港补件到交付').replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False))
open(os.path.join(W, 'session.html'), 'w', encoding='utf-8', newline='\n').write(html)
json.dump(D, open(os.path.join(W, 'data', 'session-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'checks': len(run), 'passed': all(run.values()), 'run': run}, open(os.path.join(W, 'data', 'html-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('RR_HTML states', len(S), 'images', len(IMG), 'checks', len(run), 'passed', all(run.values())); [print('  FAIL', k) for k, v in run.items() if not v]
