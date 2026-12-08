"""K01 pedal box. Dimensions in ship centimetres; +X forward, Z up.

The original lower pivot pins stay at their authored positions and ride with
the hanging levers. Both footplates have independent pivots coaxial to a pin.
"""
import math
import bmesh
import bpy
import numpy as np
from mathutils import Vector, Matrix

from detail_measure import pieces

GROUP="K01 line | foot controls"
V=Vector
UPPER=(860.45,72.30)
LOWER=(823.00,53.70)
VERT=V((.44520,0,.89543))
FACE=V((-.89543,0,.44520))


def smooth(t):
    t=min(1.0,max(0.0,t))
    return t*t*(3-2*t)


def material(name,color,metal,rough,grain=0,heel=0):
    m=bpy.data.materials.new("K01 pedals | "+name)
    m.diffuse_color=(*color,1);m.use_nodes=True
    tree=m.node_tree;new=tree.nodes.new;link=tree.links.new
    p=next(n for n in tree.nodes if n.type=="BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Metallic"].default_value=metal;p.inputs["Roughness"].default_value=rough
    pos=new("ShaderNodeNewGeometry").outputs["Position"]
    if grain:
        noise=new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=grain;noise.inputs["Detail"].default_value=2
        link(pos,noise.inputs["Vector"])
        bump=new("ShaderNodeBump");bump.inputs["Strength"].default_value=.15;bump.inputs["Distance"].default_value=.014
        link(noise.outputs["Fac"],bump.inputs["Height"]);link(bump.outputs["Normal"],p.inputs["Normal"])
    if heel:
        # Two elongated boot contact tracks on an otherwise rough deck.
        sub=new("ShaderNodeVectorMath");sub.operation="SUBTRACT";sub.inputs[1].default_value=(797.8,heel*24.6,38.1);link(pos,sub.inputs[0])
        scale=new("ShaderNodeVectorMath");scale.operation="MULTIPLY";scale.inputs[1].default_value=(.092,.14,.32);link(sub.outputs["Vector"],scale.inputs[0])
        dist=new("ShaderNodeVectorMath");dist.operation="LENGTH";link(scale.outputs[0],dist.inputs[0])
        ramp=new("ShaderNodeValToRGB");ramp.color_ramp.elements[0].color=(.29,.29,.29,1);ramp.color_ramp.elements[1].color=(rough,rough,rough,1);ramp.color_ramp.interpolation="EASE";link(dist.outputs["Value"],ramp.inputs[0]);link(ramp.outputs[0],p.inputs["Roughness"])
        lint=new("ShaderNodeVectorMath");lint.operation="MULTIPLY";lint.inputs[1].default_value=(.20,6.6,1.0);link(pos,lint.inputs[0])
        drag=new("ShaderNodeTexNoise");drag.inputs["Scale"].default_value=1.3;drag.inputs["Detail"].default_value=1.5;link(lint.outputs[0],drag.inputs["Vector"])
        gain=new("ShaderNodeMapRange");gain.inputs["From Min"].default_value=.39;gain.inputs["From Max"].default_value=.71;gain.inputs["To Min"].default_value=.12;gain.inputs["To Max"].default_value=.78;link(drag.outputs[0],gain.inputs["Value"])
        mask=new("ShaderNodeMapRange");mask.inputs["From Min"].default_value=.18;mask.inputs["From Max"].default_value=1.14;mask.inputs["To Min"].default_value=1;mask.inputs["To Max"].default_value=0;link(dist.outputs["Value"],mask.inputs["Value"])
        mult=new("ShaderNodeMath");mult.operation="MULTIPLY";link(gain.outputs[0],mult.inputs[0]);link(mask.outputs[0],mult.inputs[1]);mix=new("ShaderNodeMixRGB");mix.inputs[1].default_value=(*color,1);mix.inputs[2].default_value=(.292,.302,.284,1);link(mult.outputs[0],mix.inputs[0]);link(mix.outputs[0],p.inputs["Base Color"])
    return m


def raw(group,name,verts,faces,mats,idx=None,parent=None):
    data=bpy.data.meshes.new(name);data.from_pydata(verts,[],faces)
    for m in mats:data.materials.append(m)
    for i,f in enumerate(data.polygons):
        if idx:f.material_index=idx[i]
        f.use_smooth=True
    data.update();data.set_sharp_from_angle(angle=math.radians(39))
    ob=bpy.data.objects.new("K01 pedals | "+name,data);group.objects.link(ob)
    if parent:
        ob.parent=parent;ob.matrix_parent_inverse=parent.matrix_world.inverted()
    return ob


