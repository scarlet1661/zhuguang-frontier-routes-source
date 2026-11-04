# ART-UI-11 MAIN340 (Claude): builds redepart-sample.html from rd.template.html and work/data/redepart.json (frames, hot areas, ship states,
# offers) with the side notes. Usage: python rd_html.py <work dir> <template>
import sys, os, json
W, TPL = sys.argv[1:3]
R = json.load(open(os.path.join(W, 'data', 'redepart.json'), encoding='utf-8'))
N = '<span class="new">新</span>'; I = '<span class="inst">现装</span>'
D = {'paths': {k: {r: 'player/%s-%s.png' % (k, r) for r in ('720', '1080')} for k in R['frames']}, 'hot': R['hot'], 'frames': R['frames'],
     'ship': {k: {x: v[x] for x in ('pct', 'limit', 'kits', 'patched', 'limited')} for k, v in R['ship'].items()},
     'offers': {o['id']: {x: o[x] for x in ('name', 'tier', 'dest', 'net')} for o in R['offers'] if o['id'] in ('mine_food', 'surface_return')}}
D['titles'] = {'rd-damaged': '受损 · 高危委托', 'rd-patched': '临修 · 高危委托', 'rd-repaired': '彻修 · 高危委托',
               'rd-damaged-low': '受损 · Ⅰ 委托（对照）', 'rd-patched-low': '临修 · Ⅰ 委托（对照）', 'rd-repaired-low': '彻修 · Ⅰ 委托（对照）'}
LINES = '右栏在航线风险下多出「右推进」「备件柜」两行和一句「柜内无抢修包，途中再中弹无法临修。」'
D['notes'] = {'rd-damaged': N + '：右推进受损 67%（同一航次存档），航速上限 170 m/s，柜内 0 件，标签栏「限速」。选中的是 Ⅲ 高危的食品直运，' + LINES + '接单条件照现装，「接取委托」可用。',
              'rd-patched': N + '：临修后限功 83%，上限 175 m/s；装上的抢修包已用掉，柜内仍 0 件。同上多出两行和一句。',
              'rd-repaired': I + '页面：彻修后推进正常，没有「限速」，右栏不加任何行——伤情不再影响这次选择。',
              'rd-damaged-low': I + '页面：同样受损，但「青禾收成运输」去启明港，Ⅰ 常规、没有截击风险，伤情不影响这次选择，右栏不加行；标签栏「限速」照旧。',
              'rd-patched-low': I + '页面：临修，Ⅰ 委托，不加行。', 'rd-repaired-low': I + '页面：彻修，Ⅰ 委托。'}
html = open(TPL, encoding='utf-8').read(); assert html.count('/*@DATA@*/{}') == 1
for k in D['paths']:
    for p in D['paths'][k].values(): assert os.path.exists(os.path.join(W, p)), p
open(os.path.join(W, 'redepart-sample.html'), 'w', encoding='utf-8', newline='\n').write(html.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
json.dump(D, open(os.path.join(W, 'data', 'sample-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('RD_HTML', os.path.getsize(os.path.join(W, 'redepart-sample.html')))
