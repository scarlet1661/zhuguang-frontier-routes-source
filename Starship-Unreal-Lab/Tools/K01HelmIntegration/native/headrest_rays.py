"""Identify the original material hit by actual player-frame seat pixels."""
import json
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector

out=Path(sys.argv[-1]).resolve()
root=Path(bpy.context.scene.get('k01_source_root',Path(bpy.data.filepath).parent))
cam=json.loads((root/'day/cameras.json').read_bytes())['over-shoulder']
world=np.array(cam['matrix']);eye=Vector(cam['eye'])
tan=np.tan(np.radians(cam['horizontalFov'])/2)
for ob in bpy.context.scene.objects:
    if ob.hide_render or not ob.visible_camera:ob.hide_set(True)
bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
rows=[]
for px,py in ((170,516),(270,491),(340,544),(426,549),(500,560),(320,630),(165,645),(515,607)):
    ray=Vector(world[:3,:3] @ np.array([((px+.5)/640-1)*tan,(1-(py+.5)/360)*tan*720/1280,-1.])).normalized()
    hit,point,normal,face,obj,_=bpy.context.scene.ray_cast(deps,eye,ray)
    if not hit:raise RuntimeError(f'No headrest at {px},{py}')
    eval_ob=obj.evaluated_get(deps);poly=eval_ob.data.polygons[face]
    mat=eval_ob.material_slots[poly.material_index].material
    rows.append({'pixel':[px,py],'sourceObject':obj.name,'material':mat.name,'pointCm':list(point),'normal':list(normal)})
(out/'headrest-rays.json').write_text(json.dumps(rows,ensure_ascii=False,indent=1),encoding='utf8')
for r in rows: print(r['pixel'],r['sourceObject'],r['material'])
