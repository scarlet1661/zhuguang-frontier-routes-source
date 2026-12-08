# ART-UI-11 MAIN347 r1 (Claude, MAIN348 E348-01): rewrites next-business-sample.html with committed purchase / job states. The frames are the
# frozen staging-main347 player images (loaded from ../staging-main347/player/, SHA checked by the packager) plus the installed r3 capture of the
# in-progress factory page (ore-processing, MAIN348 Shipping, loaded from Evidence). Hot areas come from the frozen data/next-business.json;
# the in-progress page's nav rows are measured on that capture.
# Usage: python qm_html.py <source dir> <work dir> <ART-UI-11 dir>
import sys, os, json
SRC, W, K = sys.argv[1:4]
B = json.load(open(os.path.join(K, 'staging-main347', 'data', 'next-business.json'), encoding='utf-8'))
EVREL = '../../../../../Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/'
import numpy as np
from PIL import Image


def nav_hot(path):
    """the F2 nav rows on the capture: the selected row (委托加工, index 7) from its amber bar, pitch = row height + 6 units (Workbench298)"""
    A = np.asarray(Image.open(path).convert('RGB')).astype(float); s = A.shape[0] / 1080.0
    m = (np.abs(A[..., 0] - 255) < 12) & (np.abs(A[..., 1] - 181) < 14) & (np.abs(A[..., 2] - 71) < 18); yy, _ = np.nonzero(m[int(150 * s):, :int(70 * s)])
    top, h = int(150 * s) + int(yy.min()), int(yy.max() - yy.min() + 1); names = ['交易', '委托', '升级', '船员', '账本', '补给', '船坞', '委托加工']
    return {'nav:' + n: [int(round(54 * s)), int(round(top - (7 - k) * (h + 6 * s))), int(round(304 * s)), int(round(top - (7 - k) * (h + 6 * s) + h))] for k, n in enumerate(names)}
