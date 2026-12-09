"""Form the visor and the two carry/extraction handles on the actual R22 instrument saddle, in cm."""
from pathlib import Path
import math
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "craft"))
from r8_cockpit_returns import Assembly, perimeter


class Carrier(Assembly):
    prefix = "R23 instrument | "


PAINT = "Binnacle | field-grey stoved enamel"
GRAPHITE = "Binnacle | dark microporous hard anodise"
STEEL = "Binnacle | bead-blasted cut aluminium"
PAD = "Binnacle | charcoal short-pile glare shelf"
SEAL = "K01 hand | moulded graphite rubber"


def surface(obj, origin, direction):
    inv = obj.matrix_world.inverted()
    hit, point, _, _ = obj.ray_cast(inv @ Vector(origin), inv.to_3x3() @ Vector(direction))
    return obj.matrix_world @ point if hit else None


def mould_visor(group, deep=False):
    casting = bpy.data.objects["Binnacle | flight top casting"]
    sleeve = bpy.data.objects["R7 brow | moulded anti-glare sleeve and skived return"]
    sleeve.hide_set(True)
    sleeve.hide_render = True
    # Use slices of the actual fitted upper casting. Its shelf falls several cm at the berth end.
    ends = {}
    for vertex in casting.data.vertices:
        p = casting.matrix_world @ vertex.co
        ends.setdefault(round(p.y, 4), []).append(p.x)
    stations = sorted(ends)

    def casting_at(y, fraction):
        left = max(yy for yy in stations if yy <= y)
        right = min(yy for yy in stations if yy >= y)
        def x_at(yy):
            row = ends[yy]
            return min(row) + fraction * (max(row) - min(row))
        blend = (y-left)/(right-left) if right != left else 0
        x = x_at(left)*(1-blend) + x_at(right)*blend
        p = surface(casting, (x,y,171), (0,0,-1))
        if p is None:
            raise ValueError(("missing formed visor support", x, y))
        return p

    if deep:
        # One drawn shade cantilevers toward the operator. Its raised leading hem
        # follows the eye-to-glass ray; the low rear feet still land on the casting.
        rows = []
        for i in range(161):
            t = i/160
            y = -36.8+115.3*t
            a,b = casting_at(y,.045),casting_at(y,.89)
            end = min(t,1-t)
            span = min(1.,end/.095)
            overhang = 6.8+7.4*span
            def p(f,dx,dz):
                q = a.lerp(b,f)
                return q+Vector((dx,0,dz))
            rows.append([p(0,-.1,-.13),p(0,-overhang+.64,3.92),p(0,-overhang,4.35),
                         p(0,-overhang-.1,4.82),p(0,-overhang+.47,5.36),
                         p(0,-overhang+2.0,5.55),p(.18,-1.7,4.56),p(.56,0,2.90),
                         p(.95,0,.82),p(1,0,.22),p(1,0,-.14),p(.91,0,-.14),
                         p(.50,0,.86),p(.12,0,.45)])
        hood = group.loft("one piece pressed touring visor",rows,[GRAPHITE,PAD,PAINT],radius=.17)
        for face in hood.data.polygons:
            ix = {i % 14 for i in face.vertices}
            face.material_index = 1 if len(ix)==2 and 5<=min(ix)<=7 else 2 if ix in ({3,4},{4,5}) else 0
        for end,sign in ((0,-1),(-1,1)):
            section = rows[end]
            # The open underside remains visible from the opposite seat shoulder.
            # Turn each outer edge down to its own lower cheek, not across the LCD.
            outline = [section[4],section[6],section[8],section[10],
                       section[0],section[1]+Vector((1.1,0,-5.6)),
                       section[1]+Vector((-.10,0,-4.8))]
            group.loft("turned down visor cheek", [[p+Vector((0,sign*dy,0)) for p in outline]
                                                   for dy in (-.22,.5)], [PAINT],radius=.12)
        return
    # An aluminium sun hood is hemmed back at its leading edge. At the centre the
    # overhang clears the glass; its ends recede to clear the extraction handles.
    def section(y, t, side_panel=False):
        front = casting_at(y, .043)
        back = casting_at(y, .89)
        roll = min(1, t*5, (1-t)*5)
        span = .58 + .42 * math.sin(math.pi*t)**.75 if side_panel else 1
        depth = span*(3.7 if side_panel else 6.4)
        crest = roll*(.75 if side_panel else 1.05)
        def q(f, dx, dz):
            a = front.lerp(back, f)
            return (a.x+dx, y, a.z+dz)
        return [q(0, -.65, -.16), q(0, -depth+.55, .15), q(0, -depth, .53),
                q(0, -depth-.05, 1.12), q(0, -depth+.63, 1.97), q(0, -depth+2, 2.40),
                q(.20, -.65, 2.00+crest), q(.62, 0, 1.68+crest*.75),
                q(.91, 0, 1.10), q(1, 0, .30), q(1, 0, -.12),
                q(.90, 0, -.12), q(.65, 0, .70), q(.2, 0, .70)]
    for name, lo, hi, flank in (("port cheek cap",42.2,78.35,True),
                                 ("removable glare hood",-8.7,41.72,False),
                                 ("berth transition cap",-36.6,-9.18,True)):
        count = max(20, math.ceil((hi-lo)/.8))
        rows = [section(lo+(hi-lo)*i/count, i/count, flank) for i in range(count+1)]
        obj = group.loft(name, rows, [GRAPHITE, PAINT, PAD], radius=.13)
        # Profiles, rather than a second glued-on skin, define where the flock ends:
        # exposed folded edge, grained upper face, shadowed underside and bearing feet.
        for face in obj.data.polygons:
            if len(face.vertices) != 4:
                continue
            local = {v % len(rows[0]) for v in face.vertices}
            face.material_index = 2 if local in ({5,6},{6,7},{7,8}) else 1 if flank and min(local) in (3,4,8) else 0
    # Two sprung over-centre clips secure the removable hood on the folded joint.
    for y in (-8.94,41.96):
        def clip_ring(yy, f):
            front, back = casting_at(yy, .043), casting_at(yy,.86)
            p = front.lerp(back, f)
            return p
        rows = []
        for t in (0,.07,.18,.35,.63,.86,.96,1):
            f = .05 + .76*t
            rise = .55 + 2.45*math.sin(math.pi*t)**.65
            rows.append([clip_ring(y+u, f)+Vector((0,0,z)) for u,z in
                         ((-1.10,rise-.18),(-1.10,rise+.01),(-.83,rise+.26),
                          (.83,rise+.26),(1.10,rise+.01),(1.10,rise-.18))])
        group.loft("bowed spring tongue", rows, ["Binnacle | warm charcoal anodised aluminium"], radius=.06)


