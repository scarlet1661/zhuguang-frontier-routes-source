"""Sample the downlight casing and ceiling in section through the real assembly."""
import json, sys
from pathlib import Path
from mathutils import Vector
import bpy
sys.path.insert(0,str(Path(__file__).parent))
from fixture1064_probe import objects,bvh,world

can=objects['can']
panel=bpy.data.objects['H02 | ceiling | liner panel P3 inboard']
trees={key:bvh(obj) for key,obj in {'can':can,'trim':objects['trim ring'],'ceiling':panel}.items()}
rows=[]
for radius in (4.8,5.7,5.74,5.85,6.,6.25,6.5,6.75,6.9,7.,7.1,7.3,7.5,7.8,8.,8.5,9.):
    surfaces={}
    for key,tree in trees.items():
        for label,z,direction in [('face',249.,1.),('back',260.,-1.)]:
            hit=tree.ray_cast(Vector((100+radius,140,z)),Vector((0,0,direction)),15.)[0]
            if hit: surfaces[key+'.'+label]=round(hit.z,3)
    rows.append([radius,surfaces])
print('RADIAL',rows)
for key,obj in [('can',can),('trim',objects['trim ring'])]:
    pts=[p for p in world(obj) if abs(p.y-140)<.001]
    print(key,sorted(set((round(abs(p.x-100),3),round(p.z,3)) for p in pts)))
(Path(bpy.data.filepath).parent/'flange-section.json').write_text(json.dumps(rows))