def loft(group,name,rows,mats,idx=None,parent=None,cap=True):
    n=len(rows[0]);faces=[];ids=[]
    for k in range(len(rows)-1):
        for i in range(n):
            j=(i+1)%n
            faces.append((k*n+i,k*n+j,(k+1)*n+j,(k+1)*n+i));ids.append(idx[k] if idx else 0)
    if cap:
        faces.extend((tuple(reversed(range(n))),tuple(range((len(rows)-1)*n,len(rows)*n))))
        ids.extend((0,idx[-1] if idx else 0))
    return raw(group,name,[p for layer in rows for p in layer],faces,mats,ids,parent)


def turned(group,name,x,y,z,profile,mat,parent=None):
    rows=[]
    for yy,r in profile:
        rows.append([(x+r*math.cos(a*math.tau/64),y+yy,z+r*math.sin(a*math.tau/64)) for a in range(64)])
    return loft(group,name,rows,[mat],parent=parent,cap=False)


def eye(group,name,x,y,z,r0,r1,half,mat,parent=None):
    return turned(group,name,x,y,z,[(-half+.045,r0),(-half,r0+.06),(-half,r1-.10),(-half+.12,r1),(half-.12,r1),(half,r1-.10),(half,r0+.06),(half-.045,r0),(-half+.045,r0)],mat,parent)


def assembly(group,name,position,parent=None):
    o=bpy.data.objects.new("K01 pedals | "+name,None);group.objects.link(o)
    o.empty_display_type="PLAIN_AXES";o.empty_display_size=1.6
    if parent:
        o.parent=parent;o.matrix_parent_inverse=parent.matrix_world.inverted()
    o.matrix_world=Matrix.Translation(V(position));bpy.context.view_layer.update();return o


def strip_original(group):
    rack=bpy.data.objects["Reference rack, pedal shaft and side stations"]
    islands=pieces(rack);retire=[];pins={}
    for piece in islands:
        c=(piece.xyz.min(0)+piece.xyz.max(0))*.5
        x,y,z=c
        if not 12.5<abs(y)<37.2:continue
        isplate=813.1<x<828 and 41<z<68
        islink=841.7<x<842 and 63<z<65 or 849.34<x<849.66 and 60<z<61 or 836.8<x<837.2 and 62<z<63
        isheel=780<x<809 and 37.4<z<38.9 and abs(abs(y)-25)<.11
        if not(isplate or islink or isheel):continue
        retire.extend(piece.faces)
        if piece.mat=="heat" and abs(x-LOWER[0])<.2 and abs(z-LOWER[1])<.2:
            # Copy the actual authored axle and material exactly, not a proxy.
            keys={int(idx):i for i,idx in enumerate(piece.verts)}
            fs=[tuple(keys[v] for v in rack.data.polygons[f].vertices) for f in piece.faces]
            pin=raw(group,"original footplate pin "+("L" if y>0 else "R"),piece.xyz,fs,[rack.material_slots[rack.data.polygons[piece.faces[0]].material_index].material])
            pins[1 if y>0 else -1]=pin
    if len(pins)!=2:raise ValueError("The two authored lower pins were not found")
    rack.data=rack.data.copy()
    bm=bmesh.new();bm.from_mesh(rack.data);bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.faces[i] for i in retire],context="FACES");bm.to_mesh(rack.data);bm.free();rack.data.update()
    for ob in bpy.context.scene.objects:
        if ob.name.startswith("Pedal | upper hinge keeper"):
            ob.hide_render=True;ob.hide_viewport=True
    return pins


def fixed_rack(g,m):
    x,z=UPPER
    turned(g,"continuous upper fulcrum shaft",x,0,z,[(-38.1,.01),(-38.1,1),(-38,1.12),(38,1.12),(38.1,1),(38.1,.01)],m["steel"])
    for y in (-36.4,0,36.4):
        eye(g,"fixed upper pillow bearing",x,y,z,1.15,1.65,1.2,m["coat"])
        rows=[]
        for yy in (y-.96,y+.96):
            rows.append([(xx,yy,zz) for xx,zz in ((x-2.36,74.40),(x+2.36,74.40),(x+1.15,73.48),(x+.65,73.63),(x-.65,73.63),(x-1.15,73.48))])
        loft(g,"bearing flange into fixed carrier",rows,[m["coat"]])


