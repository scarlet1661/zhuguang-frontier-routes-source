"""K01: retool the retained pilot stick, cable unions and plenum cheeks in ship centimetres."""
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"K01HelmClayOptions"))
from detail_measure import frame


RACK = "R7 | Glare shield and demist"
JOINT = "K01 | instrument and pressure-shell junctions"
METAL = "Binnacle | bead-blasted cut aluminium"
HARD = "Binnacle | dark microporous hard anodise"
RUBBER = "K01 quadrant | replaceable charcoal rubber"
PAINT = "Binnacle | field-grey stoved enamel"


def tree(obj):
    graph = bpy.context.evaluated_depsgraph_get()
    # Use the local evaluation explicitly: the editable stick has a 100x
    # importer transform. BVH comparisons below must all be in ship cm.
    evaluated = obj.evaluated_get(graph)
    mesh = evaluated.to_mesh()
    try:
        return BVHTree.FromPolygons([evaluated.matrix_world@v.co for v in mesh.vertices],
                                    [list(p.vertices) for p in mesh.polygons])
    finally:
        evaluated.to_mesh_clear()


def lathe_part(obj, rings, materials, bands):
    """Replace only mesh data; retain original origin, object transform, parent and motion binding."""
    n = len(rings[0])
    points = [obj.matrix_world.inverted()@p for ring in rings for p in ring]
    faces, slots = [], []
    for row, slot in enumerate(bands):
        for i in range(n):
            j = (i+1)%n
            faces.append((row*n+i,row*n+j,(row+1)*n+j,(row+1)*n+i))
            slots.append(slot)
    faces.extend((tuple(reversed(range(n))),tuple(range(len(points)-n,len(points)))))
    slots.extend((0,bands[-1]))
    mesh = bpy.data.meshes.new("R24 | "+obj.name)
    mesh.from_pydata(points,[],faces)
    for material in materials:
        mesh.materials.append(bpy.data.materials[material])
    mesh.polygons.foreach_set("material_index",slots)
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        if not all(e.is_manifold for e in bm.edges):
            raise ValueError(("Open moulding",obj.name))
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()
    mesh.set_sharp_from_angle(angle=math.radians(42))
    for f in mesh.polygons:
        f.use_smooth = len(f.vertices)==4
    obj.data = mesh


def pilot_stick():
    obj = bpy.data.objects["stick"]
    # The old 216-triangle asset has two disconnected islands. Recover the
    # physical amber cap's centre from its own vertices, not the grip AABB.
    original = obj.matrix_world.copy()
    amber = {i for f in obj.data.polygons if obj.data.materials[f.material_index].name=="btnAmber"
             for i in f.vertices}
    cap = [obj.matrix_world@obj.data.vertices[i].co for i in amber]
    head = Vector([(min(p[j] for p in cap)+max(p[j] for p in cap))/2 for j in range(3)])
    shaft = bpy.data.objects["Sidestick | short socketed control shaft"]
    neck = [shaft.matrix_world@v.co for v in shaft.data.vertices]
    top = max(p.z for p in neck)
    tip = [p for p in neck if p.z > top-.22]
    root = Vector(((min(p.x for p in tip)+max(p.x for p in tip))*.5,-33.5,top-.56))
    if not (108.5<root.z<109.5 and 121.2<head.z<121.9):
        raise ValueError(("Unexpected hand-control registration",list(root),list(head)))
    # A moulded part with shallow, unequal finger lands and a thumb shelf. The
    # centreline follows the raked spindle; the metal tool collar fits over its end.
    rings, bands = [], []
    def ring(z,cx,cy,rx,ry,t,flute):
        pts = []
        for i in range(80):
            a = math.tau*i/80
            c,s = math.cos(a),math.sin(a)
            finger = max(0.,c)**1.7
            relief = (.17*math.cos(t*math.tau*3.5)+.055*math.cos(t*math.tau*7))*finger*flute
            # Shallow interrupted traction grooves cross the finger side at a
            # slight rake. They die out on the palm instead of corrugating the
            # whole grip. Cut into the mould so the fit envelope cannot grow.
            contact = max(0.,.45+.55*c)**2*flute
            groove = .067*max(0.,math.cos(math.tau*(t*16+.43*abs(s))))**3*contact
            # A parting line in the mould, terminating before either hard end.
            seam = .014*math.exp(-((s-.12)/.11)**2)*flute
            pts.append(Vector((cx+math.copysign(abs(c)**.86,c)*(rx+relief-seam-groove),
                               cy+math.copysign(abs(s)**.91,s)*(ry-seam-groove),z)))
        return pts
    for h,rx,ry in ((0,.96,.96),(.09,1.08,1.08),(.38,1.11,1.11),(.45,1.03,1.03)):
        rings.append(ring(root.z+h,root.x,root.y,rx,ry,0,0))
    bands += [0,0,0]
    upper = Vector((head.x-.36,head.y-.17,head.z-.25))
    for i in range(145):
        t = i/144
        origin = root.lerp(upper,t)
        z = root.z+.47+(upper.z-root.z-.47)*t
        end = min(1., min(t,1-t)*7)
        palm = math.sin(math.pi*t)**.65
        rest = math.exp(-((t-.84)/.12)**2)
        rings.append(ring(z,origin.x-.27*palm,origin.y+.20*palm,
                          1.19+.56*palm+.33*rest,1.15+.47*palm+.28*rest,t,end))
        bands.append(1 if t<.035 or t>.94 else 2)
    # Raised contact surface has a separate coloured cap, with a dark moat around its skirt.
    for z,rx,ry,dx,slot in ((.06,1.06,.98,-.28,1),(.13,.90,.77,-.11,1),
                             (.14,.67,.65,0,1),(.20,.65,.62,0,0),(.39,.62,.58,0,3),
                             (.48,.52,.48,.02,3),(.51,.33,.30,.03,3)):
        rings.append(ring(upper.z+z,head.x+dx,head.y,rx,ry,0,0))
        bands.append(slot)
    lathe_part(obj,rings,[METAL,HARD,RUBBER,"btnAmber"],bands)
    if obj.matrix_world != original:
        raise ValueError("Changed the control's mount")
    return dict(object=obj.name,module="Control stick",action="edit")


