"""Refit both eyes with shoulder pins, thrust washers and a removable socket retainer."""
import bpy,bmesh,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from hab1072 import measure
from fixture1064_probe import bvh

def retain(rows):
    records=[]
    for side,x,sign,suffix in [('aft',209.4,1,''),('forward',246.6,-1,'.001')]:
        centre=Vector((x,-158.1,26))
        part='H22 | Seat undercarriage | '
        obj=bpy.data.objects[part+'leg hardware, '+side]
        leg=bpy.data.objects[part+'leg, '+side]
        rod=bpy.data.objects['H14 | Dining | locking link'+suffix]
        assert obj.data.users==1
        inv=obj.matrix_world.inverted()
        bm=bmesh.new()
        bm.from_mesh(obj.data)
        old=[v for v in bm.verts if (obj.matrix_world@v.co).z>24]
        assert len(old)==320
        bmesh.ops.delete(bm,geom=old,context='VERTS')
        layer=bm.loops.layers.uv.active
        journal=bvh(leg)
        link=bvh(rod)
        components={}
        def turned(label,profile,annulus=False):
            # 48 clock positions include six socket flats. Tangent breaks at the shoulders.
            n=48
            rings=[]
            invverts=[]
            for it in profile:
                u,r=it[:2]
                ring=[]
                for i in range(n):
                    a=i*math.tau/n
                    rr=r*math.cos(math.pi/6)/math.cos(a%(math.pi/3)-math.pi/6) if len(it)>2 else r
                    pt=centre+Vector((sign*u,rr*math.cos(a),rr*math.sin(a)))
                    invverts.append(pt)
                    ring.append(bm.verts.new(inv@pt))
                rings.append(ring)
            faces=[]
            def face(vertices,smooth=False):
                f=bm.faces.new(vertices);faces.append(f)
                f.normal_update()
                f.smooth=smooth
                axis=max(range(3),key=lambda k:abs(f.normal[k]))
                for loop in f.loops:
                    local=obj.matrix_world@loop.vert.co-centre
                    loop[layer].uv=tuple(local[j]/9 for j in range(3) if j!=axis)
            for j in range(len(rings) if annulus else len(rings)-1):
                k=(j+1)%len(rings)
                for i in range(n):
                    a,b=rings[j],rings[k]
                    face((a[i-1],a[i],b[i],b[i-1]),len(profile[k])==len(profile[j])==2 and abs(profile[k][1]-profile[j][1])<.001)
            if not annulus:
                face(rings[0][::-1]);face(rings[-1])
            ids={v:i for i,v in enumerate(v for ring in rings for v in ring)}
            for ring in rings:
                for i in range(n):bm.edges.get((ring[i-1],ring[i])).smooth=False
            components[label]=BVHTree.FromPolygons(invverts,[[ids[v] for v in f.verts] for f in faces])
        turned('shoulder', [(-1.707,.483),(-1.691,.547),(-1.645,.618),(-1.602,.64),(-1.517,.64),(-1.503,.623),(-1.503,.40),
                           (1.474,.40),(1.491,.378),(1.491,.25),(1.474,.231),(.848,.231),(.805,.16)])
        # Actual recessed socket and matching counterbore. The thread is represented by its major diameter.
        turned('retainer',[(.871,.176),(.894,.215),(1.507,.215),(1.507,.566),(1.525,.60),(1.612,.60),(1.68,.555),
                          (1.723,.484),(1.723,.258,1),(1.692,.220,1),(1.551,.220,1)])
        for end in (-1,1):
            turned('washer'+str(end),[(q*end,r) for q,r in ((.711,.452),(.711,.621),(.734,.644),(.86,.644),
                (.88,.62),(.88,.447),(.858,.424),(.738,.424))],True)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(obj.data);bm.free()
        measure(obj,rows[obj.name])
        hits={}
        for label,c in components.items():
            for key,other in [('rod',link),('leg',journal),*components.items()]:
                if c==other or key in components and key<label:continue
                hits[label+'/'+key]=len(c.overlap(other))
        assert not any(hits.values()),hits
        clearance=[]
        for u in (-1.27,-.50,0.,.50,1.27):
            for i in range(96):
                a=math.tau*(i+.5)/96
                direction=Vector((0,math.cos(a),math.sin(a)))
                origin=centre+Vector((u,0,0))
                # A through bore from the pin centre to the first outer wall.
                radius=(link if abs(u)<.8 else journal).ray_cast(origin,direction,1.)[-1]
                shank=components['shoulder'].ray_cast(origin+.411*direction,-direction,.3)[-1]
                assert radius is not None and shank is not None
                clearance.append(radius-(.411-shank))
        assert min(clearance)>.041 and max(clearance)<.063,(min(clearance),max(clearance))
        rows[obj.name]['linkPin'].update(note='Continuous 8 mm shoulder pin. Recessed removable cap and two annular thrust washers.',headSpanCm=3.43)
        rows[obj.name]['purpose']='Two clamp collars, a bored shoulder pin, a recessed socket retainer and thrust washers.'
        records.append(dict(side=side,clearanceCm=[min(clearance),max(clearance)],rays=len(clearance),
                           pinDiameterCm=.8,headSpanCm=3.43,axialEndplayCm=.082,washerThicknessCm=.169,
                           retainedThread='envelope only',overlapCounts=hits))
    return records
