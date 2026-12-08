"""Refit the existing starboard sockets and their pierced backing, in ship centimetres."""
import math

import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


CENTRES = (666.2, 689.8)
FACE_Y = -222.065
CENTRE_Z = 157.0
COUNT = 72
RAIL = "Cabin | charcoal anodised rail"
ALLOY = "Binnacle | bead-blasted cut aluminium"
SEAL = "Cabin | compressed shadow seal"
DUCT = "Avionics finish | cold charcoal hard anodise"


def punch_backing(obj):
    """Replace the two plane caps only. Reuse the outside vertices and the formed perimeter."""
    mesh = obj.data
    caps = [p for p in mesh.polygons if len(p.vertices) == 36 and abs(p.normal.y) > .99]
    if len(caps) != 2:
        raise ValueError(("backing caps", obj.name, len(caps)))
    caps.sort(key=lambda p: p.center.y)
    old_uv = mesh.uv_layers.active
    vertices = [v.co.copy() for v in mesh.vertices]
    faces, uv_faces, smooth = [], [], []
    for poly in mesh.polygons:
        if poly.index in (caps[0].index, caps[1].index):
            continue
        faces.append(tuple(poly.vertices))
        uv_faces.append([tuple(old_uv.data[j].uv) for j in poly.loop_indices] if old_uv else None)
        smooth.append(poly.use_smooth)
    rims = []
    for cap in caps:
        rings = [list(cap.vertices)]
        for x in CENTRES:
            hole = []
            for j in range(COUNT):
                theta = math.tau*j/COUNT
                hole.append(len(vertices))
                vertices.append(Vector((x+5.15*math.cos(theta),cap.center.y,CENTRE_Z+5.15*math.sin(theta))))
            rings.append(hole)
        rims.append(rings[1:])
        ids = sum(rings, [])
        pts = [Vector((vertices[i].x,vertices[i].z)) for i in ids]
        local = {v:i for i,v in enumerate(ids)}
        edges = [(local[a],local[b]) for ring in rings for a,b in zip(ring,ring[1:]+ring[:1])]
        _,_,tris,orig_v,_,_ = delaunay_2d_cdt(pts,edges,[],0,.00001)
        for tri in tris:
            a,b,c = [ids[orig_v[i][0]] for i in tri]
            A,B,C = [vertices[i] for i in (a,b,c)]
            mid = (A+B+C)/3
            if any(math.hypot(mid.x-x,mid.z-CENTRE_Z)<5.15*math.cos(math.pi/COUNT) for x in CENTRES):
                continue
            faces.append((a,b,c) if (B-A).cross(C-A).y*cap.normal.y>0 else (a,c,b))
            uv_faces.append(None)
            smooth.append(False)
    for low,high in zip(*rims):
        for i in range(COUNT):
            k = (i+1)%COUNT
            # The old folded housing is wound outwards on its camera-far side.
            faces.append((low[i],high[i],high[k],low[k]))
            uv_faces.append(None)
            smooth.append(True)
    result = bpy.data.meshes.new(mesh.name+" pierced")
    result.from_pydata(vertices,[],faces)
    result.materials.append(mesh.materials[0])
    result.update()
    uv = result.uv_layers.new(name=old_uv.name if old_uv else "UVMap")
    for p,mapping,sm in zip(result.polygons,uv_faces,smooth):
        p.use_smooth = sm
        for index,j in enumerate(p.loop_indices):
            v = vertices[result.loops[j].vertex_index]
            uv.data[j].uv = mapping[index] if mapping else (v.x/18.,v.z/18.)
    obj.data = result
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)


