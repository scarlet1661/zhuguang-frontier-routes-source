"""R13 seat retrofit blank, reading-light housings, and lower sidewall joint ferrules. Hull cm."""
import math

import bmesh
import bpy
from mathutils import Vector, geometry


GROUP = "R13 | Cabin finish interfaces"
RETIRED = tuple(f"part_{i:05}" for i in (1172, 1173, 1174, 1175, 2283, 2284, 2285, 2286))


def build():
    if bpy.data.collections.get(GROUP):
        raise ValueError("R13 cabin finish already present")
    group = bpy.data.collections.new(GROUP)
    bpy.context.scene.collection.children.link(group)
    names = ("Cabin | warm grey glass-reinforced trim", "Cabin | charcoal anodised rail",
             "Cabin | compressed shadow seal", "E2 | bead blasted alloy",
             "K01 seat service | stamped graphite back pan")
    materials = [bpy.data.materials[name] for name in names]

    def make_mesh(name, points, faces, slots):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(points, [], faces)
        for mat in materials:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index', slots)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        uv = mesh.uv_layers.new(name="UVMap")
        for face in mesh.polygons:
            face.use_smooth = len(face.vertices)==4
            axis = max(range(3), key=lambda k: abs(face.normal[k]))
            u, v = ((1,2),(0,2),(0,1))[axis]
            for i in face.loop_indices:
                pos = mesh.vertices[mesh.loops[i].vertex_index].co
                uv.data[i].uv = pos[u]/22, pos[v]/22
        mesh.set_sharp_from_angle(angle=math.radians(40))
        obj = bpy.data.objects.new(name, mesh)
        group.objects.link(obj)
        return obj

    def sweep(name, rows, slots, cyclic=False):
        n, count = len(rows[0]), len(rows)
        faces, ids = [], []
        for i in range(count if cyclic else count-1):
            other = (i+1)%count
            for j, material in enumerate(slots):
                k = (j+1)%n
                faces.append((i*n+j,i*n+k,other*n+k,other*n+j))
                ids.append(material)
        if not cyclic:
            faces.extend((tuple(reversed(range(n))),tuple(range(n*(count-1),n*count))))
            ids.extend((slots[0],slots[0]))
        return make_mesh(name, [p for row in rows for p in row], faces, ids)

    def circle(x,y,r,z,n):
        return [(x+r*math.cos(i*math.tau/n),y+r*math.sin(i*math.tau/n),z) for i in range(n)]

    # Four retained landing feet carry the new rails. Blank off the former
    # central seat attachment on the existing deck, with four real countersinks.
    # Each hole is a constrained edge in both sheet faces; its head has a recessed slot.
    cx, cy, zfloor = 725., 0., 1.65
    bore_centres = [(cx+17*math.cos(a),cy+17*math.sin(a)) for a in
                    (math.pi*.25,math.pi*.75,math.pi*1.25,math.pi*1.75)]
    radius = 21.65
    outline = circle(cx,cy,radius,0,96)
    rings = [outline]+[circle(x,y,.66,0,32) for x,y in bore_centres]
    flat = [Vector(p[:2]) for ring in rings for p in ring]
    edges, first = [], 0
    for ring in rings:
        edges.extend((first+i,first+(i+1)%len(ring)) for i in range(len(ring)))
        first += len(ring)
    coords, _, tris, _, _, _ = geometry.delaunay_2d_cdt(flat,edges,[],0,.000003)
    def key(x,y,z):
        return (round(x,5),round(y,5),round(z,5))
    points,indices,faces,slots = [],{},[],[]
    def emit(polygon,slot):
        face = []
        for p in polygon:
            k=key(*p)
            if k not in indices:
                indices[k]=len(points)
                points.append(k)
            face.append(indices[k])
        faces.append(face)
        slots.append(slot)
    for tri in tris:
        xy=[coords[i] for i in tri]
        mid=sum(xy,Vector((0,0)))/3
        if any(math.hypot(mid.x-x,mid.y-y)<.653 for x,y in bore_centres):
            continue
        for z,slot in ((zfloor+.31,4),(zfloor+.055,4)):
            emit([(v.x,v.y,z) for v in xy],slot)
    def join_rings(shape,slot):
        for i,p in enumerate(shape[0]):
            j=(i+1)%len(shape[0])
            emit([p,shape[0][j],shape[1][j],shape[1][i]],slot)
    # Top / bottom edge keys must use the exact same Blender single-precision XY.
    def cast(loop):
        return [(float(Vector((x,y)).x),float(Vector((x,y)).y),z) for x,y,z in loop]
    outer=[cast(circle(cx,cy,r,zfloor+h,96)) for r,h in
           ((radius,.31),(21.80,.27),(21.88,.16),(21.85,.08),(radius,.055))]
    for u,v in zip(outer,outer[1:]):
        join_rings((u,v),4)
    for x,y in bore_centres:
        bore=[cast(circle(x,y,r,zfloor+h,32)) for r,h in
              ((.66,.31),(.64,.28),(.49,.11),(.51,.055),(.66,.055))]
        for u,v in zip(bore,bore[1:]):
            join_rings((u,v),3)
    make_mesh("Seat retrofit | four-bore deck closure",points,faces,slots)
    seal=[circle(cx,cy,r,zfloor+h,96) for r,h in
          ((21.39,-.04),(21.97,-.04),(22.03,.025),(21.96,.10),(21.39,.10))]
    sweep("Seat retrofit | compressed perimeter bead",list(zip(*seal)),[2]*5,True)
    # Perimeter, annulus and sunken screwdriver recess form a single closed head.
    for i,(x,y) in enumerate(bore_centres):
        N=32
        loops=[circle(x,y,r,zfloor+h,N) for r,h in
               ((.435,.06),(.47,.11),(.585,.237),(.586,.270),(.548,.297))]
        for depth, half_w, length in ((.297,.085,.41),(.212,.066,.37)):
            loops.append([(x+length*math.cos(a*math.tau/N),y+half_w*math.sin(a*math.tau/N),zfloor+depth) for a in range(N)])
        verts=[p for ring in loops for p in ring]
        faces=[(a*N+j,a*N+(j+1)%N,(a+1)*N+(j+1)%N,(a+1)*N+j) for a in range(6) for j in range(N)]
        faces.extend((tuple(reversed(range(N))),tuple(range(6*N,7*N))))
        make_mesh(f"Seat retrofit | flush recessed fixing {i+1}",verts,faces,[3]*(5*N)+[1]*N+[1,1])

    def rounded(w,h,r,z,side):
        result=[]
        for q,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            for i in range(13):
                a=(q+i/12)*math.pi/2
                result.append((605+sx*(w/2-r)+r*math.cos(a),side*125+sy*(h/2-r)+r*math.sin(a),z))
        return result

    for side,tag in ((-1,"Starboard"),(1,"Port")):
        # The luminous stock extrusion has a 190 x 5 cm footprint. Keep it
        # untouched; the new single folded bezel replaces both independent rails.
        sizes=((193.0,9.0,2.30,242.63),(193.0,9.0,2.30,242.31),
               (192.88,8.88,2.24,242.18),(192.51,8.51,2.055,242.10),
               (192.28,8.28,1.94,242.03),(192.08,8.08,1.84,241.84),
               (191.60,7.60,1.60,241.35),(191.29,7.29,1.445,241.17),
               (191.02,7.02,1.31,241.10),(190.79,6.79,1.195,241.14),
               (190.42,5.38,.34,241.23),(190.38,5.34,.32,241.32),
               (190.38,5.34,.32,242.63))
        shell=[rounded(w,h,r,z,side) for w,h,r,z in sizes]
        sweep(tag+" light | one-piece radiused lens surround",list(zip(*shell)),
              [2,2,2,0,0,0,0,1,1,1,1,1,0],True)

        # The two pre-existing extruded expansion lips gradually disappear into
        # the original kick moulding. A swaged terminal captures both on a
        # measured cross-section of the real wall, before their exposed fork.
        host=bpy.data.objects["Hull lining | CockpitWallReturn"+("Right" if side<0 else "Left")]
        web=bpy.data.objects["Sidewall | pierced continuous inner web"+("" if side<0 else ".001")]
        for sx in (586.6,635.5):
            rows=[]
            for z,w,h in ((117.4,.94,.14),(117.53,1.10,.24),(117.9,1.30,.32),
                          (119.,1.46,.39),(121.,1.62,.47),(123.4,1.95,.73),
                          (125.,2.09,1.13),(126.4,2.22,1.41),(127.3,2.28,1.48),
                          (128.2,2.28,1.42),(128.9,2.23,1.36),(129.35,2.16,1.30),
                          (129.64,2.12,1.27),(129.81,2.09,1.22)):
                row=[]
                for u,f in ((-1,-.07),(-1,.12),(-.95,.41),(-.85,.78),(-.72,.95),
                            (-.54,1),(-.32,.86),(-.14,.79),(.14,.79),(.32,.86),(.54,1),
                            (.72,.95),(.85,.78),(.95,.41),(1,.12),(1,-.07)):
                    x=sx+u*w
                    hits=[]
                    for ob in (host,web):
                        m=ob.matrix_world;inv=m.inverted()
                        ok,p,_,_=ob.ray_cast(inv@Vector((x,side*190,z)),inv.to_3x3()@Vector((0,side,0)))
                        if ok:hits.append(abs((m@p).y))
                    if not hits:raise ValueError(("Sidewall surface is missing",tag,x,z))
                    y=min(hits)-(h*f if f>0 else -.08)
                    row.append((x,side*y,z))
                rows.append(row)
            sweep(tag+f" wall joint {int(sx)} | lower formed receiver",rows,[1]*15+[2])
    for name in RETIRED:
        original=bpy.data.objects.get(name)
        if original is not None:
            original.hide_render=True
            original.hide_set(True)
    return group
