# ART-UI-11 MAIN341 (Claude): builds f3repair-sample.html from f3.template.html and work/data/f3repair.json - the six new F3 decision frames,
# the installed drill captures after a choice (备件柜, 接通应急旁路, 限功运行) as references by path, and a text card for 接手检修台.
# Usage: python f3_html.py <游戏 root> <work dir> <template>
import sys, os, json
ROOT, W, TPL = sys.argv[1:4]
F = json.load(open(os.path.join(W, 'data', 'f3repair.json'), encoding='utf-8'))
SA = '../../../../../Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/'     # from staging-main341 (and work-main341, same depth)
RUN = {'patch': {'1080': '20261103-120013-playable273-patch1080-767e3c72', '720': '20261103-120131-playable273-patch720-f7840875'},
       'locker': {'1080': '20261103-160022-playable273-locker1080-f4b447f9', '720': '20261103-130207-playable273-locker720-a177ec99'}}
ref = lambda kind, name: {r: SA + RUN[kind][r] + '/' + name for r in ('720', '1080')}
N = '<span class="new">新</span>'; R_ = '<span class="ref">等价交付（现装演练实拍，左推进）</span>'
DRILL = '配平、派轮机员、领用抢修包、接手检修台的命令与文案都取自现装演练（追逐演练 · 推进舱抢修，practice:balance / patch:dispatch / patch:authorize / patch:take）；正式航次目前只有检修工位的「抢修右推进 → 接通旁路」（Session.cpp drive_starboard / drive_bypass），配平与派轮机员待接入。'
FORMAL = '本航次伤情：右推进 0.6666（67%），左推进 100%，上限 170 m/s。'
ST = {
    'f3-hit': {'frame': 'f3-hit', 'hot': ['dispatch', 'trim', 'take', 'locker'], 'primary': 'dispatch', 'title': '1 · 中弹后打开 F3 维修', 'cond': FORMAL + '柜 1 / 2（离港前买了 1 件）。',
               'on': {'dispatch': 'f3-auth-untrim', 'trim': 'f3-trim', 'take': 'card-take', 'locker': 'ref-locker-one'},
               'note': N + '：中栏写哪一侧受损（右推进 受损 67%），右栏是右推进舱卡片：备件柜 1 / 2，主动作「派轮机员抢修」，可先「配平推力」，或「接手检修台」自己处理。' + DRILL},
    'f3-trim': {'frame': 'f3-trim', 'hot': ['dispatch', 'fullthrust', 'take', 'locker'], 'primary': 'dispatch', 'title': '2 · 已配平', 'cond': FORMAL,
                'on': {'dispatch': 'f3-auth', 'fullthrust': 'f3-hit', 'take': 'card-take', 'locker': 'ref-locker-one'},
                'note': N + '：配平后左推进读「67%（配平）」，按钮变为「恢复双机全推」；配平只稳航向，不改右推进的伤。'},
    'f3-auth-untrim': {'frame': 'f3-auth-untrim', 'hot': ['authorize', 'trim', 'take', 'locker'], 'primary': 'authorize', 'title': '3 · 轮机员到岗（未配平）', 'cond': FORMAL,
                       'on': {'authorize': 'ref-bypass', 'trim': 'f3-auth', 'take': 'card-take', 'locker': 'ref-locker-one'},
                       'note': N + '：「轮机员到岗 · 等待授权」，主动作「领用抢修包」（柜内 1 件）。到岗时间按现装演练，本样板只用「下一时刻」示意。'},
    'f3-auth': {'frame': 'f3-auth', 'hot': ['authorize', 'fullthrust', 'take', 'locker'], 'primary': 'authorize', 'title': '3 · 轮机员到岗（已配平）', 'cond': FORMAL,
                'on': {'authorize': 'ref-bypass', 'fullthrust': 'f3-auth-untrim', 'take': 'card-take', 'locker': 'ref-locker-one'},
                'note': N + '：同上，已配平。'},
    'f3-nokit': {'frame': 'f3-nokit', 'hot': ['trim', 'dispatch', 'take', 'locker'], 'primary': 'trim', 'disabled': ['dispatch'], 'reason': '柜内和手中都没有抢修包，暂不能临修。',
                 'title': '1′ · 中弹后打开 F3 维修（无件）', 'cond': FORMAL + '柜 0 / 2、手中 0（食品航次原生存档）。',
                 'on': {'trim': 'f3-nokit-trim', 'take': 'card-take-nokit', 'locker': 'ref-locker-empty'},
                 'note': N + '：「派轮机员抢修」置灰，旁边写原因；能做的是「配平推力」（主动作），也可接手检修台查看。'},
    'f3-nokit-trim': {'frame': 'f3-nokit-trim', 'hot': ['fullthrust', 'dispatch', 'take', 'locker'], 'primary': 'fullthrust', 'disabled': ['dispatch'], 'reason': '柜内和手中都没有抢修包，暂不能临修。',
                      'title': '2′ · 无件，已配平', 'cond': FORMAL, 'on': {'fullthrust': 'f3-nokit', 'take': 'card-take-nokit', 'locker': 'ref-locker-empty'},
                      'note': N + '：配平后靠单侧稳航向；临修要等补到抢修包。'},
    'ref-locker-one': {'ref': ref('locker', 'locker-one.png'), 'hot': [], 'title': '查看备件柜：柜内 1 件', 'cond': '现装演练实拍（左推进受损时）', 'note': R_ + '：备件柜里一件抢修包。Esc 返回维修页。'},
    'ref-locker-empty': {'ref': ref('locker', 'locker-empty.png'), 'hot': [], 'title': '查看备件柜：空', 'cond': '现装演练实拍', 'note': R_ + '：备件柜空。Esc 返回。'},
    'ref-bypass': {'ref': ref('patch', 'patch-bypass.png'), 'hot': [], 'title': '4 · 领用后：隔离 → 接通应急旁路', 'cond': '现装演练实拍（左推进）',
                   'next': 'ref-limited', 'nextLine': '（模拟时间）旁路接通，推进限功运行', 'nextCounts': False,
                   'note': R_ + '：领用抢修包后，轮机员隔离受损侧（该侧短时 0%）并接通应急旁路；正式航次对应 drive_starboard → drive_bypass。'},
    'ref-limited': {'ref': ref('patch', 'patch-limited.png'), 'hot': [], 'title': '5 · 限功运行', 'cond': '现装演练实拍（左推进）',
                    'note': R_ + '：临修恢复一半损失（Pursuit.cpp Lerp(damaged, 1, .5)），本航次右推进 67% → 83%、上限 175 m/s；破口仍在，彻修要到有船坞的港。'},
    'card-take': {'text': True, 'hot': [], 'title': '接手检修台', 'cond': '现装演练 patch:take；正式航次为检修工位（E）',
                  'cardTitle': '检修台已接手', 'cardLines': ['离座到推进检修台，在台上领件、隔离、接通旁路（与派轮机员同样三步）。',
                                                       '（本刻没有新画面：现装演练的「检修台已接手」与检修台实拍见字段映射。Esc 返回。）'],
                  'note': '没有新画面。'},
    'card-take-nokit': {'text': True, 'hot': [], 'title': '接手检修台（无件）', 'cond': '同上',
                        'cardTitle': '检修台已接手', 'cardLines': ['检修台显示「柜内无抢修包」，「抢修右推进」不可用（现装 缺抢修包）。', '（Esc 返回维修页。）'], 'note': '没有新画面。'}}
LINES = {'dispatch': '派轮机员抢修（patch:dispatch）→（模拟时间）轮机员到岗', 'trim': '配平推力（practice:balance）', 'fullthrust': '恢复双机全推（practice:fullthrust）',
         'authorize': '领用抢修包（patch:authorize）：柜内 1 → 0'}
D = {'states': ST, 'lines': LINES, 'paths': {k: {r: 'player/%s-%s.png' % (k, r) for r in ('720', '1080')} for k in F['states']}, 'hot': F['hot']}
for k, st in ST.items():
    if st.get('frame'):
        for h in st['hot']: assert h in F['hot']['1080'][st['frame']], (k, h)
    if st.get('ref'):
        for r, p in st['ref'].items(): assert os.path.exists(os.path.normpath(os.path.join(W, p))), p
    for t in st.get('on', {}).values(): assert t in ST, t
html = open(TPL, encoding='utf-8').read(); assert html.count('/*@DATA@*/{}') == 1
open(os.path.join(W, 'f3repair-sample.html'), 'w', encoding='utf-8', newline='\n').write(html.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
json.dump(D, open(os.path.join(W, 'data', 'f3repair-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('F3_HTML', os.path.getsize(os.path.join(W, 'f3repair-sample.html')), 'states', len(ST))
