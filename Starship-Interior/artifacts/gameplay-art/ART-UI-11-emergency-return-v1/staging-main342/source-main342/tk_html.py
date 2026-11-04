# ART-UI-11 MAIN342 (Claude): builds takeover-sample.html and data/takeover-states.json from data/takeover.json (tk_build.py).
# Usage: python tk_html.py <游戏 root> <work dir> <template>
import sys, os, json
ROOT, W, TPL = sys.argv[1:4]
T = json.load(open(os.path.join(W, 'data', 'takeover.json'), encoding='utf-8'))
UP = '../../../../../'                                                           # package (and work) dir -> 游戏 root
SA = 'Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/'
P1080, P720 = SA + '20261103-120013-playable273-patch1080-767e3c72/', SA + '20261103-120131-playable273-patch720-f7840875/'
D1080, D720 = SA + '20261104-105254-playable273-drivework1080-3f69e4e2/', SA + '20261104-104804-playable273-drivework720-547a7d2b/'
REFS = {n: {'720': UP + P720 + n + '.png', '1080': UP + P1080 + n + '.png'} for n in ('patch-station', 'patch-midreach', 'patch-bypass', 'patch-stowed')}
REFS['drive-patched'] = {'720': UP + D720 + 'return-drive-patched.png', '1080': UP + D1080 + 'return-drive-patched.png'}
for v in REFS.values():
    for p in v.values(): assert os.path.exists(os.path.normpath(os.path.join(W, p))), p
