# TL26 helm seat B8 formal material A (Claude): shots for the texture-driven renders = the two preview A shots of t2_shots.json (same camera, light, exposure, pose), seat drawn with
# the baked material, plus one detail view (same light as the close view, narrower lens on the cushion front and the port armrest) for the texture scale.
# Usage: python t3_shots.py <t2_shots.json> <work dir> <out t3_shots.json>
import json, sys, os, copy
T2, W, OUT = sys.argv[1:4]; j = json.load(open(T2, encoding='utf-8')); sh = []
for s in j['shots']:
    if s.get('matset') != 'A': continue
    t = copy.deepcopy(s); t.pop('matset'); t['seatMat'] = 'baked'; t['tags'] = ['formal']; t['note'] = 'formal material A (baked textures); camera, light, exposure and pose = the preview A shot'; sh.append(t)
    if s['name'] == 'close_front_oblique':
        d = copy.deepcopy(t); d['name'] = 'detail_cushion_arm'; d['target'] = [1022.0, -262.0, 60.0]; d['hfov'] = 16.0; d['note'] = 'detail: cushion front roll and port armrest, same eye and light as the close view'; sh.append(d)
out = {'placements': j.get('placements', {}), 'details': j.get('details', {}), 'matsets': {}, 'baked': {'uv': os.path.join(W, 'bake', 'uv0.npy'), 'tex': os.path.join(W, 'textures')}, 'shots': sh}
json.dump(out, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print([s['name'] for s in sh])