# ART-UI-11 MAIN343 (Claude): builds return-supply-sample.html and data/return-supply-states.json from data/return-supply.json (rt_build.py).
# Hot areas on the installed captures are measured on each capture (amber primary, teal confirm) or taken from the installed bench grid.
# Usage: python rt_html.py <游戏 root> <work dir> <template>
import sys, os, json
import numpy as np
from PIL import Image
ROOT, W, TPL = sys.argv[1:4]
T = json.load(open(os.path.join(W, 'data', 'return-supply.json'), encoding='utf-8'))
UP = '../../../../../'
SA = 'Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/'
DW = {'1080': SA + '20261104-105254-playable273-drivework1080-3f69e4e2/', '720': SA + '20261104-104804-playable273-drivework720-547a7d2b/'}
CAPS = {'drive-damaged': 'return-drive-damaged', 'return-resumed': 'return-resumed', 'yard-inspect': 'return-yard-inspect', 'yard-quote': 'return-yard-quote',
        'yard-own': 'return-yard-own', 'drive-equipped': 'return-drive-equipped', 'drive-patched': 'return-drive-patched', 'stopover-order': 'return-stopover-order'}
NEW = ['rt-choice', 'rt-choice-haven', 'rt-f3-nokit', 'rt-supply', 'rt-supply-fail']
IMG = {k: {r: UP + DW[r] + v + '.png' for r in ('720', '1080')} for k, v in CAPS.items()}
IMG.update({k: {r: 'player/%s-%s.png' % (k, r) for r in ('720', '1080')} for k in NEW})


def box(mask, x0, y0, x1, y1):
    yy, xx = np.nonzero(mask[y0:y1, x0:x1]); return [int(x0 + xx.min()), int(y0 + yy.min()), int(x0 + xx.max()) + 1, int(y0 + yy.max()) + 1]


HOT = {}
for r in ('720', '1080'):
    s = int(r) / 1080.0; sc = lambda b: [int(round(v * s)) for v in b]; H = HOT.setdefault(r, {})
    A = {k: np.asarray(Image.open(os.path.normpath(os.path.join(W, v[r]))).convert('RGB')).astype(int) for k, v in IMG.items()}
    amber = lambda a: (np.abs(a[..., 0] - 250) < 14) & (np.abs(a[..., 1] - 177) < 14) & (np.abs(a[..., 2] - 70) < 18)
    prim = lambda k: box(amber(A[k]), int(1200 * s), int(900 * s), A[k].shape[1], A[k].shape[0])
    NAV = lambda i: sc([53, 199 + 53 * i - 23, 304, 199 + 53 * i + 24])                 # installed F2 list rows (pitch 53 at 1080)
    TAB = {'f1': sc([33, 25, 158, 70]), 'f2': sc([166, 25, 292, 70]), 'f3': sc([299, 25, 425, 70])}
    STACK = [sc([1249, 870, 1865, 915]), sc([1249, 923, 1865, 968]), sc([1249, 976, 1865, 1021])]   # three BenchActions above the bottom
    for k in ('rt-choice', 'rt-choice-haven'):
        teal = (np.abs(A[k][..., 0] - 82) < 30) & (np.abs(A[k][..., 1] - 192) < 26) & (np.abs(A[k][..., 2] - 178) < 26)
        H[k] = {**T['hot'][r][k], 'confirm': box(teal, int(740 * s), int(520 * s), int(1180 * s), int(610 * s))}
        H[k] = {'shiji': sc([767, 430, 1152, 475]), 'haven': sc([767, 480, 1152, 525]), 'confirm': H[k]['confirm']}   # the two row buttons as drawn
    H['rt-f3-nokit'] = {'supply': T['hot'][r]['rt-f3-nokit']['supply']}
    H['rt-supply'] = {'buy': T['hot'][r]['rt-supply']['buy']}
    H['rt-supply-fail'] = {'buy': T['hot'][r]['rt-supply-fail']['buy']}
    H['drive-damaged'] = {'helm': prim('drive-damaged')}
    H['yard-inspect'] = {'quote': box(amber(A['yard-inspect']), int(560 * s), int(900 * s), int(960 * s), A['yard-inspect'].shape[0]) if False else prim('yard-inspect'),
                         'supplyNav': NAV(5), 'f3': TAB['f3']}
    H['yard-quote'] = {'own': STACK[0], 'yardConfirm': STACK[1], 'cancel': STACK[2]}
    H['yard-own'] = {'port': STACK[0], 'yardConfirm': STACK[1], 'cancel': STACK[2]}
    H['drive-equipped'] = {'self': prim('drive-equipped')}
    H['drive-patched'] = {'f2': TAB['f2']}
    H['stopover-order'] = {'resume': prim('stopover-order')}
