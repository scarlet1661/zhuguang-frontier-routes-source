# TL26 lobby lockers study (Claude): shots for now / A / B (tags now, A, B; same camera, exposure 0 and 1280 x 720 for every tag).
#   full    material preview, standing eye 162 cm on the R3 walk in the duty room (x 450, y -255), looking aft at the lockers: the best of ll_cams.py 'full'
#           (door fronts and the fore end panel both visible; the aft end panel stands 17.5 cm fore of partition_rest and is hidden from every eye on the walk)
#   close   material preview, oblique side close-up from the fore end (380, -285, 160) -> (262, -420, 105), hfov 55, the same for every tag (same scale), picked by ll_proj.py
#           (a 16:9 frame this close cannot hold the full 150 cm height: it holds z ~ 60..152 with the top / wall junction; the toe recess reads in 'full')
#   walk    supporting: the forward walk view just inside the rest door (200, -262, 162) looking port-forward at the lockers (fronts at a glance angle, no end panel)
# Usage: python ll_shots.py <cams.json> <out json>
import sys, json
sys.dont_write_bytecode = True
C = json.load(open(sys.argv[1], encoding='utf-8'))
full = C['full']['top'][0]; assert full['eye'] == [450.0, -255.0, 162.0] and full['target'] == [255.0, -424.0, 80.0], full['eye']
TAGS = ['now', 'A', 'B']
SH = [{'name': 'full', 'kind': 'look', 'eye': full['eye'], 'target': full['target'], 'hfov': full['hfov'], 'tags': TAGS, 'note': 'standing eye on R3 in the duty room looking aft (ll_cams.py best)'},
      {'name': 'close', 'kind': 'look', 'eye': [380.0, -285.0, 160.0], 'target': [262.0, -420.0, 105.0], 'hfov': 55, 'tags': TAGS,
       'note': 'oblique side close-up from the fore end (ll_proj.py): top junction, fore end panel, every pull slot and the B niche in frame; the toe recess reads in full'},
      {'name': 'walk', 'kind': 'look', 'eye': [200.0, -262.0, 162.0], 'target': [290.0, -425.0, 85.0], 'hfov': 70, 'tags': TAGS, 'note': 'forward walk view just inside the rest door (supporting)'}]
json.dump({'placements': {}, 'details': {}, 'shots': SH, 'chosen': {'full': {k: full[k] for k in ('eye', 'target', 'hfov', 'score')},
           'fullShares': {v: {g: full[v][g]['share'] for g in ('front', 'aft', 'fore')} for v in TAGS}}},
          open(sys.argv[2], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('LL_SHOTS', full['eye'], full['target'], full['score'])