def cable_lock(side,label):
    obj = bpy.data.objects["Instrument joint | "+label+" locking connector backshell"]
    axis = Vector((-.95,-side*.26,-.18)).normalized()
    u = axis.cross(Vector((0,0,1))).normalized()
    v = axis.cross(u)
    xyz = [obj.matrix_world@p.co for p in obj.data.vertices]
    lo,hi = min(p.dot(axis) for p in xyz),max(p.dot(axis) for p in xyz)
    line = sum(xyz,Vector())/len(xyz)
    origin = line + (lo-line.dot(axis))*axis
    if abs(hi-lo-2.32)>.03:
        raise ValueError(("Unexpected connector shoulder length",obj.name,hi-lo))
    rings = []
    # Lock ring has a stopped hob cut, not a many-sided approximation of a circle.
    for z,r,cut in ((0,1.69,0),(.08,1.70,0),(.16,1.78,0),(.24,1.80,0),
                    (.30,1.76,0),(.39,1.82,.035),(.50,1.83,.105),
                    (1.44,1.83,.105),(1.55,1.82,.035),(1.64,1.75,0),
                    (1.71,1.78,0),(1.80,1.75,0),(2.18,1.36,0),(hi-lo,1.29,0)):
        row = []
        for i in range(128):
            a = math.tau*i/128
            radius = r-cut*(.5+.5*math.cos(16*a))**1.5
            row.append(origin+z*axis+radius*(math.cos(a)*u+math.sin(a)*v))
        rings.append(row)
    lathe_part(obj,rings,[HARD,METAL,PAINT],[0,0,1,0,0,2,2,2,0,1,0,2,0])
    return dict(object=obj.name,module=JOINT,action="edit")


