"""Serviceable K-01 flight and berth displays. All dimensions are in hull cm."""
import math
import bpy
import bmesh
from mathutils import Matrix, Vector
from k01_bridge_displays import SCREENS


def solid(name, vertices, faces, materials, slots, collection, old=None):
    mesh=bpy.data.meshes.new("Line instruments | "+name)
    mesh.from_pydata(vertices,[],faces);mesh.update()
    for m in materials:mesh.materials.append(m)
    for p,slot in zip(mesh.polygons,slots):p.material_index=slot
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(mesh);bm.free()
    if old:
        old.data=mesh;return old
    obj=bpy.data.objects.new(mesh.name,mesh);collection.objects.link(obj)
    return obj


def section(name,rings,mats,slots,collection,closed=False,caps=False,old=None):
    n=len(rings[0]);faces=[];ids=[]
    for j,slot in enumerate(slots):
        k=(j+1)%len(rings)
        for i in range(n):
            v=(i+1)%n
            faces.append((j*n+i,j*n+v,k*n+v,k*n+i));ids.append(slot)
    if caps:
        faces.extend([tuple(reversed(range(n))),tuple(range(n*(len(rings)-1),n*len(rings)))])
        ids.extend([0,len(mats)-1])
    return solid(name,[v for ring in rings for v in ring],faces,mats,ids,collection,old)


def rounded(w,h,r):
    return [(cx+r*math.cos(math.radians(a+i*9)),cy+r*math.sin(math.radians(a+i*9)))
            for cx,cy,a in ((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)) for i in range(11)]


def cut_round(obj,name,centre,axis,r,depth,collection):
    if obj.modifiers:
        graph=bpy.context.evaluated_depsgraph_get()
        baked=bpy.data.meshes.new_from_object(obj.evaluated_get(graph),preserve_all_data_layers=True,depsgraph=graph)
        obj.modifiers.clear();obj.data=baked
    up=axis.cross(Vector((0,1,0))).normalized();right=up.cross(axis).normalized()
    rings=[[centre+axis*z+r*(right*math.cos(i*math.tau/40)+up*math.sin(i*math.tau/40))
            for i in range(40)] for z in (-depth,depth)]
    cutter=section(name,rings,[obj.data.materials[0]],[0],collection,caps=True)
    mod=obj.modifiers.new(name,"BOOLEAN");mod.operation="DIFFERENCE";mod.solver="EXACT";mod.object=cutter
    bpy.context.view_layer.objects.active=obj;bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter,do_unlink=True)


def add_property_driver(target,path,expression,variable,key):
    fc=target.driver_add(path);drv=fc.driver
    var=drv.variables.new();var.name=variable;var.targets[0].id_type="SCENE"
    var.targets[0].id=bpy.context.scene;var.targets[0].data_path='["'+key+'"]'
    drv.expression=expression
    return drv


def polariser(lcd):
    mat=lcd.active_material;graph=mat.node_tree;nodes=graph.nodes;link=graph.links.new
    surf=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
    original=surf.inputs["Emission Color"].links[0].from_socket
    def mathnode(op,a,b):
        n=nodes.new("ShaderNodeMath");n.operation=op
        for i,v in enumerate((a,b)):
            if isinstance(v,(int,float)):n.inputs[i].default_value=v
            else:link(v,n.inputs[i])
        return n.outputs[0]
    def remap(value,lo,hi,a,b,title):
        n=nodes.new("ShaderNodeMapRange");n.label=title;n.interpolation_type="SMOOTHERSTEP"
        for s,num in (("From Min",lo),("From Max",hi),("To Min",a),("To Max",b)):n.inputs[s].default_value=num
        link(value,n.inputs["Value"]);return n.outputs[0]
    geo=nodes.new("ShaderNodeNewGeometry")
    product=nodes.new("ShaderNodeVectorMath");product.operation="DOT_PRODUCT"
    link(geo.outputs["True Normal"],product.inputs[0]);link(geo.outputs["Incoming"],product.inputs[1])
    angle=mathnode("ABSOLUTE",product.outputs["Value"],0)
    transmission=remap(angle,.26,.93,.70,1.035,"Off-axis transmission of LCD analyser")
    # An ordered black matrix becomes visible with the eye close to the glass.
    # Fade before sampling the lattice below a screen pixel to avoid moire.
    img=original.node.image
    uv=nodes.new("ShaderNodeUVMap");uv.uv_map="Instrument pixel aperture"
    scale=nodes.new("ShaderNodeVectorMath");scale.operation="MULTIPLY"
    scale.inputs[1].default_value=(img.size[0],img.size[1],1);link(uv.outputs[0],scale.inputs[0])
    frac=nodes.new("ShaderNodeVectorMath");frac.operation="FRACTION";link(scale.outputs[0],frac.inputs[0])
    sep=nodes.new("ShaderNodeSeparateXYZ");link(frac.outputs[0],sep.inputs[0])
    distances=[mathnode("MINIMUM",s,mathnode("SUBTRACT",1,s)) for s in (sep.outputs[0],sep.outputs[1])]
    border=mathnode("MINIMUM",*distances)
    matrix=remap(border,.018,.095,.52,1.03,"Soft boundary of each imaging cell")
    distance=nodes.new("ShaderNodeCameraData").outputs["View Distance"]
    close=remap(distance,16,43,1,0,"Filter subpixel lattice at pilot viewing distance")
    lattice=mathnode("ADD",1,mathnode("MULTIPLY",close,mathnode("SUBTRACT",matrix,1)))
    factor=mathnode("MULTIPLY",transmission,lattice)
    out=nodes.new("ShaderNodeVectorMath");out.operation="SCALE";out.label="Live image through analyser"
    link(original,out.inputs[0]);link(factor,out.inputs["Scale"]);link(out.outputs[0],surf.inputs["Emission Color"])
    return img


