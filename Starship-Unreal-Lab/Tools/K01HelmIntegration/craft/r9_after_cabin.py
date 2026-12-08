"""Serviceable rear pressure-bulkhead trim, return-air filter, and seat track end fittings.
All dimensions in K01 hull cm. Base R8 remains editable; source group boundaries are stable.
"""
import math

import bmesh
import bpy
from mathutils import Vector


REAR = "R9 | Rear cabin liner"
RAILS = "R9 | Seat track fittings"


def build():
    if any(bpy.data.collections.get(name) for name in (REAR, RAILS)):
        raise ValueError("R9 rear cabin fittings already exist")
    groups = []
    for name in (REAR, RAILS):
        group = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(group)
        groups.append(group)
    rear, running = groups
    mats = bpy.data.materials
    paint = mats["Cabin | warm grey glass-reinforced trim"]
    dark = mats["Cabin | charcoal anodised rail"]
    seal = mats["Cabin | compressed shadow seal"]
    steel = mats["K01 seat service | stamped graphite back pan"]
    rubber = mats["K01 seat service | neck bushes and edge welt"]
    group = rear

    def skin(name, rings, materials, slots, cyclic=False):
        """Closed profile sweeps; hard designed breaks and a metric UV projection per face."""
        width = len(rings[0])
        count = len(rings)
        faces, ids = [], []
        for row in range(count if cyclic else count-1):
            following = (row+1) % count
            for col, slot in enumerate(slots):
                other = (col+1) % width
                faces.append((row*width+col, row*width+other, following*width+other, following*width+col))
                ids.append(slot)
        if not cyclic:
            faces.extend((tuple(reversed(range(width))), tuple(range(width*(count-1), width*count))))
            ids.extend((0,0))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([v for ring in rings for v in ring], [], faces)
        for m in materials:
            mesh.materials.append(m)
        mesh.polygons.foreach_set("material_index", ids)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        uv = mesh.uv_layers.new(name="UVMap")
        for f in mesh.polygons:
            f.use_smooth = len(f.vertices)==4
            perp = max(range(3),key=lambda k:abs(f.normal[k]))
            u,v = ((1,2),(0,2),(0,1))[perp]
            for li in f.loop_indices:
                co = mesh.vertices[mesh.loops[li].vertex_index].co
                uv.data[li].uv = (co[u]/24,co[v]/24)
        mesh.set_sharp_from_angle(angle=math.radians(48))
        obj = bpy.data.objects.new(name,mesh)
        group.objects.link(obj)
        return obj

    # Native aft-side shells span |Y|92..200 at X451.5. On either side of
    # the leaves each formed frame nests between the jamb and the outboard return.
    def rounded_outline(w,h,r):
        pts=[]
        for sx,sz,quarter in ((1,1,0),(-1,1,1),(-1,-1,2),(1,-1,3)):
            for j in range(13):
                a=(quarter+j/12)*math.pi/2
                pts.append((sx*(w/2-r)+r*math.cos(a),sz*(h/2-r)+r*math.sin(a)))
        return pts

    for side,tag in ((-1,"starboard"),(1,"port")):
        substrate = 451.5
        for w in (105,140,185):
            host = bpy.data.objects["Hull lining | CockpitMesh_"+("1046" if side<0 else "1024")]
            inv=host.matrix_world.inverted()
            hit,p,_,_=host.ray_cast(inv@Vector((500,side*w,113)),inv.to_3x3()@Vector((-1,0,0)))
            if not hit or abs((host.matrix_world@p).x-substrate)>.12:
                raise ValueError("Entry liner foundation missing: "+tag)
        def rearwall(u,z,d):
            return (substrate+d,side*u,z)
        def rim(name, cy, cz, width, height, radius, section, mater, slots):
            contours=[rounded_outline(width-2*k,height-2*k,max(.38,radius-k)) for k,d in section]
            rings=[[rearwall(cy+loop[i][0],cz+loop[i][1],d) for loop,(_,d) in zip(contours,section)]
                   for i in range(len(contours[0]))]
            return skin(tag+" | "+name,rings,mater,slots,True)

        # The stock openings / jamb; widening or punching through this wall
        # would change the pressure boundary. The inlet draws around a stand-off
        # filter tray into open upper/lower plenum channels.
        cy,cz=151,131
        bezel=((0,-.14),(.20,.12),(.46,.31),(.84,.29),(1.10,.21),
               (1.45,.60),(2.18,1.48),(3.28,2.06),(3.84,2.03),
               (4.07,1.73),(4.18,.8),(4.38,.20),(4.34,-.14))
        rim("returned service recess pressing",cy,cz,82,61,6.3,bezel,
            (paint,dark,seal),(0,0,0,2,2,0,0,0,0,1,1,1,0))
        if side<0:
            # An open louvre with both free ends actually entering the edge
            # runners. Rounded hems catch a thin highlight independently of the throat.
            for n in range(8):
                z=108.2+n*6.15
                w=35.95 if n in (0,7) else 36.7
                profile=((.25,1.09),(.52,1.18),(2.45,3.18),(2.77,4.19),
                         (2.54,4.65),(2.24,4.72),(1.98,4.53),(2.01,4.05),
                         (.10,1.85),(-.10,1.28))
                rings=[]
                for center in (-w,-w+.55,-w+1.5,0,w-1.5,w-.55,w):
                    turned = max(0,(abs(center)-w+2)/2)
                    rings.append([rearwall(cy+center,z+dz,d-.85*turned) for dz,d in profile])
                skin(tag+f" | open filter louvre {n+1:02}",rings,(steel,dark),(1,0,0,0,0,0,1,1,1,1))
            for orient in (-1,1):
                rings=[]
                for offset in (-25.05,-24,-18,18,24,25.05):
                    w=36.78 if abs(offset)<24 else 35.9
                    sec=((-1.0,.00),(-.95,.56),(-.69,1.13),(-.24,2.90),(-.02,3.11),
                         (.58,3.04),(.81,2.77),(.76,.80),(1.03,.14),(1.0,-.13))
                    rings.append([rearwall(cy+orient*(w+a),cz+offset,d) for a,d in sec])
                skin(tag+" | filter side runner "+str(orient),rings,(dark,),[0]*len(sec))
            # The washable pleats terminate short of the two lateral return paths.
            for line in range(32):
                p=cy-34.55+line*2.22
                sec=((-1.12,-.10),(-1.10,.45),(-.42,.95),(0,1.02),(.42,.95),(1.09,.45),(1.11,-.10))
                skin(tag+f" | cartridge pleat {line+1:02}",
                     [[rearwall(p+a,cz+b,d) for a,d in sec] for b in (-23.6,23.6)],
                     (seal,),[0]*len(sec))
        else:
            # One watertight pressed blank runs from the outside return over
            # the crown and physically down into the undercut finger cup.
            profile=((4.44,-.12),(4.52,.38),(4.56,1.08),(4.91,1.46),
                     (5.45,1.57),(6.7,1.88),(8.4,2.12))
            contours=[rounded_outline(82-2*k,61-2*k,max(.9,6.3-k)) for k,_ in profile]
            loops=[[rearwall(cy+u,cz+z,d) for u,z in loop] for loop,(_,d) in zip(contours,profile)]
            for width,height,radius,d,zc in ((49,32,5,2.37,-3.3),(32,16,4.7,2.67,-8.6),
                (24,10.4,4.20,2.82,-11.4),(22,8.25,3.8,2.90,-11.9),
                (20.35,6.75,3.0,2.71,-12.0),(19.85,6.49,2.84,2.39,-12.0),
                (19.84,6.64,2.80,1.75,-11.92),(20.12,7.0,2.95,1.07,-11.67),
                (19.96,6.85,2.89,.52,-11.64),(18.98,5.78,2.36,.25,-11.73),
                (17.64,4.82,2.10,.17,-11.77)):
                contour=rounded_outline(width,height,radius)
                loops.append([rearwall(cy+u,cz+zc+z,d) for u,z in contour])
            skin(tag+" | electrical-access formed lid",loops,(steel,),[0]*len(loops[0]))
        # Triangular folded end closeout on the lower kick shelf. It turns
        # smoothly out of the service wall and runs to the first expansion rib.
        rings=[]
        for j in range(59):
            t=j/58
            x=460.2+121.6*t
            run=min(1,t/.06,(1-t)/.09)
            run=run*run*(3-2*run)
            sect=((207.8,107.0),(207.25,107.8),(206.85,108.4),(206.6,108.68),
                  (206.4,108.59),(206.22,108.15),(206.2,106.42),
                  (207.01,105.11),(208.48,104.59),(209.45,104.36),
                  (210.65,104.29),(210.64,104.01),(208.1,104.06),(207.8,104.34))
            rings.append([(x,side*(207.6+(y-207.6)*(.25+.75*run)),104.3+(z-104.3)*(.18+.82*run)) for y,z in sect])
        skin(tag+" | lower sidewall kick-shelf rolled corner",rings,(paint,dark),[0,0,0,0,0,0,1,1,0,0,0,0,0,0])

    group = running
    # Rear ends of the fixed tracks are supported to the real through-deck pads.
    # Folded webs wrap the back of the existing uprights without entering the
    # carriage. The polyurethane stop pad sits on the rail tongue ahead of the return.
    for side,tag in ((-1,"starboard"),(1,"port")):
        yc=side*29
        def track(x,width,z):
            return (x,yc+side*width,z)
        # The foot end fans out on the mounting pad; top ends tuck under the
        # stock saddle, leaving old anchor head access clear on both sides.
        outline=((682.0,2.81,1.0),(681.1,3.18,.98),(680.0,4.22,.94),
                 (677.7,7.4,.84),(676.9,12.8,.73),(677.0,23.6,.64),
                 (677.45,29.6,.71),(679.1,33.85,.94),(680.0,35.0,.96))
        for flank in (-1,1):
            rings=[]
            for x,z,spread in outline:
                profile=((-2.28,-.02),(-1.97,.16),(-1.46,.24),(-.95,.39),
                         (-.62,.73),(-.29,.84),(.28,.85),(.78,.69),(1.33,.32),
                         (2.09,.15),(2.40,-.05),(2.31,-.27),(-2.23,-.27))
                rings.append([track(x+dx*spread,flank*(2.05+rise),z) for dx,rise in profile])
            skin(tag+" | heel-riser formed strengthening web "+str(flank),rings,(steel,),[0]*len(profile))
        toe=((670.03,36.23),(669.40,36.42),(669.0,37.05),(669.0,40.22),
             (669.32,41.10),(669.93,41.5),(671.65,41.52),(671.95,41.29),
             (671.83,41.09),(670.24,41.04),(670.0,40.81),(670,37.03),(670.26,36.82))
        rings=[]
        for y in (-5.03,-4.78,-4.0,4.0,4.78,5.03):
            lower=.30*max(0,abs(y)-4.1)
            rings.append([track(x+(lower if x<670 else 0),y,z) for x,z in toe])
        skin(tag+" | floor rail returned end shoe",rings,(dark,),[0]*len(toe))
        rings=[]
        pad=((672.01,41.38),(672.01,42.9),(672.32,43.29),(673.75,43.64),
             (674.13,43.47),(674.57,42.89),(674.65,41.45))
        for y in (-2.64,-2.43,2.43,2.64):
            rings.append([track(x,y,z-.24*(abs(y)>2.5)) for x,z in pad])
        skin(tag+" | aft carriage end cushion",rings,(rubber,),[0]*len(pad))
    return tuple(groups)