def plenum_split(label,side):
    # R23 split the two cheeks at Y=103, straight through a 6.8 cm-wide
    # cleat. Form a service reveal around the entire cleat and its hardware.
    names = ("turned pickup for demister lip","splayed demister support")
    brackets = [bpy.data.objects[f"Instrument joint | {label} {n}"] for n in names]
    ys = [side*(o.matrix_world@p.co).y for o in brackets for p in o.data.vertices]
    reveal = (min(ys)-.55,max(ys)+.55)
    changes, pairs = [], []
    for suffix in ("2", "3" if side==1 else "1"):
        obj = bpy.data.objects[f"R23 instrument | {label} formed plenum apron {suffix}"]
        before = [len(tree(obj).overlap(tree(b))) for b in brackets]
        verts = obj.data.vertices
        if len(verts)!=49*20:
            raise ValueError(("Unknown apron",obj.name))
        # Interpolate the existing, measured cross sections along the panel.
        # Reusing the old end section unchanged would lose both mounting levels.
        original = [v.co.copy() for v in verts]
        start,end = side*original[0].y,side*original[-20].y
        low,high = (start,reveal[0]) if suffix=="2" else (reveal[1],end)
        for station in range(49):
            y = low+(high-low)*station/48
            s = max(0., min(48., (y-start)/(end-start)*48))
            a = min(47,math.floor(s))
            edge = min(station,48-station)
            for j in range(20):
                p = original[20*a+j].lerp(original[20*(a+1)+j],s-a)
                # Coin the visible mouth into a narrow return at the new cut edge.
                if (station>23)==(suffix=="2") and 2<=j<=9:
                    p.x += max(0,1-edge/4)*.13
                verts[station*20+j].co = p
        obj.data.update()
        bpy.context.view_layer.update()
        after = [len(tree(obj).overlap(tree(b))) for b in brackets]
        if any(after):
            raise ValueError(("Cleat still breaks through the cheek",obj.name,after))
        pairs.append(dict(apron=obj.name,before=before,after=after))
        changes.append(dict(object=obj.name,module=RACK,action="edit"))
    if not any(sum(p["before"]) for p in pairs):
        raise ValueError("The reported R23 panel/cleat defect was not reproduced")
    return changes,dict(objects=names,fastenerBayYcm=reveal,surfacePairs=pairs)


def wing_shade(display):
    """Single folded section, including its inside edge, instead of the open-backed sheet."""
    obj=bpy.data.objects[display+" | one-piece formed glare hood"]
    origin,axes=frame(bpy.data.objects[display])
    u,v,n=map(Vector,axes)
    origin=Vector(origin)
    def surface(x,y,z):
        return origin+x*u+y*v+z*n
    # The U profile turns tangentially around both upper corners. Samples
    # on the straight legs retain the existing four screw bearing stations.
    stations=[]
    heights=sorted({-13.94+i*(33.17/49) for i in range(50)}
                   | {cy+dy for cy in (-11.6,14.8) for dy in (-1.08,-.6,.6,1.08)})
    for y in heights:
        stations.append((-34.28,y,-1.,0.))
    for i in range(1,17):
        a=math.pi-math.pi*i/32
        stations.append((-33.02+1.26*math.cos(a),19.23+1.26*math.sin(a),math.cos(a),math.sin(a)))
    for i in range(1,91):
        stations.append((-33.02+66.04*i/90,20.49,0.,1.))
    for i in range(1,17):
        a=math.pi/2-math.pi*i/32
        stations.append((33.02+1.26*math.cos(a),19.23+1.26*math.sin(a),math.cos(a),math.sin(a)))
    for y in heights[-2::-1]:
        stations.append((34.28,y,1.,0.))
    rows=[]
    for x,y,ox,oy in stations:
        t=min(1.,max(0.,(y+14)/34))
        original_depth=.30+2.45*t*t*(3-2*t)
        # The brow near each end sweeps out to overlap the outer cheek; leave
        # a low centre sightline and the old mounting lands on the two legs.
        top=max(0.,1-(20.49-y)/4.0)
        end_relief=min(1.,(y+14)/2.8)
        cheek=min(1.,abs(x)/34.28)
        d=original_depth+top*(1.5+1.85*cheek**3)
        width=.39+.28*top
        # New metal is hemmed back on itself. The inboard hem stays outside
        # the active 65.05 x 38.6 cm side LCD on both sides.
        profile=[(-width,-.86),(width,-.86),(width+.10,-.65),
                 (width+.10,d-.58),(.34,d-.17),(.18,d+.05),(-.05,d+.12),
                 (-.24,d+.07),(-.38,d-.10),(-.42,d-.31),(-.36,d-.52),
                 (-.28,d-.65),(-.22,-.48),(-width,-.65)]
        # Coin four short level lands to the backs of the retained fasteners.
        # Keep the original visible hardware and do not hide it inside the hem.
        for cy,floor in ((-11.6,.284),(14.8,2.545)):
            land=max(0.,min(1.,(1.08-abs(y-cy))/.48))
            if land:
                flat=[(-width,-.86),(width,-.86),(.49,-.65),(.49,floor-.23),
                      (.43,floor-.10),(.38,floor),(.15,floor),(-.22,floor),
                      (-.34,floor),(-.40,floor-.07),(-.41,floor-.17),
                      (-.32,floor-.28),(-.28,-.48),(-width,-.65)]
                profile=[(l+(q-l)*land,z+(h-z)*land) for (l,z),(q,h) in zip(profile,flat)]
        rows.append([surface(x+ox*l,y+oy*l,z*min(1.,.75+.25*end_relief)) for l,z in profile])
    lathe_part(obj,rows,[PAINT,"Binnacle | charcoal short-pile glare shelf",HARD],
               [0]*(len(rows)-1))
    # lathe_part connects successive stations; the painted face, exposed rim
    # and light-absorbing interior instead follow the perimeter of its section.
    for p in obj.data.polygons:
        indices={i%len(profile) for i in p.vertices}
        if len(indices)==2:
            p.material_index=1 if 8<=min(indices)<=12 else 2 if min(indices)<=1 else 0
    return dict(object=obj.name,module="Wing stations | replaceable flight hardware",action="edit")