PROC = {'720': EVREL + '20261104-144456-playable273-ore720-e03f7cb5/ore-processing.png', '1080': EVREL + '20261104-144359-playable273-ore1080-fd4ded2d/ore-processing.png'}
MEAS = '图中金额留空；本趟实测见 MAIN348 回执与 staging-main348 字段表：'
STATES = {
    'arrive': {'kind': 'text', 'title': '抵达启明港 · 卸货结算', 'cardTitle': '抵达启明港 · 卸货结算',
               'cardLines': ['BR-002 石脊矿料外运的 12 U 由搬运车卸给启明港客户，不进入自营货舱。', '卸货与结算画面沿用已交的卸货版式；本趟实收与余额未实测，下一屏账本对应行留空。',
                             '下一时刻 → 账本'], 'next': 'ledger', 'nextLine': '卸货完成 · 结算已保存',
               'note': '卸货进度条与结算提示是现装画面（货位 1 8 U、货位 2 4 U 依次卸空）；这一步不改变玩家的选择，不另出帧。'},
    'ledger': {'img': 'qm-ledger', 'fresh': True, 'title': '账本 · 最近结算',
               'on': {'nav:委托加工': 'factory-none', 'nav:委托': 'orders', 'nav:交易': 'trade-buy'},
               'refuse': {'disc:展开BR-002 结算单': '结算单：报酬 1897、服务费 −70、实收 1827 CR（MAIN348 实测）', 'disc:展开历史流水': '新增一行 BR-002 · 运输 +1827 CR（MAIN348 实测）'},
               'next': 'factory-none', 'note': MEAS + '委托净收 1827、已实现 1827、期间净变动 1827、当前余额 4363 CR；售货损益与维修支出 0。'},
    'factory-none': {'img': 'qm-factory-none', 'fresh': True, 'title': '委托加工 · 自营矿料 0 U',
                     'on': {'买入矿料': 'trade-buy', 'nav:账本': 'ledger', 'nav:委托': 'orders', 'nav:交易': 'trade-buy'}, 'refuse': {'确认加工': '需要自带 4 U 矿料。'},
                     'primary': '买入矿料', 'note': '现装已按此实现（MAIN348 Factory348）：中栏自营矿料与「委托矿料 12 U · 已交客户」，原因放在禁用的「确认加工」旁，出口「买入矿料」。'},
    'trade-buy': {'img': 'qm-trade-buy', 'fresh': True, 'title': '交易 · 买入矿料 4 U',
                  'on': {'确认买入 4 U': 'bought', '取消报价': 'factory-none', 'nav:委托加工': 'factory-none', 'nav:账本': 'ledger', 'nav:委托': 'orders'},
                  'refuse': {'qty:−': '本样板只演示一单加工所需的 4 U', 'qty:+': '本样板只演示一单加工所需的 4 U'}, 'primary': '确认买入 4 U',
                  'note': MEAS + '应付 728 CR，交易后余额 3635 CR，左栏余额 4363 CR；交易后余舱 20 U。'},
    'bought': {'kind': 'text', 'title': '已成交', 'cardTitle': '已成交 · 自营矿料 4 U', 'cardLines': ['实付 728 CR（MAIN348 实测）；持货 矿料 4 U，可送去委托加工。', '下一时刻 → 委托加工'],
               'next': 'factory-quote', 'note': '买入已提交：之后进交易不会再出现同一张买入报价。'},
    'trade-held': {'kind': 'text', 'title': '交易（已买入）', 'cardTitle': '交易 · 矿料', 'cardLines': ['持货 矿料 4 U（已买入）。再次买卖需重新报价，本样板只演示一次买入。', 'Esc 返回'],
                   'note': 'E348-01：买入提交后切页保持已提交状态。'},
    'factory-quote': {'img': 'qm-factory-quote', 'fresh': True, 'title': '委托加工 · 自营矿料 4 U',
                      'on': {'确认加工': 'started', 'nav:账本': 'ledger', 'nav:委托': 'orders', 'nav:交易': 'trade-buy'}, 'primary': '确认加工',
                      'note': MEAS + '加工费 80 CR，付款后余额 3555 CR。'},
    'started': {'kind': 'text', 'title': '加工已受理', 'cardTitle': '已下加工单', 'cardLines': ['自营矿料 4 U 已交加工厂；第 4 周期受理，第 6 周期在启明港领取工程配件 4 U。',
                                                                                        '付款 80 CR，余额 3555 CR（MAIN348 实测）。Esc 回到加工页。'], 'esc': 'processing',
                'note': 'E348-01：受理只发生一次；Esc 回到加工中，不回报价。'},
    'processing': {'img': 'ore-processing', 'title': '委托加工 · 加工中', 'on': {'nav:账本': 'ledger', 'nav:委托': 'orders', 'nav:交易': 'trade-buy'},
                   'note': '现装实拍（MAIN348 r3）：自营矿料 0 U，工单保留「加工中 · 还需完成 2 段航程」；这里没有主动作，Enter 不再受理。之后的外港与领取见 staging-main348。'},
    'orders': {'kind': 'text', 'title': '委托（启明港）', 'cardTitle': '委托 · 启明港',
               'cardLines': ['默认「本港委托」，异地按接单港列出（MAIN347 现装分组）。', '启明港的本港报价未实测，本样板不出帧；Esc 返回。'],
               'note': '石脊的本港 / 异地分组已有 MAIN347 实拍（引用见 staging-main347 字段表）。'},
}
LABELS = {'nav:委托加工': '委托加工', 'nav:委托': '委托', 'nav:交易': '交易', 'nav:账本': '账本', 'disc:展开BR-002 结算单': '展开BR-002 结算单', 'disc:展开历史流水': '展开历史流水',
          'qty:−': '减少数量', 'qty:+': '增加数量'}
IMG = {k: {t: '../staging-main347/player/%s-%s.png' % (k, t) for t in ('720', '1080')} for k in ('qm-ledger', 'qm-factory-none', 'qm-trade-buy', 'qm-factory-quote')}
IMG['ore-processing'] = PROC
HOT = {t: {k: B['hot'][t][k] for k in IMG if k != 'ore-processing'} for t in ('720', '1080')}
for t in ('720', '1080'): HOT[t]['ore-processing'] = nav_hot(os.path.normpath(os.path.join(W, PROC[t])))
for sid, st in STATES.items():
    if st.get('img'):
        for a in list(st.get('on', {})) + list(st.get('refuse', {})):
            for t in ('720', '1080'): assert a in HOT[t][st['img']], (sid, a, t)
D = {'start': 'arrive', 'states': STATES, 'img': IMG, 'hot': HOT, 'labels': LABELS}
tpl = open(os.path.join(SRC, 'qm.template.html'), encoding='utf-8').read()
os.makedirs(os.path.join(W, 'data'), exist_ok=True)
open(os.path.join(W, 'next-business-sample.html'), 'w', encoding='utf-8').write(tpl.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
json.dump(D, open(os.path.join(W, 'data', 'next-business-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('QM_R1_HTML_OK states', len(STATES))
