# ART-UI-11 MAIN341 (Claude): builds redepart-sample.html (r1) from rd.template.html and work/data/redepart.json: six cases, the MAIN340
# frames loaded by path from ../staging-main340/player/ (rebuilt byte for byte by rd_build.py), the three new cases from player/.
# Usage: python rd_html.py <work dir> <template>
import sys, os, json
W, TPL = sys.argv[1:3]
R = json.load(open(os.path.join(W, 'data', 'redepart.json'), encoding='utf-8'))
N = '<span class="new">新</span>'; I = '<span class="inst">现装</span>'
FORMAL = '正式航次：候选开、Ⅲ级才会有推进命中（WayfarerSession.cpp 接单时 ArmedDrive）'
CASES = {'damaged': {'label': '受损', 'frames': {'food': 'rd-damaged', 'low': 'rd-damaged-low'}, 'cond': '食品航次原生存档：右推进 0.6666，柜 0、手 0；' + FORMAL,
                     'note': '已交（staging-main340，原样引用）：Ⅲ级且可能再中弹，显示伤情、备件柜 0 / 2 和缺件句；Ⅰ 委托不加行。'},
         'patched': {'label': '临修', 'frames': {'food': 'rd-patched', 'low': 'rd-patched-low'}, 'cond': 'FieldPatch337：买 1 件装上，柜 0、手 0；' + FORMAL,
                     'note': '已交（原样引用）：限功 83%，上限 175 m/s；柜内无件，仍显示缺件句。'},
         'repaired': {'label': '彻修（条件样板）', 'frames': {'food': 'rd-repaired', 'low': 'rd-repaired-low'}, 'cond': '条件样板：船坞港供件彻修后的设计对照；彻修工时与港供件价格未定',
                      'note': I + '页面：推进正常，不加行。这是条件样板，不是实测存档。'},
         'hand': {'label': '柜 0 手 1', 'frames': {'food': 'rd-hand'}, 'cond': 'FieldPatch337 演练档的件况（买 1 件已领用、柜内空），伤情同食品航次；' + FORMAL,
                  'note': N + '（E341-01）：备件柜只数柜内，写 0 / 2；手中那件单列「已领用　抢修包 1 件」。手中有件仍可临修，所以不出缺件句。'},
         'tier2': {'label': 'Ⅱ级（航线远望站）', 'frames': {'relief': 'rd-tier2'}, 'cond': 'F1 航线选远望站，边境补给 Ⅱ 警戒；Ⅱ级截击不伤推进',
                   'note': N + '（E341-02）：Ⅱ级航次不会再中弹，只显示已有伤情和限速「右推进　受损 67%　上限 170 m/s」，不列备件柜，不出缺件句。'},
         'candoff': {'label': '候选关闭', 'frames': {'food': 'rd-candidate-off'}, 'cond': 'DriveDamageCandidate 关闭：Ⅲ级截击也按不伤推进的规则',
                     'note': N + '（E341-02）：同一份Ⅲ委托，但本趟不会有推进命中，只显示已有伤情和限速。'}}
D = {'cases': CASES, 'paths': {}, 'hot': R['hot'], 'frames': {}}
for k, f in R['frames'].items():
    D['paths'][k] = {r: ('player/' if f['shipped'] else '../staging-main340/player/') + '%s-%s.png' % (k, r) for r in ('720', '1080')}
    st = R['ship'][f['state']]
    D['frames'][k] = {'extraLines': f['extraLines'], 'hitLines': f['hitLines'], 'hand': f['hitLines'] and st['hand'] > 0, 'hint': f['hitLines'] and st['kits'] == 0 and st['hand'] == 0}
html = open(TPL, encoding='utf-8').read(); assert html.count('/*@DATA@*/{}') == 1
for k in D['paths']:
    for p in D['paths'][k].values(): assert os.path.exists(os.path.normpath(os.path.join(W, p))), p        # work-main341 sits where staging-main341 will
open(os.path.join(W, 'redepart-sample.html'), 'w', encoding='utf-8', newline='\n').write(html.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
json.dump(D, open(os.path.join(W, 'data', 'redepart-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('RD_HTML_R1', os.path.getsize(os.path.join(W, 'redepart-sample.html')))
