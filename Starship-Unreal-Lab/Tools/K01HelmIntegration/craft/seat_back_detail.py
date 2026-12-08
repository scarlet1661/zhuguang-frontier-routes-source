"""Removable shoulder-web chafe guards and the captured return of the headrest cover.

Made against the evaluated R6 fitted assembly, in K-01 centimetres. The broad
back-access pan is pressed rigid material. It deliberately carries no stitching.
"""
import math

import bmesh
import bpy
from mathutils import Vector


GROUP = "R7 | Seat back finish"


def build():
    if bpy.data.collections.get(GROUP):
        raise ValueError("Seat back finish already exists")
    group = bpy.data.collections.new(GROUP)
    bpy.context.scene.collection.children.link(group)
    graph = bpy.context.evaluated_depsgraph_get()
    library = bpy.data.materials
    web = library["K01 seat service | olive harness webbing"]
    woven_edge = library["K01 seat service | harness black selvedge"]
    thread = library["K01 seat service | bound hem thread"]
    binding = library["K01 seat service | turned indigo gusset"]

    def surface_reader(name):
        host = bpy.data.objects[name].evaluated_get(graph)
        inv = host.matrix_world.inverted()
        direction = (inv.to_3x3() @ Vector((1, 0, 0))).normalized()

        def hit(y, z):
            ok, p, _, _ = host.ray_cast(inv @ Vector((640, y, z)), direction)
            if not ok:
                raise ValueError(f"{name} missing under trim at y={y:.3f}, z={z:.3f}")
            return host.matrix_world @ p
        return hit

    def mesh(name, verts, faces, materials, slots):
        data = bpy.data.meshes.new(name)
        data.from_pydata(verts, [], faces)
        for mat in materials:
            data.materials.append(mat)
        data.polygons.foreach_set("material_index", slots)
        editable = bmesh.new()
        editable.from_mesh(data)
        bmesh.ops.recalc_face_normals(editable, faces=editable.faces)
        editable.to_mesh(data)
        editable.free()
        for p in data.polygons:
            p.use_smooth = True
        data.update()
        o = bpy.data.objects.new("Seat finish | " + name, data)
        group.objects.link(o)
        return o

    def loft(name, rows, materials, section_slots, closed=False):
        n, m = len(rows[0]), len(rows)
        faces, slots = [], []
        for i in range(m if closed else m - 1):
            j = (i + 1) % m
            for a in range(n):
                b = (a + 1) % n
                faces.append((i*n+a, j*n+a, j*n+b, i*n+b))
                slots.append(section_slots[a])
        if not closed:
            faces.extend((tuple(reversed(range(n))), tuple(range((m-1)*n, m*n))))
            slots.extend((0, 0))
        return mesh(name, [p for row in rows for p in row], faces, materials, slots)

    for side in ("port", "starboard"):
        y0 = -18.65 if side == "port" else 18.65
        belt = surface_reader("Harness | " + side + " over-shoulder web to rail")
        def at(u, z, proud):
            return belt(y0+u, z) - Vector((proud, 0, 0))

        # Wrap each original selvedge, leaving the olive web visible all the way
        # over the seat crown. Ends lie in the web; the load path and pin stay clear.
        for sign in (-1, 1):
            rows = []
            for k in range(57):
                f = k/56
                z = 144.20 + 9.52*f
                tapered = min(1, f/.045, (1-f)/.085)
                sec = [(1.69,-.029), (1.69,.032), (1.76,.122), (1.89,.166),
                       (2.09,.132), (2.17,.047), (2.17,-.047)]
                rows.append([at(sign*(1.95+(u-1.95)*(.42+.58*tapered)), z,
                                -.018+(relief+.018)*tapered) for u, relief in sec])
            loft(side+" shoulder guard, bound "+("inner" if sign<0 else "outer")+" edge",
                 rows, [woven_edge], [0]*7)

        # The doubled part is confined to where the rear end folds around the
        # spindle. A slightly cambered upper mouth stops before the flexible crown.
        rows = []
        for k in range(29):
            f = k/28
            row = []
            for u, relief in [(-1.87,-.042),(-1.87,.038),(-1.72,.115),
                              (-1.28,.14),(0,.15),(1.28,.14),(1.72,.115),
                              (1.87,.038),(1.87,-.042),(0,-.048)]:
                z = 144.42 + f*(3.96+.26*(1-(u/1.87)**2))
                ease = min(1,.28+f*11,.45+(1-f)*14)
                row.append(at(u,z,relief*ease))
            rows.append(row)
        loft(side+" folded spindle sleeve", rows, [web,woven_edge], [1,1,0,0,0,0,1,1,1,1])

        # Close the sleeve with a box and opposed diagonals. Each stitch end
        # passes through the fabric; only the curved span stands above the web.
        paths = [((-1.43,145.05),(-1.43,147.89)), ((1.43,145.05),(1.43,147.89)),
                 ((-1.43,145.05),(1.43,145.05)), ((-1.43,147.89),(1.43,147.89)),
                 ((-1.32,145.23),(1.32,147.69)), ((1.32,145.23),(-1.32,147.69))]
        verts, faces = [], []
        for a,b in paths:
            du, dz = b[0]-a[0], b[1]-a[1]
            length = math.hypot(du,dz)
            count = max(1, round(length/.46))
            for i in range(count):
                first=len(verts)
                for t, radius, lift in ((.05,.012,.08),(.14,.059,.168),(.40,.065,.206),
                                        (.68,.059,.168),(.77,.012,.08)):
                    f = (i+t)/count
                    u, z = a[0]+du*f, a[1]+dz*f
                    for j in range(6):
                        w = radius*math.sin(math.tau*j/6)
                        verts.append(at(u-dz/length*w, z+du/length*w,
                                        lift+radius*math.cos(math.tau*j/6)))
                for k in range(4):
                    for j in range(6):
                        p=first+k*6
                        faces.append((p+j,p+(j+1)%6,p+6+(j+1)%6,p+6+j))
                faces.extend((tuple(reversed(range(first,first+6))),tuple(range(first+24,first+30))))
        mesh(side+" stitched spindle sleeve joint", verts, faces, [thread], [0]*len(faces))

    # Trace the original moulded carrier backwards from its pad capture welt.
    # The inboard edge lands on the rigid dish. The other edge tucks into the
    # existing welt which already turns under the pad. Nothing projects beyond
    # the padded cheek. This is a continuous, separately removable bound return.
    rear = surface_reader("Head | dished moulded rear carrier and returned lip")
    welt = bpy.data.objects["Head | cover return at carrier"]
    seam = [welt.matrix_world @ Vector(p.co[:3]) for p in welt.data.splines[0].points]
    if (seam[-1]-seam[0]).length<.001:
        seam.pop()
    rows=[]
    for q in seam:
        ring=[]
        for f, proud in ((.918,-.075),(.920,.012),(.929,.145),(.950,.185),
                         (.976,.16),(.992,.09),(.999,-.08),(.966,-.1)):
            y,z=q.y*f,171.3+(q.z-171.3)*f
            if f>.994:
                ring.append(Vector((q.x+.025,y,z)))
            else:
                ring.append(rear(y,z)-Vector((proud,0,0)))
        rows.append(ring)
    loft("headrest cover, continuous captured bound return",rows,[binding,woven_edge],
         [1,1,0,0,0,1,1,1],closed=True)
    return group
