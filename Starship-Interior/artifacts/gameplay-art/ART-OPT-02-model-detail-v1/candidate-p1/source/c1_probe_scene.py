# ART-OPT-02 candidate-p1 (Claude): read-only probe of the v132 ext5 scene - lists objects whose name or mesh name mentions the canopy
# parts and prints their world-space bounds, so the stills can swap part_01838 in place. Nothing is saved.
# Usage: blender -b scene-after-EXT.blend --python c1_probe_scene.py -- <out json>
import bpy, sys, json
OUT = sys.argv[sys.argv.index('--') + 1:][0]; res = []
for o in bpy.data.objects:
    key = (o.name + ' ' + (o.data.name if o.data else '')).lower()
    if o.type == 'MESH' and any(k in key for k in ('canopy', '01838', '01839', '01822', 'n01826', 'n01827', 'n01811')):
        ws = [o.matrix_world @ v.co for v in o.data.vertices]
        res.append({'name': o.name, 'mesh': o.data.name, 'verts': len(ws), 'polys': len(o.data.polygons), 'min': [min(w[i] for w in ws) for i in range(3)],
                    'max': [max(w[i] for w in ws) for i in range(3)], 'materials': [s.material.name if s.material else None for s in o.material_slots],
                    'hide_render': o.hide_render, 'collections': [c.name for c in o.users_collection]})
cams = [{'name': c.name, 'loc': list(c.location)} for c in bpy.data.objects if c.type == 'CAMERA']
json.dump({'objects': res, 'cameras': cams, 'scene_objects': len(bpy.data.objects)}, open(OUT, 'w', encoding='utf-8'), indent=1)
print('C1_PROBE', len(res), [r['name'] for r in res][:20])
