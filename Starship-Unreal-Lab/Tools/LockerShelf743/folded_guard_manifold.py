"""K-01 service drawer, selected folded guard A. Blender scene units are centimetres."""
from math import acos, atan2, cos, pi, radians, sin, sqrt, tan, tau
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
STUDY = LAB / "Automation/Evidence/K01LockerShelfStudy/concepts"
INPUT = STUDY / "filter-service-options/A-single-core-service-bench/K01-single-core-service-bench.blend"
OUT = STUDY / "A-integrated-service-deck/folded-guard-build-r1"
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(INPUT), load_ui=False)
bpy.context.preferences.filepaths.save_version = 0
s = bpy.context.scene
s.frame_set(1)
retire = ("Fixed one-piece drip deck", "Permanent drain", "Rear bulkhead", "Drain bulkhead",
          "Dry loom bulkhead", "Short fixed loom", "Display junction", "Junction ",
          "Sealed display cable", "Display harness plug", "Fixed screen harness",
          "Rear chassis seam", "Harness clamp")
for obj in list(s.objects):
    if obj.name.startswith(retire):
        bpy.data.objects.remove(obj, do_unlink=True)
drawer = s.objects["Sliding display and storage saddle"]
stock = s.objects["C-02 - removable pump core"]
sleeve = s.objects["Hollow locating sleeve"]
screen = s.objects["Sliding screen carrier"]
cam = s.camera
V = Vector
Z = V((0, 0, 1))
steel = bpy.data.materials["Satin nickel"]
alloy = bpy.data.materials["Machined aluminium"]
plate = bpy.data.materials["Graphite painted sheet"]
oxide = bpy.data.materials["Manganese phosphate"]
rubber = bpy.data.materials["Rubber bearing pads"]


def finish(name, color, metal, roughness, anisotropy=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bs = mat.node_tree.nodes.get("Principled BSDF")
    for key, value in (("Base Color", mat.diffuse_color), ("Metallic", metal),
                       ("Roughness", roughness), ("Anisotropic", anisotropy)):
        socket=bs.inputs.get(key)
        if socket is None and key=="Anisotropic":
            socket=bs.inputs.get("Anisotropic IOR Level")
        if socket is not None:
            socket.default_value=value
    return mat


hood_paint = finish("Folded A - blue graphite enamel", (.057,.085,.092), .51,.32)
cast = finish("Valve body - bead blasted iron grey", (.15,.173,.170), .68,.42)
feed_metal = finish("Drawn feed - satin stainless", (.36,.393,.393), .86,.29,.48)
return_metal = finish("Return - passivated steel", (.225,.257,.262), .82,.41,.29)
bronze = finish("Oil darkened bronze bush", (.28,.176,.086), .74,.36)
witness = finish("Supply identification sleeve", (.075,.205,.207), .28,.45)
pcb = finish("Dry control board - conformal coat", (.039,.072,.053), .25,.39)
mask_traces = finish("Copper visible under solder mask", (.074,.133,.088), .32,.43)
tinned = finish("Plated terminal and trace", (.33,.245,.138), .74,.36)
floor_paint = finish("Bonded fixed backplane", (.108,.129,.130), .54,.43)


def mesh(name, verts, faces, material):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    ob = bpy.data.objects.new(name, data)
    s.collection.objects.link(ob)
    data.materials.append(material)
    return ob


def prism(name, polygon, lo, hi, material):
    pp = list(polygon)
    if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(pp,pp[1:]+pp[:1])) < 0:
        pp.reverse()
    n = len(pp)
    return mesh(name, [(x,y,z) for z in (lo,hi) for x,y in pp],
                [tuple(reversed(range(n))),tuple(range(n,2*n))] +
                [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)], material)


def rounded(points, trim):
    result = []
    for i,p in enumerate(points):
        a,b,c = V(points[i-1]),V(p),V(points[(i+1)%len(points)])
        distance = min(trim,(a-b).length*.43,(c-b).length*.43)
        a = b+(a-b).normalized()*distance
        c = b+(c-b).normalized()*distance
        for j in range(7):
            t=j/6
            result.append(tuple((1-t)**2*a+2*t*(1-t)*b+t*t*c))
    return result


def edge(ob, size):
    m = ob.modifiers.new("Tool radius", "BEVEL")
    m.width,m.segments,m.limit_method=size,3,'ANGLE'
    ob.modifiers.new("Machined face normals","WEIGHTED_NORMAL")
    return ob


def block(name, box, material, corner=.14):
    x0,x1,y0,y1,z0,z1=box
    return prism(name,rounded([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],corner),z0,z1,material)


def boolean(ob, cutter, operation="DIFFERENCE"):
    m=ob.modifiers.new("Local machining", "BOOLEAN")
    m.operation,m.solver,m.object=operation,'EXACT',cutter
    bpy.context.view_layer.objects.active=ob
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(cutter,do_unlink=True)
    return ob


def lathe(name, origin, axis, profile, mat, n=40):
    """Closed radial cross-section with axis-order pairs (station, radius); zero allows a cap."""
    w=V(axis).normalized()
    ref=V((0,1,0)) if abs(w.z)>.85 else Z
    u=w.cross(ref).normalized()
    v=w.cross(u)
    p=V(origin)
    verts,rows,faces=[],[],[]
    for station,r in profile:
        center=p+w*station
        if r<=.00001:
            rows.append([len(verts)])
            verts.append(tuple(center))
        else:
            rows.append(list(range(len(verts),len(verts)+n)))
            verts.extend(tuple(center+r*(cos(tau*i/n)*u+sin(tau*i/n)*v)) for i in range(n))
    for a,b in zip(rows,rows[1:]+rows[:1]):
        if len(a)==len(b)==1:
            continue
        for i in range(n):
            j=(i+1)%n
            faces.append((a[0],b[j],b[i]) if len(a)==1 else (a[i],a[j],b[0]) if len(b)==1
                         else (a[i],a[j],b[j],b[i]))
    ob=mesh(name,verts,faces,mat)
    if n>8:
        for face in ob.data.polygons:
            face.use_smooth=True
        ob.data.set_sharp_from_angle(angle=radians(38))
    return ob


def rod(name,a,b,r,mat,n=40):
    v=V(b)-V(a)
    return lathe(name,a,v,[(0,0),(0,r),(v.length,r),(v.length,0)],mat,n)


def ring(name,p,axis,lo,hi,ro,ri,mat,n=40):
    return lathe(name,p,axis,[(lo,ro),(hi,ro),(hi,ri),(lo,ri)],mat,n)


