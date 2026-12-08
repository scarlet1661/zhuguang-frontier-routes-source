"""Pressure formed seat-pan returns and the entry-side headliner joints, in hull cm."""
import math

import bmesh
import bpy
from mathutils import Vector


SEAT = "R8 | Seat rear and entry"
LINER = "R8 | Headliner junction"


def build():
    if any(bpy.data.collections.get(name) for name in (SEAT, LINER)):
        raise ValueError("R8 seat/entry fittings already exist")
    graph = bpy.context.evaluated_depsgraph_get()
    groups = []
    for name in (SEAT, LINER):
        collection = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(collection)
        groups.append(collection)
    chair, roof = groups
    mats = bpy.data.materials
    pan_mat = mats["K01 seat service | stamped graphite back pan"]
    isolator = mats["K01 seat service | neck bushes and edge welt"]
    rail_mat = mats["Cabin | charcoal anodised rail"]
    skin_mat = mats["Cabin | warm grey glass-reinforced trim"]
    joint_mat = mats["Cabin | compressed shadow seal"]

    def closed_section(name, group, rings, materials, section_ids, loop=False):
        """Caps at actual ends. Each object is separately removable in the source."""
        n, count = len(rings[0]), len(rings)
        faces, slots = [], []
        for i in range(count if loop else count-1):
            j = (i+1) % count
            for a, index in enumerate(section_ids):
                b = (a+1) % n
                faces.append((i*n+a, j*n+a, j*n+b, i*n+b))
                slots.append(index)
        if not loop:
            faces += [tuple(reversed(range(n))), tuple(range((count-1)*n, count*n))]
            slots += [0, 0]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([p for ring in rings for p in ring], [], faces)
        for m in materials:
            mesh.materials.append(m)
        mesh.polygons.foreach_set("material_index", slots)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        for p in mesh.polygons:
            p.use_smooth = True
        mesh.update()
        mesh.set_sharp_from_angle(angle=math.radians(58))
        obj = bpy.data.objects.new(name, mesh)
        group.objects.link(obj)
        return obj

    def reader(name, axis, start):
        host = bpy.data.objects[name].evaluated_get(graph)
        inv = host.matrix_world.inverted()
        direction = (inv.to_3x3() @ axis).normalized()
        def cast(u, v, bury):
            origin = Vector((start,u,v)) if axis.x else Vector((u,v,start))
            hit,p,_,_ = host.ray_cast(inv@origin,direction)
            return host.matrix_world@p - axis*bury if hit else None
        return cast

    base = bpy.data.objects["Back | pressed access pan between hinge rails"]
    pan_hit = reader(base.name,Vector((1,0,0)),648)
    def pan(y,z,proud):
        p = pan_hit(y,z,proud)
        if p is None:
            raise ValueError(f"Rear pan is missing below y={y:.2f}, z={z:.2f}")
        return p

    # Use the outline of the ORIGINAL press, including its very slightly curved
    # upper and lower edges. Shorten towards the inside by a physical distance
    # rather than a percentage, so strip width is consistent around the elbows.
    edge = bpy.data.objects["Back | edge isolation"]
    perimeter = [edge.matrix_world@Vector(k.co[:3]) for k in edge.data.splines[0].points]
    if (perimeter[-1]-perimeter[0]).length < .001:
        perimeter.pop()
    rings=[]
    for i,p in enumerate(perimeter):
        prev,after=perimeter[i-1],perimeter[(i+1)%len(perimeter)]
        a=Vector((p.y-prev.y,p.z-prev.z)).normalized()
        b=Vector((after.y-p.y,after.z-p.z)).normalized()
        across=Vector((-a.y-b.y,a.x+b.x)).normalized()
        if across.dot(Vector((-p.y,114-p.z)))<0:
            across.negate()
        across/=max(abs(across.dot(Vector((-b.y,b.x)))),.4)
        profile=((.20,-.08),(.26,.07),(.37,.17),(.56,.18),(.72,.11),
                 (1.26,.065),(1.44,.018),(1.53,-.045))
        rings.append([pan(p.y+k*across.x,p.z+k*across.y,r) for k,r in profile])
    closed_section("Seat back | pinched pan hem and isolating seat",chair,rings,
                   (pan_mat,isolator),(1,1,0,0,0,0,0,0),True)

    # Shallow raised swages press load from the wider shoulder down towards the
    # narrower lumbar pan. Both the swage ends and its side roots die tangentially
    # into the unchanged stamping. The original longitudinal embosses stay visible.
    for side in (-1,1):
        rings=[]
        for i in range(81):
            t=i/80
            y=side*(3.95+14.0*(t*t*(3-2*t))+.75*math.sin(math.pi*t))
            z=109.5+31.1*t
            dy=side*(14.0*6*t*(1-t)+.75*math.pi*math.cos(math.pi*t))
            mag=math.hypot(dy,31.1)
            ae=31.1/mag
            az=-dy/mag
            taper=min(1,t/.115,(1-t)/.165)
            taper=taper*taper*(3-2*taper)
            width=.12+2.05*taper
            sec=((-1,-.042),(-.91,.002),(-.73,.12),(-.49,.46),(-.27,.60),
                 (.22,.63),(.52,.48),(.77,.13),(.91,.002),(1,-.042),(0,-.09))
            rings.append([pan(y+ae*u*width,z+az*u*width,
                              d*taper+(-.045+.034*d)*(1-taper)) for u,d in sec])
        closed_section("Seat back | "+("port" if side<0 else "starboard")+" shoulder-to-lumbar swage",
                       chair,rings,(pan_mat,),[0]*11)

    # A real undercut to lift the released cover; the four stock captive seats
    # still retain the pan. The opening below the lip is empty for fingertips.
    rings=[]
    for i in range(65):
        y=-8.7+17.4*i/64
        e=min(1,(8.7-abs(y))/2.0)
        e=e*e*(3-2*e)
        sag=.18*(y/8.7)**2
        profile=((149.23,-.065),(149.20,.19),(148.99,.43),(148.68,.83),
                 (147.80,1.46),(146.85,1.96),(146.41,2.02),(146.20,1.89),
                 (146.29,1.69),(146.73,1.66),(147.65,1.20),(148.52,.56),
                 (148.78,.19),(148.85,-.06))
        rings.append([pan(y,149.0+(z-149.0)*(.20+.80*e)+sag,h*e+(-.11+.035*h)*(1-e))
                      for z,h in profile])
    closed_section("Seat back | turned lift edge for released cover",chair,rings,
                   (pan_mat,),[0]*14)

    # Wiper lips register on the actual blind sockets, keeping the sliding
    # chrome stems and bushings apart. A seal over a headrest pin is not a bolt.
    for suffix in ("",".001"):
        socket=bpy.data.objects["Head | blind socket"+suffix]
        stem=bpy.data.objects["Head | height adjustment post"+suffix]
        corners=[socket.matrix_world@Vector(v) for v in socket.bound_box]
        centre=sum(corners,Vector())/len(corners)
        bottom=min(p.z for p in corners)
        width=max(p.y for p in corners)-min(p.y for p in corners)
        verts=[stem.matrix_world@v.co for v in stem.data.vertices]
        stem_radius=max(math.hypot(v.x-centre.x,v.y-centre.y) for v in verts)
        inner=stem_radius+.08
        outer=width*.46
        rings=[]
        for j in range(64):
            a=math.tau*j/64
            profile=((inner,.09),(outer-.13,.10),(outer,.016),(outer-.035,-.24),
                     (outer-.25,-.40),(inner+.08,-.40),(inner,-.31))
            rings.append([(centre.x+radius*math.cos(a),centre.y+radius*math.sin(a),bottom+h)
                          for radius,h in profile])
        closed_section("Seat back | upper guide wiper"+suffix,chair,rings,(isolator,),[0]*7,True)

    # Each scarf captures a headliner edge against its canted original side
    # return. It finishes before the expansion rib and starts past the closed
    # entry frame. Headroom and door width can be measured directly on the result.
    for side,tag,part,wall_name in ((-1,"starboard","143","Right"),(1,"port","141","Left")):
        head=reader("Hull lining | Cockpit_n00"+part+"_roof_1",Vector((0,0,1)),198)
        sidewall=reader("Hull lining | CockpitWallReturn"+wall_name,Vector((0,0,1)),198)
        def substrate(x,y,depth):
            hits=[p for p in (head(x,side*y,depth),sidewall(x,side*y,depth)) if p is not None]
            if not hits:
                raise ValueError(f"Entry headliner missing at {x} / {side*y}")
            return min(hits,key=lambda p:p.z)
        rings=[]
        for i in range(83):
            t=i/82
            x=461.4+121.1*t
            t_end=min(1,t/.032,(1-t)/.037)
            t_end=t_end*t_end*(3-2*t_end)
            sec=((159.1,-.065),(159.3,.026),(159.7,.19),(161.15,.30),
                 (163.15,.33),(163.55,.23),(163.78,.25),(164.14,.52),
                 (164.46,.55),(165.12,.4),(168.20,.37),(169.40,.17),
                 (170.0,.018),(170.15,-.095),(164.8,-.19))
            rings.append([substrate(x,164.3+(y-164.3)*(.72+.28*t_end),
                                    proud*t_end+(-.07+.04*proud)*(1-t_end)) for y,proud in sec])
        closed_section("Entry liner | "+tag+" captured roof-to-cheek return",roof,rings,
                       (skin_mat,rail_mat,joint_mat),(0,0,0,0,0,2,1,1,1,0,0,0,0,0,0))
    return tuple(groups)
