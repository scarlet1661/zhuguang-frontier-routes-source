# -*- coding: utf-8 -*-
# TL26 机务舱 A 检修车: 现装件带材质的现状图 (Claude, ZG-TL26-CART-SERVICE-FINISH.1)
# Read only: wheel package pieces, candidate-cart-operator-retime (parked state of the 238-frame clock), candidate-machinery-cart-return-a (renderer), staging-p0.
#   blender --background --factory-startup --python service_finish.py -- <ART-SHIP-TL26-survey-v1 dir> <out dir> now [samples]
# Author-side Cycles CPU previews with the P0 surface material; not a client run.
import sys, os, json, shutil
sys.dont_write_bytecode = True
AV = sys.argv[sys.argv.index('--') + 1:]; ART, OUT = os.path.abspath(AV[0]), os.path.abspath(AV[1]); MODE = AV[2]; SAMPLES = int(AV[3]) if len(AV) > 3 else 48
if os.path.basename(OUT) != 'candidate-cart-service-finish' or os.path.dirname(OUT) != ART: raise SystemExit('output must be <art>/candidate-cart-service-finish')
RET = os.path.join(ART, 'candidate-cart-operator-retime'); CAND = os.path.join(ART, 'candidate-machinery-cart-return-a'); P0 = os.path.join(ART, 'staging-p0'); R4 = os.path.join(CAND, 'source', 'r4_build_bl.py'); NPZ = os.path.join(ART, 'candidate-cart-wheel-handoff', 'pieces_roll.npz'); TAG = 'sf'
for d in ('data', 'now', 'work', 'logs'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
PARK = 100                                                                                    # frame of the 238-frame clock: cart home, latched, floor lock set, nobody at the bar
CAMS = {'door': {'eye': [-150.0, -270.0, 162.0], 'target': [-330.0, -272.0, 72.0], 'hfov': 76, 'note': 'door station of candidate-machinery-cart-return-a (door_01..door_19), door open'},
        'kneel': {'eye': [-296.0, -305.0, 96.0], 'target': [-376.0, -268.0, 44.0], 'hfov': 62, 'note': 'kneeling beside the parked cart on the lever side, eye 96 cm, about 85 cm from the pump'}}
def now():
    C = json.load(open(os.path.join(RET, 'data', 'cycle_retimed.json'), encoding='utf-8')); PARTS = C['mechanism']['parts']; xf = {p: C['mechanism']['frames'][PARK][i] for i, p in enumerate(PARTS)}
    SH = [{'name': 'now_' + k, 'kind': 'look', 'eye': c['eye'], 'target': c['target'], 'hfov': c['hfov'], 'tags': [TAG], 'state': {'door_machinery': 't1'}, 'xf': xf, 'hide': [p for p in ('PV_RollMark_DockFar', 'PV_RollMark_DockLever', 'PV_RollMark_PedalFar', 'PV_RollMark_PedalLever')], 'exposure': 0.0, 'frame': PARK, 'note': 'parts as installed today, P0 surface material; ' + c['note']} for k, c in CAMS.items()]
    shp = os.path.join(OUT, 'data', 'shots_now.json'); json.dump({'placements': {}, 'details': {}, 'follow': {}, 'shots': SH}, open(shp, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False)
    argv0 = sys.argv; sys.argv = [argv0[0], '--', P0, NPZ, OUT, TAG, 'render:%d:%s' % (SAMPLES, ','.join(s['name'] for s in SH)), shp]
    try: exec(compile(open(R4, encoding='utf-8').read(), R4, 'exec'), {'__name__': '__main__', '__file__': R4})
    finally: sys.argv = argv0
    for s in SH: shutil.copyfile(os.path.join(OUT, 'views', 'raw', 'M1_%s_look_%s.png' % (s['name'], TAG)), os.path.join(OUT, 'now', s['name'] + '.png')); print('SF_FRAME', s['name'], flush=True)
if MODE == 'now': now()
print('SF_DONE', MODE, flush=True)