ST = {
    'drive-damaged': dict(img='drive-damaged', on={'helm': 'rt-choice'}, primary='helm', title='航行中缺件', note='F3：右推进 67%、柜内 0 件、「临修缺件 需 1 件抢修包」，主动作「返回航行台」。'),
    'rt-choice': dict(img='rt-choice', fresh=True, on={'shiji': 'rt-choice', 'haven': 'rt-choice-haven', 'confirm': 'card-deliver'}, title='去向框：默认停在交付地',
                      note='启明港一行写「有抢修包」；石脊矿港不供应抢修包，所以那一行不写。C 确认航向。'),
    'rt-choice-haven': dict(img='rt-choice-haven', fresh=True, on={'shiji': 'rt-choice', 'haven': 'rt-choice-haven', 'confirm': 'return-resumed'}, title='去向框：选启明港',
                            note='有船坞，也能补抢修包。C 确认航向。'),
    'card-deliver': dict(kind='text', nav='mine_surface', cardTitle='续航石脊矿港', cardLines=['按签约直接交付，右推进 67%，上限 170 m/s。', '石脊矿港不供应抢修包：这一趟没有件可装，下次出发前到有补给的港口补件。'],
                         esc='rt-choice', title='选交付地（文字卡）', note='现装续航；石脊落坪与交付见 staging-main339r1。'),
    'return-resumed': dict(img='return-resumed', nav='haven', next='yard-inspect', nextLine='到达启明港', title='续航启明港',
                           note='主仪表：导航去向「启明港」，旁写「交付地 石脊矿港」。'),
    'yard-inspect': dict(img='yard-inspect', on={'quote': 'yard-quote', 'supplyNav': 'rt-supply', 'f3': 'rt-f3-nokit'}, primary='quote', title='进港：船坞检测',
                         note='右推进机组「可用推力 67%」「破口」。可看彻修报价，也可去补给或 F3。'),
    'yard-quote': dict(img='yard-quote', on={'own': 'yard-own', 'yardConfirm': 'yard-quote', 'cancel': 'yard-inspect'}, off=['yardConfirm'], reason='船坞工时和港供件价格待定',
                       esc='yard-inspect', escLine='取消报价', title='彻修报价预览（港供件）', note='价格待定，「确认彻修」不可用；可改用自备件或取消。'),
    'yard-own': dict(img='yard-own', on={'port': 'yard-quote', 'yardConfirm': 'yard-own', 'cancel': 'yard-inspect'}, off=['yardConfirm'], reason='船坞工时价格待定',
                     esc='yard-inspect', escLine='取消报价', title='彻修报价预览（自备件）', note='柜内 0 件，自备件缺件；工时待定。'),
    'rt-f3-nokit': dict(img='rt-f3-nokit', fresh=True, on={'supply': 'rt-supply'}, primary='supply', title='靠港缺件：F3 维修',
                        note='柜内 0 件，「临修缺件 需 1 件抢修包」，主动作「查看港口补给」。'),
    'rt-supply': dict(img='rt-supply', fresh=True, on={'buy': 'drive-equipped'}, primary='buy', title='启明港补给：抢修包 91 CR',
                      note='备件柜 0 / 2，单价取本港当期报价（本航次实录 91 CR）。购买后柜内 1 件，余额 1010 → 919 CR；随后看 F3。'),
    'rt-supply-fail': dict(img='rt-supply-fail', fresh=True, on={'buy': 'drive-equipped'}, primary='buy', title='买包没存上：原位重试',
                           note='单价下一行「保存失败，本次操作未生效。」（现装 SupplyError）；余额 1010、备件柜 0 / 2 不变，「购买 1 件」再按一次即重试。'),
    'drive-equipped': dict(img='drive-equipped', on={'self': 'card-patch'}, primary='self', title='F3：柜内 1 件，去诊断台',
                           note='工位「维修区 · 系统诊断台」，主动作「离座检修」。（买完后补给页显示 1 / 2，现装，未另画。）'),
    'card-patch': dict(kind='text', cardTitle='诊断台临修', cardLines=['「1 抢修右推进」：开工并预留柜内这件，隔离 2 秒。', '「1 接通应急旁路」：站在台前 4 秒，完成写盘时扣件。',
                       '诊断台屏与存档失败重进见 staging-main342。'], next='drive-patched', nextLine='右推进恢复限功运行（83%，上限 175 m/s）', nextOps=2, esc='drive-equipped',
                       title='临修（文字卡）', note='两次台前操作计入操作数。'),
    'drive-patched': dict(img='drive-patched', on={'f2': 'stopover-order'}, title='F3：临修后', note='83% · 临修，柜内 0 件；临修后彻修 启明港船坞。'),
    'stopover-order': dict(img='stopover-order', on={'resume': 'card-depart'}, primary='resume', title='F2 委托：续运',
                           note='在途委托，去向石脊矿港，「货物仍在船上，未交付」，主动作「续运至石脊矿港」。'),
    'card-depart': dict(kind='text', nav='mine_surface', cardTitle='续运至石脊矿港', cardLines=['导航去向改回石脊矿港，交付地不变，委托条款照签约。', '右推进 83% · 临修，上限 175 m/s；柜内 0 件。'],
                        title='再出航（文字卡）', note='现装 order:resume 走正常离港（DriveWork342 审计末项）。')}
