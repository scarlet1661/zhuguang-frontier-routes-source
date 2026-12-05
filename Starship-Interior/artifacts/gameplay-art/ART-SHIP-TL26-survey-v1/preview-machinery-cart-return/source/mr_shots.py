# TL26 machinery-room loaded-cart return study (Claude): writes the shot list <work>/mr_shots.json from the route result (operator capsule positions come from route.json).
# door_*  = the machinery-door station of the accepted studies (standing eye 162 at x -150 y -270, hfov 76), door open     hand_* = at the operator's hands, cart landed on the end-wall dock
# Usage: python -B mr_shots.py <work dir>
import sys, os, json
sys.dont_write_bytecode = True
W = sys.argv[1]; RT = json.load(open(os.path.join(W, 'data', 'route.json'), encoding='utf-8')); LO = json.load(open(os.path.join(W, 'data', 'layout.json'), encoding='utf-8'))
DOOR = {'eye': [-150, -270, 162], 'target': [-330, -272, 72], 'hfov': 76}; HAND = {'eye': [-322, -246, 158], 'target': [-378, -268, 58], 'hfov': 74}; shots = []
WHAT = {'A': 'A lift-up yoke: forks under the pump handle, yellow push bar on the cart, floor-lock foot plate beside the latch pedal', 'B': 'B hold-down arms over the tray with pull pins, hands on the pump handle, yellow prop under the latch pedal'}
for tag in ('A', 'B'):
    v = RT['versions'][tag]; mid = v['midState']; low = tag.lower(); tint = LO['ride'][tag]; st = {'door_machinery': 't1'}
    shots.append({'name': 'door_turn_' + low, 'kind': 'grey', **DOOR, 'tags': [tag], 'state': st, 'xf': mid['name'], 'tint': tint, 'exposure': 0.0, 'operatorNotDrawn': [mid['operatorWorld'][0], mid['operatorWorld'][1], 0],
                  'note': 'door station, grey; loaded cart half way through the quarter turn (pose %s); the operator capsule stands at %s, 100 cm in front of this camera, and is NOT drawn (it would hide half the frame; see MR_route.png); %s' % (mid['pose'][:3], mid['operatorWorld'], WHAT[tag])})
    shots.append({'name': 'door_park_' + low, 'kind': 'grey', **DOOR, 'tags': [tag], 'state': st, 'xf': low + '_landed', 'tint': tint, 'exposure': 0.0,
                  'note': 'door station, grey; loaded cart landed on the end-wall dock, fixing closed, parking lock set; %s' % WHAT[tag]})
    shots.append({'name': 'hand_' + low, 'kind': 'grey', **HAND, 'tags': [tag], 'state': st, 'xf': low + '_landed', 'tint': tint, 'exposure': 0.0,
                  'note': "at the operator's hands (eye 158, 30 cm behind the pedal end, a step to starboard of the capsule standing point), looking down at the pedal end, grey; cart landed on the end-wall dock; %s" % WHAT[tag]})
json.dump({'placements': {}, 'details': {}, 'follow': json.load(open(os.path.join(W, 'data', 'placements.json'), encoding='utf-8')).get('follow', {}), 'shots': shots}, open(os.path.join(W, 'mr_shots.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('MR_SHOTS', [(s['name'], s['xf'], s.get('people')) for s in shots])
