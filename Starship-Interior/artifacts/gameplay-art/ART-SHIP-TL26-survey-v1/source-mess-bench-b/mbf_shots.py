# TL26 mess bench B, formal (Claude): grey views before / after (tags prev = the current assembly, cand = bench B), preview lights, clay grey.
#   grey_root  whole ship, low in the aisle under the aft table end, looking under the seat: brackets, wall plates and bolts, the free floor to the wall
#   grey_back  the mess pieces alone (table and bench) from behind the port wall (hull and liner hidden): back pad and wall plates on the curved wall line
#   grey_end   whole ship, from the galley end of the table looking at the fore bench end: pan section and lip, cushion overhang, fore bracket
# Usage: python mbf_shots.py <out json>
import sys, json
sys.dont_write_bytecode = True
DET = {'kit': {'select': [{'part': 'SM_TL26_Interior_Crew', 'pieces': ['mess_']}]}}
SH = [{'name': 'grey_root', 'kind': 'grey', 'eye': [430.0, -345.0, 25.0], 'target': [500.0, -445.0, 20.0], 'hfov': 62, 'state': {}, 'note': 'whole ship: low in the aisle, under the aft table end, looking under the seat'},
      {'name': 'grey_back', 'kind': 'grey', 'eye': [500.0, -790.0, 60.0], 'target': [500.0, -430.0, 40.0], 'hfov': 46, 'state': {}, 'show': ['kit'], 'note': 'table and bench alone from behind the port wall (hull and liner hidden)'},
      {'name': 'grey_end', 'kind': 'grey', 'eye': [612.0, -365.0, 70.0], 'target': [565.0, -430.0, 36.0], 'hfov': 50, 'state': {}, 'note': 'whole ship: in front of the galley, looking at the fore bench end'}]
json.dump({'placements': {}, 'details': DET, 'shots': SH}, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('MBF_SHOTS', len(SH))