for k, v in ST.items(): v.setdefault('kind', 'img'); v['img'] = v.get('img')
LABELS = {'helm': '返回航行台', 'shiji': '石脊矿港', 'haven': '启明港', 'confirm': '确认航向 C', 'quote': '查看报价', 'supplyNav': '补给', 'f3': '作业 F3', 'own': '改用自备件',
          'port': '改用港供件', 'yardConfirm': '确认彻修', 'cancel': '取消报价', 'supply': '查看港口补给', 'buy': '购买 1 件', 'self': '离座检修', 'f2': '靠港 F2', 'resume': '续运至石脊矿港'}
LINES = {'helm': '返回航行台', 'shiji': '选石脊矿港', 'haven': '选启明港', 'confirm': '确认航向', 'quote': '查看报价', 'supplyNav': '打开补给', 'f3': '切到 F3', 'own': '改用自备件',
         'port': '改用港供件', 'cancel': '取消报价', 'supply': '查看港口补给', 'self': '离座检修', 'f2': '切到 F2', 'resume': '续运至石脊矿港'}
v0 = T['voyage']['1080']
DATA = {'states': ST, 'img': IMG, 'hot': HOT, 'labels': LABELS, 'lines': LINES, 'free': [], 'portName': {'mine_surface': '石脊矿港', 'haven': '启明港'},
        'start': {'credits': v0['opening'], 'price': -v0['kitBuy'][0]['delta'], 'delivery': v0['delivery']}}
for k, v in IMG.items():
    for p in v.values(): assert os.path.exists(os.path.normpath(os.path.join(W, p))), p
html = open(TPL, encoding='utf-8').read().replace('/*@DATA@*/{}', json.dumps(DATA, ensure_ascii=False))
open(os.path.join(W, 'return-supply-sample.html'), 'w', encoding='utf-8', newline='\n').write(html)
json.dump(DATA, open(os.path.join(W, 'data', 'return-supply-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('RT_HTML', len(html), 'states', len(ST), {r: {k: v for k, v in HOT[r].items() if k in ('rt-choice', 'drive-damaged', 'yard-inspect')} for r in HOT})
