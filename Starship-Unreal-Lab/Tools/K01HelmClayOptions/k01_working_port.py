"""Port power-lever quadrant, built on the reviewed native K-01 cockpit.

The two lever paths are openings in one load-bearing casting. Station coordinates
are centimetres. The common shaft, levers, grip and friction wheel are reused.
"""
import math
from collections import Counter

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from detail_measure import bounds, deck, pieces


ORIGIN, AXES = deck(-1)
CENTRES = (15.4, 24.6)
GROUP = "K01 working port | power quadrant"
FRONT, REAR = -4.65, 32.2
MOUTH_FRONT, MOUTH_REAR = -2.85, 29.9


def xyz(point):
    return ORIGIN + np.asarray(point) @ AXES


def local(point):
    return (np.asarray(point) - ORIGIN) @ AXES.T


def ease(t):
    t = min(1.0, max(0.0, t))
    return t*t*(3-2*t)


def material(name, colour, metal, rough, grain=0):
    m = bpy.data.materials.new("K01 quadrant | " + name)
    m.diffuse_color = (*colour, 1)
    m.use_nodes = True
    tree = m.node_tree
    p = next((n for n in tree.nodes if n.type=="BSDF_PRINCIPLED"),None)
    if p is None:
        p=tree.nodes.new("ShaderNodeBsdfPrincipled")
        out=next((n for n in tree.nodes if n.type=="OUTPUT_MATERIAL"),None)
        if out is None: out=tree.nodes.new("ShaderNodeOutputMaterial")
        tree.links.new(p.outputs[0],out.inputs["Surface"])
    p.inputs["Base Color"].default_value = (*colour, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if grain:
        tex = tree.nodes.new("ShaderNodeTexCoord")
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 14.0
        noise.inputs["Detail"].default_value = 2
        tree.links.new(tex.outputs["Object"], noise.inputs["Vector"])
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = .012
        bump.inputs["Strength"].default_value = grain
        tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        tree.links.new(bump.outputs["Normal"], p.inputs["Normal"])
        mapping = tree.nodes.new("ShaderNodeMapRange")
        mapping.inputs["To Min"].default_value = rough-.045
        mapping.inputs["To Max"].default_value = rough+.045
        tree.links.new(noise.outputs["Fac"], mapping.inputs["Value"])
        tree.links.new(mapping.outputs["Result"], p.inputs["Roughness"])
    return m


def mesh(group, name, verts, faces, materials, indices=None, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata([xyz(point) for point in verts], [], faces)
    for m in materials:
        data.materials.append(m)
    if indices:
        for poly, index in zip(data.polygons, indices):
            poly.material_index = index
    for poly in data.polygons:
        poly.use_smooth = smooth
    data.update()
    ob = bpy.data.objects.new("K01 port | " + name, data)
    group.objects.link(ob)
    return ob


def center(ob):
    return local(ob.matrix_world @ (sum((Vector(p) for p in ob.bound_box), Vector())/8))


def retire_old():
    rack = bpy.data.objects["Reference rack, pedal shaft and side stations"]
    face_ids = []
    matches = []
    for island in pieces(rack):
        c, d = bounds(island, (ORIGIN, AXES))
        if island.mat == "metalDark" and abs(c[1]-13)<.1 and abs(c[2]-121.4)<.1 and abs(d[1]-38)<.2 and min(abs(x-c[0]) for x in (9.8,20,30.2))<.1:
            face_ids.extend(island.faces)
            matches.append(round(float(c[0]),1))
    if sorted(matches) != [9.8,20.0,30.2]:
        raise ValueError(("Unexpected quadrant rail islands",matches))
    rack.data = rack.data.copy()
    bm = bmesh.new()
    bm.from_mesh(rack.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.faces[i] for i in face_ids],context="FACES")
    bm.to_mesh(rack.data)
    bm.free()
    for ob in bpy.context.scene.objects:
        remove = ob.name.startswith(("Throttle track |","Lever travel | deep slot"))
        if ob.name.startswith(("Captive screw |","Inlaid scale division","Plate legend","Legend |","Plate |")) or ob.type=="FONT":
            u,v,z = center(ob)
            remove |= 8<u<32 and -3.5<v<30 and 125.0<z<125.8
        if remove:
            ob.hide_render = True
            ob.hide_viewport = True
    return matches


def cut_deck():
    skin = next(o for o in bpy.context.scene.objects if o.name.startswith("Console | uninterrupted top skin") and center(o)[0]<50 and np.mean([p[1] for p in [o.matrix_world@v.co for v in o.data.vertices]])>0)
    skin.data=skin.data.copy()
    bm=bmesh.new()
    bm.from_mesh(skin.data)
    inverse=skin.matrix_world.inverted()
    for axis,value in ((0,10.0),(0,31.6),(1,-3.7),(1,31.1)):
        point=xyz([value,0,119.3] if axis==0 else [0,value,119.3])
        normal=skin.matrix_world.to_3x3().transposed()@Vector(AXES[axis])
        bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],plane_co=inverse@Vector(point),plane_no=normal,dist=.00001)
    inside=[]
    for f in bm.faces:
        u,v,_=local(skin.matrix_world@f.calc_center_median())
        if 10.0<u<31.6 and -3.7<v<31.1:
            inside.append(f)
    if not inside:
        raise ValueError("The lever opening did not cut the native deck")
    bmesh.ops.delete(bm,geom=inside,context="FACES")
    bm.to_mesh(skin.data)
    bm.free()
    skin.data.update()
    apron=next(o for o in bpy.context.scene.objects if o.name.startswith("Console | folded perimeter return") and center(o)[0]<50 and (o.matrix_world@o.data.vertices[0].co).y>0)
    apron.data=apron.data.copy()
    api=apron.matrix_world.inverted()
    for vert in apron.data.vertices:
        u,v,z=local(apron.matrix_world@vert.co)
        fade=ease((-8-v)/6)*ease((25-abs(u))/7)
        shift=fade*ease((119.05-z)/1.58)
        vert.co=api@Vector(xyz((u,v+.46*shift,z-1.5*shift)))
    apron.data.update()
    return skin.name,apron.name


