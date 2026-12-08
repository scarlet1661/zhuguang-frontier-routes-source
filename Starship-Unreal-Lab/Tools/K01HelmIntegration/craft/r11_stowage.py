"""Fit the chart wallet and the communications headset to the retained side webs, in hull cm."""
import math

import bpy
import bmesh
from mathutils import Vector

GROUP = "R11 | Wall stowage retention"


def build():
    if bpy.data.collections.get(GROUP):
        raise ValueError("The side-wall stowage fittings already exist")
    group = bpy.data.collections.new(GROUP)
    bpy.context.scene.collection.children.link(group)
    graph = bpy.context.evaluated_depsgraph_get()
    material = bpy.data.materials
    canvas = material["Chart wallet | blue grey waxed duck"]
    bound = material["Chart wallet | folded edge tape"]
    strap = material["Thermal trim | olive bound tape"]
    thread = material["Thermal trim | flax lockstitch"]
    paint = material["Cabin | warm grey glass-reinforced trim"]
    metal = material["Cabin | charcoal anodised rail"]
    rubber = material["E2 | nitrile seals"]
    nickel = material["E2 | bead blasted alloy"]
    ink = material["Chart wallet | muted chart index"]

    def solid(name, rings, materials, slots, closed=False):
        """Sweep a closed section; the closing row is implicit for a rim."""
        count, n = len(rings), len(rings[0])
        vertices = [point for row in rings for point in row]
        faces, ids = [], []
        for i in range(count if closed else count-1):
            m = (i+1) % count
            for j in range(n):
                k = (j+1) % n
                faces.append((i*n+j,i*n+k,m*n+k,m*n+j))
                ids.append(slots[j])
        if not closed:
            faces.extend((tuple(reversed(range(n))),tuple(range((count-1)*n,count*n))))
            ids.extend((slots[0], slots[0]))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(vertices, [], faces)
        for mat in materials:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index",ids)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        mesh.set_sharp_from_angle(angle=math.radians(46))
        uv = mesh.uv_layers.new(name="UVMap")
        for face in mesh.polygons:
            face.use_smooth = len(face.vertices)==4
            axis = max(range(3), key=lambda i: abs(face.normal[i]))
            u,v = ((1,2),(0,2),(0,1))[axis]
            for li in face.loop_indices:
                pt = mesh.vertices[mesh.loops[li].vertex_index].co
                uv.data[li].uv = (pt[u]/9.,pt[v]/9.)
        ob = bpy.data.objects.new(name,mesh)
        group.objects.link(ob)
        return ob

    def toward(name, x, z, y, sign):
        ob = bpy.data.objects[name].evaluated_get(graph)
        m = ob.matrix_world
        inv = m.inverted()
        ok, hit, _, _ = ob.ray_cast(inv@Vector((x,y,z)),inv.to_3x3()@Vector((0,sign,0)))
        return (m@hit).y if ok else None

    front = "Chart wallet | scalloped front pocket"
    def mouth_y(x,z):
        y = toward(front,x,z,195,1)
        if y is None:
            raise ValueError(f"Missing actual chart wallet face at {x}, {z}")
        return y

    def point(side,x,z,depth):
        return (x,side*(221.25-depth),z)

    # The retained starboard web has only its outboard face. Complete the
    # pressure liner in its own existing footprint including the real gasper
    # aperture and the skewed forward join. Keep the outside of the old face.
    old_web=bpy.data.objects["Sidewall | pierced continuous inner web"]
    polys=[[old_web.matrix_world@old_web.data.vertices[k].co for k in poly.vertices]
           for poly in old_web.data.polygons]
    if len(polys)!=4 or any(p.normal.y>-.99 for p in old_web.data.polygons):
        raise ValueError("The original starboard liner is no longer the single outboard facing")
    heights=sorted({p.z for poly in polys for p in poly})
    if heights!=[127.,146.,168.,187.]:
        raise ValueError("Unexpected web stations")
    vertices,faces=[],[]
    for z in heights:
        ends=[p.x for poly in polys for p in poly if abs(p.z-z)<.01]
        for x in (460.,652.,704.,max(ends)):
            vertices.append((x,-221.09,z))
    for j in range(3):
        for i in range(3):
            if i==1 and j==1:
                continue
            n=j*4+i
            faces.append((n,n+4,n+5,n+1))
    perimeter={}
    for face in faces:
        for a,b in zip(face,face[1:]+face[:1]):
            if (b,a) in perimeter:
                del perimeter[b,a]
            else:
                perimeter[a,b]=True
    outside={}
    for a,b in perimeter:
        for index in (a,b):
            if index not in outside:
                x,_,z=vertices[index]
                outside[index]=len(vertices)
                vertices.append((x,-221.25,z))
        faces.append((b,a,outside[a],outside[b]))
    mesh=bpy.data.meshes.new("Starboard liner facing and aperture returns")
    mesh.from_pydata(vertices,[],faces)
    mesh.materials.append(old_web.data.materials[0])
    mesh.update()
    uv=mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        x,_,z=mesh.vertices[loop.vertex_index].co
        uv.data[loop.index].uv=(x/24,z/24)
    group.objects.link(bpy.data.objects.new("Starboard | inner liner and returns to the retained outer facing",mesh))

    def sealed_pad(name,side,x,z,w,h,corners,sections,mats,slots):
        rows=[]
        for dx,dz,quarter in ((1,1,0),(-1,1,1),(-1,-1,2),(1,-1,3)):
            for i in range(13):
                a = math.pi*.5*(quarter+i/12)
                row=[]
                for inset,depth in sections:
                    rad=max(.08,corners-inset)
                    px=x+dx*(w*.5-inset-rad)+math.cos(a)*rad
                    pz=z+dz*(h*.5-inset-rad)+math.sin(a)*rad
                    row.append(point(side,px,pz,depth))
                rows.append(row)
        return solid(name,rows,mats,slots,True)

    # The original wallet consisted of the front and its two end gussets. Fold
    # a genuine bottom from the web to the front, turned up into the old hem.
    rows=[]
    for i in range(129):
        x=504.02+63.96*i/128
        y=mouth_y(x,136.12)
        wall=toward("Sidewall | pierced continuous inner web.001",x,136.4,190,1)
        if wall is None:
            wall=toward("Hull lining | CockpitWallReturnLeft",x,136.4,190,1)
        if wall is None:
            raise ValueError(f"No load-bearing web under the wallet at {x}")
        rows.append([(x,wall+.12,136.8),(x,wall-.04,136.9),(x,wall-.26,136.32),
                     (x,y+.25,136.27),(x,y+.12,136.74),(x,y+.07,136.95),
                     (x,y-.10,136.86),(x,y-.22,136.27),(x,y-.18,135.83),
                     (x,y+.15,135.72),(x,wall-.14,135.83),(x,wall+.12,135.91)])
    solid("Wallet | continuous folded canvas bottom and captured welt",rows,(canvas,bound),
          (0,0,0,0,0,1,1,1,1,0,0,0))

    anchor_x=521.4
    # A real reverse fold passes through the slot in the wall cleat. Then
    # the band crosses the raised chart edge and follows the measured pouch.
    for end in (-1,1):
        foot_x=anchor_x+end*2.70
        sections=[(0,-.10),(.09,.13),(.22,.20),(.34,.74),(.44,1.48),
                  (.56,1.54),(.64,1.41),(.80,1.22),(.84,-.10)]
        sealed_pad("Wallet | "+("aft" if end<0 else "forward")+" strap cleat foot",
                   1,foot_x,179.55,2.08,4.18,.92,sections,(metal,nickel),(0,0,0,0,1,1,0,0,0))
    rows=[]
    for xx,r in ((-3.36,.36),(-3.22,.39),(3.22,.39),(3.36,.36)):
        rows.append([(anchor_x+xx,220.10+r*math.cos(a*math.tau/40),179.55+r*math.sin(a*math.tau/40)) for a in range(40)])
    solid("Wallet | through pin carrying the returned webbing",rows,(nickel,),[0]*40)
    ztop=lambda x:164-2.5*math.sin((x-504)*math.pi/64)**2
    def band_surface(x,z):
        edge=ztop(x)
        if z<=edge-.02:
            return mouth_y(x,max(136.12,min(z,edge-.02)))-.20
        y0=mouth_y(x,edge-.04)-.22
        # Hold the folded paper with its lower edge clear of the rolled mouth.
        breaks=[(edge,y0),(edge+.54,y0-.21),(edge+1.15,y0+.35),
                (170.1,218.27),(174.0,218.68),(175.7,219.0),
                (177.35,219.4),(178.5,219.48),(179.55,219.48)]
        for (lo,ya),(hi,yb) in zip(breaks,breaks[1:]):
            if z<=hi:
                t=(z-lo)/(hi-lo)
                return ya+(yb-ya)*t
        return 219.48

    rows=[]
    profile=((-1.7,.09),(-1.8,.02),(-1.83,-.15),(-1.7,-.28),(-1.35,-.29),
             (0,-.21),(1.35,-.29),(1.7,-.28),(1.83,-.15),(1.8,.02),(1.7,.09),(0,.11))
    for i in range(183):
        z=149.7+(179.55-149.7)*i/182
        cx=anchor_x+.49*math.sin((z-149.7)*math.pi/29.85)
        row=[]
        for off,face in profile:
            row.append((cx+off,band_surface(cx+off,z)+face,z))
        rows.append(row)
    for i in range(1,34):
        a=math.pi*i/33
        rows.append([(anchor_x+off,220.10-(.62-face)*math.cos(a),179.55+(.62-face)*math.sin(a))
                     for off,face in profile])
    for z in (178.95,178.1,177.35,176.8):
        rows.append([(anchor_x+off,220.72-face,z) for off,face in profile])
    solid("Wallet | woven over-centre folio keeper",rows,(strap,bound),
          (1,1,1,1,0,0,1,1,1,1,1,0))

    def small_lines(name,paths,radius,mat):
        curve=bpy.data.curves.new(name,"CURVE")
        curve.dimensions="3D"
        curve.resolution_u=1
        curve.bevel_depth=radius
        curve.bevel_resolution=2
        curve.use_fill_caps=True
        curve.materials.append(mat)
        for path in paths:
            sp=curve.splines.new("POLY")
            sp.points.add(len(path)-1)
            for p,co in zip(sp.points,path):
                p.co=(*co,1)
        ob=bpy.data.objects.new(name,curve)
        group.objects.link(ob)
        return ob

    stitches=[]
    for xoff in (-1.24,1.24):
        for i in range(37):
            seam=[]
            for z in (150.2+i*.75,150.55+i*.75):
                x=anchor_x+.49*math.sin((z-149.7)*math.pi/29.85)+xoff
                seam.append((x,band_surface(x,z)-.32,z))
            stitches.append(seam)
    small_lines("Wallet | twin sewn edges in keeper",stitches,.047,thread)
    # Socket, metal ferrule and an undercut spring cap belong to the band.
    z=151.05
    cx=anchor_x+.49*math.sin((z-149.7)*math.pi/29.85)
    rows=[]
    snap=((1.16,.12),(1.21,-.01),(1.18,-.28),(.94,-.37),(.91,-.48),
          (1.0,-.54),(.96,-.69),(.77,-.80),(.36,-.84),(.04,-.85))
    for i in range(48):
        a=i*math.tau/48
        rows.append([(cx+r*math.cos(a),band_surface(cx+r*math.cos(a),z+r*math.sin(a))+d,
                      z+r*math.sin(a)) for r,d in snap])
    solid("Wallet | serviceable press stud and counterflange",rows,(metal,nickel),
          (0,0,1,0,0,1,1,1,1,0),True)
    rows=[]
    for r,d in ((.68,.19),(.76,.06),(.59,-.08),(.49,-.40),(.53,-.51)):
        rows.append([(cx+r*math.cos(a*math.tau/40),
                      mouth_y(cx+r*math.cos(a*math.tau/40),z+r*math.sin(a*math.tau/40))+d,
                      z+r*math.sin(a*math.tau/40)) for a in range(40)])
    solid("Wallet | press-stud receiver captured in the pocket face",rows,(metal,),[0]*40)

    # Two ink line weights and registration marks follow the actual exposed
    # chart; shorten lines at its real edge and keep a thumb margin to the strap.
    paper="Chart wallet | folded navigation folio"
    def ink_at(x,z):
        y=toward(paper,x,z,190,1)
        if y is None:
            raise ValueError(f"Printed line runs off its leaf at {x}, {z}")
        return (x,y-.025,z)
    paths=[[(512.5,170.0),(514.8,169.9),(516.4,168.8),(518.0,168.1)],
           [(512.5,169.85),(514.8,169.75),(516.4,168.65),(518.0,167.95)],
           [(525.1,171.35),(528.7,171.35),(531.8,172.08),(536.1,171.02),(538.5,171.04)],
           [(525.3,167.5),(527.2,167.7),(528.75,169.03),(532.0,168.61),(533.7,169.10)]]
    for a,b in ((524.8,528.9),(530.,532.2),(533.0,536.0)):
        paths.append([(a,172.6),(b,172.6)])
    vertices,faces=[],[]
    for line_no,path in enumerate(paths):
        samples=[Vector(path[0])]
        for a,b in zip(path,path[1:]):
            a,b=Vector(a),Vector(b)
            segments=math.ceil((b-a).length/.55)
            samples.extend(a.lerp(b,t/segments) for t in range(1,segments+1))
        for i,p in enumerate(samples):
            tangent=(samples[min(len(samples)-1,i+1)]-samples[max(0,i-1)]).normalized()
            side=Vector((-tangent.y,tangent.x))*(.061 if line_no==2 else .045)
            start=len(vertices)
            vertices.extend(ink_at(*pt) for pt in (p-side,p+side))
            if i:
                faces.append((start-2,start,start+1,start-1))
    mesh=bpy.data.meshes.new("Printed route following the folded sheet")
    mesh.from_pydata(vertices,[],faces)
    mesh.materials.append(ink)
    mesh.update()
    group.objects.link(bpy.data.objects.new("Wallet | navigation sheet printed index and route",mesh))

    # The retained headband hook already takes weight. A wide wall pressing
    # houses two cushioned stops at the actual backs of the cups to limit rocking.
    rows=[]
    for i in range(97):
        t=i/96
        x=530.55+34.90*t
        z=141.85+1.6*(2*t-1)**2
        end=min(1.,t/.07,(1-t)/.07)
        height=.85+2.2*end
        profile=((-1.,-.12),(-1.,.20),(-.86,.52),(-.67,.69),(-.48,.82),
                 (-.39,.68),(.38,.68),(.58,.86),(.80,.70),(1.,.25),(1.,-.12))
        rows.append([point(-1,x,z+u*height,d) for u,d in profile])
    solid("Headset dock | one pressed web linking both anti-sway pads",rows,(paint,metal),
          (0,0,0,0,0,0,0,0,0,1,1))
    contacts={}
    for item,name in enumerate(("Crew headset | moulded ear housing","Crew headset | moulded ear housing.001")):
        x=(534.1,561.95)[item]
        z=143.3
        tips=[]
        for i in range(48):
            a=math.tau*i/48
            row=[]
            profile=((1.68,1.70,.0),(1.86,1.90,.19),(1.70,1.78,.37),
                     (1.47,1.54,.53),(1.45,1.48,.56),(1.19,1.27,.70),
                     (.86,.93,.95),(.67,.78,1.0),(.08,.10,1.0))
            for rx,rz,t in profile:
                xx=x+rx*math.cos(a);zz=z+rz*math.sin(a)
                y=toward(name,xx,zz,-225,1)
                if y is None:
                    raise ValueError(f"No earcup backing for {name} at {xx}, {zz}")
                tip=y+.038
                row.append((xx,-220.63+(tip+220.63)*t,zz))
            tips.append(row)
        solid("Headset dock | "+("aft" if item==0 else "forward")+" moulded elastomer buffer",
              tips,(metal,rubber),(0,0,0,1,1,1,1,1,1),True)
        contacts[name]=round(toward(name,x,z,-225,1)+221.25,3)
    group["headsetCupDepthFromWallCm"]=str(contacts)
    return group

