# ART-UI-11 MAIN353 (Claude): writes ledger-review.html (clickable entry, 720p / 1080p) and data/ledger-states.json.
# 麦穗 ending: native Meadow353 frames (mw-arrive / mw-quote / mw-sold / lg-m) + lg-m-hist; 远望 ending: native Relay352 frames reused by path from
# staging-main352 (rv-arrive / rv-quote / rv-sold) + lg-r / lg-r-hist. Usage: python lg_html.py <source dir> <work dir> <ART-UI-11 dir>
import sys, os, json
SRC, W, K = sys.argv[1:4]
B = json.load(open(os.path.join(W, 'data', 'ledger-review.json'), encoding='utf-8')); B352 = json.load(open(os.path.join(K, 'staging-main352', 'data', 'meadow-arrival.json'), encoding='utf-8'))
LM, LR = B['ledger']['1080']['meadow'], B['ledger']['1080']['relay']
QM = '改小后「卖出」按新数量报价'; QP = '超过持货 3 U 时报价被拒'; NB = '本样板不演示买入'; DISC = '本样板保持展开'
BRS = 'BR-002 结算单是委托收入明细，与这批配件无关；本样板不展开'
END_M = [('卖出合计', '54 + 352 = 406 CR（流水两行）'), ('售货损益', '%d CR = 406 − 808（成本含加工费 80，只计一次）' % LM['tradeProfit']), ('当前余额 / 在船成本', '3961 CR / 0 CR')]
END_R = [('卖出合计', '54 + 264 = 318 CR（流水两行）'), ('售货损益', '%d CR = 318 − 808' % LR['tradeProfit']), ('当前余额 / 在船成本', '3873 CR / 0 CR')]
def ledger_state(e, img, opened):
    m = e == 'm'; other = ('r-hist' if opened else 'r-ledger') if m else ('m-hist' if opened else 'm-ledger')
    return {'img': img, 'fresh': img != 'lg-m', 'title': ('麦穗卖出' if m else '远望卖出') + ' · 账本' + (' · 展开历史流水' if opened else ''),
            'on': dict({'hist': '%s-%s' % (e, 'ledger' if opened else 'hist'), 'nav:交易': '%s-sold' % e}, **({} if opened else {'sp': '%s-hist' % e})),
            'refuse': dict({'brs': BRS}, **({'sp': '历史流水已展开；两笔卖出在最上面几行'} if opened else {})),
            'facts': END_M if m else END_R,
            'note': ('首趟工业运输（整批卖光后才出现）。默认只看三项：售货损益、当前余额、当前在船成本 0（没有货压在船上）。' if not opened else
                     '展开历史流水（最新在前）：两笔卖出各一行，现金 + 损益（损益与「成本 808」为提案，现装流水只列现金）；加工费 −80 只作为一笔现金出现。') +
                    ('' if m else '远望结局：余额 3873、在船成本 0 为 MAIN352 实测；售货损益 −490、已实现 / 期间净变动 2863 按现装账本公式由实测流水求和，账本画面本身未实拍。')}
