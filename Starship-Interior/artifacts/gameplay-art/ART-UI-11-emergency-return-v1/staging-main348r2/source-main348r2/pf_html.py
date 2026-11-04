# ART-UI-11 MAIN348 r2 (Claude, MAIN349 E349-01): parts-flow-sample.html with committed 领取 / 成交 (see pf.template.html route / commit).
# No frame changes: pf-accepted / away / ready from staging-main348, pf-sell (cost once) from staging-main348r1, hot areas from
# staging-main348 data (SHA checked by the packager). The text cards carry the MAIN349 measured amounts.
# Usage: python pf_html.py <source dir> <work dir> <ART-UI-11 dir>
import sys, os, json
SRC, W, K = sys.argv[1:4]
B = json.load(open(os.path.join(K, 'staging-main348', 'data', 'parts-flow.json'), encoding='utf-8')); M = B['measured']
JOB = [('加工单', '4 U 矿料 → 4 U 工程配件'), ('受理周期', '%d（启明港）' % M['cycle']), ('完工周期', '%d' % M['ready'])]
STATES = {
    'accepted': {'img': 'pf-accepted', 'fresh': True, 'title': '启明港 · 加工已受理', 'next': 'leg1',
                 'facts': JOB + [('余额', '%d CR（实测：4363 − 728 − 80）' % M['credits'])],
                 'note': '与实拍 ore-processing 的差别只在右栏：现装此刻多一个灰的「领取成品」，这一步玩家没有可做的决定，按 MAIN348「只在领取需要决定时显示动作」去掉。顶部提示沿用实拍（现装受理提示三行截断，非阻断，见字段表 §六 1）。'},
    'leg1': {'kind': 'text', 'title': '航程 1', 'cardTitle': '启航 → 石脊矿港', 'cardLines': ['离开启明港，一段航程后在石脊着陆。每到一港算一个周期（第 %d 周期）。' % (M['cycle'] + 1), '下一时刻 → 石脊 F2 委托加工'],
             'next': 'away', 'note': '外港可以是任意一个港；本样板用石脊（已有同版实拍）。'},
    'away': {'img': 'pf-away', 'fresh': True, 'title': '石脊矿港 · 查看工期', 'next': 'leg2', 'facts': JOB + [('当前周期', '%d' % (M['cycle'] + 1))],
             'note': '外港只显示剩余航程：不显示「请回启明港领取。」和灰按钮（现装两者都有）。左栏「委托加工」只在有加工单时出现（现装）。'},
    'leg2': {'kind': 'text', 'title': '航程 2', 'cardTitle': '返回启明港', 'cardLines': ['第 %d 周期抵达启明港，加工单完工。' % M['ready'], '下一时刻 → 启明港 F2 委托加工'], 'next': 'ready', 'note': ''},
    'ready': {'img': 'pf-ready', 'fresh': True, 'title': '启明港 · 可以领取', 'on': {'领取成品': 'collected'}, 'primary': '领取成品', 'facts': JOB + [('当前周期', '%d' % M['ready'])],
              'note': '只有回到启明港且已完工时才出现动作「领取成品」。货位不足时动作改为禁用，并在旁边写「需要空出 4 U 货位，成品继续保存在厂内。」（现装原因，本档货舱空，不出帧）。'},
    'collected': {'kind': 'text', 'title': '已领取', 'cardTitle': '已领取 4 U 工程配件', 'cardLines': ['成品装船，配件成本 %d CR（原料 %d + 加工费 %d）。账本记「领取工程配件 4 U」0 CR。' % (M['partsCost'], M['inputCost'], M['fee']),
                                                                                     '下一时刻 → 交易 · 工程配件'], 'next': 'sell', 'esc': 'ready', 'note': '领取后的装卸动画与账本行为现装。E349-01：领取只提交一次，Esc 回看加工页时已没有工单。'},
    'factory-done': {'kind': 'text', 'title': '委托加工（已领取）', 'cardTitle': '委托加工 · 启明港', 'cardLines': ['本单 4 U 工程配件已领取装船，厂内没有加工单，不再出现「领取成品」。',
                                                                                              '下一时刻 → 交易 · 工程配件'], 'next': 'sell',
                     'note': 'E349-01：回看已领取的加工页，按实际工单决定可用动作（MAIN349 回执）。'},
    'sell': {'img': 'pf-sell', 'fresh': True, 'title': '交易 · 选出售港', 'primary': '确认卖出 4 U',
             'on': {'确认卖出 4 U': 'sold', '取消报价': 'keep'}, 'refuse': {'disc:收起比较港口 · 4 U': '表已展开（现装可收起）', 'qty:−': '本样板只演示整批 4 U'},
             'facts': [('本批成本', '%d CR' % M['partsCost']), ('本港应收（MAIN349 实测）', '210 CR，亏损 598'), ('远望站 / 麦穗站（实测预估）', '约 348（−460） / 约 465（−343）'),
                       ('说明', '图中金额仍留空，画面按 SHA 复用；实测值见 MAIN349 回执')],
             'note': '本港报价（应收、预计收益）与异港预估分开：上方是本港可成交的报价，下方表只列其他港，列名改为「预估 / CR」（现装为「应收 / CR」，与本港应收同名）。'
                     'r1：成本 808 CR 只留在本港报价的「本批成本」（玩家在这里决定卖不卖），表末行去掉重复的成本，只写「直达估价，运费另计」。'},
    'sold': {'kind': 'text', 'title': '已成交', 'cardTitle': '已成交 · 本港', 'cardLines': ['实收 210 CR，亏损 598 CR（MAIN349 实测）；余额 3555 → 3765 CR。', 'Esc 回看交易页'], 'esc': 'sell',
             'note': 'E349-01：成交只提交一次；Esc 回看交易页时按实际持货（0 U）决定可用动作，不再出现「确认卖出 4 U」。'},
    'sell-done': {'kind': 'text', 'title': '交易（已成交）', 'cardTitle': '交易 · 工程配件', 'cardLines': ['持货 0 U。本港已成交一笔：卖出 4 U，实收 210 CR。', '再买卖需重新报价；本样板不再提供卖出。'],
                  'note': 'E349-01：回看已成交的交易页，按实际持货决定可用动作。'},
    'keep': {'kind': 'text', 'title': '暂不出售', 'cardTitle': '保留 4 U，去别港出售', 'cardLines': ['按比较表的预估选港；到站后以当地报价为准，运费另计。地表港不收购配件。', 'Esc 返回'], 'esc': 'sell', 'note': ''},
}
LABELS = {'领取成品': '领取成品', '确认卖出 4 U': '确认卖出 4 U', '取消报价': '取消报价', 'disc:收起比较港口 · 4 U': '收起比较港口', 'qty:−': '减少数量'}
IMG = {k: {t: ('../staging-main348r1/player/%s-%s.png' if k == 'pf-sell' else '../staging-main348/player/%s-%s.png') % (k, t) for t in ('720', '1080')} for k in ('pf-accepted', 'pf-away', 'pf-ready', 'pf-sell')}
HOT = {t: {k: B['hot'][t][k] for k in IMG} for t in ('720', '1080')}
for sid, st in STATES.items():
    if st.get('img'):
        for a in list(st.get('on', {})) + list(st.get('refuse', {})):
            for t in ('720', '1080'): assert a in HOT[t][st['img']], (sid, a, t)
D = {'start': 'accepted', 'states': STATES, 'img': IMG, 'hot': HOT, 'labels': LABELS}
tpl = open(os.path.join(SRC, 'pf.template.html'), encoding='utf-8').read()
open(os.path.join(W, 'parts-flow-sample.html'), 'w', encoding='utf-8').write(tpl.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
json.dump(D, open(os.path.join(W, 'data', 'parts-flow-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('PF_HTML_OK states', len(STATES))