def build():
    scene=bpy.context.scene
    group=bpy.data.collections.new("K01 | field-serviceable flight instruments");scene.collection.children.link(group)
    mats=bpy.data.materials
    lip=mats["Binnacle | warm charcoal anodised aluminium"]
    base=mats["Binnacle | dark microporous hard anodise"]
    seal=mats["K01 optical bench | compressed silicone welt"]
    alloy=mats["Binnacle | bead-blasted cut aluminium"]
    liner=mats["K01 optical bench | crimped satin black retainer"]
    black=mats["Binnacle | recess velvet"]
    mark=mats["Binnacle | etched white infill"]
    nonconductive=bpy.data.materials.new("Line instruments | insulated smoke-grey cover edge")
    nonconductive.use_nodes=True;pn=next(n for n in nonconductive.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    pn.inputs["Base Color"].default_value=(.067,.134,.120,1);pn.inputs["Roughness"].default_value=.17
    pn.inputs["IOR"].default_value=1.51;pn.inputs["Coat Weight"].default_value=.55
    pn.inputs["Transmission Weight"].default_value=.62
    land=mats["K01 hand | blue-grey conversion coating"]
    scene["k01_display_service_trim"]=1.
    scene.id_properties_ui("k01_display_service_trim").update(min=.60,max=1.10,
              description="Maintenance luminance trim, 1 is nominal at shore power")
    for role,(xyz,w,h,W,H,yaw,rake,*_) in SCREENS.items():
        a,b=map(math.radians,(yaw,rake));C=Vector(xyz)
        U=Vector((-math.sin(a),-math.cos(a),0));V=Vector((math.cos(a)*math.sin(b),-math.sin(a)*math.sin(b),math.cos(b)));N=U.cross(V).normalized()
        tag="K01 "+role+" | ";prefix=role+" "
        def P(u,v,z):return C+u*U+v*V+z*N
        def row(dw,dh,r,z):return [P(x,y,z) for x,y in rounded(dw,dh,r)]
        def disk(u,v,r,z,radial=None):
            ts=[i*math.tau/64 for i in range(64)]
            return [P(u+r*(radial(t) if radial else 1)*math.cos(t),v+r*(radial(t) if radial else 1)*math.sin(t),z) for t in ts]
        old=bpy.data.objects[tag+"bevel, seal seat and inner return"]
        r=2.80 if role=="flight" else 2.15
        # Detachable pressure frame. The machined inner step sits under the
        # glass shoulder; its inner silicone lip compresses onto the bevel.
        sections=[(W-.30,H-.30,r-.15,-.83),(W-.03,H-.03,r,-.59),(W,H,r,-.24),
                  (W-.27,H-.27,r-.12,.10),(W-.64,H-.64,r-.27,.23),(W-1.22,H-1.22,r-.51,.28),
                  (w+2.20,h+2.20,1.52,.28),(w+1.83,h+1.83,1.35,.24),(w+1.31,h+1.31,1.08,.05),
                  (w+1.10,h+1.10,.94,-.09),(w+.66,h+.66,.84,-.18),(w+.45,h+.45,.77,-.48),
                  (w+.46,h+.46,.76,-.83)]
        frame=section(prefix+"machined pressure frame",[row(*s) for s in sections],
                      [base,lip,land,liner,seal],[0,0,1,1,2,1,2,1,3,0,0,0,0],group,closed=True,old=old)
        old_glass=bpy.data.objects[tag+"anti-reflective protective window"]
        cover,back,_=[s.material for s in old_glass.material_slots]
        tc=next(n for n in cover.node_tree.nodes if n.type=="VALTORGB")
        for e,v in zip(tc.color_ramp.elements,(.020,.085,.37,.81)):e.color=(v,v,v,1)
        gloss=next(n for n in cover.node_tree.nodes if n.type=="BSDF_GLOSSY")
        gloss.inputs["Color"].default_value=(.88,.956,1.,1)
        d=.30 if role=="flight" else .26
        gl=[(w+.42,h+.42,.79,-d-.07),(w+.52,h+.52,.81,-d-.01),(w+.57,h+.57,.82,-.145),
            (w+.47,h+.47,.78,-.073),(w+.23,h+.23,.69,-.016),(w+.04,h+.04,.64,-.01)]
        window=section(prefix+"radiused glazing",[row(*s) for s in gl],[back,nonconductive,cover],
                       [1,1,1,1,2],group,caps=True,old=old_glass)
        window["frontToRearCm"]=round(d+.06,3)
        # Remove the *old* lip with the wider AR cover. The underside mask is
        # retained with the original clear aperture and does not clip glyphs.
        compress=bpy.data.objects["Bonded optics | "+role+" rebate and floated glass seal"]
        gasket=[(w+1.32,h+1.32,1.09,-.19),(w+.98,h+.98,.93,-.045),
                (w+.84,h+.84,.87,.072),(w+.63,h+.63,.82,.08),(w+.38,h+.38,.75,.002),
                (w+.32,h+.32,.72,-.11),(w+.62,h+.62,.82,-.21)]
        section(prefix+"glazing lip",[row(*s) for s in gasket],[seal,liner],[1,0,0,0,0,0,0],group,closed=True,old=compress)
        screws=[o for o in scene.objects if o.name.startswith(tag+"captive bezel screw")]
        for o in screws:o.hide_render=True;o.hide_set(True)
        for sx in (-1,1):
            for sy in (-1,1):
                u=sx*(W/2-1.51);v=sy*(H/2-1.42)
                cut_round(frame,prefix+"tool",P(u,v,-.20),N,.545,1.7,group)
                # Recessed annular shoulder and shouldered screw body. A six-lobe
                # negative socket has a real floor, side wall and light-catching lip.
                profiles=[(.56,-.72),(.57,-.28),(.55,.255),(.60,.275),(.57,.325),
                          (.50,.325),(.46,.24),(.45,.1),(.405,.09),(.401,-.49)]
                section(prefix+"flush captive collar",[disk(u,v,r0,z) for r0,z in profiles],[base,liner],
                        [0,0,0,1,1,0,0,0,0,0],group,closed=True)
                rings=[disk(u,v,rad,z) for rad,z in ((.34,-.62),(.39,-.12),(.414,.04),(.405,.165),(.33,.205))]
                rings += [disk(u,v,.197,.205,lambda t:1+.185*math.cos(6*t)),
                          disk(u,v,.177,.16,lambda t:1+.185*math.cos(6*t)),
                          disk(u,v,.172,-.005,lambda t:1+.185*math.cos(6*t))]
                section(prefix+"captive lobed service head",rings,[liner,alloy,black],[0,0,0,1,1,1,2],group,caps=True)
        # Remove the four fixings, then lift the retainer by these shallow
        # spudger seats. Their floors slope away from the vulnerable glass;
        # the tool cannot enter the optical bond from the disassembly side.
        for x0 in ((-34,33) if role=="flight" else (2.4,)):
            y0=-h/2-1.70
            def hook(wid,ht,rd,z,dy=0):
                return [P(x0+x,y0+y+dy,z) for x,y in rounded(wid,ht,rd)]
            cutter=section(prefix+"lower release punch",[hook(5.15,.73,.34,z) for z in (-1.7,1.3)],[black],[0],group,caps=True)
            mod=frame.modifiers.new("Lower tool access","BOOLEAN");mod.operation="DIFFERENCE";mod.solver="EXACT";mod.object=cutter
            bpy.context.view_layer.objects.active=frame;bpy.ops.object.modifier_apply(modifier=mod.name)
            bpy.data.objects.remove(cutter,do_unlink=True)
            floor=[hook(5.18,.76,.35,-.70),hook(5.13,.72,.33,-.20),hook(4.83,.53,.25,-.09,-.04),
                   hook(4.60,.28,.13,-.09,-.16),hook(4.24,.10,.048,-.34,-.19)]
            section(prefix+"closed extraction rebate",floor,[black,liner,alloy],[0,0,1,2],group,caps=True)
        lcd=bpy.data.objects[tag+"LCD on recessed bonded layer"]
        polariser(lcd)
        shader=next(n for n in lcd.active_material.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        energy=shader.inputs["Emission Strength"]
        expr=next(f.driver.expression for f in lcd.active_material.node_tree.animation_data.drivers if f.data_path==energy.path_from_id("default_value"))
        add_property_driver(energy,"default_value","("+expr+")*trim","trim","k01_display_service_trim")
        area=bpy.data.objects["Optics | K01 "+role+" aperture"].data
        expr=next(f.driver.expression for f in area.animation_data.drivers if f.data_path=="energy")
        add_property_driver(area,"energy","("+expr+")*trim","trim","k01_display_service_trim")
    seat_cheek_fixings(group,base,alloy,black)
    service_trim(group,base,land,alloy,mark,black,seal)
    scene.update_tag();bpy.context.view_layer.update()
    return group


def seat_cheek_fixings(group,base,alloy,black):
    graph=bpy.context.evaluated_depsgraph_get()
    for obj in bpy.context.scene.objects:
        if obj.name.startswith(("K01 selector | shoulder anchor counterbore","K01 selector | cheek flush anchor")):
            obj.hide_render=True;obj.hide_set(True)
    for suffix,tag,points in (("","port",[(81.40,87.30),(82.30,123.40)]),
                              (".001","starboard",[(-85.,83.80),(-89.4,118.90)])):
        casting=bpy.data.objects["K01 selector | instrument cluster curved end casting"+suffix]
        def face(point):
            hit,p,n,_=casting.evaluated_get(graph).ray_cast(Vector((815,point.y,point.z)),Vector((1,0,0)))
            if not hit:raise ValueError("Fixing missed cheek casting "+tag)
            return p,(-n if n.x>0 else n)
        for y,z in points:
            center,n=face(Vector((815,y,z)))
            vert=Vector((0,0,1));vert=(vert-n*vert.dot(n)).normalized()
            across=vert.cross(n).normalized()
            vectors=[across*math.cos(i*math.tau/48)+vert*math.sin(i*math.tau/48) for i in range(48)]
            def surface_ring(rad,height):
                return [face(center+v*rad)[0]+n*height for v in vectors]
            collar=[surface_ring(rad,height) for rad,height in ((.648,-.10),(.655,.023),(.610,.085),(.485,.085),
                       (.458,.048),(.427,-.05),(.42,-.20))]
            cut_round(casting,tag+" cheek fastener counterbore",center,n,.487,1.8,group)
            section(tag+" cheek compression washer",collar,[base,alloy],[0,0,1,0,0,0,0],group,closed=True)
            def head(rad,height,lobes=0):
                return [center+n*height+v*rad*(1+lobes*math.cos(i*math.tau*6/48)) for i,v in enumerate(vectors)]
            rings=[head(rad,h,l) for rad,h,l in ((.28,-.73,0),(.34,-.12,0),(.424,-.07,0),(.418,.013,0),
                     (.365,.045,0),(.204,.045,.17),(.17,-.025,.17),(.17,-.19,.17))]
            section(tag+" cheek recessed shoulder fastener",rings,[base,alloy,black],[0,0,0,1,1,1,2],group,caps=True)


def service_trim(group,base,land,alloy,ink,black,rubber):
    # One service adjuster in the existing port cheek, reachable standing at
    # the display. It provides no new flight control or navigation mode.
    cheek=bpy.data.objects["K01 selector | instrument cluster curved end casting"]
    dg=bpy.context.evaluated_depsgraph_get()
    def front(y,z):
        hit,p,n,_=cheek.evaluated_get(dg).ray_cast(Vector((820,y,z)),Vector((1,0,0)))
        if not hit:raise ValueError("service trim outside casting")
        return p,n
    centre,normal=front(83.70,106.5)
    if normal.x>0:normal=-normal
    up=Vector((0,0,1));up=(up-normal*up.dot(normal)).normalized();right=up.cross(normal).normalized()
    def Q(u,v,z):return centre+right*u+up*v+normal*z
    def shell(u,v):return front(Q(u,v,0).y,Q(u,v,0).z)[0]
    ring=[(math.cos(i*math.tau/96),math.sin(i*math.tau/96)) for i in range(96)]
    circles=[]
    for rad,z in [(2.32,-.12),(2.34,.02),(2.21,.15),(1.91,.20),(1.83,.12),(1.72,.11),(1.62,.20),(1.48,.24),(1.39,.11),(1.34,-.3)]:
        circles.append([shell(rad*x,rad*y)+normal*z for x,y in ring])
    section("service trim mounting saddle",circles,[base,land,alloy,rubber],[0,0,1,1,1,0,2,1,3,0],group,closed=True)
    cut_round(cheek,"trim shaft through mounting",centre,normal,1.15,3.0,group)
    def roundrow(rad,z,flute=0):
        return [Q(rad*(1+flute*math.cos(i*math.tau*12/96))*x,rad*(1+flute*math.cos(i*math.tau*12/96))*y,z)
                for i,(x,y) in enumerate(ring)]
    body=section("service luminance trim", [roundrow(rad,z,fl) for rad,z,fl in
                ((.94,-1.4,0),(.94,.06,0),(1.23,.12,0),(1.33,.27,.035),(1.33,.85,.055),
                 (1.216,1.0,.019),(.99,1.055,0),(.914,.994,0),(.33,.988,0))],
                 [base,land,black],[0,0,1,0,0,0,1,0],group,caps=True)
    for obj in [body]:
        obj["purpose"]="Field luminance calibration. Front face, nominal at the upper tick."
    def bar(name,x0,y0,x1,y1,r,z,mat):
        side=Vector((-(y1-y0),x1-x0)).normalized()*r
        s=[(x0+side.x,y0+side.y),(x0-side.x,y0-side.y),(x1-side.x,y1-side.y),(x1+side.x,y1+side.y)]
        return section(name,[[Q(x,y,k) for x,y in s] for k in (z-.015,z+.005)],[mat],[0],group,caps=True)
    needle=bar("service trim recessed ivory pointer",0,.40,0,1.02,.074,.999,ink)
    # The knob turns around its true spindle; the five index marks stay on
    # the conformal mounting land. The mid/high mark denotes the 100% setting.
    orientation=Matrix((right,up,normal)).transposed().to_4x4();orientation.translation=centre
    empty=bpy.data.objects.new("Line instruments | trim spindle",None);group.objects.link(empty)
    empty.matrix_world=orientation;empty.empty_display_size=.2
    for ob in (body,needle):
        ob.parent=empty;ob.matrix_parent_inverse=orientation.inverted()
    for angle in (-56,-28,0,28,56):
        a=math.radians(angle)
        pts=[]
        for rad,off in ((1.89,-.038),(1.89,.038),(2.14,.038),(2.14,-.038)):
            u=rad*math.sin(a)+off*math.cos(a);v=rad*math.cos(a)-off*math.sin(a)
            pts.append(shell(u,v)+normal*.207)
        solid("service calibration index",pts,[(0,1,2,3)],[ink],[0],group)
    # The stamped sun identifies the maintenance luminance spindle in low light.
    def etch(u,v):
        return shell(u,v)+normal*.011
    glyph_rings=[[etch(r*math.cos(i*math.tau/40),3.24+r*math.sin(i*math.tau/40)) for i in range(40)]
                 for r in (.17,.26)]
    section("etched luminance symbol",glyph_rings,[ink],[0],group)
    for i in range(8):
        a=i*math.pi/4;c=math.cos(a);s=math.sin(a)
        pts=[etch(r*c-d*s,3.24+r*s+d*c) for r,d in ((.31,-.035),(.49,-.035),(.49,.035),(.31,.035))]
        solid("etched luminance ray",pts,[(0,1,2,3)],[ink],[0],group)
    # Preserve the installed spindle base orientation, and drive its local roll.
    rotor=bpy.data.objects.new("Line instruments | moving calibration shaft",None);group.objects.link(rotor)
    rotor.parent=empty;rotor.empty_display_size=.14
    for ob in (body,needle):ob.parent=rotor;ob.matrix_parent_inverse=orientation.inverted()
    fc=rotor.driver_add("rotation_euler",2);d=fc.driver;v=d.variables.new();v.name="cal"
    v.targets[0].id_type="SCENE";v.targets[0].id=bpy.context.scene;v.targets[0].data_path='["k01_display_service_trim"]'
    d.expression="(cal-1)*2.42"