def spin(obj, x, profile, materials, tilt=0., grooves=(), material_rows=None, vanes=False):
    """A closed turned profile. The two swivels share the sleeve axis down to the rear baffle."""
    vertices, faces, bands = [], [], []
    angle = math.radians(tilt)
    def point(r,theta,d):
        across,up = r*math.cos(theta),r*math.sin(theta)
        # Pivot at the spherical seat behind the flange.
        along = d+1.
        return (x+across,FACE_Y-1.+along*math.cos(angle)-up*math.sin(angle),
                CENTRE_Z+along*math.sin(angle)+up*math.cos(angle))
    rings=[]
    for row,(radius,depth) in enumerate(profile):
        if radius==0:
            rings.append([len(vertices)]*COUNT)
            vertices.append(point(0,0,depth))
            continue
        ring=[]
        for j in range(COUNT):
            theta=math.tau*j/COUNT
            # Shallow concave thumb flutes stop at the continuous mouth edge.
            relief=.088*(.5+.5*math.cos(12*theta))**2 if row in grooves else 0.
            ring.append(len(vertices))
            vertices.append(point(radius-relief,theta,depth))
        rings.append(ring)
    for i,(a,b) in enumerate(zip(rings,rings[1:]+rings[:1])):
        for j in range(COUNT):
            k=(j+1)%COUNT
            f=list(dict.fromkeys((a[j],a[k],b[k],b[j])))
            if len(f)>2:
                faces.append(f)
                bands.append(i)
    if vanes:
        # Airfoil ends seat inside the spun duct's wall by 0.02 cm. They rotate
        # with the ball, leaving the centre and both side passages open.
        foil=[(-2.48,-.01),(-2.49,.03),(-2.57,.082),(-2.76,.127),
              (-2.95,.139),(-2.97,.12),(-2.81,.060),(-2.57,-.013)]
        for height in (-1.10,1.10):
            ends=[[],[]]
            for d,dz in foil:
                z=height+dz
                r=3.12+(d+2.35)*(.12/1.44)
                dx=math.sqrt(r*r-z*z)
                for side in range(2):
                    ends[side].append(len(vertices))
                    vertices.append(point(r,math.atan2(z,dx if side else -dx),d))
            faces.extend((ends[0][::-1],ends[1]))
            bands.extend((-1,-1))
            for j in range(len(foil)):
                k=(j+1)%len(foil)
                faces.append((ends[0][j],ends[0][k],ends[1][k],ends[1][j]))
                bands.append(-1)
    mesh = bpy.data.meshes.new(obj.name+" turned")
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    # Fix winding for the solid, including the annular bore, before assigning bands.
    for m in materials:
        mesh.materials.append(bpy.data.materials[m])
    uv=mesh.uv_layers.new(name="UVMap")
    for p,i in zip(mesh.polygons,bands):
        p.material_index=(material_rows or {}).get(i,0)
        p.use_smooth=i>=0
        for j in p.loop_indices:
            v=vertices[mesh.loops[j].vertex_index]
            uv.data[j].uv=(v[0]/18.,v[2]/18.)
    import bmesh
    topology=bmesh.new()
    topology.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(topology,faces=topology.faces)
    topology.to_mesh(mesh)
    topology.free()
    mesh.update()
    mesh.set_sharp_from_angle(angle=math.radians(34))
    # New positions above are in ship space; preserve the existing object's transform.
    mesh.transform(obj.matrix_world.inverted())
    old=obj.data
    obj.data=mesh
    if old.users==0:
        bpy.data.meshes.remove(old)


def apply():
    changes=[]
    def note(obj,action):
        changes.append(dict(module=obj.users_collection[0].name,object=obj.name,action="edit",detail=action))
    for name in ("Starboard | gasper panel","Sidewall service | recessed base"):
        obj=bpy.data.objects[name]
        punch_backing(obj)
        note(obj,"Pierce two 10.30 cm through-bores behind the existing panel opening")
    for suffix,x,tilt in (("",CENTRES[0],-7.),(".001",CENTRES[1],5.)):
        def piece(prefix,name,profile,mats,action,**options):
            obj=bpy.data.objects[prefix+"Cabin air | "+name+suffix]
            spin(obj,x,profile,mats,**options)
            note(obj,action)
        piece("Inboard | ","retaining bezel",
              [(5.30,-.04),(5.72,-.04),(5.82,-.012),(6.10,-.012),(6.23,.06),
               (6.23,.16),(6.13,.26),(5.61,.26),(5.52,.22),(5.32,.12)],
              [RAIL,ALLOY],"Form the narrow stationary seating flange",material_rows={5:1})
        piece("","retaining bezel",[(0,-5.65),(4.38,-5.65),(5.115,-4.76),(5.115,-.12),
              (5.52,-.095),(5.52,-.055),(5.31,.07),(5.00,.07),(4.94,-.02),
              (4.98,-2.03),(4.81,-4.43),(4.08,-5.25),(0,-5.25)],
              [SEAL],"Fit the inset swivel bearing and the closed rear plenum")
        piece("Inboard | ","aimable gasper",[(4.27,-.97),(4.64,-.69),(4.79,-.38),
              (4.79,-.04),(4.71,.23),(4.54,.46),(4.48,.68),(4.41,.77),
              (4.22,.77),(4.12,.67),(3.72,.49),(3.58,.31),(3.51,-.20),(3.46,-.93)],
              [DUCT,ALLOY],"Turn an aimable nozzle with 12 shallow finger flutes and narrow metal lip",
              tilt=tilt,grooves=(3,4,5),material_rows={6:1,7:1,8:1})
        piece("","aimable gasper",[(3.43,-.96),(4.24,-.99),(4.08,-1.48),
              (3.74,-2.03),(3.40,-2.24),(3.26,-2.13),(3.29,-1.36)],
              [DUCT],"Form the rear taper behind the swivel",tilt=tilt)
        piece("Inboard | ","dark throat",[(3.22,-2.16),(3.39,-2.27),(3.34,-3.79),
              (3.21,-3.90),(3.04,-3.90),(2.98,-3.79),(3.10,-2.35)],
              [RAIL,DUCT],"Extend the air passage into the wall and seat its paired flow vanes",
              tilt=tilt,vanes=True,material_rows={-1:1})
        piece("","dark throat",[(0,-4.69),(3.32,-4.69),(3.32,-3.95),(3.04,-3.95),
              (2.95,-4.02),(2.87,-4.18),(2.40,-4.26),(0,-4.26)],
              [SEAL],"Close the far bend behind the deep throat",tilt=tilt)
    bpy.context.view_layer.update()
    return changes