PATHS = {k: {'720': 'player/%s-720.png' % k, '1080': 'player/%s-1080.png' % k} for k in T['states']}
DEV = {k: 'player/%s.png' % k for k in T['device']}
DEVACT = {k: v['boxes']['action0'] for k, v in T['device'].items() if 'action0' in v['boxes']}
ENG_ACTOR = '工单记执行者（轮机员 / 你）；授权时预留柜内那件，F3 与诊断台写「已预留」'
ST = {
    'tk-choose': dict(kind='f3', frame='tk-choose', primary='dispatch', on={'dispatch': 'ref-arrive', 'self': 'card-self'},
                      title='右推进受损，柜内 1 件：派人还是自己修', note='主动作「派轮机员抢修」；「离座检修」照现装自己修。此时没有工单，件不预留。',
                      eng='F3 推进检修卡加「派轮机员抢修」（现装只在演练）'),
    'ref-arrive': dict(kind='ref', ref='patch-station', next='tk-auth', nextLine='轮机员到达系统诊断台', title='轮机员到岗（演练实拍）',
                       note='机器人动作照用演练「轮机员到岗 · 等待授权」。'),
    'tk-auth': dict(kind='f3', frame='tk-auth', primary='authorize', on={'authorize': 'ref-isolate', 'self': 'card-self'},
                    title='轮机员已到诊断台：授权用柜内那件', note='授权即建工单并预留柜内那件（柜内仍记 1 件，标「已预留」；备件柜拒绝再领出）。不扣件。', eng=ENG_ACTOR),
    'ref-isolate': dict(kind='ref', ref='patch-midreach', next='tk-robot', nextLine='隔离完成，轮机员开始接通旁路', title='轮机员隔离右推进（演练实拍）',
                        note='右推进 67% · 正在隔离 → 0% · 已隔离；上限 170 → 150 m/s。'),
    'tk-robot': dict(kind='f3', frame='tk-robot', primary=None, on={'takeover': 'dv-takeover'}, next='ref-robot-bypass', nextLine='不接手：轮机员接通旁路',
                     title='隔离后：轮机员在接通旁路，可离座接手', note='没有主动作：不接手时轮机员会做完。「离座接手」去诊断台。件仍是同一件预留。',
                     eng='轮机员作业时「离座接手」；读档后工单执行者恢复'),
    'ref-robot-bypass': dict(kind='ref', ref='patch-bypass', next='ref-patched', nextLine='轮机员接通旁路完成', title='轮机员接通旁路（演练实拍）',
                             note='不接手的路径：旁路完成时扣件（kit_install 一笔）。'),
    'dv-takeover': dict(kind='dev', key='dv-takeover', on1='ref-stowed', act1='接手抢修', line1='接手抢修：工单改记为你，旁路由你重接',
                        title='系统诊断台：接手抢修', note='按 1 接手：工单执行者改为你，阶段退回「已隔离」，轮机员收回。预留不变。', eng='诊断台动作「接手抢修」与标签「旁路由你重接」'),
    'ref-stowed': dict(kind='ref', ref='patch-stowed', next='dv-isolated', nextLine='轮机员收回，诊断台交给你', title='轮机员收回（演练实拍）',
                       note='演练「左推进已隔离」，机器人收回、操作员在台：同一时刻。'),
    'dv-isolated': dict(kind='dev', key='dv-isolated', on1='dv-bypass', act1='接通应急旁路', line1='接通应急旁路', title='系统诊断台：已隔离，接通应急旁路',
                        note='现装动作「接通应急旁路」（drive_bypass）。'),
    'dv-bypass': dict(kind='dev', key='dv-bypass', next='dv-done', nextLine='旁路接通：右推进限功运行', title='系统诊断台：正在接通旁路（4 秒）',
                      note='站在台前计时（现装 TickDrivePatch）。完成时一次存档：扣件并恢复 83%。'),
    'dv-savefail': dict(kind='dev', key='dv-savefail', on1='dv-done', act1='重试保存', line1='重试保存', title='系统诊断台：存档失败，重试保存',
                        note='现装「重试保存」（drive_retry）；HUD 提示「保存失败，本次操作未生效。」。件未扣，仍预留。退出重进则回到「正在接通旁路」，再站 4 秒。'),
    'tk-reload': dict(kind='f3', frame='tk-reload', primary='self', on={'self': 'dv-bypass'}, title='退出重进：回诊断台把旁路接完',
                      note='读回最近存档「你接通旁路」：同一件仍预留，工单是你的。主动作「离座检修」。', eng='F3 抢修包值后缀「已预留」'),
    'dv-done': dict(kind='dev', key='dv-done', esc='ref-patched', title='系统诊断台：限功运行', note='扣件一次：柜内 0 件；右推进 83% · 临修，上限 175 m/s。Esc 离开终端。'),
    'ref-patched': dict(kind='ref', ref='drive-patched', title='F3 临修后（现装实拍）', note='柜内 0 件；临修后彻修 启明港船坞。'),
    'card-self': dict(kind='text', cardTitle='亲自处理（照现装）', cardLines=['离座 → 系统诊断台「抢修右推进」→ 隔离 → 「接通应急旁路」。',
                      '工单执行者是你；轮机员不出动，件在你开工时预留、旁路完成时扣。'], title='亲自处理', note='现装正式流程，无新画面。', esc='tk-choose')}
LINES = {'dispatch': '派轮机员抢修', 'self': '离座检修', 'authorize': '授权使用抢修包：预留柜内那件', 'takeover': '离座接手'}
SAVE = {'reserve': '授权：建工单、预留柜内那件（轮机员）', 'takeover': '接手：工单改记为你（已隔离）', 'bypass': '你接通旁路（正在接通旁路）', 'done': '旁路完成：扣件，限功运行'}
DATA = {'states': ST, 'paths': PATHS, 'dev': DEV, 'devAct': DEVACT, 'refs': REFS, 'hot': T['hot'], 'lines': LINES, 'saveNames': SAVE}
html = open(TPL, encoding='utf-8').read().replace('/*@DATA@*/{}', json.dumps(DATA, ensure_ascii=False))
open(os.path.join(W, 'takeover-sample.html'), 'w', encoding='utf-8', newline='\n').write(html)
json.dump(DATA, open(os.path.join(W, 'data', 'takeover-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('TK_HTML', len(html), 'states', len(ST))