def span(v):
    end=(1-ease((v-FRONT)/4.0)) + (1-ease((REAR-v)/4.1))
    waist=ease((v-3.8)/5.1)*ease((22.4-v)/5.3)
    outer_left=8.37+1.52*end+.72*waist
    outer_right=32.70-1.45*end-.40*ease((v-16)/12)
    endrad=ease((v-MOUTH_FRONT)/1.35)*ease((MOUTH_REAR-v)/1.35)
    half=1.78+.91*endrad
    a,b=CENTRES
    return (outer_left,a-half,a+half,b-half,b+half,outer_right)


def top(u,v):
    l,*_,r=span(v)
    d=min(u-l,r-u)
    knee=ease((d-.52)/2.25)
    end=ease((v-FRONT)/3.35)*ease((REAR-v)/3.15)
    return 119.61 + end*(.28+.46*ease(d/.52)+2.99*knee+.16*ease((d-2.25)/.68)) + .12*knee - .13*((v-11)/23)**2*end


def underside(u,v):
    return 118.94-2.38*ease((u-23)/7.0)*ease((v-FRONT)/4)*ease((REAR-v)/4)


def make_cast(group,mats):
    rows=sorted({FRONT,REAR,MOUTH_FRONT,MOUTH_REAR,*[round(v,3) for v in np.arange(FRONT+.25,REAR,.65)]})
    columns=6
    verts=[]
    lookup={}
    def at(ui,vi):
        if (ui,vi) not in lookup:
            v=rows[vi]
            widths=span(v)
            t=min(ui//columns,4)
            f=(ui-t*columns)/columns
            u=widths[t]+(widths[t+1]-widths[t])*f
            lookup[ui,vi]=len(verts)
            verts.append((u,v,top(u,v)))
        return lookup[ui,vi]
    faces=[]
    matsidx=[]
    for j in range(len(rows)-1):
        in_slot=MOUTH_FRONT<=(rows[j]+rows[j+1])*.5<=MOUTH_REAR
        for i in range(5*columns):
            if in_slot and i//columns in (1,3): continue
            faces.append((at(i,j),at(i+1,j),at(i+1,j+1),at(i,j+1)))
            matsidx.append(0)
    upper=list(faces)
    n=len(verts)
    flat=list(verts)
    verts.extend((u,v,underside(u,v)) for u,v,z in flat)
    for q in upper:
        faces.append(tuple(i+n for i in q[::-1]));matsidx.append(2)
    counts=Counter(tuple(sorted((a,b))) for q in upper for a,b in zip(q,(*q[1:],q[0])))
    for q in upper:
        for a,b in zip(q,(*q[1:],q[0])):
            if counts[tuple(sorted((a,b)))]!=1:continue
            u,v,_=flat[a]; u2,v2,_=flat[b]
            hole=any(abs((u+u2)*.5-c)<3.0 for c in CENTRES) and MOUTH_FRONT-.01<=(v+v2)*.5<=MOUTH_REAR+.01
            faces.append((a,a+n,b+n,b));matsidx.append(1 if hole else 0)
    ob=mesh(group,"single cast saddle with paired lever windows",verts,faces,mats,matsidx,True)
    # Separate radiused edge normals from the broad machined face.
    ob.data.set_sharp_from_angle(angle=math.radians(45))
    bev=ob.modifiers.new("Cast edge break, 1.1 mm","BEVEL")
    bev.width=.11;bev.segments=3;bev.limit_method="ANGLE";bev.angle_limit=.69
    bev.harden_normals=True
    return ob


def make_liners(group,mats):
    for c in CENTRES:
        # Rounded slot with an open bottom. Narrow stainless lips protect the
        # leading/trailing edges of the casting from recurrent lever service.
        def outline(w,front,rear,r):
            pts=[]
            for uu,vv,ang in ((c+w-r,rear-r,0),(c-w+r,rear-r,90),(c-w+r,front+r,180),(c+w-r,front+r,270)):
                for i in range(9):
                    a=math.radians(ang+i*90/8)
                    pts.append((uu+r*math.cos(a),vv+r*math.sin(a)))
            return pts
        loops=[]
        for width,front,rear,r,how in ((2.90,-3.09,30.17,1.26,0),(2.69,-2.82,29.87,1.13,1),(2.38,-2.48,29.48,1.00,2),(2.32,-2.44,29.43,.95,3),(2.28,-2.42,29.42,.92,4),(2.015,-2.39,29.39,.85,5),(2.015,-2.38,29.38,.85,6),(2.20,-2.35,29.36,.82,7)):
            path=outline(width,front,rear,r)
            loop=[]
            for u,v in path:
                z=top(u,v)
                z=(z+.017,z+.075,z+.025,z-.20,118.05,117.81,114.72,112.38)[how]
                loop.append((u,v,z))
            loops.append(loop)
        count=len(loops[0])
        faces=[];idx=[]
        for j,mi in enumerate((1,1,1,2,2,2,2)):
            for i in range(count):
                ii=(i+1)%count
                faces.append((j*count+i,j*count+ii,(j+1)*count+ii,(j+1)*count+i));idx.append(mi)
        ob=mesh(group,f"rolled slot liner {int(c)}",[p for loop in loops for p in loop],faces,mats,idx,True)
        ob.data.set_sharp_from_angle(angle=math.radians(48))


def central_bearing(group,mats):
    # Cast annular suspension under the web between both slotted passages.
    points=[]
    faces=[];indices=[]
    n=72
    for u in (18.72,21.28):
        for inner in (False,True):
            for i in range(n):
                a=2*math.pi*i/n
                r=.87 if inner else 1.60+.20*max(0,math.sin(a))
                points.append((u,8.4+r*math.cos(a),110.75+r*math.sin(a)))
    for i in range(n):
        k=(i+1)%n
        for f,mi in (((i,k,2*n+k,2*n+i),0),((n+i,3*n+i,3*n+k,n+k),1),((i,n+i,n+k,k),1),((2*n+k,3*n+k,3*n+i,2*n+i),1)):
            faces.append(f);indices.append(mi)
    mesh(group,"transverse split journal under centre bridge",points,faces,mats,indices,True)
    verts=[]
    for u in (19.12,20.88):
        verts.extend((u,v,z) for v,z in ((5.2,119.15),(6.28,114.15),(7.68,112.15),(9.23,112.15),(11.5,116),(12.50,119.15)))
    faces=[tuple(range(5,-1,-1)),tuple(range(6,12))]+[(i,(i+1)%6,(i+1)%6+6,i+6) for i in range(6)]
    ob=mesh(group,"radiused centre bearing hanger",verts,faces,mats)
    b=ob.modifiers.new("Cast fillet","BEVEL");b.width=.19;b.segments=3
    verts=[]
    for t in (-.49,.49):
        verts.extend((u,30.3+t,z) for u,z in ((22.2,119.12),(31.0,119.12),(31.0,117.80),(28.3,116.34),(24.3,115.64),(22.2,115.64)))
    ob=mesh(group,"lateral mounting rib at aft return",verts,faces,mats)
    b=ob.modifiers.new("Cast radius","BEVEL");b.width=.16;b.segments=3
    front_saddle(group,mats)


def front_saddle(group,mats):
    # A pressed support bears on the original rack's sloping wing flange.
    # The upper leg fits beneath the complete overhanging casting. Two folded
    # side returns stiffen its diagonal web and explain the load path in profile.
    verts=[];faces=[];slots=[]
    cross=(0,.085,.17,.35,.65,.83,.915,1)
    for t in cross:
        def station(u,y0,y1,z):
            v=y0+(y1-y0)*t
            return u,v,underside(u,v)+z[0] if isinstance(z,tuple) else z
        profile=[
            station(28.46,-3.94,1.07,(.105,)),
            station(30.49,-4.29,1.0,(.105,)),
            station(30.91,-4.40,.92,(-.02,)),
            station(31.12,-4.70,.78,(-.26,)),
            station(31.10,-4.90,.59,(-.51,)),
            station(30.61,-5.32,.43,117.10),
            station(29.86,-5.72,.23,115.89),
            station(29.54,-5.86,.18,115.30),
            station(29.33,-5.81,.28,115.14),
            station(29.12,-5.63,.42,115.13),
            station(28.30,-5.33,.47,115.28),
            station(27.55,-4.98,.39,115.30),
        ]
        # Sheet thickness is after forming. Bend normals are calculated at each
        # section for an even gauge, including the top toe and rack landing pad.
        for i,(u,v,z) in enumerate(profile):
            a=Vector((profile[max(0,i-1)][0],profile[max(0,i-1)][2]))
            b=Vector((profile[min(i+1,len(profile)-1)][0],profile[min(i+1,len(profile)-1)][2]))
            tangent=(b-a).normalized();normal=Vector((tangent.y,-tangent.x))
            lip=(1-ease(min(t,1-t)/.14))*.26*ease((i-2.4)/1.5)*ease((8.4-i)/1.8)
            for layer in (0,1):
                # Top pad's outside face is on the casting; the underside of
                # the turned-back lower pad lands in the original wing flange.
                d=.44*(layer-ease((i-6.3)/2.65))-lip
                verts.append((u+d*normal.x,v,z+d*normal.y))
    n=12
    def ix(j,i,l):return (j*n+i)*2+l
    for j in range(len(cross)-1):
        for i in range(n-1):
            for l in (0,1):
                q=(ix(j,i,l),ix(j+1,i,l),ix(j+1,i+1,l),ix(j,i+1,l))
                faces.append(q if l else q[::-1]);slots.append(0)
        for i in (0,n-1):
            faces.append((ix(j,i,0),ix(j,i,1),ix(j+1,i,1),ix(j+1,i,0)));slots.append(1)
    for j in (0,len(cross)-1):
        for i in range(n-1):
            faces.append((ix(j,i,0),ix(j,i+1,0),ix(j,i+1,1),ix(j,i,1)));slots.append(1)
    phosphate=material("formed support, satin manganese finish",(.125,.146,.141),.53,.39,.12)
    ob=mesh(group,"front folded saddle from underside to wing flange",verts,faces,[phosphate,mats[1]],slots,True)
    ob.data.set_sharp_from_angle(angle=math.radians(32))
    bevel=ob.modifiers.new("Rolled and trimmed sheet edges","BEVEL");bevel.width=.055;bevel.segments=3;bevel.limit_method="ANGLE"


def flange(group,mats):
    # A thin, three-sided die-cast mounting foot hauls down on the original
    # worktop. It stops where the outer span overhangs the transverse under-ribs.
    vs=[FRONT,FRONT+.22,*np.arange(FRONT+1,REAR-.8,.8),REAR-.22,REAR]
    path=[(u,FRONT) for u in np.linspace(24.1,span(FRONT)[0]+.61,19)]
    path.extend((span(v)[0],v) for v in vs)
    path.extend((u,REAR) for u in np.linspace(span(REAR)[0]+.61,24.1,19))
    verts=[];faces=[];idx=[]
    profile=((-0.32,119.505),(-.04,119.65),(.18,119.61),(.74,119.48),(.83,119.422),(.80,119.32),(.74,119.276),(-.32,119.276))
    for i,p in enumerate(path):
        prev=np.array(path[max(0,i-1)])
        nex=np.array(path[min(len(path)-1,i+1)])
        tangent=nex-prev;tangent/=np.linalg.norm(tangent)
        normal=np.array((-tangent[1],tangent[0]))
        reach=ease(min(i,len(path)-1-i)/2)*.9+.1
        if p[1]==FRONT: reach*=.26
        for offset,z in profile:
            u,v=np.array(p)+max(-.32,offset*reach)*normal
            verts.append((u,v,z))
    n=len(profile)
    for j in range(len(path)-1):
        for i,mi in enumerate((0,0,0,1,0,2,2,2)):
            k=(i+1)%n;faces.append((j*n+i,(j+1)*n+i,(j+1)*n+k,j*n+k));idx.append(mi)
    faces.extend((tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))));idx.extend((0,0))
    ob=mesh(group,"three-sided landing flange with compressed bed joint",verts,faces,mats,idx,True)
    ob.data.set_sharp_from_angle(angle=math.radians(32))


