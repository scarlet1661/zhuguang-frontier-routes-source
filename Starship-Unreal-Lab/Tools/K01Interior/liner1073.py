"""Continuous jamb returns between the vertical pressure liner and the curved door header."""
import bpy,bmesh,math
from mathutils import Vector
from hab1072 import measure

def fit(rows):
    # R34 jamb fillet runs to |x|=110. At 112 the pressure liner drops at 38:60.
    # Fit to the H24 trim's *actual* stations to share its lower edge, without
    # occupying the void the original header rounds into at its two outer corners.
    o=bpy.data.objects['H24 | Alcove closure | ceiling angle, door header']
    bm=bmesh.new()
    bm.from_mesh(o.data)
    moulding=tuple(bm.verts)
    uv=bm.loops.layers.uv.active
    o.data.materials.append(bpy.data.materials['mat_0232'])
    for sign in (-1,1):
        prev=None
        for i in [*range(3,8),7.53,7.65,*range(8,21)]:
            x=108.8+3.2*i/20
            def section(j):
                coord=108.8+.16*j
                return sorted([v.co.copy() for v in moulding if abs(v.co.x-sign*coord)<.0002 and v.co.z<275.1 and v.co.z>274.6],key=lambda v:-v.y)
            under=section(i) if i%1==0 else [a.lerp(b,i-7) for a,b in zip(section(7)[:2],section(8)[:2])]
            assert len(under)==2
            a,b=under
            front,top=-a.y,a.z
            back,high=-b.y,b.z
            # A rolled nose under the formed trim, with a shallow relieved lower face.
            # The back sits directly on the overhead panel, the end on the side of the step.
            rear=320.992
            if i<=7.53:
                rear=308.7-math.sqrt(max(0,1.2**2-(x-108.8)**2))-.028
                if i==7.53:rear=308.395
            if i==20:x-=.007
            # Pick up the curved, 12 mm radius return on the header itself.
            # The visible lower face turns continuously onto the pressure liner.
            w=min(1.,(rear-front)*.82/.48)
            joint=front+.48*w
            y2=rear-min(.192,.085*(rear-front))
            z2=top-.46*w-.63333333*(y2-joint)
            profile=[(front,top),(back,high),(back+.001,276.),(rear,276.),
                     (rear,z2),(y2,z2),
                     (joint,top-.46*w),(front+.19*w,top-.312*w),
                     (front+.081*w,top-.212*w),(front+.018*w,top-.118*w)]
            rim=[bm.verts.new((sign*x,-y,z)) for y,z in profile]
            if prev is not None:
                for j in range(len(rim)):
                    k=(j+1)%len(rim)
                    f=bm.faces.new((prev[j],prev[k],rim[k],rim[j]))
                    f.material_index=1
                    f.smooth=j>=6
                    for l in f.loops:
                        v=l.vert.co
                        l[uv].uv=(v.x/12,(-v.y-v.z)/12)
            if i in (3,20):
                f=bm.faces.new(rim)
                f.material_index=1
                for l in f.loops:l[uv].uv=(-l.vert.co.y/12,l.vert.co.z/12)
                for e in f.edges:e.smooth=False
            prev=rim
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(o.data);bm.free()
    measure(o,rows[o.name])
    rows[o.name].update(shells=3,contact='Returned between |X|109.28 and 111.993, clear of 12 mm jamb radius at 20 stations. Y limit 320.992 ahead of the moving leaves.')
    # Millimetre-scale grain on the pressed cage and screw heads, not ship-scale projection.
    for name in ('nozzle guard','nozzle rose, two halves'):
        obj=bpy.data.objects['H24 | Alcove nozzle | '+name]
        m=obj.data
        tex=m.uv_layers.active.data
        for f in m.polygons:
            if name!='nozzle guard' and not f.material_index:continue
            i,j=[v for v in range(3) if v!=max(range(3),key=lambda k:abs(f.normal[k]))]
            for l in f.loop_indices:
                pt=m.vertices[m.loops[l].vertex_index].co-Vector((60,-283,274))
                tex[l].uv=(pt[i]/4,pt[j]/4)
        m.update()
