"""Real-size, editable cockpit finish over the reviewed E2 scene. Units are cm."""
from pathlib import Path
import json
import math
import sys
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).parent))
from detail_measure import pieces, frame, deck, bounds

scene = bpy.context.scene
out = Path(bpy.data.filepath).parent.parent / "detail-machined"
out.mkdir(exist_ok=True)
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = 100
scene.cycles.samples = 30
scene.cycles.use_denoising = True
bpy.context.preferences.filepaths.save_version = 0
collection = bpy.data.collections.new("E2 | machined and upholstered fittings")
scene.collection.children.link(collection)

def material(name, rgb, rough, metal=0, grain=0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    for key, value in {"Base Color":(*rgb,1), "Roughness":rough, "Metallic":metal,
                       "Emission Strength":0., "Alpha":1.}.items():
        socket = b.inputs[key]
        for link in list(socket.links):
            links.remove(link)
        socket.default_value = value
    if grain:
        pos = nodes.new("ShaderNodeNewGeometry")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 15 if grain < .03 else 6.8
        noise.inputs["Detail"].default_value = 2
        links.new(pos.outputs["Position"], noise.inputs[0])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .24
        bump.inputs["Distance"].default_value = grain
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs[0], b.inputs["Normal"])
        ramp = nodes.new("ShaderNodeValToRGB")
        for e,v in zip(ramp.color_ramp.elements,(rough-.085,rough+.085)):
            e.color = (v,v,v,1)
        links.new(noise.outputs["Fac"],ramp.inputs[0])
        links.new(ramp.outputs[0], b.inputs["Roughness"])
    return m

def fabric(name):
    m = material(name,(.062,.073,.068),.78)
    n,L=m.node_tree.nodes,m.node_tree.links
    b=next(a for a in n if a.type=="BSDF_PRINCIPLED")
    b.inputs["Sheen Weight"].default_value=.28
    # The two yarn directions use ship-space coordinates in centimetres.
    geo=n.new("ShaderNodeNewGeometry")
    sep=n.new("ShaderNodeVectorMath"); sep.operation="DOT_PRODUCT"
    L.new(geo.outputs["Position"],sep.inputs[0]); sep.inputs[1].default_value=(.79,.55,.28)
    sep2=n.new("ShaderNodeVectorMath"); sep2.operation="DOT_PRODUCT"
    L.new(geo.outputs["Position"],sep2.inputs[0]); sep2.inputs[1].default_value=(-.38,.76,.52)
    waves=[]
    for dot,freq in ((sep,83),(sep2,67)):
        mul=n.new("ShaderNodeMath");mul.operation="MULTIPLY";mul.inputs[1].default_value=freq
        L.new(dot.outputs["Value"],mul.inputs[0])
        sin=n.new("ShaderNodeMath");sin.operation="SINE";L.new(mul.outputs[0],sin.inputs[0]);waves.append(sin)
    cross=n.new("ShaderNodeMath");cross.operation="MULTIPLY"
    for i,w in enumerate(waves):L.new(w.outputs[0],cross.inputs[i])
    bump=n.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.22;bump.inputs["Distance"].default_value=.017
    L.new(cross.outputs[0],bump.inputs["Height"]);L.new(bump.outputs[0],b.inputs["Normal"])
    return m

def setup_light():
    for obj in scene.objects:
        if obj.type=="LIGHT":
            if obj.name=="Port roof softbox":
                obj.data.color=(1,.86,.72);obj.data.energy=350000
            elif obj.name=="Starboard fill":
                obj.data.color=(.70,.83,1);obj.data.energy=205000
            elif obj.name=="Diffuse face illumination":obj.data.energy=100000
    scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.18,.21,.23,1)

def render(name,cam,samples=30):
    scene.camera=cam;scene.cycles.samples=samples
    scene.render.filepath=str(out/(name+".png"))
    bpy.ops.render.render(write_still=True)

setup_light()
whole=bpy.data.objects["Above and behind original seat"]
pilot=bpy.data.objects["K01 normal seated view"]
if not (out/"before-whole.png").is_file():
    render("before-whole",whole,16)
for name, rgb, r, met, g in (
    ("panelGrey",(.155,.181,.164),.42,.38,.017),("panelDark",(.045,.062,.062),.46,.33,.021),
    ("metalDark",(.074,.086,.085),.36,.73,.008),("metal",(.25,.28,.27),.32,.84,.006),
    ("chrome",(.47,.50,.49),.24,.91,.005),("trim",(.18,.21,.20),.35,.68,.009),
    ("heat",(.21,.116,.046),.33,.77,.009),("rubber",(.021,.026,.026),.60,0,.028),
    ("decalLight",(.60,.62,.54),.54,.03,0),("btnGreen",(.054,.215,.148),.34,.10,0),
    ("btnAmber",(.56,.225,.044),.35,.10,0),("btnWhite",(.35,.42,.38),.32,.09,0),
    ("cap",(.061,.07,.069),.46,.21,.018),("cushion",(.045,.053,.051),.61,0,.037),
    ("Unpowered optical glass",(.015,.028,.032),.195,.12,0),("Cabin liner",(.186,.208,.19),.54,.24,.017)):
    material(name,rgb,r,met,g)