def links(g,s,arm,m):
    y=s*25.
    upper=V((UPPER[0],y,UPPER[1]));lower=V((LOWER[0],y,LOWER[1]))
    axis=(lower-upper).normalized();side=V((-axis.z,0,axis.x))
    for off in (-5.2,5.2):
        yc=y+off
        # Relieve the top arc beneath the fixed instrument sill while retaining
        # full forging depth on the loaded underside of the upper journal.
        rows=[]
        for yy,r in ((-.86,1.29),(-.90,1.36),(-.90,1.76),(-.80,1.86),(.80,1.86),(.90,1.76),(.90,1.36),(.86,1.29),(-.86,1.29)):
            ring=[]
            for i in range(64):
                a=math.tau*i/64
                rr=r-.38*smooth((r-1.36)/.50)*smooth((math.sin(a)-.13)/.67)
                ring.append((upper.x+rr*math.cos(a),yc+yy,upper.z+rr*math.sin(a)))
            rows.append(ring)
        loft(g,"hanging link upper eye",rows,[m["coat"]],parent=arm,cap=False)
        eye(g,"upper press-fit bronze bush",upper.x,yc,upper.z,1.15,1.32,.96,m["bronze"],arm)
        eye(g,"hanging link lower eye",lower.x,yc,lower.z,1.55,2.28,1.02,m["coat"],arm)
        eye(g,"lower pin press-fit bush",lower.x,yc,lower.z,1.44,1.59,1.105,m["bronze"],arm)
        rows=[]
        for q,h,w in ((.035,1.28,.70),(.11,1.75,.91),(.23,1.80,1.01),(.58,1.48,.93),(.78,1.56,.98),(.92,1.77,.97),(.959,1.50,.82)):
            centre=upper.lerp(lower,q)+V((0,off,0))
            section=[(-h,-w*.63),(-h*.9,-w),(-h*.58,-w),(-h*.4,-w*.50),(h*.4,-w*.50),(h*.58,-w),(h*.9,-w),(h,-w*.63),(h,w*.63),(h*.9,w),(h*.58,w),(h*.4,w*.50),(-h*.4,w*.50),(-h*.58,w),(-h*.9,w),(-h,w*.63)]
            rows.append([centre+side*k+V((0,d,0)) for k,d in section])
        ob=loft(g,"forged ribbed rocker arm",rows,[m["coat"]],parent=arm)
        b=ob.modifiers.new("forging radius","BEVEL");b.width=.125;b.segments=3
    eye(g,"fulcrum spacer",upper.x,y,upper.z,1.15,1.43,4.34,m["oxide"],arm)
    for yy in (y-7.45,y+7.45):
        eye(g,"lower pin circlip",lower.x,yy,lower.z,1.36,1.59,.16,m["steel"],arm)


def boot_frame(s,u,v,w):
    return V((819,s*25,53.2))+V((0,u,0))+VERT*v+FACE*w


def pedal_outline(scale=1):
    # Wide toe, tapered heel, and turned-in corners leave room alongside a boot.
    p=[(-7.1,-13.4),(7.1,-13.4),(8.65,-12.65),(9.30,-11.0),(9.48,-5.7),(9.68,-4.2),(10.06,-2.0),(10.75,6.6),(10.58,9.66),(9.50,12.12),(7.88,13.12),(-7.88,13.12),(-9.50,12.12),(-10.58,9.66),(-10.75,6.6),(-10.06,-2.0),(-9.68,-4.2),(-9.48,-5.7),(-9.30,-11.0),(-8.65,-12.65)]
    return [(u*scale,v*scale) for u,v in p]


