# TL26 loaded-cart return A formal (Claude): writes the shot list <work>/mrf_shots.json: the 19 demonstration frames from the machinery-door station + close-ups that ride with the cart.
# door_NN = door station of the accepted studies (standing eye 162 at x -150 y -270, hfov 76), door open, operator capsule NOT drawn (it would stand between this camera and the cart)
# c_*     = close-ups, camera given in BAY coordinates and carried to the cart pose of the frame       look_* = same cameras with the surface material instead of grey + tint
# Usage: python -B mrf_shots.py <work dir>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
W = sys.argv[1]; j = os.path.join; LO = json.load(open(j(W, 'data', 'layout.json'), encoding='utf-8')); DM = json.load(open(j(W, 'data', 'demo.json'), encoding='utf-8')); FR = {f['i']: f for f in DM['frames']}
C0 = np.array(DM['route']['cartCentreBay'], float); TINT = LO['formalParts']['ride']; ST = {'door_machinery': 't1'}
DOOR = {'eye': [-150, -270, 162], 'target': [-330, -272, 72], 'hfov': 76}
def carry(p, cp):
    c, s = math.cos(math.radians(cp[2])), math.sin(math.radians(cp[2])); R = np.array([[c, s], [-s, c]]); q = np.array(cp[:2]) + R @ (np.array(p[:2], float) - C0); return [round(float(q[0]), 2), round(float(q[1]), 2), p[2]]
# bay-frame cameras: cart centre (-300, -322), pedal end towards +Y (y -299 uprights), dock end towards -Y, lever side x -250, far side x -350, operator at (-290, -263.6)
CAMS = {'fix': ([-214, -256, 134], [-292, -309, 68], 60, 'beside the lever-side upright, looking along the push bar: sleeve + spring pin on the cart below, fork on the pump handle above'),
        'fork': ([-300, -284, 112], [-263, -309, 91], 46, 'from between the uprights, under the push bar, at the lever-side fork: front prong in front of the pump pull handle, pad under it, rear prong behind the front bar'),
        'hand': ([-290, -252, 158], [-300, -306, 84], 68, "the operator's eye at the pedal end, looking down at the push bar (hands 104 high, 102 apart), pedal and floor lock"),
        'castor': ([-208, -250, 20], [-288, -316, 4], 50, 'low, off the lever-side pedal corner: the four swivel castors under the base'),
        'lock': ([-272, -256, 40], [-296, -303, 8], 58, 'low at the pedal end: yellow foot plate of the floor lock beside the latch pedal'),
        'socket': ([-218, -264, 80], [-250, -299, 48], 40, 'at the lever-side sleeve: upright in the sleeve, spring pin knob on the outside')}
shots = []
for i in sorted(FR):
    f = FR[i]; shots.append({'name': 'door_%02d' % i, 'kind': 'grey', **DOOR, 'tags': ['cand'], 'state': ST, 'xf': f['state'], 'tint': TINT, 'exposure': 0.0, 'operatorNotDrawn': f['operatorWorld'] + [0], 'demoFrame': i,
                             'note': 'door station, grey, new parts tinted; demonstration frame %d (%s): cart pose %s, yoke %s, floor lock %s, pump %s; operator capsule at %s not drawn' % (i, f['state'], f['cartPose'], f['yoke'], f['floorLock'], 'on the cart' if f['loaded'] else 'in the bay or on the way', f['operatorWorld'])})
def close(name, cam, i, kind='grey'):
    f = FR[i]; e, t, fov, what = CAMS[cam]; s = {'name': name, 'kind': kind, 'eye': carry(e, f['cartPose']), 'target': carry(t, f['cartPose']), 'hfov': fov, 'tags': ['cand'], 'state': ST, 'xf': f['state'], 'exposure': 0.0, 'demoFrame': i, 'camBay': {'eye': e, 'target': t},
                                              'note': '%s; demonstration frame %d (%s), cart pose %s; %s' % (what, i, f['state'], f['cartPose'], 'surface material' if kind == 'look' else 'grey, new parts tinted')}
    if kind == 'grey': s['tint'] = TINT
    shots.append(s)
def world(name, i):
    f = FR[i]; shots.append({'name': name, 'kind': 'grey', 'eye': [-180, -268, 27], 'target': [-292, -288, 2], 'hfov': 66, 'tags': ['cand'], 'state': ST, 'xf': f['state'], 'tint': TINT, 'exposure': 0.0, 'demoFrame': i,
                             'note': 'low in the open doorway (fixed camera, 27 above the deck): the swivel castors under the base; demonstration frame %d (%s), cart pose %s, castor own angles %s; grey, new parts tinted' % (i, f['state'], f['cartPose'], f['castorOwnDeg'])})
close('c_fix_low', 'fix', 11); close('c_fix_up', 'fix', 12); close('c_fork', 'fork', 12); close('c_socket', 'socket', 12); close('c_hand', 'hand', 13)
world('c_castor_straight', 13); world('c_castor_turn', 15); close('c_lock_up', 'lock', 18); close('c_lock_set', 'lock', 19)
close('look_fix', 'fix', 12, 'look'); close('look_parked', 'hand', 19, 'look')
json.dump({'placements': {}, 'details': {}, 'follow': json.load(open(j(W, 'data', 'placements.json'), encoding='utf-8')).get('follow', {}), 'shots': shots}, open(j(W, 'mrf_shots.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('MRF_SHOTS', len(shots), [(s['name'], s['xf']) for s in shots if not s['name'].startswith('door_')])