fabric("Seat and upholstery")
black=material("E2 | nitrile seals",(.017,.021,.021),.62,0,.013)
steel=material("E2 | turned stainless",(.42,.46,.44),.29,.89,.005)
edge=material("E2 | bead blasted alloy",(.20,.235,.23),.38,.78,.009)
paint=material("E2 | olive grey stove enamel",(.104,.137,.124),.405,.46,.013)
hard=material("E2 | black anodised alloy",(.049,.062,.062),.32,.78,.007)
soft=material("E2 | moulded grip elastomer",(.038,.045,.043),.54,.02,.023)
ink=material("E2 | warm ivory infill",(.68,.68,.52),.48,.03)
amber=material("E2 | amber phenolic",(.45,.182,.032),.37,.1,.009)
welt=material("E2 | upholstery binding",(.051,.060,.052),.56,0,.023)
weave=fabric("E2 | woven palm rest")

def xyz(b,x,y,z):
    return b[0]+np.array([x,y,z])@b[1]

def loops(name,b,rings,mats,intervals=None,cap=False,smooth=False):
    count=len(rings[0]);verts=np.array(rings).reshape(-1,3)@b[1]+b[0]
    faces=[];slots=[]
    for j in range(len(rings)-1):
        for i in range(count):
            a=j*count+i; r=j*count+(i+1)%count
            faces.append((a,r,r+count,a+count));slots.append(intervals[j] if intervals else 0)
    if cap:
        if cap!="end":
            faces.append(tuple(reversed(range(count))));slots.append(0)
        faces.append(tuple(range(len(verts)-count,len(verts))))
        slots.append(intervals[-1] if intervals else 0)
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts.tolist(),[],faces)
    for m in mats:mesh.materials.append(m)
    for i,(p,k) in enumerate(zip(mesh.polygons,slots)):
        p.material_index=k
        p.use_smooth=smooth and i<(len(rings)-1)*count
    mesh.update()
    obj=bpy.data.objects.new(name,mesh);collection.objects.link(obj)
    return obj

def rounded(x,y,w,h,r,z):
    pts=[]
    for sx,sy,start in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for angle in np.linspace(start,start+90,9):
            a=math.radians(angle)
            pts.append((x+sx*(w/2-r)+r*math.cos(a),y+sy*(h/2-r)+r*math.sin(a),z))
    return pts

def square_profile(name,b,x,y,profiles,mats,slots=None,cap=False):
    return loops(name,b,[rounded(x,y,*p) for p in profiles],mats,slots,cap)

def ring(name,b,x,y,z,profiles,mats,slots,n=96,flutes=0):
    rows=[]
    for radius,height,relief in profiles:
        row=[]
        for i in range(n):
            a=math.tau*i/n
            rr=radius+relief*(.5+.5*math.cos(flutes*a))
            row.append((x+rr*math.cos(a),y+rr*math.sin(a),z+height))
        rows.append(row)
    return loops(name,b,rows,mats,slots,True,True)

def socket(b,x,y,z,r=.54):
    # The recessed six-lobe drive has a floor and internal walls.
    return ring("Captive screw | six-lobe recess",b,x,y,z,
                [(r*.84,-.11,0),(r,.02,0),(r*.97,.11,0),(r*.41,.11,r*.12),
                 (r*.38,-.065,r*.12)], [steel,hard],[0,0,0,1],72,6)

def cut_islands(obj,ids,parts):
    bm=bmesh.new();bm.from_mesh(obj.data);bm.faces.ensure_lookup_table()
    faces=[bm.faces[f] for i in ids for f in parts[i].faces]
    bmesh.ops.delete(bm,geom=faces,context="FACES");bm.to_mesh(obj.data);bm.free();obj.data.update()

def mark(b,x,y,z,length,width,angle,mat):
    # Recess fill / printed scale on a single tangent plane.
    u,v=math.cos(angle),math.sin(angle)
    coords=[(x+a*u-c*v,y+a*v+c*u,z) for a,c in [
        (-length/2,-width/2),(length/2,-width/2),(length/2,width/2),(-length/2,width/2)]]
    mesh=bpy.data.meshes.new("scale");mesh.from_pydata([xyz(b,*p) for p in coords],[],[(0,1,2,3)])
    mesh.materials.append(mat);ob=bpy.data.objects.new("Inlaid scale division",mesh);collection.objects.link(ob)

def caption(b,x,y,z,word,size,mat):
    f=bpy.data.curves.new("Printed "+word,"FONT")
    f.body=word;f.size=size;f.align_x="CENTER";f.align_y="CENTER";f.resolution_u=5
    f.materials.append(mat)
    ob=bpy.data.objects.new("Legend | "+word,f);collection.objects.link(ob)
    ob.matrix_world=Matrix(b[1].T).to_4x4()
    ob.location=xyz(b,x,y,z);ob.visible_shadow=False

def host_surface(obj,parts,materials):
    vertices=[obj.matrix_world@v.co for v in obj.data.vertices]
    faces=[tuple(obj.data.polygons[i].vertices) for p in parts if p.mat in materials for i in p.faces]
    return BVHTree.FromPolygons(vertices,faces)

