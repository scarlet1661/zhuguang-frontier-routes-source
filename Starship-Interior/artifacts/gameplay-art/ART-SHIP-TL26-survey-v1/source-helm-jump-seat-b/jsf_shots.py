# TL26 helm jump seat B, formal (Claude): shots of the formal pieces (tag cand), the pan posed by the states of data/placements.json (jump_seat_down = as authored,
# jump_seat_stowed = t1 of mechanism helm_jump_seat), so the frames also show that the transform handed to engineering folds the pan as in the study.
#   full_down / full_up    material preview, the study's R2 camera at the helm door sill (880, -270, 162), helm door open, glass hidden
#   parts_down / parts_up  grey, only the fixed jump seat pieces of SM_TL26_Interior_Crew plus the side locker, and the pan part SM_TL26_JumpSeatPan tinted,
#                          the study's oblique side camera (1055, -318, 88): what stays on the wall and what moves
# Usage: python -B jsf_shots.py <out json>
import sys, json
sys.dont_write_bytecode = True
PN = 'SM_TL26_JumpSeatPan'
DET = {'fixed': {'select': [{'part': 'SM_TL26_Interior_Crew', 'pieces': ['helm_jump', 'helm_side_locker']}]}}
FULL = {'kind': 'look', 'eye': [880.0, -270.0, 162.0], 'target': [962.0, -385.0, 62.0], 'hfov': 70, 'state': {'door_helm': 't1'}, 'hide': ['SM_TL26_Glass']}
PART = {'kind': 'grey', 'eye': [1055.0, -318.0, 88.0], 'target': [953.0, -392.0, 55.0], 'hfov': 58, 'state': {}, 'show': ['fixed', PN], 'tint': [PN], 'exposure': -1.3}
SH = [dict(FULL, name='full_down', xf='jump_seat_down', note='R2 helm door sill, standing eye; pan down (as authored)'),
      dict(FULL, name='full_up', xf='jump_seat_stowed', note='R2 helm door sill, standing eye; pan stowed by t1 of placements.json'),
      dict(PART, name='parts_down', xf='jump_seat_down', note='fixed pieces (Interior_Crew) + side locker in clay, the pan part tinted; down'),
      dict(PART, name='parts_up', xf='jump_seat_stowed', note='fixed pieces (Interior_Crew) + side locker in clay, the pan part tinted; stowed by t1')]
json.dump({'placements': {}, 'details': DET, 'shots': SH}, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('JSF_SHOTS', len(SH))
