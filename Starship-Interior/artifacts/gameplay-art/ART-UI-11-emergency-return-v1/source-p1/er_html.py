# ART-UI-11 p1 · 启明港船坞流程 (Claude, MAIN338): one clickable entry for the whole emergency return - the p0r2 sample (states, frames by
# path, keyboard fixes) with the 启明港 line continued onto the F2 shipyard page. ART-UI-10 yardquote originals are loaded from
# ../../ART-UI-10-damaged-return-v1/staging-yardquote/player/; the p1 frames from player/. Hot areas of every shipyard state come from
# yp_build.py (which rebuilds the originals byte for byte, so their areas are exact).
# Usage: python er_html.py <ART-UI-11 dir> <work dir> <template>
import sys, os, json
K, W, TPL = sys.argv[1:4]
D = json.load(open(os.path.join(K, 'staging-p0r2', 'data', 'sample-states.json'), encoding='utf-8'))
Y = json.load(open(os.path.join(W, 'data', 'yardflow.json'), encoding='utf-8'))
DEST = D['contract']['destination']
UI10 = '../../ART-UI-10-damaged-return-v1/staging-yardquote/player/'
KEY = {'确认彻修': 'yconfirm', '改用港供件': 'yswitch', '改用自备件': 'yswitch', '取消报价': 'ycancel', '查看报价': 'yquote', '重试彻修': 'yretry'}
I, N = '<span class="inst">现装</span>', '<span class="new">新</span>'
A_LINE = '画面沿用 UI-10 A 线存档（左推进限功 69%、柜 1 / 2、余额 830 CR）；本例实测为右推进 67%，接入时按实际侧与数值显示（字段映射）。'
YS = {
    'y-own': ('yq-own', True, ['yconfirm', 'yswitch', 'ycancel'], '8 · 启明港船坞：自备件报价', '确认彻修，或改用港供件',
              '停靠启明港后按 F2，推进受损时默认打开「船坞 7」。中栏检测结果写出哪一侧受损：机组限功、舱装甲破口。' + I + '控件，UI-10 原图 `yq-own`。' + A_LINE + '工时、合计和修后余额待定，留空。'),
    'y-port': ('yd-port', False, ['yconfirm', 'yswitch', 'ycancel'], '8 · 启明港船坞：改用港供件', '确认彻修，或改回自备件',
               N + '：同一份存档改用港供件。自备件写「不用」，柜格不变；港供件、工时、合计、修后余额待定，留空。p1 补画：UI-10 只有 e325 的 HTML 状态 a5p，没有玩家图。'),
    'y-cancel': ('yd-cancel', False, ['yquote'], '8 · 取消报价', '查看报价', N + '：取消报价后什么都不扣，右栏回到机组详情，主动作只有「查看报价」。p1 补画。'),
    'y-fail-own': ('yd-fail-own', False, ['yretry', 'yswitch', 'ycancel'], '9 · 写盘失败（自备件）', '原位重试',
                   N + '：动作旁一行「彻修未保存，余额、备件和船况未变。」，主动作变为「重试彻修」。报价、件源和选择原位保留；柜 1 / 2、余额 830 CR、船况和账本都没动。p1 补画。'),
    'y-fail-port': ('yd-fail-port', False, ['yretry', 'yswitch', 'ycancel'], '9 · 写盘失败（港供件）', '原位重试', N + '：同上，港供件报价原位保留。p1 补画。'),
    'y-done-own': ('yd-done-own', False, [], '10 · 彻修完成（自备件）', '—（完成）',
                   N + '：中栏检测结果变为正常、完好，备件柜 0 / 2，余额为扣款后的数（待定，留空）。右栏回执写用件、工时、扣款各一次，下面一句「已记入账本。」。重试成功后也只出现这一份。p1 补画。'),
    'y-done-port': ('yd-done-port', False, [], '10 · 彻修完成（港供件）', '—（完成）', N + '：同上；备件柜仍是 1 / 2，回执写港供件、工时、扣款。p1 补画。'),
    'y-nokit': ('yq-port', True, [], '原图 · 柜内无件', '—（参照）', I + '控件，UI-10 原图 `yq-port`（B 线另一份存档：0 / 2、2983 CR、受损 39%）。这份存档只有港供件，后续与港供件线相同；本入口不再接续。'),
    'y-short': ('yq-short', True, [], '原图 · 余额不足', '—（参照）', I + '控件，UI-10 原图 `yq-short`：确认置灰，旁边写还缺多少，出口「返回委托」「取消报价」；金额待定。本入口不再接续。')}
for fid, (frame, reuse, hot, title, decide, note) in YS.items():
    D['paths'][frame] = {r: (UI10 if reuse else 'player/') + '%s-%s.png' % (frame, r) for r in ('720', '1080')}
    for r in ('720', '1080'):
        hb = Y['hot'][r][frame]; m = {KEY[c]: rect for c, rect in hb.items() if c in KEY}
        for h in hot: assert h in m, (fid, r, h)
        D['hot'][r][frame] = {h: m[h] for h in hot}
        for p in D['paths'][frame].values(): assert os.path.exists(os.path.normpath(os.path.join(W, p))), p        # work-p1 sits where staging-p1 will
    D['states'][fid] = {'frame': frame, 'hot': hot, 'nav': DEST, 'title': title, 'view': 'F2 靠港', 'decide': decide, 'note': note}
for k in ('k3-yard', 'k5-yard'):
    D['states'][k]['next'] = 'y-own'; D['states'][k]['nextLine'] = '（模拟时间）抵达启明港并停靠；去向清除，导航目的地回到交付地。推进受损，F2 默认打开「船坞 7」（新）'
    D['states'][k]['note'] += '<br>p1：「下一时刻」抵达启明港，接船坞报价。'
html = open(TPL, encoding='utf-8').read(); assert html.count('/*@DATA@*/{}') == 1
os.makedirs(os.path.join(W, 'data'), exist_ok=True)
open(os.path.join(W, 'emergency-sample.html'), 'w', encoding='utf-8', newline='\n').write(html.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
json.dump(D, open(os.path.join(W, 'data', 'sample-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ER_HTML_P1', os.path.getsize(os.path.join(W, 'emergency-sample.html')), 'states', len(D['states']))