def transfer_print(obj,parts,surface,groups,direction):
    # Old lettering floats up to a centimetre above the panels. Set every
    # ink vertex on its actual tilted receiving skin, after resizing each word.
    inverse=obj.matrix_world.inverted()
    for ids,ratio in groups:
        ids=list(ids)
        center=np.vstack([parts[i].xyz for i in ids]).mean(0)
        for i in ids:
            p=parts[i]
            for vi,original in zip(p.verts,p.xyz):
                pos=center+(original-center)*ratio
                hit,normal,_,_=surface.ray_cast(Vector(pos)+direction*1.2,-direction,8.)
                if hit is not None:
                    obj.data.vertices[int(vi)].co=inverse@(hit+normal*.016)
    obj.data.update()

def bent_wire(name,b,points,r,m):
    c=bpy.data.curves.new(name,"CURVE");c.dimensions="3D";c.resolution_u=8
    c.bevel_depth=r;c.bevel_resolution=5;c.use_fill_caps=True
    sp=c.splines.new("POLY");sp.points.add(len(points)-1)
    for node,p in zip(sp.points,points):node.co=(*xyz(b,*p),1.)
    c.materials.append(m);ob=bpy.data.objects.new(name,c);collection.objects.link(ob)

def subtract_travel_slot(obj,b,lo,hi):
    """Clip only original faces entering the slot. Keep their other UV loops."""
    bm=bmesh.new();bm.from_mesh(obj.data)
    world=np.array(obj.matrix_world)
    transform=b[1]@world[:3,:3];offset=b[1]@(world[:3,3]-b[0])
    bm.verts.index_update()
    positions=np.array([tuple(v.co) for v in bm.verts])@transform.T+offset
    current=set()
    for f in bm.faces:
        points=positions[[v.index for v in f.verts]]
        if np.all(points.max(0)>=lo) and np.all(points.min(0)<=hi):current.add(f)
    inv=obj.matrix_world.inverted()
    for axis in range(3):
        for direction,bound in ((1,lo[axis]),(-1,hi[axis])):
            local=np.zeros(3);local[axis]=bound
            point=inv@Vector(xyz(b,*local))
            normal=(obj.matrix_world.to_3x3().transposed()@Vector(b[1][axis]*direction)).normalized()
            geom=current|{e for f in current for e in f.edges}|{v for f in current for v in f.verts}
            split=bmesh.ops.bisect_plane(bm,geom=list(geom),dist=.000001,
                                         plane_co=point,plane_no=normal)
            current={f for f in split["geom"] if isinstance(f,bmesh.types.BMFace)
                     and normal.dot(f.calc_center_median()-point)>=-.000001}
    assert current, "No substrate found beneath the travel slot"
    bmesh.ops.delete(bm,geom=list(current),context="FACES")
    bm.to_mesh(obj.data);bm.free();obj.data.update()

def dial(b,x,y,z,r,name,index_angle):
    ring(name+" | bearing and seal",b,x,y,z,
         [(r*1.28,-.12,0),(r*1.28,.08,0),(1.23*r,.21,0),(1.12*r,.21,0),(1.06*r,.36,0),
          (.76*r,.36,0),(.74*r,.51,0)],[hard,edge,black],[0,1,1,0,0,2])
    top=r*.78
    ring(name+" | scalloped overmould",b,x,y,z,
         [(r*.79,.36,0),(r*.90,.51,.05*r),(r*.93,top*.41,.07*r),
          (r*.92,top*.84,.075*r),(r*.88,top,.08*r),(r*.76,top+.1,0),
          (r*.71,top+.085,0),(r*.66,top+.10,0)],
         [soft,hard],[0,0,0,0,0,1,1],192,24)
    a=math.radians(index_angle)
    mark(b,x+math.cos(a)*r*.47,y+math.sin(a)*r*.47,z+top+.112,r*.58,.115*r,a,ink)

def optical_retainer(obj):
    b=frame(obj)
    pts=np.array([tuple(obj.matrix_world@v.co) for v in obj.data.vertices])
    dims=np.ptp((pts-b[0])@b[1].T,axis=0)
    w,h=dims[:2]
    square_profile(obj.name+" | recessed glazing channel",b,0,0,[
        (w+2.4,h+2.4,1.40,-.65),(w+2.4,h+2.4,1.40,-.01),
        (w+1.95,h+1.95,1.21,.18),(w+.82,h+.82,.76,.18),
        (w+.59,h+.59,.63,.10),(w-.02,h-.02,.31,.025)],
        [hard,edge,black],[0,1,0,1,2])
    return b

screens=[bpy.data.objects[n] for n in ("mfd-0-attitude","mfd-1-systems","mfd-2-nav")]
front=optical_retainer(screens[0])
for ob in screens[1:]:optical_retainer(ob)
cass=bpy.data.objects["flight-cassette"];parts=pieces(cass)
face_support=host_surface(cass,parts,{"panelDark"})
front_groups={}
for i,p in enumerate(parts):
    ctr,d=bounds(p,front)
    if p.mat=="decalLight" and ctr[2]<3:
        key=(int(np.sign(ctr[0])) if ctr[1]>-28 else 0,round(ctr[1]))
        front_groups.setdefault(key,[]).append(i)
transfer_print(cass,parts,face_support,[(g,.78) for g in front_groups.values()],Vector(front[1][2]))
ids={3,4,*range(18,36)}
ids.update(i for i,p in enumerate(parts) if p.mat=="decalLight" and bounds(p,front)[0][2]>6)
ids.update(i for i,p in enumerate(parts) if p.mat=="decalLight" and abs(bounds(p,front)[0][0])>57)
cut_islands(cass,ids,parts)
def face_height(x,y):
    n=Vector(front[1][2]);hit,_,_,_=face_support.ray_cast(Vector(xyz(front,x,y,3)),-n,12.)
    return float((np.array(hit)-front[0])@front[1][2])

