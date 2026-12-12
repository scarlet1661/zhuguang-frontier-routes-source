"""Inspect the corner in ship cm. Read-only; round for reporting only."""
import bpy
from mathutils import Vector
from pathlib import Path

pkg=Path(__file__).resolve().parents[3]/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1'
for sub,lib in [('candidate-h24-alcove-liner-fit','closure-r2'),('candidate-h24-airlock-ceiling-service','nozzle-hatch')]:
    with bpy.data.libraries.load(str(pkg/sub/f'K01-HAB-H24-alcove-{lib}.blend'),link=False) as (src,dst):
        dst.objects=list(src.objects)
    for o in dst.objects:
        if 'closure' in o.name:
            print(o.name,sorted(set((round(v.co.x,3),round(-v.co.y,3),round(v.co.z,3)) for v in o.data.vertices if v.co.x>100 and -v.co.y>301)))
        if 'rose' in o.name:
            print('screw head',[(len(f.vertices),[round(u,4) for u in f.center]) for f in o.data.polygons if abs(f.center.x-60)<.33 and abs(f.center.y+288.05)<.33 and len(f.vertices)>5])
for o in bpy.context.scene.objects:
    if o.type!='MESH':continue
    v=[o.matrix_world @ Vector(p) for p in o.bound_box]
    a,b=[[round(op(u[i] for u in v),2)*(-1 if i==1 else 1) for i in range(3)] for op in [min,max]]
    if b[0]<106 or a[0]>127 or a[1]<302 or b[1]>324 or b[2]<265 or a[2]>276.1:continue
    print(o.name,a,b)
    if o.name.startswith('part_'):
        print(sorted(set((round(v.x,3),round(-v.y,3),round(v.z,3)) for v in (o.matrix_world @ v.co for v in o.data.vertices) if 100<v.x<140 and -v.y>241 and v.z>=250))[:22])
