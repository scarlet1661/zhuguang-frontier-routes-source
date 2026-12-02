# TL26 mess bench study (Claude): shots for now / A / B (tags now, A, B; same camera, exposure 0 and 1280 x 720 for every tag).
#   full     material preview, the standing camera of preview-mess-galley (data/ms_shots.json 'full'), unchanged
#   low      material preview, the low table-edge oblique chosen by mb_cams.py: from the aft end of the table, 85 cm up, along the bench (seat top and mounting roots)
#   lowgrey  the same camera, every part mid grey (shapes of the cushion, shell, cheeks, brackets and plates without the material contrast)
# Usage: python mb_shots.py <preview-mess-galley ms_shots.json> <cams.json> <out json>
import sys, json
sys.dont_write_bytecode = True
ST = json.load(open(sys.argv[1], encoding='utf-8')); FULL = next(s for s in ST['shots'] if s['name'] == 'full'); C = json.load(open(sys.argv[2], encoding='utf-8'))
pick = [a for a in C['top'] if a['eye'] == [350.0, -330.0, 85.0] and a['target'] == [475.0, -432.0, 30.0]][0]
TAGS = ['now', 'A', 'B']
SH = [{'name': 'full', 'kind': 'look', 'eye': FULL['eye'], 'target': FULL['target'], 'hfov': FULL['hfov'], 'tags': TAGS, 'note': 'standing camera of preview-mess-galley (walkable eye, 162 cm), unchanged'},
      {'name': 'low', 'kind': 'look', 'eye': pick['eye'], 'target': pick['target'], 'hfov': pick['hfov'], 'tags': TAGS, 'note': 'low table-edge oblique from the aft end of the table (mb_cams.py)'},
      {'name': 'lowgrey', 'kind': 'grey', 'grey': 'mid', 'eye': pick['eye'], 'target': pick['target'], 'hfov': pick['hfov'], 'tags': TAGS, 'note': 'the low oblique, mid grey'}]
json.dump({'placements': {}, 'details': {}, 'shots': SH, 'chosen': {'low': {k: pick[k] for k in ('eye', 'target', 'hfov', 'score')}, 'lowShares': {v: {g: pick[v][g]['share'] for g in ('seat', 'root')} for v in ('now', 'A', 'B') if v in pick}}},
          open(sys.argv[3], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('MB_SHOTS', pick['eye'], pick['target'], pick['score'])