def screw(name,x,y,z,r=.24):
    head=lathe(name,(x,y,z),Z,[(-.11,0),(-.11,r*.80),(-.045,r),(0,r),
                                 (.032,r*.86),(.032,r*.43)],steel)
    boolean(head,rod("Socket broach",(x,y,z-.057),(x,y,z+.18),r*.44,plate,6))
    return edge(head,.009)


def sweep(name,points,r,mat,inner=0):
    """Parallel-transport tube section with real end faces and optional open bore."""
    pp=[V(p) for p in points]
    verts,faces=[],[]
    n=32 if inner else 12
    ts=[]
    for i,p in enumerate(pp):
        a=pp[min(i+1,len(pp)-1)]-pp[max(i-1,0)]
        ts.append(a.normalized())
    side=(Z if abs(ts[0].z)<.90 else V((1,0,0))).cross(ts[0]).normalized()
    frames=[]
    for i,t in enumerate(ts):
        if i: side=ts[i-1].rotation_difference(t) @ side
        frames.append((side,t.cross(side)))
    for k,radius in enumerate((r,inner) if inner else (r,)):
        for p,(u,v) in zip(pp,frames):
            verts.extend(tuple(p+radius*(u*cos(tau*j/n)+v*sin(tau*j/n))) for j in range(n))
        offset=k*n*len(pp)
        for i in range(len(pp)-1):
            for j in range(n):
                a=offset+i*n+j;b=offset+i*n+(j+1)%n
                f=(a,b,b+n,a+n)
                faces.append(f if k==0 else f[::-1])
    rear=(len(pp)-1)*n
    if inner:
        inside=len(pp)*n
        for i in range(n):
            j=(i+1)%n
            f=(j,i,inside+i,inside+j)
            faces.extend((f,tuple(v+rear for v in f[::-1])))
    else:
        faces.extend((tuple(reversed(range(n))),tuple(rear+i for i in range(n))))
    ob=mesh(name,verts,faces,mat)
    for f in ob.data.polygons: f.use_smooth=True
    ob.data.set_sharp_from_angle(angle=radians(45))
    return ob


def formed_path(waypoints, radii):
    """True circular centreline bends, with straight tangents at both unions."""
    pp=list(map(V,waypoints))
    result=[pp[0]]
    for a,b,c,r in zip(pp,pp[1:],pp[2:],radii):
        u=(b-a).normalized();v=(c-b).normalized()
        angle=acos(max(-1,min(1,u.dot(v))))
        n=u.cross(v).normalized()
        trim=r*tan(angle/2)
        start=b-trim*u
        if (start-result[-1]).dot(u)<-.0001:
            raise ValueError("Two bends overlap on a straight land")
        if trim>=(c-b).length:
            raise ValueError("Bend reaches the next fitting")
        center=start+r*n.cross(u)
        for j in range(19):
            result.append(center+Matrix.Rotation(angle*j/18,3,n)@(start-center))
    result.append(pp[-1])
    return result


def attach(ob,parent):
    ob.parent=parent
    return ob


def pivot(name,xyz):
    ob=bpy.data.objects.new(name,None)
    s.collection.objects.link(ob)
    ob.location=xyz
    ob.empty_display_size=.45
    return ob


def about(ob,rig):
    ob.parent=rig
    ob.matrix_parent_inverse=Matrix.Translation(-rig.location)
    return ob


# Shared low backplane and receiver shoulders, no auxiliary cartridge or catch basin.
FLOOR=-2.72
lead=[(-4.95,-13),(-4.67,-12.57),(-4.5,-11.75)]
slot=lead+[(4.5*cos(pi-j*pi/72),4.5*sin(pi-j*pi/72)) for j in range(73)]
slot+=[(-x,y) for x,y in reversed(lead)]
pan=prism("Fixed level service backplane",[(-32,-13),*slot,(12,-13),(12,16),(-32,16)],
          FLOOR-.13,FLOOR,floor_paint)
edge(pan,.045)
# Outboard stationary strip supports the inherited flex reliefs; top skin remains open towards the player.
strip=prism("Dry sill alongside the locating sleeve",
            rounded([(4.82,-13),(12,-13),(12,15.77),(8.74,15.77),(8.74,7.84),
                     (7.72,6.41),(5.63,4.61),(5.63,2.4),(4.82,0)],.33),.14,.32,plate)
edge(strip,.055)


def socket_union(name,p,axis,r):
    w=V(axis).normalized()
    ring(name+" wall",p,w,-.06,.19,r*1.29,r*.77,alloy)
    edge(ring(name+" hex",p,w,.17,.78,r*1.48,r*.83,steel,6),.045)
    lathe(name+" flare nut",p,w,[(.74,r*1.17),(.86,r*1.20),(.98,r*1.08),
                                  (1.14,r*1.05),(1.14,r*.83),(.74,r*.83)],alloy)


feed_points=formed_path([(-26.65,16.47,-.46),(-26.65,1.18,-.46),(-17.13,-2.62,-.46)],[4.60])
return_points=formed_path([(-6.94,6.85,-.56),(-6.94,10.55,-.56),
                           (6.58,10.55,-.56),(6.58,16.47,-.56)],[2.32,2.32])
feed=sweep("Supply - one swept entry to the valve",feed_points,.55,feed_metal,.43)
ret=sweep("Return - short offset behind guard",return_points,.445,return_metal,.335)