base_z=face_height(75,15)
panel_z=base_z+.64
for s in (-1,1):
    square_profile("Encoder bank | removable chassis and perimeter seal",front,s*74.88,.1,[
        (18.0,63.,1.48,base_z-.09),(18.1,63.1,1.48,base_z+.13),
        (17.92,62.9,1.36,base_z+.23),(17.76,62.76,1.30,base_z+.49),
        (17.41,62.41,1.15,panel_z)],[black,paint],[0,0,1,1],True)
    for y in (-29.5,29.7):
        for x in (-7.2,7.2):socket(front,s*74.88+x,y,panel_z,.42)
    # Radiused casting oriented about the archived transverse trunnion axis.
    u,v,w=front[1]; a=math.radians(22);c,si=math.cos(a),math.sin(a)
    joint=(xyz(front,s*88.35,23.61,-1.41),np.array([v*c+w*si,-v*si+w*c,u]))
    cheek=square_profile("Floating cassette | cast trunnion cheek",joint,0,0,[
        (26.6,31.5,4.0,-5.5),(28.0,32.9,4.6,-5.1),(28.5,33.4,4.7,-4.5),
        (28.6,33.5,4.8,-3.7),(28.6,33.5,4.8,3.7),(28.5,33.4,4.7,4.5),
        (28.0,32.9,4.6,5.1),(26.6,31.5,4.,5.5)],[hard],cap=True)
    for f in cheek.data.polygons:f.use_smooth=len(f.vertices)==4
    axle=(xyz(front,s*88.35,20.33,7.29),np.array([v,w,u]))
    for polarity in (-1,1):
        b=(axle[0],np.array([v,w*polarity,u*polarity]))
        ring("Trunnion | spun dust cap and joint line",b,0,0,4.85,
             [(10.9,-.30,0),(11.1,.12,0),(10.9,.37,0),(10.62,.42,0),
              (10.55,.57,0),(10.49,.72,0),(10.27,1.0,0),(9.74,1.13,0)],
             [black,edge,hard],[0,0,0,1,1,1,2],128)
square_profile("Annunciator strip | continuous rear flange",front,0,34.06,[
    (122.4,7.1,.85,base_z-.08),(122.4,7.1,.85,base_z+.21),
    (121.4,6.36,.65,-.82)],[hard],cap=True)
for i,(x,y,angle) in enumerate([(*bounds(parts[j],front)[0][:2],a) for j,a in
                                 zip(range(30,36),(108,71,127,79,117,86))]):
    # 54 mm grasp diameter on a 1180 mm display; lower than the old 85 mm cap.
    dial(front,x,y,panel_z,2.70,"Cassette encoder %d"%(i+1),angle)
    caption(front,x,y-5.66,panel_z+.016,("BARO","REF","DIM","RANGE","MAP","SEL")[i],1.78,ink)
    for a in np.linspace(22,158,5):
        theta=math.radians(a)
        mark(front,x+4.12*math.cos(theta),y+4.12*math.sin(theta),panel_z+.016,.47,.13,theta,ink)
for x in (-86.84,86.84):
    for y in (-33.61,33.61):socket(front,x,y,face_height(x,y),.85)

# Shallow mechanical switch bezels fit the existing sloped annunciator rail.
for i in [5,6,7,8,9,10,11,12,14,15,16,17]:
    (x,y,z),d=bounds(parts[i],front)
    square_profile("Annunciator | moulded individual bezel",front,x,y,[
        (8.03,4.08,.52,1.78),(8.03,4.08,.52,2.03),(7.79,3.84,.43,2.13),
        (7.12,3.21,.30,2.13),(7.04,3.14,.28,2.02)], [black,hard],[0,1,1,0])
    words=("PWR","GEN","BUS","HYD","OIL","TEMP","CAB","AIR","NAV","COM","TRIM","AUX")
    caption(front,x,y,z+d[2]/2+.016,words[round((x+49.92)/9.08)],.91,black)

fixed=bpy.data.objects["Reference rack, pedal shaft and side stations"];fixed_parts=pieces(fixed)
shell=host_surface(fixed,fixed_parts,{"panelGrey","panelDark"})
transfer_print(fixed,fixed_parts,shell,[(range(265,273),.66),(range(273,283),.66),
    (range(289,295),.76),(range(295,299),.68),(range(299,303),.68),
    (range(315,326),.72),(range(326,330),.75)],Vector((0,0,1)))
old_switches=set()
for i,part in enumerate(fixed_parts):
    b=deck(-1 if part.xyz[:,1].mean()>0 else 1)
    center,span=bounds(part,b)
    if abs(center[0])<18 and 42<center[1]<51 and center[2]>114 and max(span)<6:
        old_switches.add(i)
cut_islands(fixed,{*range(74,83),*range(169,184),*range(206,217),*range(332,336),
                   *range(283,289),*range(303,315),226,258,259,260,261,262,345,346,
                   *old_switches}-{81},fixed_parts)
right,left=deck(1),deck(-1)
for x in (15.4,24.6):
    subtract_travel_slot(fixed,left,np.array([x-2.19,-2.92,106.1]),np.array([x+2.19,28.92,123.0]))
