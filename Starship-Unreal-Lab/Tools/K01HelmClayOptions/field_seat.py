"""K-01 seat trim, in hull centimetres. Build on the assembled in-service cabin."""
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector


def _material(name, color, rough, metal=0):
    m = bpy.data.materials.new("K01 seat service | " + name)
    m.use_nodes = True
    m.diffuse_color = (*color, 1)
    shader = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for key, value in (("Base Color", (*color, 1)), ("Roughness", rough), ("Metallic", metal)):
        shader.inputs[key].default_value = value
    return m, shader


def _yarn_sample():
    # Isolate undyed yarns between the dark check stripes of the game's cloth scan.
    path = Path(__file__).resolve().parents[3] / "Starship-Interior/assets/pbr/fabric_pattern_05_col_01_1k.jpg"
    source = bpy.data.images.load(str(path), check_existing=True)
    w, h = source.size
    raw = np.empty(w*h*4, np.float32)
    source.pixels.foreach_get(raw)
    crop = raw.reshape(h,w,4)[72:264,72:264,:3].mean(axis=2)
    dark, light = np.quantile(crop, [.025,.975])
    level = np.clip((crop-dark)/(light-dark), 0, 1)
    # Feather periodic edges with the opposite edge, retaining the scan's direction.
    level = np.roll(level, (96,96), (0,1))
    for axis in (0,1):
        rows = level if axis == 0 else level.T
        mix = np.linspace(0,1,13,dtype=np.float32)[:,None]
        a, b = rows[84:97].copy(), rows[96:109].copy()
        rows[84:97] = a*(1-.5*mix)+b*(.5*mix)
        rows[96:109] = a*(.5*(1-mix))+b*(.5+.5*mix)
    pixels = np.ones((*level.shape,4),dtype=np.float32)
    pixels[:,:,:3] = level[:,:,None]
    tile = bpy.data.images.new("K01 seat | scanned yarn swatch",width=192,height=192,alpha=False)
    tile.colorspace_settings.name = "Non-Color"
    tile.pixels.foreach_set(pixels.ravel())
    tile.pack()
    return tile