def idle_stops(group,mats):
    # The old lever's forward edge at the idle limit crosses v=4.99 at
    # z=121.75. The short bumper noses are just clear at the sampled end pose.
    for c in CENTRES:
        for name,half,profile,mat in (
            ("key between guide sleeves",2.43,((2.23,120.26),(2.23,121.50),(3.86,121.56),(4.33,121.31),(3.62,120.22)),mats[2]),
            ("replaceable idle bumper",1.49,((2.83,121.33),(2.82,121.72),(4.54,121.80),(4.88,121.70),(4.65,121.52),(3.68,121.32)),mats[4])):
            n=len(profile)
            verts=[(c+sign*half,v,z) for sign in (-1,1) for v,z in profile]
            faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
            obj=mesh(group,name+" "+str(int(c)),verts,faces,[mat])
            bev=obj.modifiers.new("Soft corner at the stop","BEVEL");bev.width=.071;bev.segments=3


def index_strip(group,mats):
    # The raised spine between slots is also the instrument datum. The scale
    # follows the surface tangent. Dull pale fill remains legible in grazing light.
    verts=[];faces=[]
    for i in range(5):
        v=5.14+i*1.32
        end=21.68
        length=3.20 if i==0 else 1.37 if i in (2,4) else .80
        u=end-length
        stroke=.32 if i==0 else .18
        base=len(verts)
        pts=[(u,v),(end,v),(end,v+stroke),(u,v+stroke)]
        verts.extend((x,y,top(x,y)+.021) for x,y in pts)
        faces.append(tuple(range(base,base+4)))
    mesh(group,"engraved and paint-filled power index",verts,faces,[mats[3]])
    for v,text in ((4.73,"IDLE"),):
        u=20
        curve=bpy.data.curves.new("quadrant engraving "+text,"FONT");curve.body=text;curve.size=1.86;curve.align_x="CENTER";curve.align_y="TOP"
        curve.materials.append(mats[3])
        ob=bpy.data.objects.new("K01 port | recessed scale "+text,curve);group.objects.link(ob)
        h=.001;du=(top(u+h,v)-top(u-h,v))/(2*h);dv=(top(u,v+h)-top(u,v-h))/(2*h)
        v1=Vector(AXES[0])+Vector((0,0,du));v2=Vector(AXES[1])+Vector((0,0,dv))
        ob.matrix_world=Matrix([v1,v2,v1.cross(v2).normalized()]).transposed().to_4x4()
        ob.location=xyz((u,v,top(u,v)+.038))


