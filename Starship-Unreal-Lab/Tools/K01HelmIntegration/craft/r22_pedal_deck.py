"""Close only the missing rolled edge of the original 2 cm foot-deck pressing."""
import bpy
import bmesh
from mathutils import Vector


RACK = "Reference rack, pedal shaft and side stations"
DECK = "deckMat"
# As-installed ship centimetres, measured along the open upper edge. The bottom
# counterpart is symmetric in the Z37 middle plane, including both corner returns.
UPPER = [(717.744,131.961,37),(717.917,131.898,37.577),(718.385,132.260,37.707),
         (734.245,139.655,37.707),(750.106,147.051,37.707),(765.966,154.447,37.707),
         (768.527,172.125,37.707),(768.640,172.735,37.577),(768.585,173.048,37)]
CREST = [(717.744,131.961,37),(718.261,132.525,37),(734.122,139.921,37),
         (749.982,147.317,37),(765.843,154.713,37),(768.377,172.445,37),(768.585,173.048,37)]


def local_point(obj,xyz):
    return obj.matrix_world.inverted() @ Vector((xyz[0],-xyz[1],xyz[2]))


def geometry(obj):
    m = obj.data
    def find(p):
        position=local_point(obj,p)
        near=min(m.vertices,key=lambda v:(v.co-position).length_squared)
        if (obj.matrix_world.to_3x3()@(near.co-position)).length>.003:
            raise ValueError(('Original pedal rim not found at',p))
        return near.co.copy()
    up=[find(p) for p in UPPER]
    down=[find((x,y,74-z)) for x,y,z in UPPER]
    ridge=[find(p) for p in CREST]
    # The two small fan ends converge to the existing corner points. The
    # perimeter changes direction at ridge[4], preserving the genuine notch.
    mid=[ridge[0],ridge[0].lerp(ridge[1],.32),*ridge[1:-1],ridge[-2].lerp(ridge[-1],.66),ridge[-1]]
    def blend(zrow):
        result=[]
        for a,b in zip(mid,zrow):
            p=a.lerp(b,.2598915)  # 22.5-degree station on the original R1 rolled edge.
            p.z=a.z+(b.z-a.z)*.5411961
            result.append(p)
        return result
    # One collapsed planar fan spur spanned the *outside* of the concave
    # notch. Its Z37 triangle is removed, leaving real clearance below the foot.
    fan={tuple(round(a,6) for a in p) for p in (ridge[3],ridge[4],ridge[5])}
    bad=[f.index for f in m.polygons if m.materials[f.material_index].name==DECK and
         {tuple(round(a,6) for a in m.vertices[v].co) for v in f.vertices}==fan]
    if len(bad)!=1:raise ValueError(('Original false triangular spur not found',bad))
    return (up,blend(up),mid,blend(down),down),bad[0]


def apply():
    obj=bpy.data.objects[RACK];mesh=obj.data
    rows,broken=geometry(obj);mat=mesh.materials.find(DECK)
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh);bm.faces.ensure_lookup_table()
        # The existing UV/normal seams are split by vertex in this imported rack.
        # Use separate render vertices for the rolled surface so adjacent authored
        # corner normals and UVs are untouched. Boundary positions match exactly.
        bm.faces.remove(bm.faces[broken])
        verts={}
        def vertex(p):
            key=tuple(p)
            if key not in verts:verts[key]=bm.verts.new(p)
            return verts[key]
        count=0
        for row,(a,b) in enumerate(zip(rows,rows[1:])):
            for i in range(len(a)-1):
                quad=[a[i],b[i],b[i+1],a[i+1]]
                for tri in ((0,1,2),(0,2,3)):
                    pts=[quad[j] for j in tri]
                    vs=[vertex(p) for p in pts]
                    if len(set(vs))<3:continue
                    # The lower half faces below, the upper half above, with the
                    # outermost crest tangent shared at mid-height on the two sides.
                    normal=(pts[1]-pts[0]).cross(pts[2]-pts[0])
                    if normal.z*(1 if row<2 else -1)<0:vs.reverse()
                    f=bm.faces.new(vs);f.material_index=mat;f.smooth=True;count+=1
                    for lp in f.loops:
                        p=obj.matrix_world@lp.vert.co
                        # Continuous coordinates on the formed metal, including
                        # the second editable mapping used by the existing rack.
                        for layer in bm.loops.layers.uv.values():
                            lp[layer].uv=(p.x/64.,(-p.y+p.z)/64.)
        if count!=56:raise ValueError(('Unexpected lip triangle count',count))
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()
    return [RACK]
