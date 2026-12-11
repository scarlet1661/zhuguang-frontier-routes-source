"""Form both sill end shoes and ceiling returns in the parent part's coordinate frame."""
from mathutils import Vector
import bpy,bmesh,math
import numpy as np

def dress(ob,row):
    name=row['object']
    ramp='threshold end ramp,' in name
    cornice='forward bulkhead cornice,' in name
    if not (ramp or cornice):return
    bm=bmesh.new()
    if ramp:
        # Fold the downhill edge into the deck just short of the pillar.
        # Raise the first tangent to the original 4.6 cm contact at |Y|=90.
        outline=[(90.003,1.723),(90.003,4.596),(90.29,4.596)]
        for i in range(1,17):
            a=i/16
            outline.append((90.29+5.08*a,4.596-2.7*(a*a*(3-2*a))))
        outline.append((95.37,1.723))
        sign=1 if row['boundsMin'][1]<0 else -1
        coords=lambda s,t:(t,sign*s[0],s[1])
        start,end=-186.906,-182.90
        finish='Satin1033'
    else:
        # A rolled inside corner catches a thin grazing highlight. The part
        # meets both liners without moving the four pin seats on its leg.
        outline=[(406.497,247.0),(406.497,254.997),(404.50,254.997),(404.50,254.5)]
        for i in range(13):
            a=i*math.pi/24
            outline.append((405.16+1.04*math.sin(a),253.46+1.04*math.cos(a)))
        outline.extend([(406.2,247.20),(406.22,247.105),(406.29,247.035),(406.38,247.0)])
        coords=lambda s,t:(s[0],t,s[1])
        start,end=-row['boundsMax'][1],-row['boundsMin'][1]
        finish='mat_0234'
    inv=ob.matrix_world.inverted()
    rings=[[bm.verts.new(inv@Vector(coords(v,t))) for v in outline] for t in (start,end)]
    left,right=rings
    bm.faces.new(left)
    bm.faces.new(right[::-1])
    for i in range(len(left)):
        bm.faces.new((left[i-1],left[i],right[i],right[i-1]))
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    if ramp:
        edges=[e for e in bm.edges if all(abs((ob.matrix_world@v.co).x-end)<.001 for v in e.verts)]
        bmesh.ops.bevel(bm,geom=edges,offset=.075,segments=3,affect='EDGES',clamp_overlap=True)
    bm.normal_update()
    for face in bm.faces:face.smooth=True
    for edge in bm.edges:edge.smooth=edge.calc_face_angle()<.54
    assert all(e.is_manifold for e in bm.edges) and bm.calc_volume(signed=True)>0
    bm.to_mesh(ob.data)
    bm.free()
    mesh=ob.data
    mesh.update()
    mesh.materials[0]=bpy.data.materials[finish]
    uv=mesh.uv_layers.active or mesh.uv_layers.new(name='Turned steel' if ramp else 'Surface')
    for f in mesh.polygons:
        for i in f.loop_indices:
            x,y,z=ob.matrix_world@mesh.vertices[mesh.loops[i].vertex_index].co
            uv.data[i].uv=((x if abs(f.normal.x)<.8 else y)/18,(y if abs(f.normal.z)>.65 else z)/18)
    p=np.array([tuple(ob.matrix_world@v.co) for v in mesh.vertices])*[1,-1,1]
    mesh.calc_loop_triangles()
    row.update(authorFinish=row['finish'],finish=finish,triangles=len(mesh.loop_triangles),uvLayer=uv.name,
               boundsMin=p.min(0).tolist(),boundsMax=p.max(0).tolist(),revision='24B',
               contact='3-4 hundredths of a millimetre nominal clearance to original mating planes')

