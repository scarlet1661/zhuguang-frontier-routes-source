import json, sys
L = {r['id']: r for r in json.load(open(sys.argv[1], encoding='utf-8'))}
def lt(pos, d, cd, typ, inner, outer, rng): return {'pos': pos, 'dir': d, 'cd': cd, 'type': typ, 'inner': inner, 'outer': outer, 'range': rng}
helm = lt([600.0, 0.0, 348.64], [0, 0, -1], 6.0, 'spot', 50, 78, 500)
cfg = {'baseline': [lt([770.0, 0.0, 330.98], [0, 0, -1], 4.9, 'point', 0, 0, 460), helm],
       'main521': [lt([770.0, 0.0, 330.98], [0, 0, -1], 9.8, 'spot', 50, 78, 460), helm],
       'candidate': [lt(L['cockpit_ambient']['position'], L['cockpit_ambient']['direction'], 0.7 * 7.0, 'spot', 60, 88, 460), helm,
                     lt(L['cockpit_task']['position'], L['cockpit_task']['direction'], 0.7 * 7.0, 'spot', 26, 38, 450)]}
json.dump(cfg, open(sys.argv[2], 'w'), indent=1); print('ok')
