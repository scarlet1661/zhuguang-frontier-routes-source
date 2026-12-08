"""Refit the three existing rubber/metal joints against their installed neighbours (ship cm)."""
from math import sqrt
import bpy
from mathutils import Vector

SHELF_MODULE = "K01 | instrument and pressure-shell junctions"
BROW_MODULE = "K01 pilot | demountable instrument binnacle"
BOOT_MODULE = "R8 | Binnacle and windshield saddles"


def top(obj, x, y):
    mat = obj.matrix_world
    inv = mat.inverted()
    hit, point, _, _ = obj.ray_cast(inv @ Vector((x,y,180)), inv.to_3x3() @ Vector((0,0,-1)))
    return (mat @ point).z if hit else None


def trim_underlap(obj, side_panel, middle_panel):
    # The spine is hidden on both sides of a real removable 5.8 mm panel seam.
    # Match both actual rolled front edges before turning back underneath them.
    bounds = []
    for panel, y in ((side_panel, 104.1), (middle_panel, 101.85)):
        sign = 1 if obj.name.endswith(".001") else -1
        lo, hi = 870., 890.
        for _ in range(18):
            x = (lo+hi)*.5
            if top(panel, x, sign*y) is None:
                lo = x
            else:
                hi = x
        bounds.append(hi)
    front, back = obj.data.vertices[0].co.copy(), obj.data.vertices[4].co.copy()
    dx = max(bounds)+1.25-front.x
    if not .1 < dx < 12:
        raise ValueError(("unrecognised shelf front", obj.name, bounds, dx))
    for vertex in list(obj.data.vertices)[:4]:
        vertex.co.x += dx
        vertex.co.z += dx*(back.z-front.z)/(back.x-front.x)
    obj.data.update()
    return {"edgeStationsX":bounds,"frontSetbackCm":dx}


def seat_end_return(obj, side):
    # The previous final two stations doubled back through the neighbouring cheek.
    # Bend the original section down where it leaves the brow. Finish behind the
    # casting's top, without traversing the player-facing face of that casting.
    mesh = obj.data
    if len(mesh.vertices) != 90:
        raise ValueError(obj.name)
    ring = [v.co.copy() for v in list(mesh.vertices)[:15]]
    center = sum(ring, Vector())/len(ring)
    # The helm side and radio side have different castings and compression depths.
    end_drop = 2.15 if side > 0 else 1.65
    for row,(dy,dx,dz,flatten_x,flatten_z) in enumerate((
        (0.,0.,0.,1.,1.),(.35,.20,-.07,.91,.96),(.73,.48,-.29,.76,.83),
        (1.05,.66,-.62,.65,.65),(1.29,.77,-1.18,.56,.47),
        (1.40,.80,-end_drop,.52,.36))):
        for i, point in enumerate(ring):
            mesh.vertices[row*15+i].co = (center.x+dx+(point.x-center.x)*flatten_x,
                center.y+side*dy+(point.y-center.y)*flatten_z,
                center.z+dz+(point.z-center.z)*flatten_z)
    mesh.update()
    return {"terminalTravelXcm":.80,"terminalDropCm":end_drop,"terminalTravelOutboardCm":1.40}


def radius_boot(obj, brow, shelf):
    mesh = obj.data
    if len(mesh.vertices) != 165*16:
        raise ValueError(obj.name)
    edited = 0
    for j in range(165):
        row = [mesh.vertices[j*16+i] for i in range(16)]
        y = row[0].co.y
        distance = min(y+33.5,76.5-y)
        if distance >= 2.30:
            continue
        inward = 1 if y < 0 else -1
        near,far = row[0].co.copy(),row[11].co.copy()
        t_edge = max(0.,1-distance/2.30)
        for vertex in row:
            p = vertex.co.copy()
            t = (p.x-near.x)/(far.x-near.x)
            # Quarter-round both corners in plan. Between them the edge follows
            # a very shallow arc instead of a shear-cut square rubber tongue.
            u = abs(2*t-1)
            inset = 1.75*(1-sqrt(max(0.,1-u*u)))+.22*u*u
            new_y = y+inward*inset*t_edge*t_edge
            # Follow the real saddle and shelf at the revised station so the
            # radius doesn't float. The compression bead dies into its turned edge.
            z0,z1 = top(brow,near.x,new_y),top(shelf,far.x,new_y)
            if z0 is None or z1 is None:
                raise ValueError(("missing boot support",near.x,far.x,new_y))
            old_baseline=(near.z+.10)*(1-t)+(far.z+.03)*t
            lift=p.z-old_baseline
            surface=z0*(1-t)+z1*t
            vertex.co.y=new_y
            vertex.co.z=surface+lift*(1-.4*t_edge*t_edge)-.06*t_edge*t_edge
            edited+=1
    mesh.update()
    return {"roundedEndVertices":edited,"rollLengthCm":2.30}


def apply():
    graph=bpy.context.evaluated_depsgraph_get()
    def evaluated(name):return bpy.data.objects[name].evaluated_get(graph)
    changes=[]
    details={}
    def edit(module,name,method,*args):
        details[name]=method(bpy.data.objects[name],*args)
        changes.append({"module":module,"object":name,"action":"edit"})
    for sign,suffix,index in ((-1,"",1),(1,".001",3)):
        edit(SHELF_MODULE,"Instrument joint | sill joint underlap"+suffix,trim_underlap,
             evaluated(f"Instrument joint | removable demist shelf {index}"), evaluated("Instrument joint | removable demist shelf 2"))
    for sign,suffix in ((1,""),(-1,".001")):
        edit(BROW_MODULE,"Binnacle | moulded brow end return"+suffix,seat_end_return,sign)
    edit(BOOT_MODULE,"R8 | continuous flexible expansion boot beneath instrument brow",radius_boot,
         evaluated("R7 brow | moulded anti-glare sleeve and skived return"),evaluated("Instrument joint | removable demist shelf 2"))
    return changes,details

