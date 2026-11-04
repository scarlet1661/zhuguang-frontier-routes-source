# ART-UI-11 MAIN339 r1 (Claude, 2026-11-03): the clickable entry of staging-main339 (states, keyboard fixes, E339-01 logic, 远望临停) carried
# over unchanged in behaviour, with the frames of this round:
#   - the shipyard flow frames (yh-*, yt-*, now with yh-cancel) and rw-transit redrawn with the installed 限速 tab badge (player/);
#   - 石脊矿港: s-berthed (text card: the F1 plate 「交付并卸货」 is an existing delivery), rs-unload-start, rs-unload-done, rs-reload-ledger.
# Every other frame loads by its old path (staging-p0 / p0r1 / ART-UI-04). Usage: python er_html.py <ART-UI-11 dir> <work dir> <template>
import sys, os, json
K, W, TPL = sys.argv[1:4]
D = json.load(open(os.path.join(K, 'staging-main339', 'data', 'sample-states.json'), encoding='utf-8'))
Y = json.load(open(os.path.join(W, 'data', 'yardflow.json'), encoding='utf-8'))
R = json.load(open(os.path.join(W, 'data', 'transit.json'), encoding='utf-8'))
SJ = json.load(open(os.path.join(W, 'data', 'shiji.json'), encoding='utf-8'))
KEY = {'确认彻修': 'yconfirm', '改用港供件': 'yswitch', '改用自备件': 'yswitch', '取消报价': 'ycancel', '查看报价': 'yquote', '重试彻修': 'yretry'}
N = '<span class="new">新</span>'
BADGE = '标签栏右侧「限速」（现装 CargoBadge：右推进上限 170 < 180）'
# ---- shipyard: same states, the frames of this round
for sid, frame in (('y-own', 'yh-own'), ('y-port', 'yh-port'), ('y-cancel', 'yh-cancel'), ('t-own', 'yt-own'), ('t-port', 'yt-port'), ('t-fail-own', 'yt-fail-own'),
                   ('t-fail-port', 'yt-fail-port'), ('t-done-own', 'yt-done-own'), ('t-done-port', 'yt-done-port')):
    D['states'][sid]['frame'] = frame
    D['paths'][frame] = {r: 'player/%s-%s.png' % (frame, r) for r in ('720', '1080')}
    for r in ('720', '1080'):
        m = {KEY[c]: rect for c, rect in Y['hot'][r][frame].items() if c in KEY}
        for h in D['states'][sid]['hot']: assert h in m, (sid, r, h)
        D['hot'][r][frame] = {h: m[h] for h in D['states'][sid]['hot']}
    D['states'][sid]['note'] += ('<br>r1：' + BADGE + '。' if not frame.startswith('yt-done') else '<br>r1：彻修后推进不再受限，标签栏的「限速」消失。')
D['paths'].pop('yr-cancel', None)
for r in ('720', '1080'): D['hot'][r].pop('yr-cancel', None)
# ---- 远望站 F2 在途委托 with the badge
D['paths']['rw-transit'] = {r: 'player/rw-transit-%s.png' % r for r in ('720', '1080')}
for r in ('720', '1080'): D['hot'][r]['rw-transit']['resume'] = R['hot'][r]['resume']
D['states']['rw-transit']['note'] += '<br>r1：' + BADGE + '。'
# ---- 石脊矿港
D['states'].pop('s-shiji', None)
D['states']['k7-contract']['next'] = 's-berthed'
D['states']['k7-contract']['nextLine'] = '（模拟时间）抵达石脊矿港，落坪停靠'
D['states']['s-berthed'] = {'text': True, 'hot': [], 'nav': '石脊矿港', 'title': '8 · 石脊矿港已停靠：交付并卸货', 'view': '驾驶座 F1',
                            'decide': '交付并卸货（F1 牌主动作）', 'next': 'rs-unload-start', 'nextLine': '交付并卸货（现装 act:deliver）',
                            'cardTitle': '石脊矿港 · 已停靠', 'cardLines': ['F1 牌：停靠 石脊矿港 · 货舱 8 / 24 U · 主动作「交付并卸货」',
                                                                       '（本刻没有新画面：同一控件见等价交付 berth-handoff k04-berthed；用「下一时刻」交付）'],
                            'note': '没有新画面：F1 牌「交付并卸货」是现装控件（等价交付见 transit-fields-r1.md）。驾驶座在石脊落坪的实拍还没有，等价画面里的货量和港名属另一航次。'}
D['states']['rs-unload-start'] = {'frame': 'rs-unload-start', 'hot': [], 'nav': '石脊矿港', 'title': '9 · 交付后：F3 装卸，卸货中', 'view': 'F3 作业',
                                  'decide': '—（搬运车在卸，按钮暂不可用）', 'next': 'rs-unload-done', 'nextLine': '（模拟时间）搬运车运完货位 1 的 8 U 并归位',
                                  'note': N + '（同航次）：「交付并卸货」后自动切到 F3。提示「结算 +1617 CR · 卸货中」——结算在交付时记一次；本次卸货「空车取货 · 还要卸 8 U · 1 个货位」，'
                                          '8 U 食品全在货位 1（装舱顺序 1、2、4、3、5），在船 8 / 24 U。' + BADGE + '。'}
D['states']['rs-unload-done'] = {'frame': 'rs-unload-done', 'hot': ['neworders'], 'nav': '石脊矿港', 'title': '10 · 卸完：已入库 8 U', 'view': 'F3 作业',
                                 'decide': '查看新订单（Enter），或启航 C',
                                 'note': N + '（同航次）：「已归位 · 已入库 8 U」，收货区 8 U，在船 0 / 24 U，提示「交付完成 · +1617 CR」；主动作「查看新订单」。推进仍受损，「限速」照旧。用卡外「退出重进」核对存档。'}
D['states']['rs-reload-ledger'] = {'frame': 'rs-reload-ledger', 'hot': [], 'nav': '石脊矿港', 'title': '11 · 退出重进后：账本只有一次结算', 'view': 'F2 靠港 · 账本 5',
                                   'decide': '—（核对结果）',
                                   'note': N + '（同航次）：读档后提示「已载入 · 石脊矿港 · 已停靠」。账本「最近结算」：委托净收 1617 CR、售货损益 0、维修支出 0（远望线没有修船）、已实现 1617 CR；'
                                           '现金：期间净变动 1617、当前余额 1617（截击后余额 0）、在船成本 0；「展开BR-001 结算单」。再退出重进仍是这一笔。'}
for k_ in ('rs-unload-start', 'rs-unload-done', 'rs-reload-ledger'):
    D['paths'][k_] = {r: 'player/%s-%s.png' % (k_, r) for r in ('720', '1080')}
    for r in ('720', '1080'): D['hot'][r][k_] = dict(SJ['hot'][r].get(k_, {}))
for st in D['states'].values():
    if not st.get('text') and not st.get('ref'):
        for r in ('720', '1080'):
            p = D['paths'][st['frame']][r]; assert os.path.exists(os.path.normpath(os.path.join(W, p))), p      # work-main339r1 sits where staging-main339r1 will
html = open(TPL, encoding='utf-8').read(); assert html.count('/*@DATA@*/{}') == 1
open(os.path.join(W, 'emergency-sample.html'), 'w', encoding='utf-8', newline='\n').write(html.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
json.dump(D, open(os.path.join(W, 'data', 'sample-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ER_HTML_MAIN339R1', os.path.getsize(os.path.join(W, 'emergency-sample.html')), 'states', len(D['states']))