def footplate(g,s,parent,m):
    def fp(u,v,n):return boot_frame(s,u,v,n)
    rows=[]
    for sc,z in ((.973,-.94),(1,-.62),(1,.07),(.988,.23),(.944,.26),(.934,.04)):
        rows.append([fp(u,v,z) for u,v in pedal_outline(sc)])
    plate=loft(g,"flanged footplate and rubber seat",rows,[m["coat"],m["edge"]],[0,0,0,1,0],parent)
    for d in (-1,1):
        yc=s*25.+d*2.92
        eye(g,"footplate hinge lug",*([LOWER[0],yc,LOWER[1]]),1.46,2.03,.82,m["coat"],parent)
        rows=[]
        native_pin=V((LOWER[0]-819,0,LOWER[1]-53.2));pivot_v=native_pin.dot(VERT);pivot_d=native_pin.dot(FACE)
        for u in (d*2.92-.76,d*2.92+.76):
            rows.append([fp(u,pivot_v+v,w) for v,w in ((-3.1,-.73),(4.0,-.73),(2.7,-1.47),(.65,pivot_d+1.58),(-.85,pivot_d+1.60),(-2.28,-1.45))])
        ob=loft(g,"pressed rear return into hinge boss",rows,[m["coat"]],parent=parent)
        b=ob.modifiers.new("root fillet","BEVEL");b.width=.16;b.segments=3
    # Single vulcanised tread. Interlocking tapered lugs, a centre relief and
    # radiused shoulder are part of the same geometry as the backing sheet.
    verts=[];faces=[];idx=[]
    nv,nu=120,52
    for j in range(nv+1):
        q=j/nv;v=-11.15+22.8*q
        half=8.50+.65*smooth((v+.4)/7)-1.20*(1-smooth(q/.075))-1.42*(1-smooth((1-q)/.085))
        for i in range(nu+1):
            h=(i/nu*2-1);u=h*half
            edge=smooth((1-abs(h))/.13)*smooth(q/.065)*smooth((1-q)/.074)
            valley=.55+.23*math.sin(v*.23+s*.18)
            groove=abs(((v+.12*abs(u)+.47*s*h+1.4)%3.42)-1.71)
            rib=smooth((groove-.35)/.43)*smooth((abs(u)-valley)/.50)
            pressure=math.exp(-((u-.5*s)/4.5)**2-((v-2.6)/7)**2)
            w=.12+.32*edge+(.39-.10*pressure)*rib*edge+.14*h*h*edge
            verts.append(fp(u,v,w))
    for j in range(nv):
        for i in range(nu):
            k=j*(nu+1)+i;faces.append((k+nu+1,k+nu+2,k+1,k));idx.append(0)
    ob=raw(g,"moulded sole tread with water channels",verts,faces,[m["rubber"]],idx,parent)
    solid=ob.modifiers.new("overmould bed","SOLIDIFY");solid.thickness=.15
    for d in (-1,1):
        rows=[]
        for v,wid,ht in ((-12,.16,.09),(-10.2,.48,.80),(-6.8,.57,1.12),(1.0,.47,.89),(7.5,.43,.68),(10.65,.21,.16)):
            u=d*(9.10+.70*smooth((v+4)/12))
            rows.append([fp(u+d*du,v,z) for du,z in ((-.31,.25),(-.15,ht+.23),(.10,ht+.33),(wid,ht+.13),(wid,.20))])
        loft(g,"rolled outer boot curb",rows,[m["coat"]],parent=parent)


def heel_tray(g,s,m):
    # Stamped removable heel slip insert, long shallow swages along boot travel.
    # A dark moulded edge seats on the retained stainless tray, with its old screws.
    yc=s*25;verts=[];fs=[];ids=[];nu,nv=58,100
    for j in range(nv+1):
        t=j/nv;x=781.01+t*31.98
        half=16.75-2.0*(1-smooth(t/.09))-1.5*(1-smooth((1-t)/.10))
        for i in range(nu+1):
            h=i/nu*2-1;dy=h*half
            landing=smooth((1-abs(h))/.14)*smooth(t/.085)*smooth((1-t)/.08)
            z=37.68+.54*landing-.16*(1-h*h)*landing
            for channel in (-10.2,-5.6,5.6,10.2):
                lean=.035*(x-797)*s
                z+=.32*math.exp(-((dy-channel-lean)/.63)**2)*smooth((t-.09)/.13)*smooth((.91-t)/.13)
            z+=.045*math.exp(-((dy-.7*s)/3.3)**2-((x-799)/10.0)**2)
            verts.append((x,yc+dy,z))
    for j in range(nv):
        for i in range(nu):
            k=j*(nu+1)+i;fs.append((k+nu+1,k+nu+2,k+1,k));ids.append(0 if 3<i<nu-4 and 4<j<nv-5 else 1)
    tray=raw(g,"longitudinal pressed heel slide "+str(s),verts,fs,[m["heel"+str(s)],m["rubber"]],ids)
    solid=tray.modifiers.new("turned perimeter to native heel pan","SOLIDIFY");solid.thickness=.19