def drawn_finish(tube,curve,mat,low,high):
    # Circumferential and axial coordinates in real cm keep the brushed sheen
    # attached through the bends and give both tubes the same machining scale.
    radius=.55 if tube==feed else .445
    count=32; length=[0.]
    for a,b in zip(curve,curve[1:]):length.append(length[-1]+(b-a).length)
    uv=tube.data.uv_layers.new(name="Drawn tube")
    for poly in tube.data.polygons:
        ids=[tube.data.loops[j].vertex_index for j in poly.loop_indices]
        crossed=any(n%count==0 for n in ids) and any(n%count==count-1 for n in ids)
        for j,n in zip(poly.loop_indices,ids):
            phi=n%count
            if crossed and phi==0:phi=count
            uv.data[j].uv=(phi/count*tau*radius,length[(n//count)%len(curve)])
    nt=mat.node_tree
    tex=nt.nodes.new("ShaderNodeTexCoord")
    scale=nt.nodes.new("ShaderNodeVectorMath");scale.operation="MULTIPLY"
    scale.inputs[1].default_value=(64.,.85,1.)
    noise=nt.nodes.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=1.;noise.inputs["Detail"].default_value=2.
    remap=nt.nodes.new("ShaderNodeMapRange")
    remap.inputs["To Min"].default_value=low;remap.inputs["To Max"].default_value=high
    nt.links.new(tex.outputs["UV"],scale.inputs[0]);nt.links.new(scale.outputs[0],noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"],remap.inputs["Value"])
    nt.links.new(remap.outputs["Result"],nt.nodes.get("Principled BSDF").inputs["Roughness"])
drawn_finish(feed,feed_points,feed_metal,.225,.338)
drawn_finish(ret,return_points,return_metal,.31,.41)
rear_panel=block("Rear bulkhead - separated feed and return",(-32.31,12.59,15.86,16.28,-5.30,1.47),plate)
for points,r in ((feed_points,.55),(return_points,.445)):
    p=points[0] if points is feed_points else points[-1]
    boolean(rear_panel,rod("Bulkhead drill",(p.x,15.62,p.z),(p.x,16.6,p.z),r*1.10,plate))
    socket_union("Rear feed" if points is feed_points else "Rear return",(p.x,15.88,p.z),(0,-1,0),r)
edge(rear_panel,.045)
flow=(feed_points[-1]-feed_points[-2]).normalized()
line_end=feed_points[-1]
socket_union("Angled valve inlet",line_end,-flow,.55)
ring("Blue grey witness collar",line_end,-flow,1.48,1.82,.583,.548,witness)
socket_union("Recessed return union",return_points[0],(0,1,0),.445)

base_outline=[(-28.55,-4.91),(-27.65,-7.05),(-24.35,-8.00),(-19.90,-7.3),(-16.08,-8.05),
              (-11.64,-8.45),(-10.30,-7.45),(-10.30,1.02),(-8.82,2.34),(-5.66,2.60),
              (-5.47,4.8),(-4.25,5.85),(.80,5.91),(2.65,7.03),(2.82,12.80),
              (1.22,14.41),(-14.44,14.46),(-17.88,12.11),(-18.86,5.08),
              (-20.42,.0),(-22.46,-2.66),(-26.44,-3.52)]
casting=prism("Shared casting - rocker fork, spool and receiver gallery",rounded(base_outline,.81),
              FLOOR-.025,-1.76,cast)
valve=block("Valve blank",(-17.14,-12.78,-5.52,-1.48,-1.95,.38),cast,.59)
boolean(casting,valve,"UNION")
boss=rod("Valve angled inlet boss",line_end-flow*.075,line_end+flow*1.41,.81,cast)
boolean(casting,boss,"UNION")
# The pressurised outlet is a cored diagonal neck of this same casting. The two bores
# meet under the inboard dock; the returning fluid stays in the second socket.
g0=V((-14.80,-2.64,-1.85))
g1=V((-9.12,5.13,-1.85))
bridge=rod("Gallery cast below dry electronics",g0,g1,.565,cast)
boolean(casting,bridge,"UNION")
dock_x=(-9.12,-6.94)
AX=.82
MOUTH=3.60
dock=block("Docking head blank",(-10.09,-5.95,3.61,6.88,-1.87,1.33),cast,.39)
boolean(casting,dock,"UNION")
pivot_xy=V((-24.65,-6.35))
boolean(casting,rod("Rocker pedestal",(*pivot_xy,-1.88),(*pivot_xy,-.79),1.06,cast),"UNION")
spool_y=-3.65
spool_z=-.29
boolean(casting,rod("Spool gland boss",(-17.79,spool_y,spool_z),(-16.18,spool_y,spool_z),
                    .82,cast),"UNION")
feed_boring=rod("Spool mouth",(-18,spool_y,spool_z),(-13.35,spool_y,spool_z),.441,plate)
for tool in [
        rod("Inlet drilling",line_end-flow*.25,line_end+flow*3.25,.427,plate),
        rod("Drop boring beneath spool",(-15.54,-3.65,spool_z+.10),(-15.54,-3.65,-1.94),.368,plate),
        rod("Diagonal fluid drilling",g0-(g1-g0).normalized()*1.42,g1+(g1-g0).normalized()*.12,.375,plate),
        rod("Supply upward drilling",g1-Z*.10,(-9.12,5.13,AX+.13),.367,plate),
        rod("Supply socket bore",(dock_x[0],3.43,AX),(dock_x[0],5.90,AX),.449,plate)]:
    boolean(feed_boring,tool,"UNION")
boolean(casting,feed_boring)
return_boring=rod("Return socket bore",(dock_x[1],3.43,AX),(dock_x[1],5.90,AX),.449,plate)
boolean(return_boring,rod("Return downward drilling",(-6.94,5.68,AX+.12),(-6.94,5.68,-.67),.33,plate),"UNION")
boolean(return_boring,rod("Return behind head",(-6.94,5.58,-.56),(-6.94,7.05,-.56),.332,plate),"UNION")
boolean(casting,return_boring)
edge(casting,.079)

# Quiet flared saddle mounts. Each clamp actually lands on the fixed floor.
def saddle_clip(name,center,direction,r):
    p=V(center);t=V(direction).normalized()
    u=V((-t.y,t.x,0)).normalized()
    # Side profile: two feet, rubber-lined arch, metal strap. Built across a straight land.
    cap_z=p.z-r*.44
    padlength=r+1.00
    footprint=[tuple((p+u*side+t*along).xy) for side,along in
               [(-padlength,-.42),(padlength,-.42),(padlength,.42),(-padlength,.42)]]
    footbase=prism(name+" contoured hard point",rounded(footprint,.21),FLOOR-.018,cap_z,cast)
    boolean(footbase,rod("Lower clamp saddle bore",p-t*.7,p+t*.7,r+.085,plate))
    edge(footbase,.065)
    def strap(label,outer,inner,half_width,mat,feet):
        arch=[(outer*cos(i*pi/30),outer*sin(i*pi/30)) for i in range(31)]
        inside=[(inner*cos(i*pi/30),inner*sin(i*pi/30)) for i in range(30,-1,-1)]
        drop=cap_z-p.z
        profile=([(outer+.49,drop),(outer+.49,drop+.10),(outer+.10,drop+.10),(outer,.0)]
                 if feet else [])+arch+([(-outer,drop+.1),(-outer-.49,drop+.1),
                 (-outer-.49,drop),(-inner,drop),(-inner,0)] if feet else [])+inside+(
                 [(inner,drop)] if feet else [])
        profile=[a for i,a in enumerate(profile) if i==0 or (V(a)-V(profile[i-1])).length>1.e-5]
        n=len(profile)
        verts=[tuple(p+u*a+Z*b+t*w) for w in (-half_width,half_width) for a,b in profile]
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        return edge(mesh(label,verts,faces,mat),.022)
    strap(name+" rubber liner",r+.095,r+.008,.278,rubber,False)
    strap(name+" pressed P-clip",r+.16,r+.094,.239,steel,True)
    for sign in (-1,1):
        foot=p+u*sign*(r+.42)
        screw(name+" foot screw",foot.x,foot.y,cap_z+.127,.202)


saddle_clip("Feed line support",line_end-flow*4.50,flow,.55)
saddle_clip("Return line support",(6.58,13.75,-.56),(0,1,0),.445)

# True sockets, axial to drawer motion. They share a small shielded nose beside the guide.
fixed_ports=[]
male_ports=[]
moving_gallery=block("Travelling C-02 twin-channel shoe",(-9.85,-6.15,1.35,2.57,.40,1.69),plate,.21)
attach(moving_gallery,drawer)
for i,x in enumerate(dock_x):
    axis=(0,1,0);p=(x,MOUTH,AX)
    fixed_ports.append(lathe(("Supply" if i==0 else "Return")+" guided dock collar",p,axis,
             [(0,.52),(.055,.595),(.17,.60),(.24,.52),(.54,.46),(.54,.394),(.145,.394),(0,.448)],steel))
    ring("Internal socket elastomer seat",p,axis,.31,.40,.452,.389,rubber)
    pp=(x,4.50,AX)
    lathe("Recessed flow guide",pp,axis,[(0,.282),(.055,.376),(.16,.38),(.16,.206),
                                         (.044,.206),(0,.225)],oxide)
    pin=lathe(("Feed" if i==0 else "Return")+" moving probe",(x,2.44,AX),axis,
              [(0,.407),(.20,.411),(.26,.345),(1.67,.345),(1.83,.316),
               (1.86,.26),(1.86,.195),(0,.195)],steel)
    male_ports.append(attach(pin,drawer))
    attach(ring("Recessed probe seal",(x,2.44,AX),axis,1.39,1.49,.359,.337,rubber),drawer)
    attach(ring("Travelling gland",(x,2.44,AX),axis,-.14,.10,.48,.335,alloy),drawer)
    # The return bridge lives in the travelling shoe below the cradle. The spare
    # cartridge on the saddle remains a stored part, with no second filter.
    boolean(moving_gallery,rod("Axial takeoff",(x,1.90,AX),(x,2.9,AX),.20,plate))
    boolean(moving_gallery,rod("Under-saddle drilling",(x,1.99,.66),(x,1.99,1.34),.184,plate))
boolean(moving_gallery,rod("Under-saddle cross drilling",(-10.02,1.99,1.25),(-6.83,1.99,1.25),.162,plate))
edge(moving_gallery,.05)
side_plug=lathe("Cross-drilling closure plug",(-9.863,1.99,1.25),(1,0,0),
                [(0,0),(0,.173),(.053,.20),(.12,.151),(.42,.151),(.42,0)],bronze,12)
attach(side_plug,drawer)

# The two accessible service faces show their real parting lines and mounting.
gasket=block("Metering plate perimeter seal",(-17.04,-12.88,-5.41,-1.66,.37,.424),rubber,.32)
lid=block("Valve metering cover",(-17.01,-12.90,-5.39,-1.68,.421,.575),cast,.32)
for o in (gasket,lid):
    for xx in (-14.64,-13.85):
        boolean(o,rod("Sensor seat", (xx,-2.34,.30),(xx,-2.34,.69),.355,plate))
    edge(o,.037)
for xx,yy in [(-16.60,-4.91),(-13.31,-4.91),(-16.31,-2.05)]:
    screw("Metering cover captive screw",xx,yy,.569,.23)
face=block("Twin receiver face insert",(-10.06,-5.98,3.49,3.655,.10,1.398),alloy,.20)
for xx in dock_x:
    boolean(face,rod("Collar relief",(xx,3.40,AX),(xx,3.76,AX),.605,plate))
edge(face,.035)
for xx in (-9.62,-6.43):
    lathe("Dock plate retaining pin",(xx,3.486,.29),(0,-1,0),[(0,0),(0,.11),(.021,.10),(.021,0)],oxide,8)

# One folded cap with a scooped service opening. The folded edge is part of the
# sheet itself: the profile goes under the lip and closes the inner skin.
rim=rounded([(-18.55,12.5),(-18.45,6.4),(-17.65,1.95),(-17.10,.75),
             (-16.35,1.2),(-15.95,2.95),(-14.45,5.12),(-12.1,6.72),
             (-9.15,7.83),(-7.10,8.17),(-5.35,7.98),(-3.60,6.72),
             (-1.15,5.85),(1.8,5.92),(3.65,7.10),(3.80,11.00),
             (2.96,13.72),(1.70,14.82),(-15.60,14.82),(-17.70,14.05)],.82)

def folded(name,outline,material):
    if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(outline,outline[1:]+outline[:1]))<0:
        outline=outline[::-1]
    count=len(outline)
    inward=[]
    for i,b in enumerate(map(V,outline)):
        a,c=V(outline[i-1]),V(outline[(i+1)%count])
        u=(b-a).normalized();v=(c-b).normalized()
        n1,n2=V((-u.y,u.x)),V((-v.y,v.x))
        inward.append((n1+n2)/(1+n1.dot(n2)))
    profile=[(.18,1.235),(.075,1.22),(.018,1.17),(0,1.10),(0,.775),
             (.027,.735),(.097,.735),(.122,.775),(.122,1.066),(.185,1.112)]
    verts=[(*(V(p)+n*d),z) for d,z in profile for p,n in zip(outline,inward)]
    faces=[tuple(range(count))]
    for row in range(len(profile)-1):
        for i in range(count):
            j=(i+1)%count;a=row*count
            faces.append((a+j,a+i,a+i+count,a+j+count))
    faces.append(tuple(reversed(range((len(profile)-1)*count,len(profile)*count))))
    ob=mesh(name,verts,faces,material)
    for face in list(ob.data.polygons)[1:-1]: face.use_smooth=True
    ob.data.set_sharp_from_angle(angle=radians(37))
    ob.modifiers.new("Flat sheet weighting","WEIGHTED_NORMAL")
    return ob

guard=folded("A cover - continuous inward folded service edge",rim,hood_paint)
cover_parts=[guard]
for x,y in [(-16.78,12.48),(1.14,11.7)]:
    rod("Rear cover riser",(x,y,-1.8),(x,y,1.115),.45,cast)
    cover_parts.append(screw("Captive cover fixing",x,y,1.218,.26))

# The dry edge is retained under the lip with its connectors serviceable from the front.
dry_shape=rounded([(-16.27,.0),(-14.66,-.94),(-12.14,-1.22),(-10.35,-.77),
                   (-10.35,4.62),(-11.55,7.62),(-14.85,8.22),(-16.27,7.76)],.45)
board=prism("Conformal-coated dry board",dry_shape,-1.035,-.887,pcb)
edge(board,.032)
for x,y in [(-15.51,.69),(-11.18,.39),(-14.75,6.90)]:
    rod("Bonded PCB mounting post",(x,y,-1.80),(x,y,-1.03),.215,bronze)
    screw("Board captive fixing",x,y,-.85,.18)
for i,x in enumerate((-14.69,-12.45)):
    y=.95+i*.41
    edge(block("Keyed dry connector",(x-.68,x+.68,y-.45,y+1.08,-.89,-.05),oxide),.083)
    edge(block("Connector retainer",(x-.49,x+.49,y+.03,y+.50,-.07,.065),alloy),.041)
    for dx in (-.32,.32):
        edge(block("Keyed plug shoulders",(x+dx-.09,x+dx+.09,y-.45,y-.18,-.62,-.13),rubber),.023)
    for j in range(3):
        sx=x+(j-1)*.26
        tx=-14.38+(3*i+j)*.255
        sy=y+1.08;turn_y=sy+.19+.09*abs(j-1)
        edge(block("Connector solder foot",(sx-.073,sx+.073,sy-.16,sy+.23,-.89,-.811),tinned),.018)
        sweep("Keyed connector signal to controller",[(sx,sy+.12,-.86),(sx,turn_y,-.86),
              (tx,turn_y+abs(tx-sx),-.86),(tx,4.49,-.86)],.028,mask_traces)
        edge(block("Controller gull-wing pin",(tx-.067,tx+.067,4.42,4.78,-.89,-.802),tinned),.019)
edge(block("Regulator package",(-14.59,-12.89,4.66,5.86,-.89,-.61),oxide),.068)
for i in range(4):
    xx=-14.35+i*.415
    edge(block("Controller output foot",(xx-.065,xx+.065,5.76,6.00,-.89,-.804),tinned),.018)
    sweep("Controller decoupling feed",[(xx,5.96,-.86),(xx,6.35,-.86)],.028,mask_traces)
    edge(block("Plated component contacts",(xx-.102,xx+.102,6.25,6.71,-.89,-.799),tinned),.021)
    edge(block("Controller decoupling ceramic",(xx-.104,xx+.104,6.33,6.64,-.81,-.685),oxide),.019)
for i in range(2):
    for j in range(3):
        x=-14.05+j*.44;y=-.70+i*.27
        edge(block("Decoupling capacitor",(x,x+.28,y,y+.14,-.89,-.74),bronze),.018)
for x in (-14.64,-13.85):
    edge(ring("Valve stroke sensor bushing",(x,-2.34,.525),Z,-.025,.12,.345,.18,oxide,6),.03)
powered=sweep("Shielded stroke sensor loom",formed_path([(-14.64,-2.34,.64),(-14.68,-1.98,.83),
             (-14.95,-1.59,.77),(-14.95,-.68,.032),(-14.95,.68,-.32)], [.28,.31,.46]),.109,rubber)
rod("Service transducer auxiliary cap",(-13.85,-2.34,.59),(-13.85,-2.34,.70),.235,steel,12)
screen_wire=sweep("Dry screen connection to original flex anchorage",formed_path(
             [(-12.45,2.29,-.28),(-12.45,3.28,.53),(-12.45,12.10,.62),
              (9.63,12.10,.62),(9.63,-8.66,.62),(10.51,-9.62,.72)],
             [.5,.73,1.35,1.30,.64]),.115,rubber)
for xx in (-10.35,.05):
    rod("Guarded harness mounting post",(xx,12.10,-1.79),(xx,12.10,.447),.195,cast)
    ring("Insulated dry-loom saddle",(xx,12.10,.62),(1,0,0),-.14,.14,.205,.12,rubber)
for yy in (-5.3,3.9):
    edge(block("Dry loom clip",(9.38,9.89,yy-.14,yy+.14,.32,.80),oxide),.05)

# The display carriage closes the valve with a roller and a slotted spool link.
# The cam is generated from the actual follower path in moving-carriage coordinates.
P=pivot_xy
f0=V((-4.9,1.85))
c0=V((2.3,2.70))
def xy_rotate(p,a):
    return V((p.x*cos(a)-p.y*sin(a), p.x*sin(a)+p.y*cos(a)))

def mechanism(travel):
    u=max(0,min(1,(travel+4.)/4.))
    angle=-radians(15)*u*u*(3-2*u)
    roller=P+xy_rotate(f0,angle)
    pin=P+xy_rotate(c0,angle)
    eye=P+xy_rotate(V((.42,1.14)),angle)
    end=V((pin.x+sqrt(3.15**2-(spool_y-pin.y)**2),spool_y))
    return angle,roller,pin,end,eye

rocker=pivot("A linkage - follower rocker",(*P,0))
outline=[(-5.48,1.15),(-4.35,.89),(-1.38,-.68),(-.78,-1.01),(.25,-1.05),
         (.91,-.71),(1.45,.39),(2.84,2.08),(3.,2.69),(2.72,3.20),(2.10,3.31),
         (1.62,3.10),(.65,1.56),(-.12,.91),(-1.6,1.05),(-4.38,2.39),
         (-5.09,2.53),(-5.60,2.19),(-5.62,1.65)]
rock=prism("One-piece forged follower lever",rounded([tuple(P+V(q)) for q in outline],.31),-.79,-.31,alloy)
channel=[(-4.44,1.51),(-4.20,1.71),(-1.42,.66),(-1.18,.38),(-1.44,.20)]
boolean(rock,prism("Rolled lever relief",rounded([tuple(P+V(q)) for q in channel],.10),-.419,-.25,plate))
for d,r in [(V((0,0)),.55),(f0,.31),(c0,.275)]:
    pp=P+d
    boolean(rock,rod("Lever bearing bore",(*pp,-1.0),(*pp,.05),r,plate))
about(edge(rock,.070),rocker)
ring("Main pivot bronze liner",(*P,-.87),Z,0,.74,.55,.395,bronze)
rod("Fixed pivot through pin",(*P,-1.23),(*P,-.10),.392,oxide)
ring("Pivot washer",(*P,-.28),Z,-.03,.062,.69,.39,steel)
screw("Pivot retaining cap",*P,-.108,.44)
F=P+f0
about(rod("Follower axle",(*F,-.80),(*F,1.075),.298,oxide),rocker)
about(ring("Hardened cam follower",(*F,.50),Z,0,.56,.530,.305,steel),rocker)
about(ring("Follower bronze sleeve",(*F,-.34),Z,0,.84,.354,.295,bronze),rocker)
about(screw("Follower retaining head",*F,1.096,.355),rocker)
for x,y in ((-26.86,-4.34),(-12.1,-7.00),(-20.6,-5.89)):
    screw("Valve chassis fixing",x,y,-1.728,.25)

link=pivot("A linkage - clevis drive link",(0,0,0))
link_plate=prism("Spool link saddle",rounded([(-.35,-.39),(.32,-.495),(2.85,-.35),(3.51,-.30),
                        (3.51,.31),(2.81,.36),(.24,.495),(-.35,.39)],.25),-.295,.065,steel)
for x,r in [(0,.215),(3.15,.22)]:
    boolean(link_plate,rod("Clevis bore",(x,0,-.45),(x,0,.18),r,plate))
attach(edge(link_plate,.054),link)
for x in (0,3.15):
    attach(rod("Link press fit pin",(x,0,-.62),(x,0,.095),.208,bronze),link)
    attach(screw("Link pivot cap",x,0,.10,.258),link)
slider=pivot("A linkage - translating valve spool",(0,0,0))
attach(rod("Ground spool rod",(.1,0,spool_z),(5.12,0,spool_z),.316,steel),slider)
attach(edge(block("Spool fork",(-.35,1.12,-.39,.39,spool_z-.29,-.307),bronze),.06),slider)
ring("Fixed wiper at spool mouth",(-17.81,spool_y,spool_z),(1,0,0),-.13,.12,.57,.32,oxide)
edge(ring("Fixed packing nut",(-17.80,spool_y,spool_z),(1,0,0),.04,.33,.68,.427,steel,6),.03)
spiral_origin=V((-27.23,.44))
spring_foot=prism("Cast tab for spring anchorage",rounded([(-28.00,.86),(-26.76,.93),
    (-25.18,-4.62),(-26.20,-5.11),(-27.47,-2.21)],.34),FLOOR-.026,-1.87,cast)
edge(spring_foot,.070)
rod("Return spring pillar",(*spiral_origin,-1.89),(*spiral_origin,-.18),.23,bronze)
ring("Spring pivot washer",(*spiral_origin,-.34),Z,-.05,.03,.34,.227,steel)
about(rod("Rocker return lug",(*(P+V((.42,1.14))),-.35),(*(P+V((.42,1.14))),-.13),.18,bronze),rocker)
# Shape keys keep both spring eyes attached as the unstretched helix extends.
def spring_points(eye):
    direction=(eye-spiral_origin).normalized();side=V((-direction.y,direction.x))
    length=(eye-spiral_origin).length
    coords=[(*spiral_origin,-.14),(*(spiral_origin+direction*.35),-.14)]
    for j in range(121):
        t=j/120;a=t*11*tau;pp=spiral_origin+direction*(.57+(length-1.14)*t)+side*.22*sin(a)
        coords.append((pp.x,pp.y,-.14+.22*cos(a)))
    coords.extend([(*(eye-direction*.35),-.14),(*eye,-.14)])
    return coords
spring=sweep("Eleven-turn spring on the return lug",spring_points(mechanism(-26.5)[4]),.061,oxide)
spring.shape_key_add(name="Open valve")
compressed=spring.shape_key_add(name="Lever depressed")
spring_closed=sweep("Spring closed reference",spring_points(mechanism(0)[4]),.061,oxide)
for v,w in zip(compressed.data,spring_closed.data.vertices): v.co=w.co
bpy.data.objects.remove(spring_closed,do_unlink=True)
cam_path=[]
for i in range(61):
    travel=-4.+4.*i/60
    f=mechanism(travel)[1]
    cam_path.append(V((f.x,f.y-travel)))
edge_path=[]
for i,q in enumerate(cam_path):
    delta=(cam_path[min(i+1,len(cam_path)-1)]-cam_path[max(i-1,0)]).normalized()
    normal=V((delta.y,-delta.x))
    edge_path.append(q+normal*.551)
outline_cam=[(-30.95,edge_path[0].y+.72),tuple(edge_path[0]+V((-.25,.72))),
             *[tuple(p) for p in edge_path],tuple(edge_path[-1]+V((0,-.74))),
             (-30.95,edge_path[-1].y-.74)]
cam_strike=attach(edge(prism("Drawer cam - roller lead and dwell",outline_cam,.50,1.05,steel),.038),drawer)
for y in (edge_path[-1].y,edge_path[0].y):
    attach(edge(block("Cam rail mounting tab",(-31.67,-30.84,y-.32,y+.32,.54,.99),plate),.057),drawer)
for frame in range(1,97):
    s.frame_set(frame)
    angle,_,pin,end,eye=mechanism(drawer.location.y)
    rocker.rotation_euler.z=angle;link.location=(*pin,0);link.rotation_euler.z=atan2(end.y-pin.y,end.x-pin.x)
    slider.location=(*end,0);compressed.value=min(1,max(0,-angle/radians(15)))
    if frame==1 or frame==96 or frame<=22 or frame>=72:
        rocker.keyframe_insert(data_path="rotation_euler",index=2,frame=frame)
        link.keyframe_insert(data_path="location",frame=frame)
        link.keyframe_insert(data_path="rotation_euler",index=2,frame=frame)
        slider.keyframe_insert(data_path="location",frame=frame)
        compressed.keyframe_insert(data_path="value",frame=frame)


def measured_mesh(obj,graph):
    evaluated=obj.evaluated_get(graph)
    points=[evaluated.matrix_world@v.co for v in evaluated.data.vertices]
    evaluated.data.calc_loop_triangles()
    polys=[tuple(f.vertices) for f in evaluated.data.loop_triangles]
    lo=V(tuple(min(v[i] for v in points) for i in range(3)))
    hi=V(tuple(max(v[i] for v in points) for i in range(3)))
    return (lo,hi,BVHTree.FromPolygons(points,polys,all_triangles=True))

def overlap(a,b):
    return (all(a[0][i]<b[1][i] and b[0][i]<a[1][i] for i in range(3))
            and bool(a[2].overlap(b[2])))

def check_passage(label,solid,points):
    tree=solid[2]
    for p,q in zip(map(V,points),map(V,points[1:])):
        segment=q-p;length=segment.length
        if length<.011:
            continue
        at,norm,_,dist=tree.ray_cast(p+segment.normalized()*.005,segment.normalized(),length-.01)
        if at is not None:
            raise AssertionError((label,"closed boring",list(p),list(q),list(at),list(norm),dist))

def verify():
    s.frame_set(1)
    graph=bpy.context.evaluated_depsgraph_get()
    fixed=[pan,strip,casting,guard,feed,ret,board,powered,screen_wire,face,lid,*cover_parts[1:],
           *fixed_ports,*[o for o in s.objects if o.name.startswith(
              ("Recessed flow guide","Internal socket elastomer","Exposed folded lead-in",
               "Replaceable mouth wear shoe","U-notched front crossmember","Folded sides of receiver",
               "Return line support","Feed line support"))]]
    scanned={o:measured_mesh(o,graph) for o in fixed}
    for a,b in [(feed,ret),(feed,board),(feed,guard),(ret,guard),(powered,feed),(screen_wire,ret),
                (casting,board),(strip,ret)]:
        assert not overlap(measured_mesh(a,graph),measured_mesh(b,graph)),(a.name,b.name)
    crossing=line_end+flow*((spool_y-line_end.y)/flow.y)
    check_passage("feed to saddle",scanned[casting],[line_end-flow*.20,crossing,
                  (crossing.x,spool_y,spool_z),(-15.54,spool_y,spool_z),
                  (-15.54,spool_y,-1.85),g1,(dock_x[0],5.13,AX),(dock_x[0],3.46,AX)])
    check_passage("saddle return",scanned[casting],[(dock_x[1],3.46,AX),(dock_x[1],5.68,AX),
                  (dock_x[1],5.68,-.56),(dock_x[1],7.02,-.56)])
    check_passage("moving return bridge",measured_mesh(moving_gallery,graph),
                  [(dock_x[0],2.8,AX),(dock_x[0],1.99,AX),(dock_x[0],1.99,1.25),
                   (dock_x[1],1.99,1.25),(dock_x[1],1.99,AX),(dock_x[1],2.80,AX)])
    s.frame_set(1)
    sleeve_radius=max(abs((sleeve.matrix_world@V(p)).x) for p in sleeve.bound_box)
    assert 4.5-sleeve_radius>.28
    moving=[screen,sleeve,moving_gallery,*male_ports,side_plug,cam_strike,*[o for o in s.objects if o.name.startswith("Recessed probe seal")]]
    # The existing screen has intentional in-place guide contact elsewhere. These
    # sets check only new wet/dry parts and their interfaces across the movement.
    faults=[]
    screen_gap=1.e4
    for frame in range(1,97):
        s.frame_set(frame)
        graph=bpy.context.evaluated_depsgraph_get()
        for obj in moving:
            a=measured_mesh(obj,graph)
            for f,b in scanned.items():
                if obj in (sleeve,screen) and f not in (casting,guard,feed,ret,board,screen_wire,pan,strip,*fixed_ports):
                    continue
                if overlap(a,b):
                    faults.append((frame,obj.name,f.name))
            if obj==screen:
                screen_gap=min(screen_gap,a[0].z-max(scanned[f][1].z for f in (casting,face,guard,feed,ret,board)))
        for part in (rock,link_plate):
            a=measured_mesh(part,graph)
            for f in (feed,ret,pan,board,guard):
                if overlap(a,scanned[f]):
                    faults.append((frame,part.name,f.name))
        angle,_,pin,end,eye=mechanism(drawer.location.y)
        assert (V(link.location[:2])-pin).length<.003
        assert (V(slider.location[:2])-end).length<.003
        assert abs(rocker.rotation_euler.z-angle)<.001
    if faults:
        print("CLEARANCE CONTACTS",len(faults), sorted(set((a,b) for _,a,b in faults)),faults[:12], flush=True)
        raise AssertionError("New moving/fixed face contact detected")
    assert screen_gap>.25
    centers=[]
    for frame in (1,21,96):
        s.frame_set(frame); graph=bpy.context.evaluated_depsgraph_get()
        stations=[]
        for i,p in enumerate(male_ports):
            lo,hi,_=measured_mesh(p,graph)
            dx=(lo.x+hi.x)*.5-dock_x[i];dz=(lo.z+hi.z)*.5-AX
            assert abs(dx)<.002 and abs(dz)<.002
            stations.append({"centreOffsetCm":round(sqrt(dx*dx+dz*dz),4),"tipY":round(hi.y,3),
                             "tipBeyondFaceCm":round(hi.y-MOUTH,3)})
        centers.append({"frame":frame,"drawerY":round(drawer.location.y,3),"tips":stations})
    assert abs(centers[0]["tips"][0]["tipBeyondFaceCm"]-.70)<.006
    assert abs(centers[1]["tips"][0]["tipBeyondFaceCm"]+25.80)<.006
    assert abs(centers[-1]["drawerY"])<.004
    return {"units":"cm","basis":"Evaluated Blender meshes, preserved drawer animation, frames 1 through 96",
            "supply":{"OD":1.10,"centrelineRadii":[4.6],"developedLength":round(sum((q-p).length for p,q in zip(feed_points,feed_points[1:])),2)},
            "return":{"OD":.89,"centrelineRadii":[2.32,2.32],"developedLength":round(sum((q-p).length for p,q in zip(return_points,return_points[1:])),2)},
            "dock":centers,"minimumNominalRadialSealClearance":round(.389-.359,3),"closedTipToFixedFlowGuide":.20,
            "clearMeshBores":["fixed inlet to dock","travelling return bridge","fixed dock to return"],
            "minimumScreenUndersideToGuardValvePipesZ":round(screen_gap,3),
            "guideClearEachSide":round(4.5-sleeve_radius,3),"sweepFrames":96,"testedMovingFixedContacts":0,
            "moving":[o.name for o in moving],"fixed":[o.name for o in fixed],
            "rockerStrokeDegrees":15,"slideValveStroke":round(abs(mechanism(0)[3].x-mechanism(-26.5)[3].x),3),
            "appliedInRuntime":False,"inGameCapture":False}


def booth():
    shell_mat=finish("Studio cabinet graphite",(.075,.089,.094),.56,.43)
    jamb_mat=finish("Studio cabinet edge",(.13,.147,.153),.69,.38)
    col=bpy.data.collections.new("Presentation only - cabinet surround")
    s.collection.children.link(col)
    objs=[edge(block("Study cabinet back",(-36,16,16.52,18.0,-5.54,25),shell_mat,.26),.15),
          edge(block("Study left jamb",(-35.3,-32.62,-14.30,16.68,-5.55,24.96),shell_mat,.29),.18),
          edge(block("Study right jamb",(12.90,15.68,-14.30,16.68,-5.55,24.96),shell_mat,.29),.18),
          edge(block("Left aperture return",(-35.4,-32.61,-14.66,-14.20,-5.56,25.04),jamb_mat,.09),.09),
          edge(block("Right aperture return",(12.90,15.78,-14.66,-14.20,-5.56,25.04),jamb_mat,.09),.09)]
    for o in objs:
        for c in list(o.users_collection):c.objects.unlink(o)
        col.objects.link(o)
    # Long soft reflected bands show the different bend radii in the metal.
    for nm,loc,target,watts,length,width,colrgb in [
            ("Left service strip",(-28,-19,30),(-19,4,-.4),13400,34,4,(.97,.97,1.)),
            ("Rear rim strip",(12,1.6,27),(-8,7,.2),8400,25,4.8,(1.,.94,.87))]:
        dat=bpy.data.lights.new(nm,"AREA");dat.shape="RECTANGLE";dat.size=length;dat.size_y=width
        dat.energy=watts;dat.color=colrgb
        lamp=bpy.data.objects.new(nm,dat);col.objects.link(lamp);lamp.location=loc
        lamp.rotation_euler=(V(target)-lamp.location).to_track_quat("-Z","Y").to_euler()
    return objs

def view(loc,look,width):
    cam.data.type="ORTHO";cam.data.ortho_scale=width
    cam.location=loc;cam.rotation_euler=(V(look)-cam.location).to_track_quat("-Z","Y").to_euler()
    bpy.context.view_layer.update()

def still(name,camera,scale=100):
    view(*camera)
    s.render.resolution_percentage=scale
    s.render.filepath=str(OUT/(name+".png"))
    bpy.ops.render.render(write_still=True)

def studio():
    s.render.engine="CYCLES";s.cycles.device="CPU";s.cycles.samples=20;s.cycles.use_denoising=True
    s.cycles.max_bounces=6;s.cycles.glossy_bounces=3
    s.render.threads_mode,s.render.threads="FIXED",8
    s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=1552,980,100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.use_file_extension=True

hero=((-6,-87,64),(-9.84,-10.5,1.26),64.2)
working=((-11.3,-62,54),(-11.7,1.0,-.28),46.0)
dock_close=((-8.35,-43.0,35.2),(-10.0,4.65,-.25),23.8)
dry=((-16.8,-45.0,48.2),(-10.25,4.15,-.16),31.2)
engagement=((-10.45,-36.5,21.5),(-8.16,2.99,.53),10.6)
survey=((28,-55,60),(-9.4,-7.8,1.35),64.0)
reverse=((-41.9,50.0,55.4),(-12.1,2.02,.10),46.8)

args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
mode=args[0] if args else "all"
if mode!="baseline":
    fit=verify()
    (OUT/"fit.json").write_text(json.dumps(fit,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("VERIFIED",json.dumps({k:fit[k] for k in ("sweepFrames","minimumScreenUndersideToGuardValvePipesZ","guideClearEachSide","slideValveStroke")}),flush=True)

if mode=="baseline":
    bpy.ops.wm.open_mainfile(filepath=str(INPUT),load_ui=False)
    s=bpy.context.scene;cam=s.camera;stock=s.objects["C-02 - removable pump core"]
    s.frame_set(21);stock.hide_render=True
    booth();studio();still("00-previous-matched",hero)
else:
    booth_objs=booth();studio()
    s.frame_set(21)
    stock.hide_render=True;stock.hide_set(True)
    stock["inspection_note"]="Toggle the original C-02 back on to view its removal and refitting on the saddle."
    s["inspection_note"]="Frame 1 closed. Frame 21 open. Frame 96 closed. Units in this study are centimetres."
    # Place the opening inspection view in the editable scene, including when
    # opening with the default UI on another machine.
    view(*hero)
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            space=area.spaces.active
            space.region_3d.view_perspective="CAMERA";space.overlay.show_overlays=False
            space.shading.color_type="MATERIAL"
    bpy.data.orphans_purge(do_recursive=True)
    s.render.filepath="//"
    if mode in ("all","check","model"):
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-folded-guard-A.blend"),compress=True)
    if mode in ("all","beauty","draft"):
        if mode=="draft":s.cycles.samples=7
        scale=48 if mode=="draft" else 100
        prefix="draft-" if mode=="draft" else ""
        still(prefix+"01-open",hero,scale)
        still(prefix+"02-valve-and-lines",working,scale)
        still(prefix+"03-docking-face",dock_close,scale)
    if mode in ("all","inspection"):
        for o in cover_parts:o.hide_render=True
        still("04-cover-off",dry)
        for o in cover_parts:o.hide_render=False
        for o in booth_objs:o.hide_render=True
        neutral=finish("Inspection clay",(.23,.24,.245),.16,.45)
        s.view_layers[0].material_override=neutral
        still("05-clay-open",survey,80)
        for o in cover_parts:o.hide_render=True
        still("06-clay-reverse-cover-off",reverse,80)
        s.view_layers[0].material_override=None
        # Ghost neither metal nor thread. Remove the overlying original moving
        # display only for these two matched inspection views; its actual motion
        # remains active and drives both male probes.
        for o in s.objects:
            if o.name=="SM_K01_C02_Saddle" or o==screen or o.name.startswith(("Display bonded gasket","Flush display","Recessed carrier fixing")):
                o.hide_render=True
        s.frame_set(1)
        still("08-dock-seated-cutaway",engagement,68)
        for f in range(2,22):
            s.frame_set(f)
            if drawer.location.y<=-2.:break
        still("07-dock-separated-cutaway",engagement,68)
