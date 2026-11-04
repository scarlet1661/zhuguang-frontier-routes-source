# ART-UI-11 MAIN344 (Claude): builds delivery-sample.html and data/delivery-states.json from data/delivery.json (dl_build.py).
# Usage: python dl_html.py <游戏 root> <work dir> <template>
import sys, os, json
ROOT, W, TPL = sys.argv[1:4]
T = json.load(open(os.path.join(W, 'data', 'delivery.json'), encoding='utf-8'))
R339 = '../staging-main339r1/player/'
IMG = {n: {r: R339 + '%s-%s.png' % (n, r) for r in ('720', '1080')} for n in ('rs-unload-start', 'rs-unload-done', 'rs-reload-ledger')}
IMG.update({n: {r: 'player/%s-%s.png' % (n, r) for r in ('720', '1080')} for n in ('dl-unload-start', 'dl-unload-done', 'dl-ledger', 'dl-ledger-history')})
for v in IMG.values():
    for p in v.values(): assert os.path.exists(os.path.normpath(os.path.join(W, p))), p
HOT = {r: {k: {'history': T['hot'][r]['history']} for k in ('rs-reload-ledger', 'dl-ledger', 'dl-ledger-history')} for r in ('720', '1080')}
d, p = T['records']['direct'], T['records']['patched-1080']
DIRECT_ROWS = ['BR-001 · 运输　+%d CR' % d['contract'][0], '抵达 石脊矿港　+0 CR', '抵达 启明港　+0 CR', 'BR-001　+0 CR', 'BR-001　+0 CR', '抵达 青禾地表港　+0 CR']
ST = {
    'a-land': dict(kind='text', cardTitle='石脊矿港 · 落坪', cardLines=['主仪表「交付并卸货」，同一控件见 ART-UI-07 k04-berthed（另一航次，读数不是本航次的）。', '右推进 67%，上限 170 m/s；柜内 0 件。'],
                   next='a-unload', nextLine='交付并卸货', title='带伤直接交付 · 落坪（文字卡）', note='落坪画面两条路径相同，不另画。'),
    'a-unload': dict(img='rs-unload-start', next='a-done', nextLine='卸完 8 U', title='卸货中', note='提示「结算 +1617 CR · 卸货中」，还要卸 8 U · 1 个货位（staging-main339r1，Emergency339 实测）。'),
    'a-done': dict(img='rs-unload-done', next='a-ledger', nextLine='退出重进，打开 F2 账本', title='卸完', note='「交付完成 · +1617 CR」，已入库 8 U，在船 0 / 24 U。'),
    'a-ledger': dict(img='rs-reload-ledger', on={'history': 'a-history'}, title='账本（退出重进后）', note='委托净收 1617、维修支出 0、已实现 1617；期间净变动 1617、当前余额 1617。'),
    'a-history': dict(kind='text', cardTitle='历史流水（Emergency339 实录）', cardLines=DIRECT_ROWS, esc='a-ledger', title='历史流水（文字卡）', note='带伤交付没有购包和安装两行。'),
    'b-land': dict(kind='text', cardTitle='石脊矿港 · 落坪', cardLines=['主仪表「交付并卸货」，与带伤直接交付同一控件。', '右推进 83% · 临修，上限 175 m/s；柜内 0 件（启明港买的那件已装上）。'],
                   next='b-unload', nextLine='交付并卸货', title='经启明临修后交付 · 落坪（文字卡）', note='落坪画面两条路径相同，不另画。'),
    'b-unload': dict(img='dl-unload-start', fresh=True, next='b-done', nextLine='卸完 8 U', title='卸货中', note='货位与件数同带伤交付；结算金额在这份存档上未实测，留空。'),
    'b-done': dict(img='dl-unload-done', fresh=True, next='b-ledger', nextLine='退出重进，打开 F2 账本', title='卸完', note='「交付完成 · +____ CR」：金额未实测。'),
    'b-ledger': dict(img='dl-ledger', fresh=True, on={'history': 'b-history'}, title='账本（退出重进后）',
                     note='维修支出 91 CR（启明港购包，实测）；委托净收、已实现、期间净变动、当前余额未实测，留空。'),
    'b-history': dict(img='dl-ledger-history', fresh=True, on={'history': 'b-ledger'}, title='历史流水',
                      note='「启明港 · 抢修包 1 件 -91 CR」实测；「右推进临修 · 抢修包 1 件 +0 CR」为新增行（现装不列安装）；运输一行金额未实测。')}
for v in ST.values(): v.setdefault('kind', 'img')
RECON = {'a': {'name': '带伤直接交付', 'record': 'Emergency339 实测', 'opening': d['opening'], 'kit': 0, 'install': '无', 'freight': d['contract'][0], 'final': d['credits']},
         'b': {'name': '经启明临修后交付', 'record': 'DriveWork342 实测到续运', 'opening': p['opening'], 'kit': p['kitBuy'][0]['delta'],
               'install': '0 CR（kit_install，柜内件）', 'freight': None, 'final': None}}
DATA = {'states': ST, 'img': IMG, 'hot': HOT, 'recon': RECON, 'labels': {'history': '展开 / 收起历史流水'}, 'lines': {'history': '历史流水'}}
html = open(TPL, encoding='utf-8').read().replace('/*@DATA@*/{}', json.dumps(DATA, ensure_ascii=False))
open(os.path.join(W, 'delivery-sample.html'), 'w', encoding='utf-8', newline='\n').write(html)
json.dump(DATA, open(os.path.join(W, 'data', 'delivery-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('DL_HTML', len(html), 'states', len(ST))