def toe_damper(g,s,arm,toe,m):
    # A forked clevis on the footplate displaces a steel pushrod. Cylinders
    # and rods are separate rigid parts, their lengths fixed at every pose.
    y=s*25
    top=V((UPPER[0],y,UPPER[1]));pin=V((LOWER[0],y,LOWER[1]))
    a=top.lerp(pin,.44);b=boot_frame(s,0,6.8,-3.23)
    turned(g,"rocker cross-shaft for brake cylinder",a.x,y,a.z,[(-5.68,.01),(-5.68,.97),(-5.5,1.04),(5.5,1.04),(5.68,.97),(5.68,.01)],m["steel"],arm)
    eye(g,"upper damper trunnion",a.x,y,a.z,1.056,1.53,.93,m["oxide"],arm)
    turned(g,"footplate brake clevis pin",b.x,y,b.z,[(-2.05,.01),(-2.05,.55),(-1.94,.64),(1.94,.64),(2.05,.55),(2.05,.01)],m["steel"],toe)
    for d in (-1,1):
        eye(g,"toe casting fork",b.x,y+d*1.48,b.z,.651,.94,.38,m["coat"],toe)
        layer=[]
        for u in (d*1.48-.30,d*1.48+.30):
            layer.append([boot_frame(s,u,v,w) for v,w in ((5.9,-.70),(7.8,-.70),(7.42,-2.32),(6.64,-2.55),(6.16,-2.17))])
        loft(g,"clevis foot to rear casting",layer,[m["coat"]],parent=toe)
    eye(g,"pushrod spherical eye",b.x,y,b.z,.654,1.01,.82,m["steel"],toe)
    start=assembly(g,"damper rear trunnion "+str(s),a,arm)
    end=assembly(g,"damper forward trunnion "+str(s),b,toe)
    def moving(name,org,target,parent,shape,mats,idx):
        rows=[[(r*math.cos(i*math.tau/48),r*math.sin(i*math.tau/48),length) for i in range(48)] for length,r in shape]
        obj=loft(g,name,rows,mats,idx,cap=False)
        obj.parent=parent;obj.matrix_parent_inverse=parent.matrix_world.inverted()
        obj.matrix_world=Matrix.Translation(org)
        track=obj.constraints.new("DAMPED_TRACK");track.target=target;track.track_axis="TRACK_Z"
        return obj
    moving("honed damper sleeve "+str(s),a,end,arm,
           [(1.21,.74),(2.13,.83),(2.53,1.20),(2.74,1.26),(12.40,1.26),(12.62,1.10),(12.69,.81),(12.59,.58),(11.35,.58)],
           [m["coat"],m["edge"],m["oxide"]],[0,0,1,0,1,2,2,2])
    moving("ground sliding rod "+str(s),b,start,toe,
           [(.80,.56),(1.65,.65),(1.97,.52),(10.75,.52),(10.82,.48)],
           [m["steel"],m["oxide"]],[1,1,0,0])


def build():
    if bpy.data.collections.get(GROUP):raise ValueError("foot controls already fitted")
    g=bpy.data.collections.new(GROUP);bpy.context.scene.collection.children.link(g)
    mats={"coat":material("bead blasted anodised castings",(.105,.129,.129),.49,.44,17),
          "edge":material("tumbled lip with rubbed edge",(.24,.25,.235),.78,.32),
          "steel":material("ground steel spindle",(.29,.31,.30),.88,.27),
          "bronze":material("sintered bronze bushes",(.21,.147,.078),.64,.46),
          "oxide":material("blackened spacer",(.083,.088,.079),.64,.44),
          "rubber":material("oil resistant tread compound",(.064,.076,.073),.035,.63,23)}
    for s in (-1,1):mats["heel"+str(s)]=material("worn heel slide "+str(s),(.165,.182,.18),.66,.50,14,heel=s)
    pins=strip_original(g);fixed_rack(g,mats)
    for s in (-1,1):
        arm=assembly(g,"yaw lever "+str(s),(UPPER[0],s*25,UPPER[1]))
        toe=assembly(g,"toe lever "+str(s),(LOWER[0],s*25,LOWER[1]),arm)
        pin=pins[s];pin.parent=arm;pin.matrix_parent_inverse=arm.matrix_world.inverted()
        links(g,s,arm,mats);footplate(g,s,toe,mats);toe_damper(g,s,arm,toe,mats);heel_tray(g,s,mats)
    g["upperPivotXZCm"]=list(UPPER);g["originalLowerPinXZCm"]=list(LOWER)
    bpy.context.view_layer.update();return g
