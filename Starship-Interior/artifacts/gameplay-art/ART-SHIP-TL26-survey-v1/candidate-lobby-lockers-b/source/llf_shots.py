# TL26 lobby lockers B, formal (Claude): grey views before / after (tags prev = the current assembly, cand = lockers B), preview lights, clay grey.
#   grey_full   whole ship, the standing camera of preview-lobby-lockers (R3 in the duty room looking aft)
#   grey_toe    whole ship, low in the aisle fore of the lockers: toe recess, kick plate, end panel notch
#   grey_side   the locker pieces alone (hull and liner hidden) seen along -x from fore: end panel / top / divider backs following the curved wall line
#   grey_niche  whole ship, standing eye in front of the niche: sill, shelf, bag and loop, the door under it
# Usage: python llf_shots.py <out json>
import sys, json
sys.dont_write_bytecode = True
DET = {'kit': {'select': [{'part': 'SM_TL26_Interior_Crew', 'pieces': ['lobby_']}]}}
SH = [{'name': 'grey_full', 'kind': 'grey', 'eye': [450.0, -255.0, 162.0], 'target': [255.0, -424.0, 80.0], 'hfov': 70, 'state': {}, 'note': 'whole ship: the standing camera of the study'},
      {'name': 'grey_toe', 'kind': 'grey', 'eye': [370.0, -330.0, 32.0], 'target': [262.0, -414.0, 14.0], 'hfov': 60, 'state': {}, 'note': 'whole ship: low in the aisle, toe recess and end panel notch'},
      {'name': 'grey_side', 'kind': 'grey', 'eye': [620.0, -430.0, 78.0], 'target': [255.0, -432.0, 76.0], 'hfov': 52, 'state': {}, 'show': ['kit'], 'note': 'locker pieces alone from fore along -x: backs on the wall line'},
      {'name': 'grey_niche', 'kind': 'grey', 'eye': [250.0, -300.0, 150.0], 'target': [212.0, -420.0, 108.0], 'hfov': 50, 'state': {}, 'note': 'whole ship: standing eye in front of the niche'}]
json.dump({'placements': {}, 'details': DET, 'shots': SH}, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('LLF_SHOTS', len(SH))
