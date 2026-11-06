# ART-OPT-02 (Claude): read-only geometry dump for the proposal - imports SourceData/FBX/batch_010.fbx in background Blender (no render,
# nothing saved) and writes the world-space vertices / polygons of the canopy frame candidates to JSON, in Blender's imported frame
# (the analysis maps it to UE cm by fitting the import-manifest bounds).
# Usage: blender -b --factory-startup --python o2_dump.py -- <batch_010.fbx> <out json> <name,name,...>
import bpy, sys, json
a = sys.argv[sys.argv.index('--') + 1:]; FBX, OUT, NAMES = a[0], a[1], a[2].split(',')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
dg = bpy.context.evaluated_depsgraph_get(); res = {}
def hit(o):                                   # match by object name or by the name of any parent (FBX nodes often carry the source name)
    p = o
    while p is not None:
        if any(n in p.name for n in NAMES): return True
        p = p.parent
    return False
print('O2_NAMES', sorted(o.name for o in bpy.data.objects)[:60])
for o in bpy.data.objects:
    if o.type != 'MESH' or not hit(o): continue
    e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world
    res[o.name] = {'verts': [list(M @ v.co) for v in me.vertices], 'polys': [list(p.vertices) for p in me.polygons],
                   'normals': [list((M.to_3x3() @ p.normal).normalized()) for p in me.polygons], 'materials': [s.material.name if s.material else None for s in o.material_slots]}
    e.to_mesh_clear()
json.dump(res, open(OUT, 'w', encoding='utf-8')); print('O2_DUMP', {k: (len(v['verts']), len(v['polys'])) for k, v in res.items()})