def keeper_tabs(group,mats):
    # The service-end tabs pin the underside of both guide liners. The darker
    # shank lies in a bored collar; the shallow slot is formed in the screw head.
    for u in (15.4,24.6):
        v=30.96
        dz=(top(u,v+.01)-top(u,v-.01))/.02
        dv=Vector((0,1,dz)).normalized()
        normal=Vector((0,-dv.z,dv.y))
        origin=Vector((u,v,top(u,v)+.04))
        def pt(x,y,z):
            return tuple(origin+Vector((x,0,0))+dv*y+normal*z)
        verts=[]; faces=[];idx=[]
        n=48
        for r,z in ((.56,0),(.56,.055),(.48,.09),(.375,.09),(.35,.035)):
            verts.extend(pt(r*math.cos(i*2*math.pi/n),r*math.sin(i*2*math.pi/n),z) for i in range(n))
        for row in range(4):
            for i in range(n):
                ii=(i+1)%n
                faces.append((row*n+i,row*n+ii,(row+1)*n+ii,(row+1)*n+i));idx.append(1 if row in (1,2) else 2)
        for side in (-1,1):
            first=len(verts)
            outline=[(.345*math.cos(a),side*.345*math.sin(a)) for a in np.linspace(.14,math.pi-.14,24)]
            verts.extend(pt(x,y,.048) for x,y in outline)
            faces.append(tuple(range(first,len(verts))));idx.append(1)
        mesh(group,"guide rail keeper collar and slotted head",verts,faces,mats,idx)


def build():
    if bpy.data.collections.get(GROUP):
        raise ValueError("The port quadrant is already installed.")
    group=bpy.data.collections.new(GROUP);bpy.context.scene.collection.children.link(group)
    old=retire_old();skin,apron=cut_deck()
    mats=[material("graphite blue cast enamel",(.048,.072,.078),.23,.48,.15),
          material("honed nickel guide bevel",(.225,.270,.266),.84,.33),
          material("black oxide sleeve",(.025,.032,.032),.57,.42,.08),
          material("ivory recessed index fill",(.67,.68,.58),.08,.47),
          material("replaceable charcoal rubber",(.034,.041,.038),.05,.65,.11)]
    make_cast(group,mats);make_liners(group,mats);central_bearing(group,mats);index_strip(group,mats);keeper_tabs(group,mats);flange(group,mats);idle_stops(group,mats)
    group["retiredRailCentresCm"]=old
    group["cutNativeSkin"]=skin
    group["formedNativeApron"]=apron
    group["leverSweepDegrees"]=[-12,12]
    group["reservedButtonBed"]="u -3.9..15.5, v -12.6..-4.9 cm"
    bpy.context.view_layer.update()
    return group
