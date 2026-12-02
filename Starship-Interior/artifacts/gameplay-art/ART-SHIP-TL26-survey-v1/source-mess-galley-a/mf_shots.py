# TL26 mess table + galley A, formal (Claude): grey views before / after (tags prev = the current assembly, cand = A), preview lights, clay grey.
#   grey_root  whole ship, low in the aisle looking under the table: deck plate, bolts, column, spider plate, knee braces, the bench knee space
#   grey_back  the mess / galley pieces and the bench alone from behind the port wall (hull and liner hidden): the cabinet backs following the curved wall
#   grey_end   whole ship, from over the table looking at the galley end: cup holder arm root, counter slab and lip section, well flange, upper cabinet end on the wall
# Usage: python mf_shots.py <out json>
import sys, json
sys.dont_write_bytecode = True
DET = {'kit': {'select': [{'part': 'SM_TL26_Interior_Crew', 'pieces': ['mess_', 'galley']}]}}
SH = [{'name': 'grey_root', 'kind': 'grey', 'eye': [585.0, -292.0, 38.0], 'target': [500.0, -372.0, 28.0], 'hfov': 62, 'state': {}, 'note': 'whole ship: low in the aisle, under the table'},
      {'name': 'grey_back', 'kind': 'grey', 'eye': [560.0, -790.0, 120.0], 'target': [560.0, -410.0, 92.0], 'hfov': 46, 'state': {}, 'show': ['kit'], 'note': 'mess / galley pieces and the bench alone from behind the port wall (hull and liner hidden)'},
      {'name': 'grey_end', 'kind': 'grey', 'eye': [522.0, -372.0, 112.0], 'target': [612.0, -418.0, 90.0], 'hfov': 56, 'state': {}, 'note': 'whole ship: over the table, at the galley end'}]
json.dump({'placements': {}, 'details': DET, 'shots': SH}, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('MF_SHOTS', len(SH))