def _cloth(tile, name, color, belt=False):
    m,p = _material(name,color,.75)
    nodes, link = m.node_tree.nodes, m.node_tree.links.new
    p.inputs["Sheen Weight"].default_value = .11 if belt else .18
    p.inputs["Sheen Tint"].default_value = (.23,.28,.29,1)
    p.inputs["Specular IOR Level"].default_value = .27
    coord = nodes.new("ShaderNodeNewGeometry")
    scale = nodes.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    scale.inputs["Scale"].default_value = .19
    if belt:
        uv = nodes.new("ShaderNodeUVMap")
        uv.uv_map = "Loom | centimetres"
        link(uv.outputs["UV"],scale.inputs[0])
    else:
        link(coord.outputs["Position"],scale.inputs[0])
    yarn = nodes.new("ShaderNodeTexImage")
    yarn.image = tile
    yarn.projection = "FLAT" if belt else "BOX"
    yarn.projection_blend = .18
    link(scale.outputs[0],yarn.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    for e, mult in zip(ramp.color_ramp.elements,(.60,1.55)):
        e.color = (*[c*mult for c in color],1)
    link(yarn.outputs["Color"],ramp.inputs[0]);link(ramp.outputs[0],p.inputs["Base Color"])
    height = yarn.outputs["Color"]
    if belt:
        rib = nodes.new("ShaderNodeTexWave")
        rib.bands_direction = "X"
        rib.inputs["Scale"].default_value = 1.18
        link(uv.outputs["UV"],rib.inputs["Vector"])
        mix = nodes.new("ShaderNodeMixRGB")
        mix.inputs[0].default_value=.48
        link(height,mix.inputs[1]);link(rib.outputs["Fac"],mix.inputs[2])
        height = mix.outputs["Color"]
        link(height,ramp.inputs[0])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .25
    bump.inputs["Distance"].default_value = .033
    link(height,bump.inputs["Height"]);link(bump.outputs[0],p.inputs["Normal"])
    varying = nodes.new("ShaderNodeMapRange")
    varying.inputs["To Min"].default_value = .59 if belt else .70
    varying.inputs["To Max"].default_value = .82 if belt else .92
    link(height,varying.inputs["Value"]);link(varying.outputs[0],p.inputs["Roughness"])
    return m


def _remove_original_head():
    o = bpy.data.objects["part_00064"]
    o.data = o.data.copy()
    bm = bmesh.new()
    bm.from_mesh(o.data)
    highest = max(bm.verts,key=lambda v:(o.matrix_world@v.co).z)
    group = {highest}; frontier = [highest]
    while frontier:
        v = frontier.pop()
        for edge in v.link_edges:
            w = edge.other_vert(v)
            if w not in group:
                group.add(w);frontier.append(w)
    zs = [(o.matrix_world@v.co).z for v in group]
    if not (152 < min(zs) < 154 and 181 < max(zs) < 183):
        raise ValueError("Unexpected headrest island bounds")
    bmesh.ops.delete(bm,geom=list(group),context="VERTS")
    bm.to_mesh(o.data);bm.free()
    for obj in bpy.context.scene.objects:
        if obj.name.startswith("Head restraint |"):
            obj.hide_render=True
            obj.hide_set(True)


def build(scene=None):
    scene = scene or bpy.context.scene
    _remove_original_head()
    group = bpy.data.collections.new("K01 | removable headrest and load shell")
    scene.collection.children.link(group)
    tile = _yarn_sample()
    fabric = _cloth(tile,"blue graphite seat textile",(.027,.046,.058))
    gusset = _cloth(tile,"turned indigo gusset",(.018,.031,.040))
    webbing = _cloth(tile,"olive harness webbing",(.071,.064,.038),True)
    shell, sh = _material("stamped graphite back pan",(.079,.094,.091),.43,.42)
    grain = shell.node_tree.nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value=330
    bump = shell.node_tree.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value=.037
    bump.inputs["Strength"].default_value=.16
    shell.node_tree.links.new(grain.outputs["Fac"],bump.inputs["Height"])
    shell.node_tree.links.new(bump.outputs[0],sh.inputs["Normal"])
    poly,_ = _material("neck bushes and edge welt",(.017,.020,.021),.55)
    steel,_ = _material("satin steel neck posts",(.24,.27,.26),.30,.87)
    thread,_ = _material("bound hem thread",(.063,.086,.094),.83)
    dark_thread,_ = _material("harness black selvedge",(.034,.033,.021),.81)
    for o in scene.objects:
        if o.type not in {"MESH","CURVE"} or not o.material_slots:
            continue
        name = o.name
        if name.startswith(("Back cushion |","Seat pan | shaped")) and "seam" not in name:
            o.material_slots[0].material=fabric
        elif name.startswith(("Restraint | supple woven","Restraint | stitched return")):
            o.material_slots[0].material=webbing
        elif name.startswith("Restraint | bound selvedge"):
            o.material_slots[0].material=dark_thread
        elif name == "part_00069":
            o.material_slots[0].material=shell

    def rings(name, sections, mat, smooth=True):
        count=len(sections[0])
        faces = [tuple(reversed(range(count)))]
        for j in range(len(sections)-1):
            for i in range(count):
                a=j*count+i;b=j*count+(i+1)%count
                faces.append((a,b,b+count,a+count))
        faces.append(tuple(range(count*(len(sections)-1),count*len(sections))))
        data=bpy.data.meshes.new(name)
        data.from_pydata([v for row in sections for v in row],[],faces)
        bm=bmesh.new();bm.from_mesh(data)
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(data);bm.free()
        obj=bpy.data.objects.new(name,data);group.objects.link(obj);data.materials.append(mat)
        for p in data.polygons:
            p.use_smooth=smooth
        return obj

    def cord(name, paths, rad, mat, closed=False):
        data=bpy.data.curves.new(name,"CURVE")
        data.dimensions="3D";data.bevel_depth=rad;data.bevel_resolution=2
        for path in paths:
            sp=data.splines.new("POLY");sp.points.add(len(path)-1);sp.use_cyclic_u=closed
            for p,v in zip(sp.points,path):
                p.co=(*v,1)
        o=bpy.data.objects.new(name,data);group.objects.link(o);data.materials.append(mat)
        return o

    def stem(name, x, y, levels, mat):
        return rings(name,[[(x+r*math.cos(t*math.tau/32),y+r*math.sin(t*math.tau/32),z)
                            for t in range(32)] for z,r in levels],mat)

    # Loft both side rolls from the fitted control sections. The original ten
    # polygon rings left a corner exactly at the outward turn of each shoulder.
    # A shape-preserving cubic through the measured bounds controls the long
    # profile; a periodic spline controls the actual hoop, including its seam.
    levels=np.asarray([(69,26.3,3.25,711.3),(70.2,26.5,4.05,711.6),
                       (76,27.4,5.5,713.0),(89,27.8,5.0,713.7),
                       (100,28,4.8,713.5),(113,29,6.8,713.3),(124,29,6.6,713.7),
                       (133,26.2,5,713.0),(140,25.1,4.2,712.2),
                       (145,22.8,3.3,710.4),(146.3,21.4,2.85,709.25),
                       (146.8,20.55,2.53,708.82),(147,20,2.02,708.60)],dtype=float)
    lengths=np.diff(levels[:,0])
    secants=np.diff(levels[:,1:],axis=0)/lengths[:,None]
    slopes=np.zeros_like(levels[:,1:])
    slopes[0],slopes[-1]=secants[0],secants[-1]
    for i in range(1,len(slopes)-1):
        prev,nxt=secants[i-1],secants[i]
        shared=prev*nxt>0
        w1=2*lengths[i]+lengths[i-1];w2=lengths[i]+2*lengths[i-1]
        slopes[i,shared]=(w1+w2)/(w1/prev[shared]+w2/nxt[shared])
    hoop=np.asarray([(-.88,-.80),(-1.15,.03),(-.73,.71),(-.17,.91),(.39,.88),
                     (.81,.53),(1,.10),(.85,-.30),(.47,-.65),(-.02,-.83)])
    def hoop_point(s):
        j=int(s)%len(hoop);t=s-int(s)
        a,b,c,d=[hoop[k%len(hoop)] for k in (j-1,j,j+1,j+2)]
        return .5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3)
    hoop_samples=[hoop_point(t) for t in np.arange(0,10,1/6)]
    def profile(i,t):
        return ((2*t**3-3*t*t+1)*levels[i,1:]+(t**3-2*t*t+t)*lengths[i]*slopes[i]+
                (-2*t**3+3*t*t)*levels[i+1,1:]+(t**3-t*t)*lengths[i]*slopes[i+1])
    for side,suffix in ((-1,""),(1,".001")):
        for stem_name in ("Back cushion | continuous outboard bolster","Back cushion | bolster seam"):
            old=bpy.data.objects[stem_name+suffix]
            old.hide_render=True;old.hide_set(True)
        rows=[];piping=[];stitch_path=[]
        for i in range(len(lengths)):
            steps=max(4,math.ceil(lengths[i]/.58))
            for j in range(steps+int(i==len(lengths)-1)):
                t=j/steps;z=levels[i,0]+t*lengths[i]
                y,r,x=profile(i,t)
                rows.append([(x+dx*r,side*(y+dy*r),z) for dx,dy in hoop_samples])
                for path,s in ((piping,5.0),(stitch_path,5.12)):
                    dx,dy=hoop_point(s)
                    path.append(Vector((x+dx*r+.021,side*(y+dy*r+.013),z)))
        rings("Back | continuous sewn outer bolster",rows,fabric)
        cord("Back | continuous outer bolster piping",[piping],.096,gusset)
        stitched=[]
        for j in range(1,len(stitch_path)-2,2):
            stitched.append([stitch_path[j],stitch_path[j].lerp(stitch_path[j+1],.76)])
        cord("Back | outer bolster top stitch",stitched,.033,thread)

    # These two clevises already pass through the rear links in the source.
    # Finish the exposed pin ends at the measured aft face, keeping the old
    # link spacing. A recessed hex and snap ring give a real fastener silhouette.
    for side in (-1,1):
        y=side*27.12
        def bearing_row(x,r,n=48):
            return [(x,y+r*math.cos(i*math.tau/n),148.73+r*math.sin(i*math.tau/n)) for i in range(n)]
        rings("Back | upper clevis bearing boss",
              [bearing_row(x,r) for x,r in ((681.4,3.10),(680.75,3.22),(680.35,2.94),(680.31,2.29))],shell)
        rings("Back | pivot ring and pin cap",
              [bearing_row(x,r) for x,r in ((680.38,2.31),(680.15,2.30),(680.0,2.03),(679.94,1.73))],steel)
        rings("Back | pin hex well",[bearing_row(679.92,.87,6),bearing_row(679.909,.72,6)],poly,False)
        points=[(679.87,y+1.70*math.cos(t),148.73+1.70*math.sin(t)) for t in np.linspace(.46,math.tau-.16,48)]
        cord("Back | retaining spring",[points],.12,poly)

    # The three fitted cover pieces bend around one support. Each has a
    # pressed-in pelvic or thoracic centre, a compliant roll under the
    # harness, turn-under at the seam, and a narrow stitched gusset.
    for o in scene.objects:
        if o.name.startswith("Seat trim | French welt") and o.name!="Seat trim | French welt":
            o.hide_render=True;o.hide_set(True)
    for name,base,w,h,zc,inset in (("shaped lumbar",712.0,28,15.3,84,1.15),
                                   ("shoulder support",711.8,30.8,13.3,115,1.0),
                                   ("thoracic return",711.6,26.8,8.85,138,.62)):
        old=bpy.data.objects["Back cushion | "+name]
        old.hide_render=True;old.hide_set(True)
        def front(y,z):
            u=y/w;v=(z-zc)/h
            edge=max(0,1-abs(v)**5)*max(0,1-abs(u)**7)
            tension=(2.13*math.exp(-((abs(u)-.65)/.26)**2)
                     -inset*math.exp(-((u-.045)/.42)**2))
            hem_roll=1.12*math.exp(-((v+.73)/.24)**2)
            shaped=base-1.16*v+2.15*abs(u)**3+edge*(1.62+tension+hem_roll)
            # The two harness legs dictate foam depth. Keep the pressure track
            # under each existing belt and its guide, and let the foam recover
            # in the uncovered space between them and outside the shoulders.
            harness_y=float(np.interp(z,[69.5,74,78,86,96,105,115,119,125.3,131,136,142,145.4,147],
                                        [4.24,5.65,6.51,7.9,9.05,11,13,14.04,15.2,16.4,17.1,18.3,19,19]))
            distance=abs(abs(y)-harness_y)
            pressure=min(1,max(0,(7.4-distance)/3.6))
            pressure=pressure*pressure*(3-2*pressure)
            original=(base+1.45*(1-max(abs(u),abs(v))**6)+2.3*abs(u)**3
                      -1.1*math.exp(-(u/.53)**2)-1.25*v)
            if name=="shaped lumbar": original+=.45*math.cos(v*math.pi)
            return shaped-pressure*max(0,shaped-(original-.65))
        def surface(t,r,offset):
            c,s=math.cos(t),math.sin(t)
            y=w*r*math.copysign(abs(c)**.39,c)
            z=zc+h*r*math.copysign(abs(s)**.44,s)
            y*=1-.055*((z-zc)/h)**2
            return (front(y,z)+offset,y,z)
        angles=np.arange(100)*math.tau/100
        levels=[(.91,-5.5),(.98,-3.55),(1,-2.55),(1.006,-1.45),
                (1.001,-.85),(.983,-.38),(.953,-.08)]
        levels.extend((r,0) for r in np.linspace(.92,.0005,35))
        pad=rings("Back | contoured "+name,[[surface(t,r,off) for t in angles] for r,off in levels],fabric)
        pad.data.materials.append(gusset)
        for p in pad.data.polygons:
            if p.index and (p.index-1)//len(angles)<4: p.material_index=1
        cord("Back | turned cushion perimeter",[[surface(t,.998,-.64) for t in angles]],.091,gusset,True)
        for side in (-1,1):
            pts=[]
            for v in np.linspace(-.75,.78,73):
                y=side*w*(.698+.095*v*v-.035*v);z=zc+v*h
                pts.append(Vector((front(y,z)+.025,y,z)))
            cord("Back | curved cover dart",[pts],.061,gusset)
            thread_rows=[]
            for a,b in zip(pts[::2],pts[1::2]):
                shift=Vector((.034,-.23*side,0))
                thread_rows.append([a+shift,b+shift])
            cord("Back | edge of dart stitch",thread_rows,.037,thread)

    for suffix,sign in (("",-1),(".001",1)):
        web=bpy.data.objects["Restraint | supple woven shoulder web"+suffix]
        def web_x(y,z):
            inv=web.matrix_world.inverted()
            hit,point,_,_=web.ray_cast(inv@Vector((740,y,z)),(inv.to_3x3()@Vector((-1,0,0))).normalized())
            if not hit:
                raise ValueError(("Harness no longer on its keeper path",y,z))
            return (web.matrix_world@point).x
        def across(z):
            return sign*float(np.interp(z,[105,115,119.1,120.65,122.5,124.1],
                                        [11.0,13,14.04,14.31,14.6,14.85]))
        # Short return through the ladderlock. The sewn sleeve gathers the
        # folded end; the main load web continues to the lap-release buckle.
        heights=np.linspace(111.6,121.6,22)
        rows=[]
        for z in heights:
            row=[];centre=across(z)
            for u,hx in ((-1,0),(-.97,.15),(-.55,.21),(0,.23),(.55,.21),(.97,.15),(1,0),(1,-.09),(-1,-.09)):
                y=centre+u*2.00
                row.append((web_x(y,z)+.15+hx,y,z+.12*u*sign))
            rows.append(row)
        tail=rings("Harness | returned tail through ladderlock",rows,webbing)
        uv=tail.data.uv_layers.new(name="Loom | centimetres")
        for loop in tail.data.loops:
            vertex=tail.data.vertices[loop.vertex_index].co
            uv.data[loop.index].uv=(vertex.y-across(vertex.z),vertex.z)
        bars=[]
        for z in np.arange(111.97,112.76,.23):
            for y in np.linspace(-1.56,1.50,8):
                points=[]
                for yy,zz in ((across(z)+y,z),(across(z)+y+.28,z+.065)):
                    points.append((web_x(yy,zz)+.422,yy,zz))
                bars.append(points)
        cord("Harness | return end bar tacks",bars,.057,dark_thread)
        z=117.85;centre=across(z)
        x=web_x(centre,z)
        loops=[]
        for dz in (-.64,-.57,.57,.64):
            loop=[]
            for u,hx in ((-1,.0),(-.91,.365),(-.56,.48),(0,.56),(.56,.48),(.91,.365),
                         (1,0),(.96,-.31),(.71,-.42),(-.71,-.42),(-.96,-.31)):
                y=across(z+dz)+2.46*u
                loop.append((x+hx,y,z+dz+.11*u*sign))
            loops.append(loop)
        rings("Harness | elastic end keeper",loops,dark_thread)

    # Both bushes seat in the existing upper crossmember; each metal post enters
    # the blind socket in the pad carrier rather than disappearing into fabric.
    for side in (-1,1):
        y=side*12.7
        stem("Head | flanged lower guide",695,y,[(152,1.7),(155.8,1.7),(156.15,2.13),(156.65,2.13),(156.9,1.52)],poly)
        stem("Head | height adjustment post",695,y,[(153.9,1.16),(162.5,1.16)],steel)
        stem("Head | blind socket",695,y,[(160.5,1.62),(161,1.87),(164,1.87)],shell)

    ang = np.arange(112)*math.tau/112
    def contour(t):
        c,s=math.cos(t),math.sin(t)
        yc=math.copysign(abs(c)**.58,c)
        zc=math.copysign(abs(s)**.70,s)
        return (22.1*yc*(1+.065*zc),171.3+10.8*zc-.95*yc*yc)
    def row(x, factor, aft=False):
        points=[]
        for t in ang:
            y, z=contour(t)
            y *= factor; z=171.3+(z-171.3)*factor
            lateral=(y/22.1)**2
            xu=x+2.65*lateral-.085*(z-171.3)
            if not aft:
                xu += .46*math.exp(-((abs(y)-17)/2.9)**2)*max(0,(172.7-z)/9)
            points.append((xu,y,z))
        return points
    # Pressed carrier reaches the sockets; removable upholstery folds around its lip.
    carrier = [row(x,f,True) for x,f in ((685,.035),(685.1,.55),(685.4,.88),(686,.958),(686.7,.988),(687.5,.989),(690,.94))]
    rings("Head | dished moulded rear carrier and returned lip",carrier,shell)
    profile = ((686.9,.936),(687.4,.974),(687.9,.997),(688.8,1.010),(692,1.022),
               (696,1.019),(700,1.002),(703,.979),(704.6,.938),(705.6,.855),
               (706.1,.70),(706.2,.51),(706.1,.31),(706,.10),(706,.002))
    pad=rings("Head | one sewn pad with loaded cheeks", [row(x,f) for x,f in profile],fabric)
    pad.data.materials.append(gusset)
    for p in pad.data.polygons:
        if 0<(p.index-1)//len(ang)<7:
            p.material_index=1
    welt=row(703,.986);cord("Head | inset front piping",[welt],.092,gusset,True)
    cord("Head | cover return at carrier",[row(687.65,.991)],.112,poly,True)
    seam=row(703.49,.965)
    # The stitch line follows arc length to hold its pitch around the corners.
    pts=[Vector(p) for p in seam];pts.append(pts[0])
    lengths=np.cumsum([0]+[(b-a).length for a,b in zip(pts,pts[1:])])
    def arc(s):
        j=min(np.searchsorted(lengths,s,side="right")-1,len(pts)-2)
        return pts[j].lerp(pts[j+1],(s-lengths[j])/(lengths[j+1]-lengths[j]))
    steps=int(lengths[-1]/.43);pitch=lengths[-1]/steps
    cord("Head | stitching along front turnover",[[arc(i*pitch),arc((i+.63)*pitch)] for i in range(steps)],.035,thread)

    # Single pressed, rear-facing access skin nested between the original side
    # rails. The channels are formed in the sheet; screws sit down in the skin.
    ys=np.linspace(-1,1,53);zs=np.linspace(0,1,74)
    def backpos(u,v):
        width=19.5+5.0*math.sin(math.pi*v*.88)+2.8*v
        z=77.2+72.8*v - 3.7*(abs(u)**5)*v**12 + 3.3*(abs(u)**5)*(1-v)**12
        end=min(1,v*8,(1-v)*10)
        channel=1.45*math.exp(-((abs(u)-.66)/.12)**2)*math.sin(math.pi*v)**.52
        x=682.08+.44*(2*v-1)**2+.95*abs(u)**3-1.35*end*(1-u*u)+channel
        return Vector((x,width*u,z))
    vs=[backpos(u,v) for v in zs for u in ys]
    fs=[(j*len(ys)+i,j*len(ys)+i+1,(j+1)*len(ys)+i+1,(j+1)*len(ys)+i)
        for j in range(len(zs)-1) for i in range(len(ys)-1)]
    data=bpy.data.meshes.new("Pressed rear load pan");data.from_pydata(vs,[],fs)
    o=bpy.data.objects.new("Back | pressed access pan between hinge rails",data);group.objects.link(o)
    data.materials.append(shell)
    for face in data.polygons: face.use_smooth=True
    thickness=o.modifiers.new("Returned panel gauge","SOLIDIFY");thickness.thickness=.30
    outer=([backpos(u,0) for u in ys]+[backpos(1,v) for v in zs[1:]]+
           [backpos(u,1) for u in ys[-2::-1]]+[backpos(-1,v) for v in zs[-2:0:-1]])
    cord("Back | edge isolation",[outer],.135,poly,True)
    for u in (-.86,.86):
        for v in (.11,.89):
            c=backpos(u,v)
            def circles(r,h):
                return [(c.x-h,c.y+r*math.cos(i*math.tau/24),c.z+r*math.sin(i*math.tau/24)) for i in range(24)]
            rings("Back | recessed captive screw seating",[circles(.54,-.11),circles(.77,.02),circles(.73,.14),circles(.48,.12)],poly)
            rings("Back | satin captive screw",[circles(.47,.10),circles(.42,.19),circles(.35,.205)],steel)
            cord("Back | tool slot",[[c+Vector((-.21,-.25,-.05)),c+Vector((-.21,.25,.05))]],.057,poly)
    return group
