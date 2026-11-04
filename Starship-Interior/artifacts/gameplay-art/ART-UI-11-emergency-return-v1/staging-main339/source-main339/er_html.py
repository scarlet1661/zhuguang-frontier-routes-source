# ART-UI-11 MAIN339 (Claude, 2026-11-03): one clickable entry for the whole emergency return, built on the p0r2 states (frames by path,
# keyboard fixes) and the p1 shipyard line, with three changes:
#   1. 启明港船坞 on the corrected readings (右推进受损 67%) and E339-01: a quote with a missing price cannot be confirmed (frame yh-*,
#      确认彻修 disabled, reason beside it); the success line runs on a complete test quote (yt-*, 工时 120 CR, 港供件 260 CR, test values).
#   2. 远望站临停: F2 opens on 委托 2 with the contract in transit (rw-transit), one primary action 「续运至石脊矿港」 -> k7-contract.
#   3. 石脊矿港: landing, 交付并卸货, unloading 8 U, one settlement and a reload are existing deliveries (path + hash in the field map) and
#      Codex's native run of the same voyage; the entry shows them as one simulated card with the voyage counters, no new player image.
# Usage: python er_html.py <ART-UI-11 dir> <work dir> <template>
import sys, os, json
K, W, TPL = sys.argv[1:4]
D = json.load(open(os.path.join(K, 'staging-p0r2', 'data', 'sample-states.json'), encoding='utf-8'))
Y = json.load(open(os.path.join(W, 'data', 'yardflow.json'), encoding='utf-8'))
R = json.load(open(os.path.join(W, 'data', 'transit.json'), encoding='utf-8'))
DEST = D['contract']['destination']
KEY = {'确认彻修': 'yconfirm', '改用港供件': 'yswitch', '改用自备件': 'yswitch', '取消报价': 'ycancel', '查看报价': 'yquote', '重试彻修': 'yretry'}
I, N = '<span class="inst">现装</span>', '<span class="new">新</span>'
TESTV = '<span class="new">测试数值</span>'
YS = {   # state id: (frame, folder, hot, title, decide, note)
    'y-own': ('yh-own', 'player/', ['yconfirm', 'yswitch', 'ycancel'], '8 · 启明港船坞：自备件报价（价格未定）', '暂不能彻修；可改用港供件或取消报价',
              '停靠启明港后按 F2，推进受损时默认打开「船坞 7」。中栏写哪一侧受损：右推进机组受损 67%、右推进舱装甲破口（本航次 Drive336）。' + N +
              '（E339-01）：工时未报价，「确认彻修」置灰，旁边写原因；点击和 Enter 都不写盘、不扣件、不扣款、不修船、不记账。'),
    'y-port': ('yh-port', 'player/', ['yconfirm', 'yswitch', 'ycancel'], '8 · 启明港船坞：港供件报价（价格未定）', '暂不能彻修；可改回自备件或取消报价',
               N + '（E339-01）：港供件和工时未报价，确认置灰；自备件写「不用」，柜格不变。'),
    'y-cancel': ('yr-cancel', 'correction/', ['yquote'], '8 · 取消报价', '查看报价', '取消报价后什么都不扣，右栏回到机组详情（读数已改为右推进受损 67%）。'),
    't-own': ('yt-own', 'player/', ['yconfirm', 'yswitch', 'ycancel'], '8 · 启明港船坞：自备件报价（测试数值）', '确认彻修，或改用港供件',
              TESTV + '：工时 120 CR、合计 120 CR、修后余额 710 CR。报价完整，「确认彻修」可按；Enter 同效。'),
    't-port': ('yt-port', 'player/', ['yconfirm', 'yswitch', 'ycancel'], '8 · 启明港船坞：港供件报价（测试数值）', '确认彻修，或改回自备件',
               TESTV + '：港供件 260 CR、工时 120 CR、合计 380 CR、修后余额 450 CR；柜格不动。'),
    't-fail-own': ('yt-fail-own', 'player/', ['yretry', 'yswitch', 'ycancel'], '9 · 写盘失败（自备件，测试数值）', '原位重试',
                   '动作旁一行「彻修未保存，余额、备件和船况未变。」，主动作原位变为「重试彻修」；同一 quote_id 重试成功只成交一次。'),
    't-fail-port': ('yt-fail-port', 'player/', ['yretry', 'yswitch', 'ycancel'], '9 · 写盘失败（港供件，测试数值）', '原位重试', '同上，港供件报价原位保留。'),
    't-done-own': ('yt-done-own', 'player/', [], '10 · 彻修完成（自备件，测试数值）', '—（完成）',
                   '中栏正常、完好、柜 0 / 2，余额 710 CR；右栏回执：用件、工时 120 CR、扣款 −120 CR，「已记入账本。」。再按 Enter 或重复确认不再成交。'),
    't-done-port': ('yt-done-port', 'player/', [], '10 · 彻修完成（港供件，测试数值）', '—（完成）', '柜仍 1 / 2，余额 450 CR；回执：港供件 260 CR、工时 120 CR、扣款 −380 CR。')}
