# TL26 mess table + galley study (Claude): shots for now / A / B (tags now, A, B; same camera, exposure 0 and 1280 x 720 for every tag).
#   full   material preview from the standing eye chosen by ms_cams.py (the walkable eye whose worst score over now / A / B is best), target and hfov of the search
#   near   material preview, table-edge oblique: from the aisle at the galley end of the table, down onto the table corner, the setting and the galley end / counter front
#   side   grey model, side elevation from the aisle at counter height: plate thickness, turned-down edges, lip, toe recess, pedestal foot and braces, cabinet roots
# Usage: python ms_shots.py <cams.json> <out json>
import sys, json
sys.dont_write_bytecode = True
C = json.load(open(sys.argv[1], encoding='utf-8')); ev = [a for a in C['walk'] if 'minScoreABnow' in a]; best = max(ev, key=lambda a: (a['minScoreABnow'], a['eye'][1]))
TAGS = ['now', 'A', 'B']
SH = [{'name': 'full', 'kind': 'look', 'eye': best['eye'], 'target': C['target'], 'hfov': C['hfov'], 'tags': TAGS, 'note': 'standing eye (162 cm) at a walkable point (capsule r 32 clear of every collision box), chosen by ms_cams.py'},
      {'name': 'near', 'kind': 'look', 'eye': [612.0, -262.0, 140.0], 'target': [566.0, -396.0, 80.0], 'hfov': 60, 'tags': TAGS, 'note': 'table-edge oblique from the aisle at the galley end of the table'},
      {'name': 'side', 'kind': 'grey', 'grey': 'mid', 'eye': [562.0, -130.0, 82.0], 'target': [562.0, -420.0, 82.0], 'hfov': 66, 'tags': TAGS, 'show': ['kitview', 'SM_TL26_Glass'],
       'note': 'side elevation from the aisle at counter height, mid grey; only the duty room shell (liner, deck, duty bulkhead), the window pane and the mess / galley pieces (the duty seat back would cover the table)'}]
DET = {'kitview': {'select': [{'part': 'SM_TL26_Interior_Crew', 'pieces': ['mess_', 'galley', 'liner', 'deck', 'bulkhead_duty']}]}}
json.dump({'placements': {}, 'details': DET, 'shots': SH, 'chosen': {'eye': best['eye'], 'score': best['score'], 'minScoreABnow': best['minScoreABnow']}}, open(sys.argv[2], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('MS_SHOTS', best['eye'], best['minScoreABnow'])
