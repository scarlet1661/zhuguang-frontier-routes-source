"""Editable port power and starboard navigation consoles over the machined E2 cockpit.

Deck coordinates and join dimensions are in centimetres. Both worktops are rebuilt
around real openings. The throttle uses the shaft and travel wells in the source.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).parent))
from detail_measure import bounds, deck, frame, pieces
from detail_pivot import tree

scene = bpy.context.scene
out = Path(bpy.data.filepath).parent.parent / "detail-wing-stations"
out.mkdir(exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
group = bpy.data.collections.new("Wing stations | replaceable flight hardware")
scene.collection.children.link(group)
left, right = deck(-1), deck(1)
materials = bpy.data.materials
paint = materials["E2 | olive grey stove enamel"]
rim = materials["E2 | bead blasted alloy"]
metal = materials["E2 | turned stainless"]
black = materials["E2 | nitrile seals"]
dark = materials["E2 | black anodised alloy"]
rubber = materials["E2 | moulded grip elastomer"]
ink = materials["E2 | warm ivory infill"]
brass = materials["heat"]
amber = materials["E2 | amber phenolic"]
weave = materials["E2 | woven palm rest"]
side_skin = materials["panelDark"]


def pos(b, x, y, z):
    return b[0] + np.array((x, y, z)) @ b[1]


def shift_basis(b, x, y, z, slope=0):
    c, s = math.cos(slope), math.sin(slope)
    u, v, n = b[1]
    return pos(b, x, y, z), np.array([u, c*v+s*n, c*n-s*v])


def basis_matrix(b):
    m = Matrix(b[1].T).to_4x4()
    m.translation = Vector(b[0])
    return m


def mesh(name, b, verts, faces, mats, ids, smooth=()):
    data = bpy.data.meshes.new(name)
    data.from_pydata((np.array(verts) @ b[1] + b[0]).tolist(), [], faces)
    for mat in mats:
        data.materials.append(mat)
    data.polygons.foreach_set("material_index", ids)
    for i in smooth:
        data.polygons[i].use_smooth = True
    data.update()
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    return obj


def fillet(corners, radius, divisions=7):
    """Tangent circular arcs with a bounded setback at each convex or concave corner."""
    p = np.array(corners, dtype=float)
    path = []
    for i, point in enumerate(p):
        a, b = p[i-1]-point, p[(i+1) % len(p)]-point
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a/la, b/lb
        angle = math.acos(np.clip(a@b, -1, 1))
        setback = min(radius/math.tan(angle/2), .42*la, .42*lb)
        centre = point + (a+b)*setback/(1+a@b)
        start, finish = point+a*setback-centre, point+b*setback-centre
        sweep = math.atan2(start[0]*finish[1]-start[1]*finish[0], start@finish)
        theta = math.atan2(start[1], start[0])
        path.extend(centre+np.linalg.norm(start)*np.array([math.cos(t),math.sin(t)])
                    for t in np.linspace(theta, theta+sweep, divisions))
    return np.array(path)


def rect(x, y, w, h, radius):
    return fillet([(x-w/2,y-h/2),(x+w/2,y-h/2),(x+w/2,y+h/2),(x-w/2,y+h/2)],radius)


def circle(x, y, r, count=64):
    a = np.arange(count)*math.tau/count
    return np.column_stack((x+r*np.cos(a), y+r*np.sin(a)))


def scaled(path, amount, centre=None):
    centre = (path.max(0)+path.min(0))/2 if centre is None else centre
    return (path-centre)*amount+centre


def rows(name, b, profiles, mats, indices, top=False, smooth=False):
    count = len(profiles[0][0])
    verts = [(x,y,z) for line,z in profiles for x,y in line]
    faces, ids = [], []
    for j, idx in enumerate(indices):
        for i in range(count):
            a, n = j*count+i, j*count+(i+1)%count
            faces.append((a,n,n+count,a+count))
            ids.append(idx)
    sides = len(faces)
    if top:
        faces.append(tuple(range(len(verts)-count,len(verts))))
        ids.append(indices[-1])
    return mesh(name,b,verts,faces,mats,ids,range(sides) if smooth else ())


def inside(p, path):
    x,y = p
    a, b = path, np.roll(path, -1, axis=0)
    cross = (a[:,1]>y) != (b[:,1]>y)
    return bool(np.count_nonzero(x < (b[cross,0]-a[cross,0])*
        (y-a[cross,1])/(b[cross,1]-a[cross,1])+a[cross,0])%2)


def skin(name, b, outline, holes, z, mat):
    """Cut the sheet in its own plane. Every visible pocket has a real opening."""
    verts, edges = [], []
    for loop in [outline,*holes]:
        first = len(verts)
        verts.extend(Vector(p) for p in loop)
        edges.extend((first+i,first+(i+1)%len(loop)) for i in range(len(loop)))
    pts,_,tri,*_ = delaunay_2d_cdt(verts,edges,[],0,.00001)
    faces = []
    for f in tri:
        centre = np.mean([pts[i][:] for i in f],axis=0)
        if inside(centre,outline) and not any(inside(centre,h) for h in holes):
            faces.append(f)
    return mesh(name,b,[(p.x,p.y,z) for p in pts],faces,[mat],[0]*len(faces))


def edge_stack(name,b,path,spec,mats,slots,cap=False):
    return rows(name,b,[(scaled(path,s),z) for s,z in spec],mats,slots,cap)


def screw(b,x,y,z,r=.42):
    a = np.arange(48)*math.tau/48
    def profile(radius,relief=0):
        rad=radius+relief*np.cos(6*a)
        return np.column_stack((x+rad*np.cos(a),y+rad*np.sin(a)))
    rows("Service captive | counterbore, shoulder and broached drive",b,[
        (profile(r*1.22),z+.006),(profile(r*1.11),z+.032),(profile(r*.99),z+.025),
        (profile(r*.94),z+.085),(profile(r*.40,r*.10),z+.085),
        (profile(r*.35,r*.09),z-.043)],[dark,metal,black],[0,0,1,1,2],True)


def legend(b,x,y,z,word,size,mat=ink):
    f=bpy.data.curves.new("Plate legend","FONT")
    f.body=word; f.align_x="CENTER"; f.align_y="CENTER"; f.size=size
    f.resolution_u=4; f.materials.append(mat)
    o=bpy.data.objects.new("Plate legend | "+word,f); group.objects.link(o)
    o.matrix_world=basis_matrix(shift_basis(b,x,y,z))
    o.visible_shadow=False


def update_substrate():
    ob=bpy.data.objects["Reference rack, pedal shaft and side stations"]
    parts=pieces(ob)
    remove=[]
    counts=[0,0]
    for p in parts:
        side=-1 if p.xyz[:,1].mean()>0 else 1
        b=deck(side)
        points=(p.xyz-b[0])@b[1].T
        low,high=points.min(0),points.max(0)
        centre,_=bounds(p,b)
        if p.mat=="panelDark" and np.all(low>=[-25.1,-15.1,117.05]) and np.all(high<=[25.1,39.1,119.36]):
            remove.extend(p.faces); counts[int(side>0)]+=len(p.faces)
        elif side==1 and p.mat=="btnGreen" and abs(centre[1]-12)<.1:
            remove.extend(p.faces)
        elif p.mat=="decalLight" and side==-1 and -18<centre[0]<-5 and -1<centre[1]<21:
            remove.extend(p.faces)
        elif p.mat=="decalLight" and side==-1 and 11<centre[0]<26 and abs(centre[1]+8.1)<1:
            remove.extend(p.faces)
        elif p.mat=="decalLight" and side==1 and (abs(centre[1]+6)<1.0 or abs(centre[1]-9.36)<.65):
            remove.extend(p.faces)
    assert min(counts)>150,counts
    bm=bmesh.new(); bm.from_mesh(ob.data); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.faces[i] for i in remove],context="FACES")
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    return counts


def formed_opening(name,b,mouth,z,floor):
    edge_stack(name,b,mouth,[(1,z),(.986,z-.08),(.957,z-.16),(.938,floor+.17),
               (.927,floor+.06),(.907,floor)],[rim,side_skin,black],[0,1,1,1,2])


floor_left=118.06
floor_right=118.43
port_outline=fillet([(-20.5,2.2),(-18.5,.45),(-4.6,.45),(.6,2.7),(.6,26.3),
                     (-2.4,32.7),(-17.8,32.7),(-20.5,29.4)],1.0)
nav_outline=fillet([(-4.9,-4.0),(12.8,-4.0),(19.4,1.8),(19.4,32.1),(15.3,36.0),
                    (-2.6,36.0),(-7.3,31.1),(-7.3,19),(-7.6,15.4),(-7.6,.1)],1.1)
key_outline=fillet([(-2.2,19),(12.8,19),(15.6,21.8),(15.6,31.8),(13.9,33.4),
                    (-1.6,33.4),(-3.0,32.0),(-3.0,20.4)],.74)
removed=update_substrate()
drag_slot=rect(6.10,13,4.74,9.35,.89)

for is_left,b in ((True,left),(False,right)):
    if is_left:
        # The starboard edge of this particular casting is interrupted by
        # the outboard lever well. Its opposite well is fully internal.
        outer=fillet([(-25,-15),(25,-15),(25,-2.86),(22.39,-2.86),(22.39,28.86),
                      (25,28.86),(25,39),(-25,39)],.72)
        holes=[port_outline,rect(15.4,13,4.38,31.84,.52),drag_slot]
    else:
        outer=rect(0,12,50,54,1.65); holes=[nav_outline]
    rows("Console | folded perimeter return",b,[(scaled(outer,.997),117.45),(outer,117.81),
         (outer,119.02),(scaled(outer,.991),119.30)],[dark,side_skin],[0,1,1])
    skin("Console | uninterrupted top skin outside service recess",b,scaled(outer,.991),holes,119.3,side_skin)

# Port: an electrical drawer drops into a swaged recess; the breaker shoe in
# front remains on the fixed housing, and the power lever travels alongside.
formed_opening("Power bay | rolled shoulder and inset dark well",left,port_outline,119.30,floor_left)
port_lid=scaled(port_outline,.912)
edge_stack("Power bay | removable enamelled chassis edge",left,port_lid,[
    (1,floor_left-.19),(1,floor_left+.02),(.985,floor_left+.12)],[black,paint],[0,1])
jacks=[(-4.4,10.7),(-4.4,17)]
holes=[circle(-11,y,1.02) for y in (6,22)]
holes.extend(circle(x,y,1.34) for x,y in jacks)
skin("Power bay | punched faceplate",left,scaled(port_lid,.985),holes,floor_left+.12,paint)
for ob in list(scene.objects):
    if ob.name.startswith(("Bus toggle |","Guard | swaged","Safety bow |")):
        ob.location.z+=floor_left+.12-119.3
for y,txt in ((6,"BUS B"),(22,"BUS A")):
    legend(left,-11,y-3.16,floor_left+.132,txt,1.05)
for i,(x,y) in enumerate(jacks):
    z=floor_left+.12
    radii=[(1.39,-.08),(1.51,.12),(1.36,.31),(1.06,.31),(.95,.11),(.94,-.45),(.86,-.56)]
    rows("Power bay | shrouded meter socket",left,[(circle(x,y,r),z+h) for r,h in radii],
         [dark,rim,amber if i else rubber],[0,1,1,2,2,0],True)
    for dx in (-.34,.34):
        rows("Meter socket | recessed contact sleeve",left,[(circle(x+dx,y,r,32),z+h)
              for r,h in ((.22,-.53),(.22,-.24),(.15,-.21),(.14,-.45))],[brass],[0,0,0],True)
for yy,word in ((10.7,"J2 / B"),(17,"J1 / A")):
    legend(left,-4.4,yy-2.32,floor_left+.135,word,.68)
for x,y in ((-17.1,3.9),(-3.25,4.2),(-17.6,29.5),(-4.35,29.5)):
    screw(left,x,y,floor_left+.12)
# Keep the service strip between the opening and the lip of the console.
# The earlier 15.4 cm carrier cantilevered beyond the front of the worktop.
for ob in list(scene.objects):
    if ob.name.startswith("Breaker bank |"):
        for vertex in ob.data.vertices:
            p=(np.array(ob.matrix_world@vertex.co)-left[0])@left[1].T
            p[1]=-7.25+.84*(p[1]+8.8)
            vertex.co=ob.matrix_world.inverted()@Vector(pos(left,*p))
        ob.data.update()
    elif ob.name.startswith("Thermal breaker |") or (
            ob.type=="FONT" and ob.location.y>0 and ob.data.body in ("5","10")):
        center=ob.location if ob.type=="FONT" else np.mean([ob.matrix_world@v.co for v in ob.data.vertices],axis=0)
        y=((np.array(center)-left[0])@left[1].T)[1]
        old_y=min((-4.,-7.2,-10.4,-13.6),key=lambda value:abs(value-y))
        new_y=-2.9+(old_y+4)*2.9/3.2
        ob.location+=Vector(left[1][1])*(new_y-old_y)
edge_stack("Friction adjuster | relieved opening through console skin",left,drag_slot,[
    (1,119.30),(.96,119.19),(.90,118.93),(.89,117.66)],[rim,dark,black],[0,1,2],True)
# The stationary cheek runs under the rotating wheel. Its two ends bolt to the
# side of the quadrant. The driver has the entire upper half free to grip.
cheek=(pos(left,7.51,13,121.85),np.array([left[1][1],-left[1][2],-left[1][0]]))
angles=np.linspace(-.04,math.pi+.04,89)
def fork_profile(outer,inner):
    return np.array([(r*math.cos(a),r*math.sin(a)) for r,arc in
                     ((outer,angles),(inner,angles[::-1])) for a in arc])
rows("Friction adjuster | fixed U-shaped bearing guard",cheek,[
    (fork_profile(4.22,3.73),-.25),(fork_profile(4.22,3.73),2.44),
    (fork_profile(4.14,3.80),2.55)],[dark,rim],[0,1],True)
for axis in (-1,1):
    screw(cheek,axis*3.965,.13,2.55,.17)
legend(left,2.03,7.5,119.319,"FRIC",.77)
legend(left,20,-7.9,119.319,"THRUST",1.13)
for y,text in ((1.20,"IDLE"),(25.9,"MAX")):
    legend(left,10.18,y,125.235,text,.56)

# Starboard: the near end is a broad thumb-wheel seat. The keyboard mounts on
# an inclined rear casting with a finger fence on its blind side.
formed_opening("Navigation well | flared die-cast throat",right,nav_outline,119.3,floor_right)
nav_lid=scaled(nav_outline,.915)
edge_stack("Navigation well | cassette perimeter and gasket",right,nav_lid,[
    (1,floor_right-.18),(1,floor_right+.03),(.988,floor_right+.13)],[black,dark],[0,1])
skin("Navigation well | machined wheel deck",right,scaled(nav_lid,.988),
     [circle(4,6,4.45),key_outline],floor_right+.13,paint)
wheel_offset=floor_right+.13-119.29
for ob in list(scene.objects):
    if ob.name.startswith("Survey jog wheel") or ob.name.startswith("Inlaid scale division") and ob.type=="MESH" and (
            -180<ob.data.vertices[0].co.y<-65 and abs(ob.data.vertices[0].co.z-119.315)<.025):
        ob.location.z+=wheel_offset
# Re-seat the old index stripe, which was instanced on the wheel rather than the faceplate.
for ob in list(scene.objects):
    if ob.name.startswith("Inlaid scale division") and ob.type=="MESH":
        centre=np.mean([v.co[:] for v in ob.data.vertices],axis=0)
        x,y,z=(centre-right[0])@right[1].T
        if abs(x-4)<6 and abs(y-6)<6 and z>122: ob.location.z+=wheel_offset
key_pitch=math.radians(7)
key_b=shift_basis(right,0,19,floor_right+.23,key_pitch)
key_local=key_outline-np.array([0.,19.])
upper=[(x,19+y*math.cos(key_pitch),floor_right+.23+y*math.sin(key_pitch)) for x,y in key_local]
verts=[(x,y,floor_right-.15) for x,y in key_outline]+upper
k=len(key_outline)
mesh("Navigation keys | sloped front and return flanges",right,verts,
     [(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)],[dark],[0]*k)
keyholes=[rect(x,y-19,2.63,2.46,.26) for x in (1,4.6,8.2,11.8) for y in (23.2,26.6,30)]
skin("Navigation keys | punched keyboard carrier",key_b,key_local,keyholes,0,dark)
move_keys=basis_matrix(key_b)@basis_matrix(shift_basis(right,0,19,119.3)).inverted()
for ob in list(scene.objects):
    if ob.name.startswith("Entry key |") or (ob.type=="FONT" and ob.name.startswith("Legend |")
            and ob.location.y<0 and ob.data.body in set("1234567890+−")):
        ob.matrix_world=move_keys@ob.matrix_world
for x,y in ((-3.05,-.2),(13.55,12.6)):
    screw(right,x,y,floor_right+.13,.36)
for x,y in ((-.9,1.76),(12.9,1.76),(-.82,12.4)):
    screw(key_b,x,y,.002,.32)
for dx in (-.28,0,.28):
    bump=rect(4.6+dx,26.6-19-.65,.105,.29,.048)
    edge_stack("Number five | home-key tactile nib",key_b,bump,[(1,.901),(.81,.986)], [rubber],[0],True)

# Flush replaceable three-window lens assembly. Individually hooded, with the
# indicator face set below the upper edge and a visible dark separating wall.
lamp=rect(-14,12,9.35,3.32,.57)
edge_stack("Gear indication | black gasket and lens housing",right,lamp,[
   (1,119.28),(1,119.47),(.969,119.59),(.920,120.12)], [black,dark],[0,1,1])
pixels=[rect(x,12,2.26,1.79,.32) for x in (-16.5,-14.,-11.5)]
skin("Gear indication | three aperture mask",right,scaled(lamp,.92),pixels,120.12,dark)
lens=materials["btnGreen"].copy();lens.name="E2 | unpowered smoked indicator glass"
glass_node=next(n for n in lens.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
glass_node.inputs["Base Color"].default_value=(.016,.039,.032,1)
glass_node.inputs["Roughness"].default_value=.23
glass_node.inputs["Emission Strength"].default_value=0
for p in pixels:
    rows("Gear indication | grained green lens, shadow lip",right,[
        (p,120.12),(scaled(p,.91),119.83),(scaled(p,.84),119.89)],
        [black,lens],[0,1],True)
for x,word in zip((-16.5,-14,-11.5),("UP","TR","DN")):
    legend(right,x,9.83,119.317,word,.65)
legend(right,-14,7.91,119.318,"GEAR",1.13)
for yy,word in ((15.8,"UP"),(28.2,"DN")):
    legend(right,-19.2,yy,119.318,word,.76)
gear_base=(pos(right,-14,24.2,127.15),right[1][[1,2,0]])
for sign in (-1,1):
    b=(gear_base[0],np.array([gear_base[1][0],sign*gear_base[1][1],sign*gear_base[1][2]]))
    rows("Gear lever | recessed hub bearing and turned cap",b,[(circle(0,0,r),h)
         for r,h in ((1.50,.86),(1.43,1.02),(1.32,1.10),(1.02,1.10),(.98,.99),(.79,1.0),(.76,1.11))],
         [dark,rim,black],[0,0,1,1,2,0],True)
    screw(b,0,0,1.11,.39)

# The detachable thumb wheel is turned in one blank. Its face is sampled as
# concentric rings with a concave, off-centre cup a finger can actually enter.
wheel=bpy.data.objects["Survey jog wheel | scalloped overmould"]
bpy.data.objects.remove(wheel,do_unlink=True)
z=floor_right+.13
n=144
a=np.arange(n)*math.tau/n
wheelbase=[(4.25,.36,0),(4.83,.57,.19),(4.95,1.15,.24),(4.98,2.95,.24),
           (4.83,3.58,.23),(4.61,3.86,.15),(4.42,3.96,0),(4.19,3.97,0)]
paths=[]
for r,h,relief in wheelbase:
    radial=r+relief*(.5+.5*np.cos(24*a))
    paths.append(np.column_stack((4+radial*np.cos(a),6+radial*np.sin(a),np.full(n,z+h))))
for r in np.linspace(4.13,.019,54):
    x,y=r*np.cos(a),r*np.sin(a)
    d=np.hypot(x-1.52,y+.94)
    t=np.clip(1-(d/1.51)**2,0,1)
    h=3.99+.13*(1-(r/4.13)**2)-.9*t**2
    paths.append(np.column_stack((4+x,6+y,z+h)))
verts=np.vstack(paths); faces=[]; ids=[]
for j in range(len(paths)-1):
    for i in range(n):
        p=j*n+i;q=j*n+(i+1)%n
        faces.append((p,q,q+n,p+n));ids.append(0 if j<5 else 1 if j==5 else 2)
faces.append(tuple(range(len(verts)-n,len(verts))));ids.append(2)
mesh("Navigation | thumb-cupped wheel and fluted driving rim",right,verts,faces,
     [rubber,rim,dark],ids,range(len(faces)-1))
# Exchange the old pointer for a pocket of contrasting inlay following the
# crown of the wheel. Radial subdivision prevents it disappearing in the dome.
for ob in list(scene.objects):
    if ob.name.startswith("Inlaid scale division") and ob.type=="MESH":
        w=np.array([ob.matrix_world@v.co for v in ob.data.vertices])
        local=(w-right[0])@right[1].T
        if abs(local[:,0].mean()-4)<6 and abs(local[:,1].mean()-6)<6 and local[:,2].mean()>122:
            bpy.data.objects.remove(ob,do_unlink=True)
direction=np.array([math.cos(math.radians(113)),math.sin(math.radians(113))])
side=np.array([-direction[1],direction[0]])
index_vertices=[]
for r in np.linspace(2.12,3.95,10):
    for d in (-.16,.16):
        v=direction*r+side*d
        index_vertices.append((4+v[0],6+v[1],z+3.99+.13*(1-v@v/4.13**2)+.018))
mesh("Navigation | indexed ivory wheel inlay",right,index_vertices,
     [(i,i+2,i+3,i+1) for i in range(0,18,2)],[ink],[0]*9)
# Scale the complete assembly including the annular bearing, marks and inlay
# about its shared axle. A diameter of 8.3 cm leaves a grip-clear land.
bpy.context.view_layer.update()
for ob in list(scene.objects):
    if ob.type!="MESH": continue
    if not ob.name.startswith(("Survey jog wheel","Navigation | thumb-cupped","Navigation | indexed","Inlaid scale division")):continue
    world=ob.matrix_world
    local=(np.array([world@v.co for v in ob.data.vertices])-right[0])@right[1].T
    if np.max(np.abs(local[:,:2]-[4,6]))>9.6:continue
    for v,p in zip(ob.data.vertices,local):
        x,y=np.array([4,6])+.80*(p[:2]-[4,6])
        v.co=world.inverted()@Vector(pos(right,x,y,p[2]))
    ob.data.update()
legend(right,4,-.59,floor_right+.146,"SURVEY RANGE",1.03)
for x,y,word in ((-2.68,1.84,"MIN"),(10.68,1.84,"MAX")):
    legend(right,x,y,floor_right+.146,word,.64)


def grip_overmould():
    """Rebuild the original grip around its existing ferrules. Each end has the
    original docking diameter; only the hand span bulges and rolls under."""
    old=bpy.data.objects["Throttle | shaped palm grip with ferrules"]
    parent=old.parent
    bpy.data.objects.remove(old,do_unlink=True)
    base=(pos(left,20,14.5,133.4),left[1][[1,2,0]])
    samples=np.linspace(-7.02,7.02,127)
    verts=[]; faces=[]; indices=[]
    for u in samples:
        t=min(1.,abs(u)/7.02)
        # Soft palm crown above, index and middle-finger scallops below.
        swell=max(0.,1-t**2)
        for j in range(112):
            a=math.tau*j/112
            ca,sa=math.cos(a),math.sin(a)
            px=math.copysign(abs(ca)**.75,ca)
            py=math.copysign(abs(sa)**.8,sa)
            band=min(1.,max(0.,(6.28-abs(u))/.45))
            underneath=max(0.,-.75*ca-.65*sa)**2
            seat=sum(math.exp(-((u-centre)/.88)**2) for centre in (-4.1,-1.4,1.28,3.92))
            # Twenty-six shallow moulded chevrons terminate on the side of the
            # pad, leaving the top free of abrasion under the pilot's palm.
            wave=max(0.,math.cos(math.tau*(u/.53+.44*abs(sa))))**4
            knurl=.090*wave*band*(max(0.,-ca)**1.6)
            groove=.27*underneath*seat*band+knurl
            seam=.038*math.exp(-((sa+.24)/.045)**2)*band
            ferrule=.085*math.exp(-((abs(u)-6.61)/.072)**2)
            x=px*(2.37+.80*swell-groove-seam-ferrule)+.13*swell
            y=py*(1.79+.73*swell-groove-seam-ferrule)+.13*swell
            verts.append((x,y,u))
    for k in range(len(samples)-1):
        u=(samples[k]+samples[k+1])/2
        for j in range(112):
            a=k*112+j;q=k*112+(j+1)%112
            faces.append((a,q,q+112,a+112))
            indices.append(1 if abs(u)>6.79 else 2 if abs(u)>6.52 else 3 if abs(u)>6.33 else 0)
    faces.extend([tuple(range(111,-1,-1)),tuple(range(len(verts)-112,len(verts)))])
    indices.extend([1,1])
    body=mesh("Throttle | thumb shoulder and scalloped elastomer",base,verts,faces,
              [rubber,rim,dark,black],indices,range(len(faces)-2))
    body.parent=parent
    body.matrix_parent_inverse=parent.matrix_world.inverted()


def hood(b, name):
    """Return-folded sheet, with one continuous front hem from cheek to cheek.
    Its upper crest sits outside the glass. The side feet die into the bezel."""
    outline=fillet([(-34.7,-14),(-34.7,20.9),(34.7,20.9),(34.7,-14),
                    (33.87,-13.7),(33.87,20.02),(-33.87,20.02),(-33.87,-13.7)],.44,9)
    def protrusion(y):
        t=np.clip((y+14)/34.0,0,1)
        return .30+2.45*t*t*(3-2*t)
    profiles=[[(x,y,-.90) for x,y in outline],
              [(x,y,protrusion(y)-.18) for x,y in outline],
              [(x*.9994,y,protrusion(y)) for x,y in outline]]
    verts=sum(profiles,[]); count=len(outline); faces=[]; indices=[]
    for k in (0,1):
        for i in range(count):
            a=k*count+i; q=k*count+(i+1)%count
            faces.append((a,q,q+count,a+count)); indices.append(k)
    # End face is non-planar: triangulate its three strips rather than asking
    # the renderer to span the open viewing aperture with an ngon.
    points=[Vector(xy) for xy in outline]
    edges=[(i,(i+1)%count) for i in range(count)]
    vs,_,tri,*_=delaunay_2d_cdt(points,edges,[],0,.00001)
    for f in tri:
        centre=np.mean([vs[i][:] for i in f],axis=0)
        if inside(centre,outline):
            face=[len(verts)+i for i in range(3)]
            verts.extend((vs[i].x,vs[i].y,protrusion(vs[i].y)) for i in f)
            faces.append(face); indices.append(0)
    mesh(name+" | one-piece formed glare hood",b,verts,faces,[dark,rim],indices)
    for x in (-34.2,34.2):
        for y in (-11.6,14.8):
            screw(b,x,y,protrusion(y),.25)


grip_overmould()
for name in ("mfd-1-systems","mfd-2-nav"):
    hood(frame(bpy.data.objects[name]),name)

def rocker_bank(b, words):
    """One sight line from a rocker to its telltale, on a shared tilted sheet."""
    chassis=bpy.data.objects["Reference rack, pedal shaft and side stations"]
    fixed=tree(chassis)
    def sample(x,y):
        p,*_=fixed.ray_cast(Vector(pos(b,x,y,143)),Vector((0,0,-1)),50)
        return np.array(p)
    u=sample(1,47.2)-sample(-1,47.2);u/=np.linalg.norm(u)
    normal=np.cross(u,sample(0,48.2)-sample(0,46.2));normal/=np.linalg.norm(normal)
    surface=(sample(0,47.2),np.array([u,np.cross(normal,u),normal]))
    lid=shift_basis(surface,0,0,.98,math.radians(8))
    outline=rect(0,0,38.5,10.2,1.08)
    base=scaled(outline,1.018)
    rows("Switch shelf | sealed mounting flange",surface,[(base,-.10),(base,.14),
         (outline,.24)],[black,dark],[0,1])
    lower=[(x,y,.19) for x,y in outline]
    upper=[(x,y*math.cos(math.radians(8)),.98+y*math.sin(math.radians(8))) for x,y in outline]
    count=len(outline)
    mesh("Switch shelf | wedge folded down to original sloping deck",surface,lower+upper,
         [(i,(i+1)%count,count+(i+1)%count,count+i) for i in range(count)],[dark],[0]*count)
    cuts=[]
    for i,word in enumerate(words):
        x=(i-2)*6.6
        rocker=rect(x,-1.34,3.74,4.91,.67)
        window=rect(x,3.12,2.66,.89,.25)
        cuts.extend((rocker,window))
        edge_stack("Rocker station | gasket rolled inside cut edge",lid,rocker,[
            (1,0),(.967,-.08),(.927,-.28),(.88,-.33)], [rim,black],[0,1,1],True)
        # Both ends dip below the surrounding coaming. The fixed pivot runs
        # across the middle, so only one end of the key stands proud.
        body=rect(0,0,3.28,4.58,.54)
        switch=shift_basis(lid,x,-1.34,.12,math.radians(10 if i in (0,3) else -9))
        edge_stack("Rocker station | crowned paddle and recessed hinge",switch,body,[
            (.94,-.28),(1,-.02),(.995,.28),(.90,.44),(.83,.48)], [dark,rubber],[0,0,1,1],True)
        for y in (-1.41,-1.09,-.77):
            ribs=rect(0,y,1.96,.105,.05)
            edge_stack("Rocker paddle | moulded touch ridge",switch,ribs,
                       [(1,.47),(.94,.53)], [rubber],[0],True)
        edge_stack("Telltale | optical tunnel and recessed diffuser",lid,window,[
            (1,0),(.90,-.12),(.80,-.065)], [black,materials["btnAmber" if i==3 else "btnGreen"]],[0,1],True)
        legend(switch,0,.52,.496,word,.67)
    skin("Switch shelf | common punched face",lid,outline,cuts,0,paint)
    for x in (-17.6,17.6):
        for y in (-3.18,3.13):
            screw(lid,x,y,0,.36)
    # Remove the close-by four former bolts on the original flat lip.
    for ob in list(bpy.data.collections["E2 | machined and upholstered fittings"].objects):
        if not ob.name.startswith("Captive screw") or ob.type!="MESH":continue
        c=(np.array([ob.matrix_world@v.co for v in ob.data.vertices]).mean(0)-surface[0])@surface[1].T
        if abs(abs(c[0])-17.72)<.3 and abs(abs(c[1])-3.33)<.3 and abs(c[2]-.36)<.3:
            bpy.data.objects.remove(ob,do_unlink=True)


for ob in list(scene.objects):
    if ob.name.startswith(("Status window | rim","Switch bank |","Switch row | sealed carrier")):
        bpy.data.objects.remove(ob,do_unlink=True)
rocker_bank(left,("CABIN","VENT","PUMP","TIE","AUX"))
rocker_bank(right,("NAV","COM","BEACON","SCAN","MARK"))

def upholster(b):
    # Two pierced rows of lock stitch turn with the upper radius; no isolated
    # floating dashes. The ribbon rises only between its two puncture points.
    base=rect(0,-26,44.2,14.74,3.40)
    inside_seam=rect(0,-26,43.5,14.18,3.39)
    profiles=[(base,119.135),(inside_seam,119.16)]
    rows("Palm rest | pressed welt along cover shoulder",b,profiles,[materials["E2 | upholstery binding"]],[0])
    curve=np.vstack([inside_seam,inside_seam[:1]])
    length=np.linalg.norm(np.diff(curve,axis=0),axis=1)
    total=np.r_[0,np.cumsum(length)]
    def point(s):
        s%=total[-1]; i=min(np.searchsorted(total,s,side="right")-1,len(length)-1)
        return curve[i]+(curve[i+1]-curve[i])*(s-total[i])/length[i]
    v,f=[],[]
    for dist in np.arange(0,total[-1]-.60,.54):
        ends=[point(dist+t) for t in (.04,.12,.23,.34,.41)]
        for k,(pt,h) in enumerate(zip(ends,(119.141,119.177,119.19,119.177,119.141))):
            tangent=ends[min(k+1,4)]-ends[max(k-1,0)]
            lateral=np.array([-tangent[1],tangent[0]])/np.linalg.norm(tangent)*.033
            offset=len(v)
            for rad in np.arange(6)*math.tau/6:
                x,y=pt+lateral*math.cos(rad)
                v.append((x,y,h+.029*math.sin(rad)))
            if k:
                f.extend((offset+j-6,offset+(j+1)%6-6,offset+(j+1)%6,offset+j) for j in range(6))
    mesh("Palm rest | lock stitch returning through upholstery",b,v,f,[weave],[0]*len(f),range(len(f)))


for b in (left,right): upholster(b)
bpy.context.view_layer.update()
whole=bpy.data.objects["Above and behind original seat"]
pilot=bpy.data.objects["K01 normal seated view"]
close_left=bpy.data.objects["Machining detail | quadrant"]
close_right=bpy.data.objects["Machining detail | starboard palm station"]
def camera_from_deck(name,b,eye,target,fov):
    data=bpy.data.cameras.new(name);data.sensor_fit="HORIZONTAL";data.angle=math.radians(fov)
    data.clip_end=3000
    obj=bpy.data.objects.new(name,data);scene.collection.objects.link(obj)
    obj.location=pos(b,*eye)
    obj.rotation_euler=(Vector(pos(b,*target))-obj.location).to_track_quat("-Z","Y").to_euler()
    return obj
port_overview=camera_from_deck("Port | entire working surface and wrist roll",left,
    (48,-73,191),(0,26,120),66)
starboard_overview=camera_from_deck("Starboard | entire working surface and wrist roll",right,
    (-48,-73,191),(0,26,120),66)
scene.camera=whole
scene.render.resolution_percentage=100
scene.render.resolution_x,scene.render.resolution_y=1920,1080
scene.render.filepath="//whole.png"
scene.cycles.samples=32
scene.cycles.use_denoising=True
bpy.ops.wm.save_as_mainfile(filepath=str(out/"K01-E2-wing-stations.blend"),compress=True)

def render(name,cam,samples=32):
    scene.camera=cam;scene.cycles.samples=samples;scene.render.filepath=str(out/(name+".png"))
    bpy.ops.render.render(write_still=True)

for name,cam in (("quadrant",close_left),("starboard",close_right),("whole",whole),("pilot",pilot),
                 ("port-workstation",port_overview),("starboard-workstation",starboard_overview)):
    render(name,cam)
grey=bpy.data.materials.new("Inspection porcelain"); grey.diffuse_color=(.47,.49,.48,1)
scene.view_layers[0].material_override=grey
render("left-clay",close_left,20);render("right-clay",close_right,20)
scene.view_layers[0].material_override=None
for ob in scene.objects:
    if ob.name.startswith(("part_","Studio floor")):ob.hide_render=True
scene.render.film_transparent=True
scene.render.resolution_x,scene.render.resolution_y=1440,810
render("aperture",pilot,8)

parent=bpy.data.objects["throttle"]
pose=parent.matrix_world.copy()
stationary=[(ob.name,tree(ob)) for ob in group.objects if ob.type=="MESH" and ob.parent!=parent]
hits=[]
for a in range(-12,13):
    parent.matrix_world=pose@Matrix.Rotation(math.radians(a),4,"X")
    bpy.context.view_layer.update()
    for ob in parent.children:
        moving=tree(ob)
        for name,test in stationary:
            if moving.overlap(test):hits.append([a,ob.name,name])
parent.matrix_world=pose
bpy.context.view_layer.update()
view_checks={}
for name in ("mfd-0-attitude","mfd-1-systems","mfd-2-nav"):
    ob=bpy.data.objects[name]
    pts=[ob.matrix_world@v.co for v in ob.data.vertices]
    u,v=sorted([p-pts[0] for p in pts[1:]],key=lambda p:p.length)[:2]
    visible=0
    for i in np.linspace(.03,.97,23):
        for j in np.linspace(.03,.97,13):
            ray=pts[0]+u*float(i)+v*float(j)-pilot.location
            ok,_,_,_,hit,_=scene.ray_cast(bpy.context.evaluated_depsgraph_get(),
                pilot.location,ray.normalized(),distance=ray.length+.12)
            visible+=int(ok and hit==ob)
    view_checks[name]=visible
report={"originalTopFacesRemoved":removed,"newFixedMeshes":len(stationary),"throttlePoses":25,
        "screenSamplesVisibleOutOf299":view_checks,
        "throttleContacts":hits,"keybedDegrees":7,"wheelThumbCupDepthCm":.9,
        "leftPanelRecessCm":119.3-floor_left-.12,"pilotEyeCm":list(pilot.location),
        "horizontalFov":round(math.degrees(pilot.data.angle),3)}
(out/"inspection.json").write_text(json.dumps(report,indent=2),encoding="utf8")
assert not hits,hits[:5]
assert min(view_checks.values())==299,view_checks