dial(right,4,6,119.29,5.4,"Survey jog wheel",113)
# A stationary engraved scale surrounds the turning rim.
for i,a in enumerate(np.linspace(-32,212,27)):
    a=math.radians(a)
    mark(right,4+8.23*math.cos(a),6+8.23*math.sin(a),119.315,
         .78 if i%2==0 else .38,.12,a,ink)
for i,x in enumerate((1,4.6,8.2,11.8)):
    for j,y in enumerate((30,26.6,23.2)):
        square_profile("Entry key | dust seal and dished face",right,x,y,[
            (3.06,2.91,.34,119.24),(3.10,2.93,.32,119.43),
            (2.83,2.65,.30,119.5),(2.57,2.39,.29,119.48),(2.44,2.27,.33,120.14),
            (2.17,2.00,.31,120.25),(1.82,1.64,.29,120.19)],
            [black,soft,paint],[0,0,0,1,1,2],True)
        caption(right,x,y,120.215,(("1","2","3","+"),("4","5","6","−"),("7","8","9","0"))[j][i],1.24,ink)

square_profile("Gear selector | slotted casting",right,-14,22,[
    (7.25,16.0,1.02,119.19),(7.52,16.24,1.23,119.58),(7.31,15.97,1.26,120.07),
    (6.28,14.98,1.16,121.43),(5.94,14.63,1.1,121.59),
    (2.57,11.65,.87,121.59),(2.26,11.35,.77,121.32),(2.17,11.2,.70,119.38)],
    [black,paint,edge,hard],[0,1,1,2,1,2,3])
for y in (15.8,28.2):socket(right,-14,y,121.59,.37)
loops("Gear selector | swept stainless lever",right,[
    rounded(-14,y,w,d,.24,z) for y,w,d,z in
    ((22,1.41,2.4,119.34),(22,1.39,2.4,121.8),(22.6,1.16,2.21,123.8),
     (23.85,1.13,1.81,126.3),(24.15,1.4,2.3,127.1))],[edge],cap=True)
gear_axis=(xyz(right,-14,24.2,127.15),right[1][[1,2,0]])
ring("Gear selector | wheel profile and tyre",gear_axis,0,0,-1.07,
     [(1.38,0,0),(1.86,.05,0),(2.42,.32,0),(2.58,.57,0),
      (2.58,1.51,0),(2.42,1.77,0),(1.87,2.03,0),(1.4,2.08,0)],
     [hard,soft,edge],[2,0,1,1,1,0,2],80)
socket(gear_axis,0,0,1.02,.48)

def surface_plane(b,x,y,heading=0):
    def sample(xx,yy):
        ray=Vector(xyz(b,xx,yy,143))
        hit,_,_,_=shell.ray_cast(ray,Vector((0,0,-1)),55)
        if hit is None:raise ValueError(("Missing console skin",xx,yy))
        return np.asarray(hit)
    u=sample(x+1,y+heading)-sample(x-1,y-heading)
    v=sample(x-heading,y+1)-sample(x+heading,y-1)
    u/=np.linalg.norm(u);n=np.cross(u,v);n/=np.linalg.norm(n)
    return sample(x,y),np.array([u,np.cross(n,u),n])

def perforations(b):
    # Each pair of cells shares its plate edge. The holes have real walls;
    # the recessed black cassette below them is visible through the openings.
    square_profile("Display cooling | formed flange and well",b,0,0,[
        (43.8,5.36,1.22,-.11),(43.8,5.36,1.22,.16),(43.49,5.12,1.16,.42),
        (41.0,4.1,.56,.42),(40.72,3.98,.46,.21),(40.62,3.94,.42,.05)],
        [black,paint,edge],[0,1,1,2,0],True)
    verts=[];faces=[];midx=[]
    for j in range(2):
        for i in range(13):
            x=(i-6)*3.14;y=(j-.5)*1.93
            # Matching parametric rectangles have the same 36-point loop,
            # preserving the annular strips around an elongated punched slot.
            outer=rounded(x,y,3.14,1.93,.001,.42)
            lip=rounded(x,y,2.58,1.02,.46,.42)
            inner=rounded(x,y,2.44,.89,.39,.355)
            bottom=rounded(x,y,2.44,.89,.39,.21)
            off=len(verts);num=len(outer)
            for pts in (outer,lip,inner,bottom):verts.extend(xyz(b,*p) for p in pts)
            for row,material_index in enumerate((0,1,2)):
                for k in range(num):
                    k2=(k+1)%num;a=off+row*num
                    faces.append((a+k,a+k2,a+k2+num,a+k+num));midx.append(material_index)
    mesh=bpy.data.meshes.new("Punched and folded aluminium");mesh.from_pydata(verts,[],faces)
    for m in (hard,edge,black):mesh.materials.append(m)
    for f,i in zip(mesh.polygons,midx):f.material_index=i
    ob=bpy.data.objects.new("Display cooling | perforated intake sheet",mesh);collection.objects.link(ob)