def cheek_handle(group, cheek, zlow, zhigh, label):
    # Front faces of the cheeks are raked in two directions. Find the usable interval
    # at both heights independently before building the socket and its reverse flange.
    ys = [(cheek.matrix_world @ v.co).y for v in cheek.data.vertices]
    middle = (max(ys)+min(ys))/2
    def centre(z):
        samples = [middle+i*.12 for i in range(-50,51)]
        hits = [y for y in samples if surface(cheek, (804,y,z), (1,0,0)) is not None]
        if len(hits) < 28:
            raise ValueError(("No sound landing on cheek", cheek.name,z))
        y = (min(hits)+max(hits))*.5
        return surface(cheek,(804,y,z),(1,0,0))
    roots = [centre(z) for z in (zlow,zhigh)]
    for p in roots:
        def place(u, v, h):
            q = surface(cheek, (804,p.y+u,p.z+v), (1,0,0))
            if q is None:
                raise ValueError(("Cheek socket runs past casting", label, u,v))
            return q-Vector((h,0,0))
        rings = [[place(u,v,h) for u,v in perimeter(0,0,w,l,.72)] for w,l,h in
                 ((3.6,5.8,-.15),(3.6,5.8,.16),(3.45,5.6,.33),(3.39,5.55,.56),
                  (3.28,4.85,1.02),(2.88,3.65,1.67),(2.67,3.44,1.79))]
        group.loft(label+" keyed mounting shoe", rings, [GRAPHITE,STEEL,PAINT], [0,1,2,2,2,1], radius=.085)
    # A single forged D pull: limbs curve out of each shoe; the flattened oval
    # finger bar has 40 mm of open knuckle space behind it in the parked position.
    lo,hi = roots
    bend = [(0,.11,1.26),(.012,1.30,1.23),(.027,2.95,1.18),(.064,4.65,1.07),
            (.105,5.8,1.04),(.155,6.15,1.09),(.23,6.3,1.16),(.5,6.42,1.20)]
    keys = bend + [(1-t,d,r) for t,d,r in reversed(bend[:-1])]
    path = []
    for (t0,d0,r0),(t1,d1,r1) in zip(keys,keys[1:]):
        steps = max(2,math.ceil((t1-t0)*132))
        for i in range(steps):
            a = i/steps
            t = t0+(t1-t0)*a
            depth = d0+(d1-d0)*a
            # Bring the hand contact towards the cheek rather than projecting it
            # across the loom behind it. The fixings remain on the measured lands.
            inset = (1 if label == "flight" else -1)*2.2*math.sin(math.pi*t)**.8
            path.append((lo.lerp(hi,t)-Vector((depth,inset,0)),r0+(r1-r0)*a,t))
    path.append((hi-Vector((keys[-1][1],0,0)),keys[-1][2],1.))
    rings = []
    contact = []
    for i,(p,r,t) in enumerate(path):
        tangent = (path[min(i+1,len(path)-1)][0]-path[max(i-1,0)][0]).normalized()
        across = Vector((0,1,0))
        across = (across-tangent*across.dot(tangent)).normalized()
        normal = tangent.cross(across)
        ring = []
        swell = min(1.,max(0.,(t-.14)/.08),max(0.,(.86-t)/.08))
        for j in range(40):
            a = math.tau*j/40
            finger = max(0.,-math.sin(a))
            scallop = .13*math.cos((t-.20)*math.tau*8)*finger*swell
            ring.append(p+across*((r*1.14+.22*swell)*math.cos(a))
                        +normal*((r*.89+swell*.35+scallop)*math.sin(a)))
            contact.append(swell*(.24+.68*finger))
        rings.append(ring)
    slots = []
    for _,_,t in path[:-1]:
        edge = min(t,1-t)
        slots.append(0 if edge<.115 else 1 if edge<.17 else 2)
    grip = bpy.data.materials.get("R23 | sage grey extractor overmould")
    if grip is None:
        grip = bpy.data.materials[SEAL].copy()
        grip.name = "R23 | sage grey extractor overmould"
        shader = next(n for n in grip.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        pigment = shader.inputs["Base Color"].links[0].from_node
        pigment.inputs[1].default_value = (.124,.153,.135,1.)
        pigment.inputs[2].default_value = (.172,.199,.179,1.)
        grip.diffuse_color = (.153,.18,.16,1.)
    pull = group.loft(label+" forged pull with keyed overmould",rings,[PAINT,STEEL,grip.name],slots)
    pull.data.attributes.new("contact","FLOAT","POINT").data.foreach_set("value",contact)


def demist_deflectors(group):
    # The upper edge of each as-fitted flange is slanted in both plan and elevation.
    # Fit the new directional lip to the *near* land, leaving the far half of the
    # outlet and its original vanes open. The end ramps die down into that land.
    for start in (-147,-63,22,119):
        flange = bpy.data.objects["R7 demist | rolled outlet flange "+str(start)]
        points = [flange.matrix_world @ v.co for v in flange.data.vertices]
        rim = points[:len(points)//7]
        low, high = min(p.y for p in rim)+1.45, max(p.y for p in rim)-1.45
        rows = []
        for station in range(65):
            t = station/64
            y = low + t*(high-low)
            cuts = [a.x+(b.x-a.x)*(y-a.y)/(b.y-a.y)
                    for a,b in zip(rim,rim[1:]+rim[:1]) if min(a.y,b.y) <= y < max(a.y,b.y)]
            near = min(cuts)
            p = surface(flange, (near+.36,y,172), (0,0,-1))
            if p is None:
                raise ValueError(("Missing outlet flange",start,y))
            f = min(t*(high-low)/3.6,(1-t)*(high-low)/3.6,1.)
            h = .14+.86*f*f*(3-2*f)
            section = [(-.24,-.12),(.29,-.12),(.43,.30),(.47,.67),
                       (.77,1.17),(1.29,1.73),(1.89,2.16),(1.92,2.39),
                       (1.80,2.56),(1.47,2.60),(.94,2.31),(.21,1.68),
                       (-.28,.98),(-.37,.48)]
            rows.append([p+Vector((dx*h,0,dz*h)) for dx,dz in section])
        lip = group.loft("directional demist lip "+str(start),rows,[GRAPHITE,PAINT],radius=.035)
        for face in lip.data.polygons:
            indices = {i % len(section) for i in face.vertices}
            if 8 <= min(indices) and max(indices) <= 13:
                face.material_index = 1


def plenum_aprons(group):
    """Bridge each visible opening above the cable saddle. Keep its finger hole free below."""
    def slice_edges(obj):
        points = [obj.matrix_world @ v.co for v in obj.data.vertices]
        return [(points[e.vertices[0]],points[e.vertices[1]]) for e in obj.data.edges]

    def cross(edges, y):
        return [a.lerp(b,(y-a.y)/(b.y-a.y)) for a,b in edges if min(a.y,b.y)<=y<max(a.y,b.y)]

    for sign,side in ((1,"port"),(-1,"starboard")):
        saddle = slice_edges(bpy.data.objects["R8 | "+side+" formed service saddle and rolled cable window"])
        for lo,hi,shelf_index in ((86.7,102.45,"2"),(103.55,122.2,"3" if sign==1 else "1")):
            shelf = bpy.data.objects["Instrument joint | removable demist shelf "+shelf_index]
            rim = slice_edges(shelf)
            rows = []
            for i in range(49):
                t = i/48
                y = sign*(lo+(hi-lo)*t)
                bottom = max(cross(saddle,y),key=lambda p:p.z)
                foremost = min(cross(rim,y),key=lambda p:p.x)
                top = surface(shelf,(foremost.x+1.6,y,100),(0,0,1))
                if top is None or top.z-bottom.z < 1:
                    raise ValueError(("No upper plenum wall mounting flange",side,round(y,2)))
                crown = math.sin(math.pi*t)**1.1
                def p(v, recess, dz=0):
                    return bottom.lerp(top,v)+Vector((recess,0,dz))
                # The broad face joggles inward in the middle; both end shoulders
                # return full depth. A lower flange seats behind the *existing* saddle.
                rows.append([p(0,.40,-.48),p(0,-.10,-.48),p(.07,-.22),
                             p(.16,-.23),p(.24,.07),p(.33,.28+1.18*crown),
                             p(.64,.64+2.12*crown),p(.77,.75+1.81*crown),
                             p(.87,.44),p(.94,.14),p(1,.09,.08),p(1,1.79,.08),
                             p(1,1.79,-.23),p(.94,.48),p(.87,.78),
                             p(.77,1.09+1.81*crown),p(.64,.98+2.12*crown),
                             p(.33,.62+1.18*crown),p(.24,.41),p(.16,.11)])
            obj = group.loft(side+" formed plenum apron "+shelf_index,rows,[PAINT,GRAPHITE],radius=.07)
            for face in obj.data.polygons:
                ids = {j % len(rows[0]) for j in face.vertices}
                if min(ids) >= 11 or ids in ({0,1},{1,2}):
                    face.material_index = 1


def build():
    group = Carrier("Fitted split sun visor and extractor bows")
    short = Carrier("A - split workshop shade")
    mould_visor(short)
    long = Carrier("B - deep touring shade")
    mould_visor(long, deep=True)
    long.collection.hide_render = True
    long.collection.hide_viewport = True
    demist_deflectors(group)
    plenum_aprons(group)
    cheek_handle(group,bpy.data.objects["K01 selector | instrument cluster curved end casting"],
                 112.,131.,"flight")
    cheek_handle(group,bpy.data.objects["K01 selector | instrument cluster curved end casting.001"],
                 92.,113.,"berth")
