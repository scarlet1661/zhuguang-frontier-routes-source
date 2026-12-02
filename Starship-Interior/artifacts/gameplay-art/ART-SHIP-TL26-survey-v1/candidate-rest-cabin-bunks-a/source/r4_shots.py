# TL26 rest cabin bunks A, formal (Claude): grey views before / after (tags prev = the current assembly, cand = A), preview lights, clay grey.
#   grey_end    the bunks alone (detail 'bunks' = every Interior_Crew piece named bunk_*), seen from the foot end: beam profile, ladder, treads, grab
#   grey_back   the bunks alone from behind the port wall (the hull hidden): root plates, wall pads, mattress wall edges
#   grey_mount  the whole ship, low in the aisle looking up under the upper bunk at the middle beam root on the liner (the mount)
# Usage: python r4_shots.py <out json>
import sys, json
sys.dont_write_bytecode = True
DET = {'bunks': {'select': [{'part': 'SM_TL26_Interior_Crew', 'pieces': ['bunk_']}]}}
SH = [{'name': 'grey_end', 'kind': 'grey', 'eye': [440.0, -380.0, 112.0], 'target': [-50.0, -410.0, 96.0], 'hfov': 44, 'state': {}, 'show': ['bunks'], 'note': 'the bunks alone from the foot end'},
      {'name': 'grey_back', 'kind': 'grey', 'eye': [-40.0, -780.0, 120.0], 'target': [-50.0, -405.0, 95.0], 'hfov': 44, 'state': {}, 'show': ['bunks'], 'note': 'the bunks alone from behind the port wall (hull hidden)'},
      {'name': 'grey_mount', 'kind': 'grey', 'eye': [-5.0, -338.0, 62.0], 'target': [-55.0, -458.0, 118.0], 'hfov': 58, 'state': {}, 'note': 'whole ship: low in the aisle, looking up under the upper bunk at the middle beam root'}]
json.dump({'placements': {}, 'details': DET, 'shots': SH}, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('R4_SHOTS', len(SH))
