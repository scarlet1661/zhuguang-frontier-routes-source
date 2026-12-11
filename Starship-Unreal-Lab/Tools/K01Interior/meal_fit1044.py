"""Narrow phase on actual serving against fork and bowl. Ship units are cm."""
from pathlib import Path
from mathutils.bvhtree import BVHTree
import bpy,json
root=Path(bpy.data.filepath).parent
def tree(o):
    mesh=o.data
    mesh.calc_loop_triangles()
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in mesh.vertices],[t.vertices[:] for t in mesh.loop_triangles],all_triangles=True)
meal=[o for o in bpy.data.objects if o.name.startswith('H23 | Table retained |') and max((o.matrix_world@p.co).z for p in o.data.vertices)>88]
ware=[o for o in bpy.data.objects if o.name.startswith('H23 | Dining |') and ('fork' in o.name or 'bowl' in o.name)]
assert len(ware)>=6 and meal
hits=[]
t={o:tree(o) for o in meal+ware}
for a in meal:
    for b in ware:
        crossing=t[a].overlap(t[b])
        if crossing:hits.append((a.name,b.name,len(crossing)))
report={'serving':[o.name for o in meal],'ware':[o.name for o in ware],'hits':hits}
(root/'meal-fit.json').write_text(json.dumps(report,indent=1),encoding='utf8')
print(len(meal),len(ware),hits[:7])