for sign,b in ((-1,left),(1,right)):
    perf=surface_plane(b,0,72,-sign*.286)
    perforations(perf)
    # The 12 cm service insert follows the actual local slope of the deck.
    # Controls and their indicator lenses share this removable carrier.
    sw=surface_plane(b,0,47.2)
    square_profile("Switch row | sealed carrier",sw,0,0,[
        (38.9,10.68,1.30,-.12),(38.9,10.68,1.30,.10),(38.57,10.38,1.15,.20),
        (38.13,9.96,.99,.35)],[black,paint],[0,0,1],True)
    for x in (-17.72,17.72):
        for y in (-3.33,3.33):socket(sw,x,y,.35,.34)
    for j in (0,1):
        for i in range(7):
            x=(i-3)*4.25;y=(j-.5)*4.35
            if (i+j+sign)%3==0:
                square_profile("Status window | rim and lens",sw,x,y,[
                    (2.54,1.56,.29,.31),(2.54,1.56,.29,.58),(2.15,1.18,.20,.62),
                    (2.08,1.10,.16,.72)], [hard,bpy.data.materials["btnGreen" if j else "btnAmber"]],
                    [0,0,1],True)
            else:
                ring("Switch bank | gasket and locknut",sw,x,y,.35,
                     [(.79,-.04,0),(.79,.1,0),(.66,.23,0),(.48,.24,0),(.36,.53,0)],
                     [hard,edge,black],[0,1,1,2],32)
                angle=math.radians(18 if i%3 else -18);c,s=math.cos(angle),math.sin(angle)
                stalk=(xyz(sw,x,y,.67),np.array([sw[1][0],c*sw[1][1]-s*sw[1][2],s*sw[1][1]+c*sw[1][2]]))
                ring("Switch bank | pivoted handle",stalk,0,0,0,
                     [(.24,0,0),(.20,.91,0),(.31,1.08,0),(.30,1.63,0),(.23,1.75,0)],
                     [steel,soft],[0,0,1,1],32)

# Removable bushing, tapered stem, and a single bent safety bow with two feet.
for y in (6.,22.):
    x=-11.;z=119.3
    ring("Bus toggle | keyed hex retaining nut",left,x,y,z,[(1.32,-.08,0),(1.45,.02,0),
         (1.45,.29,0),(1.24,.39,0)],[edge],[0,0,0],6)
    ring("Bus toggle | sealed spherical pivot",left,x,y,z,[(1.14,.34,0),(1.02,.49,0),(.82,.52,0),
         (.71,.94,0),(.51,1.09,0)],[black,hard],[0,0,1,1],48)
    tilt=math.radians(-14 if y<10 else 14);c,s=math.cos(tilt),math.sin(tilt)
    b=(xyz(left,x,y,z+.72),np.array([left[1][0],c*left[1][1]-s*left[1][2],s*left[1][1]+c*left[1][2]]))
    ring("Bus toggle | stainless shaft and moulded tip",b,0,0,0,
         [(.36,0,0),(.33,1.75,0),(.47,2.05,0),(.48,3.05,0),(.43,3.50,0),(.28,3.67,0)],
         [steel,soft],[0,0,1,1,1],48)
    bow_x=x-2.25
    path=[(bow_x,y-3.03,z+.12),(bow_x,y-3.03,z+3.35)]
    for a in np.linspace(math.pi,math.pi/2,10):
        path.append((bow_x,y-2.16+.87*math.cos(a),z+3.35+.87*math.sin(a)))
    for a in np.linspace(math.pi/2,0,10):
        path.append((bow_x,y+2.16+.87*math.cos(a),z+3.35+.87*math.sin(a)))
    path.append((bow_x,y+3.03,z+.12))
    bent_wire("Safety bow | continuous bent rod",left,path,.22,edge)
    for yy in (y-3.03,y+3.03):
        ring("Guard | swaged foot",left,bow_x,yy,z,[(.47,-.08,0),(.48,.12,0),(.31,.23,0)],[hard],[0,0],32)

square_profile("Breaker bank | countersunk phenolic strip",left,-11,-8.8,[
    (4.3,15.4,.74,119.19),(4.3,15.4,.74,119.43),(4.04,15.14,.65,119.53)],[hard],cap=True)
for j,yy in enumerate((-4.,-7.2,-10.4,-13.6)):
    ring("Thermal breaker | pull collar and reset button",left,-11,yy,119.53,
         [(1.18,-.05,0),(1.22,.12,0),(1.10,.24,0),(.86,.24,0),(.83,.59,0),
          (.88,.68,0),(.82,.92,0),(.7,.98,0)],[edge,black,soft],[0,0,0,1,1,2,2],48)
    caption(left,-11,yy,120.525,("5","5","10","5")[j],.58,ink)

for x in (9.8,20,30.2):
    square_profile("Throttle track | hard anodised cap, bevel and shoe",left,x,13,[
        (3.29,34.5,.90,124.49),(3.52,34.68,.97,124.73),(3.53,34.68,.96,125.03),
        (3.33,34.44,.86,125.17),(3.14,34.26,.83,125.22)], [black,hard,edge],[0,1,2,1],True)
for s,b in [(-1,left),(1,right)]:
    for x in (-21.6,21.6):
        for y in (-11.2,35.2):socket(b,x,y,119.32,.67)
    # Separate laced skin terminates on the underside of the bolted palm support.
    pad=square_profile("Palm pad | rigid support, binding, sewn cover",b,0,-26,[
        (46.8,17.4,2.4,115.52),(47.3,17.7,2.6,116.06),(47.1,17.5,2.7,116.3),
        (47.6,17.9,3.0,116.5),(47.9,18.0,3.2,117.28),(47.7,17.8,3.35,117.45),
        (46.8,17.0,3.4,118.48),(44.7,15.1,3.4,119.08),(39.7,11.2,3.5,119.28)],
        [hard,welt,weave],[0,0,1,1,1,2,2,2],True)
    for face in pad.data.polygons:
        face.use_smooth=len(face.vertices)==4