def rim_heights(cover, neighbours):
    crown=tree(cover)
    probe_points=[cover.matrix_world@Vector(pt) for pt in cover.bound_box]
    result={}
    for ob in neighbours:
        target=tree(ob)
        fixed=[ob.matrix_world@Vector(pt) for pt in ob.bound_box]
        xmin,ymin=[max(min(p[i] for p in fixed),min(p[i] for p in probe_points)) for i in (0,1)]
        xmax,ymax=[min(max(p[i] for p in fixed),max(p[i] for p in probe_points)) for i in (0,1)]
        if xmax<=xmin or ymax<=ymin:
            continue
        highest=-1000.
        samples=0
        for i in range(101):
            for j in range(61):
                p=(xmin+(xmax-xmin)*(i+.5)/101,ymin+(ymax-ymin)*(j+.5)/61,171)
                a=crown.ray_cast(p,(0,0,-1),60)[0]
                b=target.ray_cast(p,(0,0,-1),60)[0]
                if a is not None and b is not None:
                    highest=max(highest,b.z-a.z)
                    samples+=1
        result[ob.name]=dict(samples=samples,highestOldOverCrownCm=highest if samples else None)
    return result


def form_cap_end():
    """Raise the instrument-side hem, without lifting the shelf-side bearing foot."""
    obj=bpy.data.objects["R23 instrument | berth transition cap"]
    rims=[bpy.data.objects[n] for n in ("Bridge | flight rolled upper eyebrow",
                                        "Bridge | flight eyebrow corner return.001")]
    before=rim_heights(obj,rims)
    if not all(r["highestOldOverCrownCm"]>.35 for r in before.values()):
        raise ValueError(("Not the R23 tapered cap interference",before))
    for v in obj.data.vertices:
        p=v.co
        t=max(0.,min(1.,(-25.-p.y)/8.))
        # Keep the blind rear fixing land and the bridge over the expansion
        # joint at their old levels. Carry the *whole thickness* of the forward
        # hem above the retained roll and spring back over ten centimetres.
        h=max(0.,min(1.,(883.-p.x)/8.))
        p.z+=1.95*t*t*(3-2*t)*h*h*(3-2*h)
    obj.data.update()
    bpy.context.view_layer.update()
    after=rim_heights(obj,rims)
    if any(not r["samples"] or r["highestOldOverCrownCm"]>-.045 for r in after.values()):
        raise ValueError(("Retained roll pierces outer crown",after))
    return dict(object=obj.name,module=RACK,action="edit",variantOnly="A"),dict(before=before,after=after)


def build():
    rows = [pilot_stick(),wing_shade("mfd-1-systems"),wing_shade("mfd-2-nav")]
    results = {}
    for label,side in (("port",1),("starboard",-1)):
        changes,results[label] = plenum_split(label,side)
        rows.extend(changes)
        rows.append(cable_lock(side,label))
    change,results["transitionCap"]=form_cap_end()
    rows.append(change)
    return rows,results