STATES = {
    'm-arrive': {'img': 'mw-arrive', 'fresh': True, 'title': '麦穗卖出 · 到港（原生）', 'primary': '卖出', 'on': {'卖出': 'm-quote'},
                 'refuse': {'买入': NB, 'qty:−': QM, 'qty:+': QP, 'disc:收起比较港口 · 3 U': DISC, 'nav:账本': '先决定卖不卖；卖出后再看账本'},
                 'facts': [('本港报价', '352 CR（−254）'), ('出港时预估', '约 352（远望站比较表）')], 'note': 'Meadow353 原生截图，替换 staging-main352 的改字帧。'},
    'm-quote': {'img': 'mw-quote', 'fresh': True, 'title': '麦穗卖出 · 报价（原生）', 'primary': '确认卖出 3 U', 'esc': 'm-arrive',
                'on': {'确认卖出 3 U': 'm-sold', '取消报价': 'm-arrive'}, 'refuse': {'qty:−': QM, 'disc:收起比较港口 · 3 U': DISC},
                'facts': [('应收', '352 CR'), ('本批成本', '606 CR'), ('亏损', '-254 CR')], 'note': 'Meadow353 原生截图。'},
    'm-sold': {'img': 'mw-sold', 'fresh': True, 'title': '麦穗卖出 · 成交（原生）', 'on': {'nav:账本': 'm-ledger'}, 'next': 'm-ledger', 'nextLine': '查看账本',
               'refuse': {'买入': NB, '卖出': '持货 0 U，不能再卖', 'qty:−': NB, 'qty:+': NB},
               'facts': [('实收', '352 CR'), ('余额', '3609 → 3961 CR')], 'note': 'Meadow353 原生截图；点「账本」做复盘。'},
    'm-ledger': ledger_state('m', 'lg-m', False), 'm-hist': ledger_state('m', 'lg-m-hist', True),
    'r-arrive': {'img': 'rv-arrive', 'title': '远望卖出 · 到港（原生，复用）', 'primary': '卖出', 'on': {'卖出': 'r-quote'},
                 'refuse': {'买入': NB, 'qty:−': QM, 'qty:+': QP, 'disc:收起比较港口 · 3 U': DISC, 'nav:账本': '先决定卖不卖；卖出后再看账本', 'tab:航行': '本结局在远望卖出'},
                 'facts': [('本港报价', '264 CR（−342）')], 'note': 'Relay352 原生截图，按路径复用 staging-main352。'},
    'r-quote': {'img': 'rv-quote', 'title': '远望卖出 · 报价（原生，复用）', 'primary': '确认卖出 3 U', 'esc': 'r-arrive',
                'on': {'确认卖出 3 U': 'r-sold', '取消报价': 'r-arrive'}, 'refuse': {'qty:−': QM, 'disc:收起比较港口 · 3 U': DISC},
                'facts': [('应收', '264 CR'), ('本批成本', '606 CR'), ('亏损', '-342 CR')], 'note': 'Relay352 原生截图。'},
    'r-sold': {'img': 'rv-sold', 'title': '远望卖出 · 成交（原生，复用）', 'on': {'nav:账本': 'r-ledger'}, 'next': 'r-ledger', 'nextLine': '查看账本',
               'refuse': {'买入': NB, '卖出': '持货 0 U，不能再卖', 'qty:−': NB, 'qty:+': NB},
               'facts': [('实收', '264 CR'), ('余额', '3609 → 3873 CR')], 'note': 'Relay352 原生截图；点「账本」做复盘。'},
    'r-ledger': ledger_state('r', 'lg-r', False), 'r-hist': ledger_state('r', 'lg-r-hist', True),
}
PAIR = {'m-arrive': 'r-arrive', 'm-quote': 'r-quote', 'm-sold': 'r-sold', 'm-ledger': 'r-ledger', 'm-hist': 'r-hist'}; PAIR.update({v: k for k, v in list(PAIR.items())})
LABELS = {'卖出': '卖出', '买入': '买入', '确认卖出 3 U': '确认卖出 3 U', '取消报价': '取消报价', 'qty:−': '减少数量', 'qty:+': '增加数量', 'nav:账本': '账本', 'nav:交易': '交易',
          'tab:航行': '航行 F1', 'disc:收起比较港口 · 3 U': '收起比较港口', 'hist': '展开 / 收起历史流水', 'brs': '展开BR-002 结算单',
          'sp': '售货损益（提案：点开即展开历史流水）'}
IMG = {**{k: {t: 'player/%s-%s.png' % (k, t) for t in ('720', '1080')} for k in ('mw-arrive', 'mw-quote', 'mw-sold', 'lg-m', 'lg-m-hist', 'lg-r', 'lg-r-hist')},
       **{k: {t: '../staging-main352/player/%s-%s.png' % (k, t) for t in ('720', '1080')} for k in ('rv-arrive', 'rv-quote', 'rv-sold')}}
HOT = {t: {**{k: B352['hot'][t][k] for k in ('mw-arrive', 'mw-quote', 'mw-sold', 'rv-arrive', 'rv-quote', 'rv-sold')}, **{k: B['hot'][t][k] for k in ('lg-m', 'lg-m-hist', 'lg-r', 'lg-r-hist')}} for t in ('720', '1080')}
for sid, st in STATES.items():
    for a in list(st.get('on', {})) + list(st.get('refuse', {})):
        for t in ('720', '1080'): assert a in HOT[t][st['img']], (sid, a, t)
    for t_ in list(st.get('on', {}).values()) + [st.get('esc'), st.get('next')]: assert t_ is None or t_ in STATES, (sid, t_)
D = {'start': 'm-ledger', 'states': STATES, 'img': IMG, 'hot': HOT, 'labels': LABELS, 'pair': PAIR}
tpl = open(os.path.join(SRC, 'lg.template.html'), encoding='utf-8').read()
open(os.path.join(W, 'ledger-review.html'), 'w', encoding='utf-8').write(tpl.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
json.dump(D, open(os.path.join(W, 'data', 'ledger-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('LG_HTML_OK states', len(STATES))