# The quadrant grip is one moulding split around the existing three lever webs.
throttle=bpy.data.objects["throttle"];throttle_parts=pieces(throttle)
cut_islands(throttle,set(range(6)),throttle_parts)
# Use a true transverse swept grip. Sections narrow toward the thumb and index
# finger, with the elastomer ending against the shoulder of each metal ferrule.
grip_frame=(xyz(left,20,14.5,133.4),left[1][[1,2,0]])
grip_sections=[(-9.0,5.9,4.3),(-8.8,6.3,4.7),(-8.35,6.45,4.82),(-8.14,6.42,4.79),
               (-7.94,6.50,4.88),(-7.4,6.85,5.15),(-5.8,7.42,5.59),(-3.1,7.68,5.9),
               (0,7.76,6.02),(3.3,7.66,5.92),(6.3,7.40,5.75),(7.75,7.0,5.31),
               (8.14,6.51,4.90),(8.35,6.44,4.82),(8.8,6.36,4.75),(9.0,6.05,4.48)]
loops("Throttle | shaped palm grip with ferrules",grip_frame,
      [rounded(0,0,w*.78,h*.79,min(1.48,.33*h),a*.78) for a,w,h in grip_sections],
      [hard,edge,black,soft],[1,0,2,0,3,3,3,3,3,3,3,3,2,0,1],True,True)
ring("Thumb button | ferrule and amber plunger",grip_frame,-.1,.12,7.03,
     [(1.57,-.15,0),(1.50,.04,0),(1.31,.16,0),(1.1,.16,0),(1.07,.40,0),(.89,.54,0)],
     [hard,edge,amber],[0,1,0,2,2],64)
pivot=(xyz(left,20,8.4,110.75),left[1][[1,2,0]])
ring("Quadrant | common transverse pivot",pivot,0,0,0,[
     (.68,-6.9,0),(.81,-6.74,0),(.81,6.74,0),(.68,6.9,0)],[steel],n=72,slots=[0,0,0])
moving_fittings=[]
for x in (15.4,24.6):
    # Recess sidewalls are folded from the track top into the pedestal. The
    # bottom is behind the crank. An actual opening remains between the rails.
    square_profile("Lever travel | deep slot and folded lip",left,x,13,[
        (6.62,35.4,1.67,119.26),(6.42,35.45,1.56,122.61),
        (5.99,35.02,1.45,122.85),(5.32,34.3,1.3,122.85),
        (5.07,33.95,1.21,122.59),(4.62,33.55,1.04,119.47),
        (3.94,31.36,.64,119.39),(3.86,31.26,.61,119.20),(3.86,31.26,.61,106.65)],
        [hard,edge,black],[0,1,0,1,2,0,2,2],"end")
    sections=((109.06,8.4,2.48,2.7),(109.37,8.4,2.82,3.4),(110.75,8.4,2.84,3.78),
              (113.1,8.52,2.65,3.48),(117.5,9.05,2.56,4.02),
              (119.35,9.3,2.67,5.3),(121.5,9.8,2.63,5.4),(124.5,10.7,2.49,5.12),
              (128.4,12.2,2.22,4.15),(130.7,13.6,2.51,4.3),(132.4,14.5,2.8,4.81))
    crank=loops("Throttle | forged crank and top boss",left,
          [rounded(x,y,w,d,.54,z) for z,y,w,d in sections],[edge],cap=True,smooth=True)
    bore_basis=(xyz(left,x,8.4,110.75),left[1][[1,2,0]])
    cutter=ring("Temporary axle bore",bore_basis,0,0,0,
                [(.825,-2.6,0),(.825,2.6,0)],[hard],[0],80)
    bore=crank.modifiers.new("Reamed axle bore","BOOLEAN");bore.operation="DIFFERENCE"
    bore.solver="EXACT";bore.object=cutter
    bpy.context.view_layer.objects.active=crank
    bpy.ops.object.modifier_apply(modifier=bore.name)
    bpy.data.objects.remove(cutter,do_unlink=True)
    polarity=-1 if x<20 else 1
    hub=(xyz(left,x,14.4,131.76),np.array([left[1][1],left[1][2]*polarity,left[1][0]*polarity]))
    ring("Throttle | visible shoulder pin and washer",hub,0,0,0,
         [(1.98,-1.45,0),(2.07,-1.28,0),(2.07,1.35,0),(1.94,1.53,0),
          (1.55,1.54,0),(1.47,1.68,0),(1.22,1.76,0)], [hard,edge,steel],[0,0,1,1,2,2],72)
    moving_fittings.append(socket(hub,0,0,1.76,.52))
    # A split saddle and its exposed front fastener are visible under both ends.
    square_profile("Throttle | clamped grip saddle",left,x,14.43,[
        (2.85,4.41,.62,129.75),(3.22,4.74,.75,130.05),(3.69,5.68,.78,131.22),
        (3.71,5.76,.80,131.52),(3.51,5.56,.74,132.45)],[hard,edge],[1,1,0,0],True)
    face=(xyz(left,x,11.58,131.33),np.array([left[1][0],left[1][2],-left[1][1]]))
    moving_fittings.append(socket(face,0,0,.02,.62))