for fid, (frame, folder, hot, title, decide, note) in YS.items():
    D['paths'][frame] = {r: folder + '%s-%s.png' % (frame, r) for r in ('720', '1080')}
    for r in ('720', '1080'):
        hb = Y['hot'][r][frame]; m = {KEY[c]: rect for c, rect in hb.items() if c in KEY}
        for h in hot: assert h in m, (fid, r, h)
        D['hot'][r][frame] = {h: m[h] for h in hot}
        for p in D['paths'][frame].values(): assert os.path.exists(os.path.normpath(os.path.join(W, p))), p        # work-p1r1 sits where staging-main339 will
    D['states'][fid] = {'frame': frame, 'hot': hot, 'nav': DEST, 'title': title, 'view': 'F2 靠港', 'decide': decide, 'note': note}
for k in ('k3-yard', 'k5-yard'):
    D['states'][k]['next'] = 'y-own'; D['states'][k]['nextLine'] = '（模拟时间）抵达启明港并停靠；去向清除，导航目的地回到交付地。推进受损，F2 默认打开「船坞 7」（新）'
    D['states'][k]['note'] += '<br>「下一时刻」抵达启明港，接船坞报价（价格未定时不能成交，E339-01）。'
# ---- 远望站临停 -> 石脊
TAB = {'720': {'f2': [127, 16, 227, 49], 'f1': [21, 16, 108, 47]}, '1080': {'f2': [190, 24, 340, 73], 'f1': [33, 25, 158, 70]}}   # the 靠港 F2 / 航行 F1 tabs
D['paths']['rw-transit'] = {r: 'player/rw-transit-%s.png' % r for r in ('720', '1080')}
for r in ('720', '1080'):
    D['hot'][r]['k6-docked'] = dict(D['hot'][r]['k6-docked'], f2=TAB[r]['f2'])
    D['hot'][r]['rw-transit'] = {'resume': R['hot'][r]['resume'], 'f1': TAB[r]['f1']}
D['states']['k6-docked']['hot'] = ['depart', 'f2']
D['states']['k6-docked']['note'] = D['states']['k6-docked'].get('note', '') + '<br>MAIN339：按 F2 打开靠港台，看在途委托与货物（新）。'
D['states']['rw-transit'] = {'frame': 'rw-transit', 'hot': ['resume', 'f1'], 'nav': DEST, 'title': '6b · 远望站靠港台：在途委托', 'view': 'F2 靠港',
                             'decide': '续运至石脊矿港（Enter），或 F1 回驾驶座',
                             'note': N + '：临停港 F2 默认打开「委托 2」。中栏只列在途委托；右栏为现装委托详情（去向、货量、储运、航线风险、报酬、服务费、净收入上限），'
                                     '「已接单」换成「货物仍在船上，未交付」，唯一主动作「续运至石脊矿港」＝ F1「启航 C」同一动作（Depart298）。数值取同一航次 BR-001：报酬 1687 CR、服务费 −70 CR、上限 1617 CR。'}
D['states']['k7-contract']['next'] = 's-shiji'
D['states']['k7-contract']['nextLine'] = '（模拟时间）石脊矿港落坪 → 交付并卸货 → 卸完 8 U → 结算一次'
D['states']['s-shiji'] = {'text': True, 'hot': [], 'nav': DEST, 'title': '8 · 石脊矿港：落坪、交付并卸货、结算（等价交付）', 'view': '—',
                          'decide': '—（已结算；可退出重进核对）',
                          'note': '这一段没有新的决策画面：落坪后 F1 牌「交付并卸货」、F3 卸货、结算与读档均为已有交付，路径与哈希见 transit-fields.md。'
                                  '同一航次的原生回执（Emergency339 journey.json）：报酬 1687、服务费 70、实收 1617 CR，结算一次；reopen.json 退出重进 4 次不再结算。'}
D['voyage'] = {'id': 'BR-001', 'gross': 1687, 'service': 70, 'net': 1617, 'units': 8, 'credits': 0}
D['quotes'] = {'pending': {'own': {'part': 0, 'labour': None}, 'port': {'part': None, 'labour': None}},
               'test': {'own': {'part': 0, 'labour': Y['test']['labour']}, 'port': {'part': Y['test']['portPart'], 'labour': Y['test']['labour']}}}
html = open(TPL, encoding='utf-8').read(); assert html.count('/*@DATA@*/{}') == 1
os.makedirs(os.path.join(W, 'data'), exist_ok=True)
open(os.path.join(W, 'emergency-sample.html'), 'w', encoding='utf-8', newline='\n').write(html.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
json.dump(D, open(os.path.join(W, 'data', 'sample-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ER_HTML_MAIN339', os.path.getsize(os.path.join(W, 'emergency-sample.html')), 'states', len(D['states']))
