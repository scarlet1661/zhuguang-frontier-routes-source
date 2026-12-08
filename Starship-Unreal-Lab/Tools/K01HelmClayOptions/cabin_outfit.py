"""Fit service blankets, a chart wallet and a crew headset to the K-01 pressure hull.

Dimensions and texture coordinates are in centimetres in hull space.
"""
import math
from pathlib import Path
import bpy
from mathutils import Vector


def build():
    group = bpy.data.collections.new("K01 | cockpit soft trim and crew equipment")
    bpy.context.scene.collection.children.link(group)
    data = bpy.data
    assets = Path(__file__).resolve().parents[3] / "Starship-Interior/assets/pbr"

    def surface(name, rgb, rough, metal=0, textile=False):
        mat = data.materials.new(name)
        mat.diffuse_color = (*rgb, 1)
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        bs = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        bs.inputs["Base Color"].default_value = (*rgb, 1)
        bs.inputs["Roughness"].default_value = rough
        bs.inputs["Metallic"].default_value = metal
        if textile:
            bs.inputs["Sheen Weight"].default_value = .27
            uv = nodes.new("ShaderNodeTexCoord").outputs["UV"]
            scale = nodes.new("ShaderNodeVectorMath"); scale.operation = "SCALE"
            scale.inputs["Scale"].default_value = 1 / 17
            links.new(uv, scale.inputs[0])
            for filename, is_normal in (("fabric_pattern_05_nor_gl_1k.jpg",True),
                                         ("fabric_pattern_05_rough_1k.jpg",False)):
                tex = nodes.new("ShaderNodeTexImage")
                tex.image = data.images.load(str(assets/filename), check_existing=True)
                tex.image.colorspace_settings.name = "Non-Color"
                if not tex.image.packed_file:
                    tex.image.pack()
                links.new(scale.outputs[0], tex.inputs["Vector"])
                if is_normal:
                    n = nodes.new("ShaderNodeNormalMap"); n.inputs["Strength"].default_value=.30
                    links.new(tex.outputs[0], n.inputs["Color"]); links.new(n.outputs[0], bs.inputs["Normal"])
                else:
                    val = nodes.new("ShaderNodeMapRange")
                    val.inputs["To Min"].default_value=rough-.16
                    val.inputs["To Max"].default_value=min(.99,rough+.12)
                    links.new(tex.outputs[0], val.inputs["Value"]);links.new(val.outputs[0],bs.inputs["Roughness"])
        return mat

    insulation=surface("Thermal trim | smoke olive glass cloth",(.164,.181,.153),.75,textile=True)
    web=surface("Thermal trim | olive bound tape",(.107,.119,.095),.72,textile=True)
    thread=surface("Thermal trim | flax lockstitch",(.224,.215,.166),.80)
    duck=surface("Chart wallet | blue grey waxed duck",(.057,.103,.116),.69,textile=True)
    binding=surface("Chart wallet | folded edge tape",(.031,.052,.060),.62)
    stock=surface("Chart wallet | warm synthetic paper",(.71,.68,.52),.73)
    printed=surface("Chart wallet | muted chart index",(.20,.30,.29),.72)
    ear=surface("Crew headset | replaceable black ear cushions",(.026,.032,.032),.51)
    case=surface("Crew headset | satin moulded sage cap",(.114,.139,.12),.48,.10)
    dark=data.materials["Cabin | charcoal anodised rail"]
    rubber=data.materials["E2 | nitrile seals"]
    metal=data.materials["E2 | bead blasted alloy"]

    def mesh(name,vertices,faces,material,uv=None,smooth=False):
        m=data.meshes.new(name);m.from_pydata(vertices,[],faces);m.materials.append(material);m.update()
        if uv:
            lay=m.uv_layers.new(name="Surface in centimetres")
            for loop in m.loops: lay.data[loop.index].uv=uv[loop.vertex_index]
        if smooth:
            for p in m.polygons:p.use_smooth=True
        ob=data.objects.new(name,m);group.objects.link(ob)
        return ob

    def sheet(name,fun,width,height,nx,ny,mat):
        v=[];uv=[];f=[]
        for j in range(ny+1):
            for i in range(nx+1):
                a=i/nx;b=j/ny;v.append(fun(a,b));uv.append((a*width,b*height))
                if i<nx and j<ny:
                    k=j*(nx+1)+i;f.append((k,k+1,k+nx+2,k+nx+1))
        return mesh(name,v,f,mat,uv,True)

    def lines(name,paths,rad,mat,cyclic=False):
        c=data.curves.new(name,"CURVE");c.dimensions="3D";c.resolution_u=2
        c.bevel_depth=rad;c.bevel_resolution=2;c.use_fill_caps=True;c.materials.append(mat)
        for pts in paths:
            s=c.splines.new("POLY");s.points.add(len(pts)-1)
            for p,co in zip(s.points,pts):p.co=(*co,1)
            s.use_cyclic_u=cyclic
        ob=data.objects.new(name,c);group.objects.link(ob);return ob

    def extrusion(name,rings,material,smooth=False):
        n=len(rings[0])
        faces=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
               for j in range(len(rings)-1) for i in range(n)]
        faces += [tuple(reversed(range(n))),tuple(range((len(rings)-1)*n,len(rings)*n))]
        o=mesh(name,[p for row in rings for p in row],faces,material,smooth=smooth)
        for p in list(o.data.polygons)[-2:]:p.use_smooth=False
        return o

    def stud(name,p,n,rad):
        n=Vector(n).normalized();a=Vector((1,0,0));a=(a-n*a.dot(n)).normalized();b=n.cross(a);p=Vector(p)
        extrusion(name,[[p+n*h+(a*math.cos(t*math.tau/28)+b*math.sin(t*math.tau/28))*r
                        for t in range(28)] for h,r in ((-.17,rad*.92),(0,rad),(.14,rad*.88),(.22,rad*.64))],metal,True)
        lines(name+" | slot",[[p+n*.224-a*rad*.39,p+n*.224+a*rad*.39]],.055,dark)

    # The existing lamp conduit follows z205.8. All three tailored bays land
    # above it, between the real expansion joints at x586.6 and x635.5.
    for side in (-1,1):
        for bay,(start,end) in enumerate(((471,583),(590,632),(639,702))):
            width=end-start
            def textile(u,v):
                z=209.3+30.8*v
                y=221.20-(z-187)*(22.2/32) if z<=219 else 199-(z-219)*(33/23.55)
                # A soft corner in the material only; the shaped metal behind it retains its crease.
                margin=max(0,min(u*width,(1-u)*width,v*45,(1-v)*45))
                inflate=1-math.exp(-margin/4.2)
                pocket=math.sin(math.pi*v)**.70 * math.sin(math.pi*u)**.65
                seam=sum(math.exp(-((u-p)/(.65/width))**2) for p in (.34,.69))
                folds=.28*math.sin(u*15+v*4+bay)*math.sin(v*math.pi)
                for x0 in (.06,.94):
                    folds+=.46*math.sin(10*u+19*v)*math.exp(-((u-x0)*6)**2-((v-.16)*4)**2)
                d=.18+inflate*(.72+1.2*pocket+.70*folds)-.52*seam*inflate
                return Vector((start+u*width,side*(y-d*.79),z-d*.61))
            panel=sheet("Thermal liner | cut-and-sewn shoulder bay",textile,width,47,52,32,insulation)
            sol=panel.modifiers.new("Returned hem","SOLIDIFY");sol.thickness=.13
            contour=[textile(i/60,0) for i in range(61)]+[textile(1,j/40) for j in range(1,41)]
            contour += [textile(1-i/60,1) for i in range(1,61)]+[textile(0,1-j/40) for j in range(1,40)]
            lines("Thermal liner | bound selvedge",[contour],.30,web,True)
            for u0 in (.34,.69):
                stitches=[]
                for row in range(46):
                    a=(row+.08)/46;b=(row+.64)/46
                    stitches.append([textile(u0,a)+Vector((0,-side*.072,-.04)),textile(u0,b)+Vector((0,-side*.072,-.04))])
                lines("Thermal liner | quilt tie stitching",stitches,.065,thread)
            for u in (.033, .967):
                for v in (.085,.915):
                    stud("Thermal liner | quick release washer",textile(u,v),(0,-side,-.69),.65)

    # A gusseted nav wallet opens at its mouth. The forked side pieces turn
    # back to the bulkhead and leave a real shadow between the folios.
    left=lambda x,z,d: Vector((x,221.25-d,z))
    def wallet(u,v):
        x=504+64*u;z=136+28*v
        z-=2.5*math.sin(math.pi*u)**2*v**4
        mid=max(0,math.sin(math.pi*u))
        d=1.15+(1.35+5.4*v)*mid**.42+1.3*u+.42*math.sin(math.pi*v)
        d+=.65*math.sin(5*math.pi*u+2.7*v)*mid**.6*math.sin(math.pi*v)
        return left(x,z,d)
    sheet("Chart wallet | scalloped front pocket",wallet,64,28,60,29,duck)
    for u in (0,1):
        def gusset(t,v):
            p=wallet(u,v);d=221.25-p.y
            return left(p.x+(.86 if u else -.86)*math.sin(math.pi*t),p.z,d*(1-t)+.12*t)
        sheet("Chart wallet | bellows return",gusset,4.4,28,12,26,duck)
    def welt(v,mat,r):
        line=[wallet(i/80,v)+Vector((0,-.04,0)) for i in range(81)]
        lines("Chart wallet | rolled edge",[line],r,mat)
    welt(1,binding,.42);welt(.04,binding,.16)
    stitches=[]
    for i in range(98):
        a=(i+.08)/98;b=(i+.66)/98
        for v in (.072,.962):
            stitches.append([wallet(a,v)+Vector((0,-.10,0)),wallet(b,v)+Vector((0,-.10,0))])
    lines("Chart wallet | double needle hem",stitches,.054,thread)
    for i,(xc,w,top,tilt,col) in enumerate(((529,36,174,.06,stock),(546,33,168,-.065,printed))):
        def leaf(u,v):
            x=xc+(u-.5)*w; z=153+(top-153)*v+tilt*(x-xc)
            return left(x,z,1.5+i*1.28+.47*math.sin(math.pi*u)+.30*v)
        o=sheet("Chart wallet | folded navigation folio",leaf,w,top-153,20,9,col)
        thick=o.modifiers.new("Fold stack","SOLIDIFY");thick.thickness=.18
        for k in range(3):
            lines("Folio | folded paper leaves",[[leaf(t/24,1)+Vector((0,.20*k,.16*k)) for t in range(25)]],.058,stock)
        for v in (.68,.79):
            lines("Folio | printed chart rule",[[leaf(t/20*.7+.12,v)+Vector((0,-.05,0)) for t in range(21)]],.068,printed if i==0 else stock)
    for x in (505,567):
        for z in (137,164):stud("Chart wallet | snap fastener",left(x,z,1.49 if x==505 else 2.49),(0,-1,0),.61)

    # A compact two-ear communications headset hangs on a hook through its
    # padded crown. The shells sit below two separate yokes and the short
    # flexible stalk terminates in a porous microphone windscreen.
    def pos(x,z,d):return Vector((548+x,-221.25+d,151+z))
    def arch(a,r,h,depth):
        t=math.pi*a
        return pos(r*math.cos(t),h*math.sin(t),depth)
    # Contoured pad, slightly flattened against the supporting hook.
    def headband(t,w):
        a=.075+.85*t;mid=math.sin(math.pi*t)**.55;v=w*2-1
        return arch(a,12.7,20.2,5.5+v*(1.18+1.18*mid))+Vector((0,0,.90*mid*(1-v*v)))
    band=sheet("Crew headset | curved padded headband",headband,33,4,64,16,ear)
    sol=band.modifiers.new("Headband section","SOLIDIFY");sol.thickness=.85
    for v in (.055,.945):
        lines("Crew headset | piped headband seam",[[headband(t/48,v) for t in range(49)]],.125,rubber)
    for d in (5.05,6.35):
        lines("Crew headset | continuous spring rail",[[arch(t/60,12.8,20.6,d) for t in range(61)]],.24,dark)
    for s in (-1,1):
        cx=12.7*s
        for d in (3.70,7.30):
            lines("Crew headset | stamped pivot yoke",[[pos(cx,.8,5.5),pos(cx+1.1*s,-1.5,d),pos(cx+1.4*s,-6,d)]],.37,dark)
        def cup(name,profiles,mat,cap=True):
            rings=[]
            for offset,ry,rz,d0 in profiles:
                pts=[]
                for j in range(64):
                    t=j*math.tau/64; yy=math.copysign(abs(math.cos(t))**.83,math.cos(t))
                    zz=math.copysign(abs(math.sin(t))**.83,math.sin(t))
                    pts.append(pos(cx+offset*s+.09*rz*zz, -8.5+rz*zz, d0+ry*yy))
                rings.append(pts)
            if cap:return extrusion(name,rings,mat,True)
            return mesh(name,[p for row in rings for p in row],[
                (j*64+i,j*64+(i+1)%64,(j+1)*64+(i+1)%64,(j+1)*64+i)
                for j in range(len(rings)-1) for i in range(64)],mat,smooth=True)
        cup("Crew headset | hollow ear seal",[
            (-.49,2.16,3.80,6.2),(-2.8,2.14,3.63,6.2),(-3.83,2.44,4.04,6.2),
            (-4.06,3.04,4.85,6.2),(-3.84,4.06,5.99,6.2),(-2.45,4.55,6.53,6.2),
            (-.70,4.42,6.34,6.2)],ear,False)
        cup("Crew headset | recessed acoustic well",[(-.51,2.73,4.37,6.2),(-.43,2.73,4.37,6.2)],rubber)
        # Actual diagonal crossed strands span the recessed opening. Its
        # shadow remains visible through the weave behind the replaceable cuff.
        strands=[]
        for slope in (-.61,.61):
            for j in range(-25,26):
                zz=.24*j
                pts=[]
                for k in range(41):
                    yy=(k-20)*.119;z0=zz+slope*yy
                    if (yy/2.25)**2+(z0/3.94)**2<1.0:
                        pts.append(pos(cx-.60*s+.09*z0,-8.5+z0,6.2+yy))
                if len(pts)>1:strands.append([pts[0],pts[-1]])
        lines("Crew headset | recessed grille weave",strands,.039,dark)
        cup("Crew headset | moulded ear housing",[(-.72,4.38,6.32,6.2),(-.28,4.58,6.45,6.2),
            (.5,4.65,6.40,6.2),(1.90,4.22,5.88,6.2),(3.20,3.55,4.98,6.2),(3.47,2.50,3.86,6.2)],case)
        cup("Crew headset | lower cover joint",[(.04,4.66,6.48,6.2),(.16,4.69,6.46,6.2),(.24,4.65,6.44,6.2)],binding,False)
        stud("Crew headset | yoke pin",pos(cx+s*3.52,-7.65,6.2),(s,.03,.05),.78)
        for dz in (-2.5,2.4):
            stud("Crew headset | cover screw",pos(cx+s*(3.46+.09*dz),-8.5+dz,7.9),(s,.06,.05),.25)
        # The short lead has a slack loop where the metal slider adjusts.
        arc=[pos(cx+s*xx,zz,dd) for xx,zz,dd in [
            (-.57,2.05,4.85),(-1.07,1.02,4.18),(-1.56,.12,3.60),(-1.68,-1.2,3.35),
            (-1.18,-2.4,3.57),(-.09,-2.83,4.18),(.39,-3.36,4.42)]]
        lines("Crew headset | slider lead and strain relief",[arc],.17,rubber)
    arm=[pos(-15.78,-8.8,7.8),pos(-16.53,-10.55,8.7),pos(-16.44,-11.71,9.1),
         pos(-15.96,-12.62,10.5),pos(-14.60,-13.86,12.0),pos(-12.5,-14.80,13.1),
         pos(-10.3,-15.35,14.13),pos(-8.4,-15.72,14.65),pos(-3.2,-15.8,14.9)]
    lines("Crew headset | flexible microphone arm",[arm],.28,dark)
    mic=[[pos(x,-15.8+rz*math.cos(t*math.tau/32),14.85+rz*.83*math.sin(t*math.tau/32))
          for t in range(32)] for x,rz in ((-4,.14),(-3.5,.72),(-2.5,1.05),(-.75,.99),(0,.46))]
    extrusion("Crew headset | microphone windscreen",mic,rubber,True)
    hook=[pos(0,12,-.1),pos(0,12,3),pos(0,18.9,4.2),pos(0,19.05,7.2),pos(0,20.95,8.6)]
    lines("Crew headset | folded wall hook",[hook],.76,metal)
    for z in (11,14):stud("Crew headset | bracket screw",pos(0,z,.24),(0,1,0),.64)
    # The lower ledge was a blank unbroken extrusion. Its service edge now
    # turns down into a kick strip. The lower slots are real, hemmed openings
    # backed by a dark plenum. It is fitted below the crew stowage shelf.
    for side in (-1,1):
        def ledge(x,z,d):return (x,side*(225.50-d),z)
        for x0,x1 in ((469,583),(590,632),(639,746)):
            frame_mat=data.materials["Cabin | dark olive service panel"]
            shadow=data.materials["Cabin | compressed shadow seal"]
            # y=226 at z73, y=225 at z104. The back lip enters this wall.
            ydim=x1-x0
            s0=x0+7;s1=x1-7
            openings=[]
            if ydim>75:
                openings=[(s0+4+i*5.3,s0+5.65+i*5.3) for i in range(11)]
            breaks=sorted({x0,x1,*(i for pair in openings for i in pair)})
            fs=[];vs=[];idx={};mi=[]
            def add(coords,material):
                ids=[]
                for a in coords:
                    if a not in idx:idx[a]=len(vs);vs.append(a)
                    ids.append(idx[a])
                fs.append(ids);mi.append(material)
            # Fold a single sheet including the radiused belt at the top.
            section=[(73.8,-.84),(74.3,.32),(75.4,.66),(80.9,.79),(88.8,.84),
                     (91,1.12),(92.4,2.28),(93.1,2.4),(94.3,2.39),(95.2,1.35),
                     (96.15,.52),(101.0,.51),(101.7,.22),(102.0,-.63)]
            for a,b in zip(breaks,breaks[1:]):
                slot=any(lo<(a+b)/2<hi for lo,hi in openings)
                for j,((z,d),(zz,dd)) in enumerate(zip(section,section[1:])):
                    if j==3 and slot:
                        rim=[ledge(a,z,d),ledge(b,z,d),ledge(b,zz,dd),ledge(a,zz,dd)]
                        bottom=[ledge(a+.25,z+.35,.09),ledge(b-.25,z+.35,.09),
                                ledge(b-.25,zz-.35,.09),ledge(a+.25,zz-.35,.09)]
                        for k in range(4):add((rim[k],rim[(k+1)%4],bottom[(k+1)%4],bottom[k]),1)
                        add(bottom,2);continue
                    add((ledge(a,z,d),ledge(b,z,d),ledge(b,zz,dd),ledge(a,zz,dd)),0)
            o=mesh("Lower sill | pressed and hemmed service lining",vs,fs,frame_mat)
            o.data.materials.append(dark);o.data.materials.append(shadow)
            o.data.polygons.foreach_set("material_index",mi)
            for x in (x0+2.6,x1-2.6):
                stud("Lower sill | panel retainer",ledge(x,97.5,.57),(0,-side,0),.49)

    # Share normals between the swept cheek and its original straight web.
    # Start the turn earlier on the available opaque web. Keep the last
    # tangent heading into the jamb and the service cutout in its original place.
    def setback(z):
        knots=((104.5,0),(111,0),(127,28),(187,24),(219,5),(242.55,0))
        for (a,da),(b,db) in zip(knots,knots[1:]):
            if a<=z<=b:return da+(db-da)*(z-a)/(b-a)
        return 0
    for o in bpy.context.scene.objects:
        is_web=o.name.startswith("Sidewall | pierced continuous inner web")
        is_cheek=o.name.startswith(("Hull lining | CockpitWallReturn","Hull lining | CockpitWindowReturn"))
        if not (is_web or is_cheek):continue
        for v in o.data.vertices:
            x,y,z=v.co
            depth_shift=setback(z)
            if is_web:
                on_seam=abs(x-(755-(z-127)*.25))<.12
            else:
                # Both leaves of the folded sheet must move as one. The end
                # cap otherwise spans the old and new stations and shows as
                # a bright triangular fin through the swept window surround.
                on_seam=False
                for station,inner,outer in ((755,127,122),(740,187,191),(713,219,224.5)):
                    if abs(x-station)<.15 and min(abs(z-inner),abs(z-outer))<.15:
                        on_seam=True
                        depth_shift=setback(inner)
                        break
            if on_seam:v.co.x-=depth_shift
        o.data.update()
    all_returns=[obj for obj in bpy.context.scene.objects if obj.name.startswith("Quarter light return | formed inner cheek")]
    normals={}
    for obj in all_returns:
        m=obj.data;row=15
        if len(m.vertices)!=row*19:raise ValueError(obj.name)
        starts=[m.vertices[i].co.copy() for i in range(row)]
        ends=[m.vertices[18*row+i].co.copy() for i in range(row)]
        for j in range(19):
            u=j/18
            for i in range(row):
                p=m.vertices[j*row+i]
                start=starts[i];end=ends[i]
                x0=start.x-setback(start.z)
                p.co.x=x0+(end.x-x0)*u
                ease=u*u*(2.-u)
                p.co.y=start.y+(end.y-start.y)*ease
                p.co.z=start.z+(end.z-start.z)*ease
        m.update()
        for v in m.vertices:
            key=tuple(round(c,2) for c in v.co)
            n=v.normal.copy()
            if n.y*v.co.y>0:n=-n
            normals.setdefault(key,[]).append(n)
    cheek_mat=surface("Window return | non-reflective moulded windscreen trim",(.069,.077,.067),.83,.015)
    from cabin_finishing import surface_finish
    surface_finish(cheek_mat,assets/"fabric_pattern_05_rough_1k.jpg",.125,
                   (.069,.077,.067),(.70,.85),.47)
    for obj in all_returns:
        m=obj.data
        m.materials[0]=cheek_mat
        custom=[]
        for v in m.vertices:
            key=tuple(round(c,2) for c in v.co)
            n=sum(normals[key],Vector((0,0,0)))
            if v.normal.dot(n)<0:n=-n
            custom.append(n.normalized() if n.length else v.normal)
        m.normals_split_custom_set_from_vertices(custom)
    # Continue the same reveal around the original forward jamb. Stopping
    # its finish on the new liner left a light triangle just before the glass.
    for ob in bpy.context.scene.objects:
        if ob.name.startswith("Hull lining | CockpitWindowReturn"):
            ob.data.materials[0]=cheek_mat
    for side in (-1,1):
        joint=[(755,207.5,110.7),(755,221.2,127),(740,221.2,187),(713,199,219),(705,166,242.55)]
        lines("Window return | continuous bedding lip",
              [[(x-setback(z),side*(y-.12),z-.06) for x,y,z in joint]],.24,rubber)
    return group