friction=(xyz(left,7.51,13,121.85),np.array([left[1][1],-left[1][2],-left[1][0]]))
ring("Friction trim | bushing, serrations and pin",friction,0,0,0,
     [(3.36,-.53,0),(3.38,.12,0),(3.06,.31,0),(2.48,.34,0),(2.52,.59,0),
      (3.31,.91,.21),(3.31,1.88,.21),(3.19,2.07,.10),(2.89,2.14,0)],
     [edge,black,soft],[0,0,0,1,1,2,2,2],160,32)
socket(friction,0,0,2.14,.61)
for x in (9.8,20,30.2):
    for y in (-2.5,28.5):socket(left,x,y,125.22,.41)
for i in range(12):
    mark(left,9.48,-.75+i*2.5,125.232,.8 if i%3 else 1.26,.115,0,ink)

def camera(name,pos,target,hfov):
    d=bpy.data.cameras.new(name);d.sensor_fit="HORIZONTAL";d.angle=math.radians(hfov);d.clip_end=3000
    ob=bpy.data.objects.new(name,d);scene.collection.objects.link(ob)
    ob.location=pos;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat("-Z","Y").to_euler()
    return ob

close_left=camera("Machining detail | quadrant",xyz(left,31,-31,162),xyz(left,8,12,123),57)
close_front=camera("Machining detail | glazing and encoder",
                   xyz(front,53,-6,62),xyz(front,67,9,.8),58)
close_right=camera("Machining detail | starboard palm station",
                   xyz(right,-36,-45,169),xyz(right,-1,8,117),58)
inspection=camera("Service view | transverse axle and cranks",
                  xyz(left,59,-40,142),xyz(left,20,12.0,122.5),31)
# Preserve the reference objects' local transforms for their child fittings.
for obj in collection.objects:
    if obj in moving_fittings or obj.name.startswith(("Throttle | shaped","Thumb button","Throttle | forged","Throttle | visible","Throttle | clamped")):
        obj.parent=throttle
        obj.matrix_parent_inverse=throttle.matrix_world.inverted()
    elif obj.name.startswith("mfd-"):
        obj.parent=bpy.data.objects[obj.name.split(" |",1)[0]]
        obj.matrix_parent_inverse=obj.parent.matrix_world.inverted()
bpy.context.view_layer.update()
from detail_pivot import set_axis
set_axis()

def sight(glass):
    coords=[glass.matrix_world@v.co for v in glass.data.vertices]
    start=coords[0];u,v=sorted([q-start for q in coords[1:]],key=lambda p:p.length)[:2]
    deps=bpy.context.evaluated_depsgraph_get()
    hits=0
    for i in np.linspace(.03,.97,23):
        for j in np.linspace(.03,.97,13):
            ray=start+u*float(i)+v*float(j)-pilot.location
            ok,_,_,_,other,_=scene.ray_cast(deps,pilot.location,ray.normalized(),distance=ray.length+.12)
            hits+=int(ok and other==glass)
    return hits,[round(a.length,2) for a in (v,u)]

check={ob.name:sight(ob) for ob in screens}
deps=bpy.context.evaluated_depsgraph_get()
well_hits=[]
for x in (15.4,24.6):
    for y in (1.0,22.5):
        hit,point,_,_,target,_=scene.ray_cast(deps,Vector(xyz(left,x,y,122.2)),Vector((0,0,-1)),distance=20)
        assert hit and target.name.startswith("Lever travel") and abs(point.z-106.65)<.03,(target,point)
        well_hits.append(round(float(point.z),3))
report={"eyeCm":list(pilot.location),"horizontalFovDeg":round(math.degrees(pilot.data.angle),3),
        "screenRaysAndSizeCm":check,"detailObjects":len(collection.objects),
        "wellBottomHitsZcm":well_hits,"pivotZcm":110.75,"axleDiameterCm":1.62,"crankBoreCm":1.65,
        "cameras":{"whole":whole.name,"pilot":pilot.name},
        "sourceBlend":"capture-deck-e2-r2/K01-E2-source-fit.blend"}
(out/"geometry.json").write_text(json.dumps(report,indent=2),encoding="utf8")
assert all(row[0]==299 for row in check.values()),check
assert check[screens[0].name][1]==[118.0,53.6],check
scene.camera=whole;scene.render.filepath="//whole.png"
bpy.ops.wm.save_as_mainfile(filepath=str(out/"K01-E2-machined.blend"),compress=True)
for name,cam in (("whole",whole),("quadrant",close_left),("encoder",close_front),
                 ("starboard",close_right),("pilot",pilot),("rear",bpy.data.objects["Aft overview"])):
    render(name,cam)
for obj in scene.objects:
    if obj.name.startswith(("part_","Studio floor")):obj.hide_render=True
scene.render.film_transparent=True
scene.render.resolution_x,scene.render.resolution_y=1440,810
render("aperture",pilot,8)
# Both service photographs use the same assembled crank geometry. Temporarily
# lift away the stationary sheet metal to expose the shared shaft for inspection.
from detail_service import service_views
service_views(out)
