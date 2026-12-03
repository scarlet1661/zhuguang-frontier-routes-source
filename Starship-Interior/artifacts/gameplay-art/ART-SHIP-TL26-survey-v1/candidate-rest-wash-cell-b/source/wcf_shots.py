# TL26 rest cabin wash cell B, formal (Claude): grey views before / after (tags prev = the current assembly, cand = wash cell B), preview lights, clay grey.
#   grey_full   whole ship, the R3 standing camera of preview-rest-wash-cell
#   grey_toe    whole ship, low on the open floor fore of the cell: toe recess under the cabinet, kick plate, stand pad
#   grey_front  the wash pieces alone (hull, liner and bulkheads hidden) seen along -x from fore: chase and cheek edges following the curved starboard wall line,
#               boards, basin, cabinet
#   grey_user   whole ship, the user's own eye standing on the pad: bowl, fall to the drain, nozzle over the bowl
# Usage: python -B wcf_shots.py <out json>
import sys, json
sys.dont_write_bytecode = True
DET = {'kit': {'select': [{'part': 'SM_TL26_Interior_Crew', 'pieces': ['wash_']}]}}
SH = [{'name': 'grey_full', 'kind': 'grey', 'eye': [110.0, -270.0, 162.0], 'target': [-125.0, -140.0, 75.0], 'hfov': 70, 'state': {}, 'note': 'whole ship: the R3 standing camera of the study'},
      {'name': 'grey_toe', 'kind': 'grey', 'eye': [-20.0, -205.0, 32.0], 'target': [-120.0, -140.0, 10.0], 'hfov': 60, 'state': {}, 'note': 'whole ship: low on the open floor, toe recess, kick and stand pad'},
      {'name': 'grey_front', 'kind': 'grey', 'eye': [150.0, -132.0, 100.0], 'target': [-150.0, -132.0, 100.0], 'hfov': 64, 'state': {}, 'show': ['kit'], 'note': 'wash pieces alone along -x from fore: edges on the curved wall line'},
      {'name': 'grey_user', 'kind': 'grey', 'eye': [-62.0, -141.0, 160.0], 'target': [-130.0, -141.0, 96.0], 'hfov': 60, 'state': {}, 'note': 'whole ship: the user standing on the pad looking into the basin'}]
json.dump({'placements': {}, 'details': DET, 'shots': SH}, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('WCF_SHOTS', len(SH))
