# TL26 helm door study (Claude): shots (1280 x 720, same camera, P0 preview lights and exposure for every tag).
#   dh_r2    material preview, R2_pilot standing eye: the route's vestibule point (790, -300) of staging-p0 layout.json at eyeStanding 162, looking at the door along the
#            route toward the helm door point (880, -270): target (880, -268, 149), hfov 76 (the hfov of the r2-* engineering cameras), exposure 0
#   dh_edge  grey, oblique close-up from the vestibule: (848, -258, 150) -> (879, -229, 118), hfov 42, exposure -1.3 (vestibule grey), on the _near tags (leaf 10 cm short
#            of closed, leading edge at y -233.5): the edge profile on the left, the 8.5 cm gap, the receiving jamb with its fin and channel on the right
# Tags: dh_r2 now, now_half, A, A_half, B, B_half; dh_edge now_near, A_near, B_near (the _half / _near tags carry the leaf at -46.5 / -10 in their own pieces;
#       no door_helm state is applied)
# Usage: python -B dh_shots.py <out json>
import sys, json
sys.dont_write_bytecode = True
T = ['now', 'now_half', 'A', 'A_half', 'B', 'B_half']
SH = [{'name': 'dh_r2', 'kind': 'look', 'eye': [790.0, -300.0, 162.0], 'target': [880.0, -268.0, 149.0], 'hfov': 76, 'tags': T, 'state': {}, 'exposure': 0.0,
       'note': 'R2_pilot standing eye at the vestibule point, facing the helm door'},
      {'name': 'dh_edge', 'kind': 'grey', 'eye': [848.0, -258.0, 150.0], 'target': [879.0, -229.0, 118.0], 'hfov': 42, 'tags': ['now_near', 'A_near', 'B_near'], 'state': {}, 'exposure': -1.3,
       'note': 'grey, oblique close-up from the vestibule, leaf 10 cm short of closed: leading edge and receiving jamb'}]
json.dump({'placements': {}, 'details': {}, 'shots': SH}, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('DH_SHOTS ok')
