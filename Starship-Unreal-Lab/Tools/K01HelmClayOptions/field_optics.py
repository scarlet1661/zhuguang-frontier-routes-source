"""K01 docked cockpit display graphics and laminated glazing. Blender entry point: build()."""
from pathlib import Path
from math import cos, sin, radians


OUTPUT = (Path(__file__).resolve().parents[2] / "Automation/Evidence/K01HelmClayOptions"
          / "field-finish/work-optics")
ROLES = ("attitude", "systems", "nav")


def draw_faces():
    from PIL import Image, ImageDraw, ImageFont

    OUTPUT.mkdir(parents=True, exist_ok=True)
    fonts = {}
    ivory, dim, green, amber, cyan = "#e2ede7", "#94a9ac", "#b2d5ae", "#e6bd79", "#91c6ce"
    line, dark = "#455b63", "#0b151b"
    for role in ROLES:
        w, h = (1536, 696) if role == "attitude" else (1120, 667)
        img = Image.new("RGB", (w, h), dark)
        dr = ImageDraw.Draw(img)

        def label(x, y, string, size=25, color=ivory, anchor="lm"):
            if size not in fonts:
                fonts[size] = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", size)
            dr.text((x, y), string, font=fonts[size], fill=color, anchor=anchor, stroke_width=0)

        def path(points, color=line, thick=3):
            dr.line(points, fill=color, width=thick, joint="curve")

        label(42, 43, {"attitude": "PFD", "systems": "ELEC", "nav": "NAV"}[role], 41)
        label(160, 45, {"attitude": "ATTITUDE", "systems": "GROUND POWER", "nav": "ROUTE"}[role], 27, cyan)
        label(w - 43, 42, "K-01", 28, dim, "rm")
        path((42, 73, w - 42, 73), line, 2)
        path((42, h - 70, w - 42, h - 70), line, 2)
        label(43, h - 40, "QIMING   /   BERTH 01", 26, dim)
        label(w - 44, h - 40, "EXT PWR", 25, green, "rm")
        if role == "attitude":
            cx, cy, radius = 764, 335, 205
            # The instrument carries its own horizon; the matte black surround is continuous.
            mask = Image.new("L", img.size)
            ImageDraw.Draw(mask).ellipse((cx-radius, cy-radius, cx+radius, cy+radius), fill=255)
            horizon = Image.new("RGB", img.size)
            hd = ImageDraw.Draw(horizon)
            for y in range(cy-radius, cy+radius+1):
                t = 1 - abs(y-cy)/radius
                c = ((33+int(t*18), 55+int(t*24), 70+int(t*25)) if y < cy
                     else (55+int(t*18), 47+int(t*12), 36+int(t*13)))
                hd.line((cx-radius, y, cx+radius, y), fill=c)
            img.paste(horizon, (0, 0), mask)
            dr.ellipse((cx-radius,cy-radius,cx+radius,cy+radius), outline="#66828a", width=3)
            path((cx-radius+2,cy,cx+radius-2,cy), ivory, 4)
            for k in (-3,-2,-1,1,2,3):
                y, span = cy-k*40, 48 if abs(k)%2 else 80
                path((cx-span,y,cx-13,y), ivory, 3); path((cx+13,y,cx+span,y), ivory, 3)
                if abs(k)==2: label(cx+span+12, y, f"{k*5:+}", 23)
            for a in (-60,-45,-30,-20,-10,0,10,20,30,45,60):
                q = radians(a)
                length = 16 if abs(a)%30==0 else 9
                path((cx+(radius+5)*sin(q),cy-(radius+5)*cos(q),
                      cx+(radius+5+length)*sin(q),cy-(radius+5+length)*cos(q)), ivory, 3)
            dr.polygon([(cx,cy-radius+1),(cx-9,cy-radius+14),(cx+9,cy-radius+14)], fill=amber)
            for s in (-1, 1):
                path([(cx+s*99,cy-1),(cx+s*26,cy-1),(cx+s*26,cy+14)], "#14232a", 13)
                path([(cx+s*99,cy-1),(cx+s*26,cy-1),(cx+s*26,cy+14)], amber, 7)
            dr.ellipse((cx-6,cy-6,cx+6,cy+6),fill=amber)
            for x,title,value,unit in [(95,"REL SPEED","000","m/s"),(1152,"BERTH DATUM","0.0","m")]:
                label(x,138,title,30,cyan); label(x,228,value,74);label(x+11,290,unit,26,dim)
                path((x+8,335,x+260,335), line, 2)
            for i in range(10):
                y=158+i*38
                for x,s in [(489,-1),(1038,1)]:
                    path((x,y,x+s*(35 if i%2==0 else 18),y), dim, 3)
            for x,s in [(488,-1),(1038,1)]:
                path((x,150,x,508), line, 3)
                dr.polygon([(x,cy),(x+s*13,cy-8),(x+s*13,cy+8)], fill=amber)
            label(cx,584,"HDG   090",42,ivory,"mm")
        elif role == "systems":
            label(63,118,"EXT",30,cyan)
            dr.rounded_rectangle((65,162,268,248), radius=6, outline=green,width=4)
            label(166,205,"ON",41,green,"mm")
            path([(269,205),(365,205),(365,291)],green,5)
            path([(365,205),(365,143),(460,143)],green,5)
            path([(365,291),(460,291)],green,5)
            dr.ellipse((358,198,372,212),fill=green)
            for y, name, value in [(143,"BUS A","28.2"),(291,"BUS B","28.1")]:
                path((465,y-24,465,y+24),ivory,6)
                label(491,y,name,34);label(965,y,value,60,green,"rm");label(985,y+5,"V",27,dim)
            path((62,362,w-62,362),line,2)
            for x,name,val,unit in [(67,"CABIN","101","kPa"),(625,"VENT","34","%")]:
                label(x,408,name,30,cyan);label(x,486,val,65);label(x+141,497,unit,27,dim)
                if name=="VENT":
                    for i in range(16):
                        dr.rectangle((x+i*25,548,x+i*25+16,558),fill=green if i<5 else line)
        else:
            # A route schematic, not a star catalogue or additional navigable waypoints.
            cx,cy=348,336
            for r in (88,165,214):
                dr.ellipse((cx-r,cy-r,cx+r,cy+r),outline="#37494f",width=2)
            for i in range(0,360,10):
                an=radians(i); a=202 if i%30==0 else 208
                path((cx+a*cos(an),cy+a*sin(an),cx+214*cos(an),cy+214*sin(an)),dim,2)
            path((cx-201,cy,cx+201,cy),"#34474d",2);path((cx,cy-198,cx,cy+198),"#34474d",2)
            home=(cx-100,cy+91);dest=(cx+107,cy-128)
            for i in range(12):
                ab=[]
                for t in (i/12,(i+.60)/12):
                    ab.append((home[0]+t*(dest[0]-home[0]),home[1]+t*(dest[1]-home[1])))
                path(ab,cyan,5)
            dr.ellipse((home[0]-12,home[1]-12,home[0]+12,home[1]+12), fill=dark,outline=green,width=5)
            x,y=dest;path([(x,y-12),(x+12,y),(x,y+12),(x-12,y),(x,y-12)],amber,5)
            label(647,176,"ORIGIN",25,dim);label(647,224,"QIMING",47)
            path((647,283,1025,283),line,2)
            label(647,337,"DEST",25,dim);label(647,384,"SHIJI",47)
            label(647,503,"STANDBY",32,amber)
        img.save(OUTPUT / (role+".png"), optimize=True)


def coated(name, transmission, reflectance, roughness):
    import bpy
    material=bpy.data.materials.new(name)
    material.use_nodes=True
    nodes=material.node_tree.nodes
    link=material.node_tree.links.new
    nodes.clear()
    out=nodes.new("ShaderNodeOutputMaterial")
    clear=nodes.new("ShaderNodeBsdfTransparent")
    clear.inputs[0].default_value=(*transmission,1)
    glossy=nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value=(.94,.98,1,1)
    glossy.inputs["Roughness"].default_value=roughness
    fresnel=nodes.new("ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value=1.48
    curve=nodes.new("ShaderNodeValToRGB")
    curve.color_ramp.interpolation="EASE"
    stops=curve.color_ramp.elements
    stops[0].position=.0375
    stops[0].color=(*([reflectance]*3),1)
    stops[1].color=(.79,.79,.79,1)
    for p,s in ((.12,.048),(.35,.20)):
        stops.new(p).color=(s,s,s,1)
    mix=nodes.new("ShaderNodeMixShader")
    link(fresnel.outputs[0],curve.inputs[0]);link(curve.outputs[0],mix.inputs[0])
    link(clear.outputs[0],mix.inputs[1]);link(glossy.outputs[0],mix.inputs[2])
    link(mix.outputs[0],out.inputs["Surface"])
    return material


def edge_mask(material, width, height, inset):
    """A ceramic opaque perimeter on the inside of the protective glass, measured in cm."""
    nodes=material.node_tree.nodes;link=material.node_tree.links.new
    output=next(n for n in nodes if n.type=="OUTPUT_MATERIAL")
    clear_surface=output.inputs["Surface"].links[0].from_socket
    uv=nodes.new("ShaderNodeTexCoord"); sep=nodes.new("ShaderNodeSeparateXYZ")
    link(uv.outputs["UV"],sep.inputs[0])

    def math_node(op,a,b):
        n=nodes.new("ShaderNodeMath");n.operation=op
        for i,v in enumerate((a,b)):
            if isinstance(v,(float,int)):n.inputs[i].default_value=v
            else:link(v,n.inputs[i])
        return n.outputs[0]

    dx=math_node("MULTIPLY",math_node("MINIMUM",sep.outputs["X"],math_node("SUBTRACT",1,sep.outputs["X"])),width)
    dy=math_node("MULTIPLY",math_node("MINIMUM",sep.outputs["Y"],math_node("SUBTRACT",1,sep.outputs["Y"])),height)
    mask=math_node("LESS_THAN",math_node("MINIMUM",dx,dy),inset)
    ink=nodes.new("ShaderNodeBsdfPrincipled")
    ink.inputs["Base Color"].default_value=(.007,.009,.010,1)
    ink.inputs["Roughness"].default_value=.30
    mixed=nodes.new("ShaderNodeMixShader")
    link(mask,mixed.inputs[0]);link(clear_surface,mixed.inputs[1]);link(ink.outputs[0],mixed.inputs[2])
    link(mixed.outputs[0],output.inputs["Surface"])


def glass_spacer(owner,center,right,up,normal,width,height,inset):
    """Four folded foil edges between the bonded cover and the active matrix."""
    import bpy
    material=bpy.data.materials.get("Optics | satin return beneath cover")
    if material is None:
        material=bpy.data.materials.new("Optics | satin return beneath cover");material.use_nodes=True
        p=next(n for n in material.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        p.inputs["Base Color"].default_value=(.137,.166,.174,1)
        p.inputs["Metallic"].default_value=.58;p.inputs["Roughness"].default_value=.34
    verts=[]
    for pad,z in ((inset-.045,-.018),(inset+.09,-.07),(inset+.28,-.225)):
        for a,b in ((-1,-1),(1,-1),(1,1),(-1,1)):
            verts.append(center+right*a*(width/2-pad)+up*b*(height/2-pad)+normal*z)
    faces=[(k+j,k+(j+1)%4,k+4+(j+1)%4,k+4+j) for k in (0,4) for j in range(4)]
    mesh=bpy.data.meshes.new(owner.name+" spacer");mesh.from_pydata(verts,[],faces);mesh.materials.append(material)
    obj=bpy.data.objects.new(owner.name+" | internal LCD spacer",mesh)
    owner.users_collection[0].objects.link(obj);obj.parent=owner;obj.matrix_parent_inverse=owner.matrix_world.inverted()


def local_emitter(owner,name,center,right,up,normal,width,height,energy,color,reach):
    """Sample local exitance at the actual powered aperture."""
    import bpy
    from mathutils import Matrix
    lamp=bpy.data.lights.new("Optics | "+name,"AREA")
    lamp.shape="RECTANGLE";lamp.size=width;lamp.size_y=height
    lamp.color=color;lamp.energy=energy;lamp.use_custom_distance=True;lamp.cutoff_distance=reach
    lamp.specular_factor=.34;lamp.transmission_factor=0;lamp.volume_factor=0
    obj=bpy.data.objects.new(lamp.name,lamp);owner.users_collection[0].objects.link(obj)
    xf=Matrix([right,up,-normal]).transposed().to_4x4()
    if xf.to_3x3().determinant()<0:
        xf=Matrix([-right,up,-normal]).transposed().to_4x4()
    xf.translation=center
    obj.parent=owner;obj.matrix_world=xf
    drive=lamp.driver_add("energy").driver
    v=drive.variables.new();v.name="power";v.targets[0].id_type="SCENE";v.targets[0].id=bpy.context.scene
    v.targets[0].data_path='["ground_power"]';drive.expression=f"{energy}*power"


def sample_receivers(scene):
    """Sample the bonded display stack locally; only the real screens reflect in the windshield."""
    import bpy
    group=bpy.data.collections.new("Optics | omit glazing from local sampling")
    excluded=[o for o in scene.objects if o.name.startswith(("Transparency | front","Side transparency |"))]
    for ob in excluded:
        group.objects.link(ob)
    for entry in group.collection_objects:
        entry.light_linking.link_state="EXCLUDE"
    return group


def build():
    import bpy
    from mathutils import Vector

    scene=bpy.context.scene;eye=bpy.data.objects["K01 normal seated view"].matrix_world.translation
    for i,role in enumerate(ROLES):
        nm="mfd-"+str(i)+"-"+role
        glass=bpy.data.objects[nm]
        coordinates=[glass.matrix_world@v.co for v in glass.data.vertices]
        center=sum(coordinates,Vector())/4
        normal=(coordinates[1]-coordinates[0]).cross(coordinates[2]-coordinates[0]).normalized()
        if normal.dot(eye-center)<0:
            normal.negate()
        panel=glass.copy();panel.data=glass.data.copy()
        panel.name="Optics | recessed active matrix | "+role
        glass.users_collection[0].objects.link(panel)
        inward=glass.matrix_world.inverted().to_3x3()@(-.27*normal)
        for vert in panel.data.vertices:vert.co+=inward
        glassmat=coated("Optics | cover laminate | "+role,(.984,.994,.995),.008,.099)
        edge_mask(glassmat,(coordinates[1]-coordinates[0]).length,(coordinates[3]-coordinates[0]).length,.55 if i==0 else .40)
        glass.material_slots[0].material=glassmat
        # The in-service monitors can be switched off without losing the protective surface.
        mod=panel.material_slots[0].material.copy();mod.name="Optics | addressable phosphor | "+role
        panel.material_slots[0].material=mod
        graph=mod.node_tree
        tex=next(n for n in graph.nodes if n.type=="TEX_IMAGE")
        tex.image=bpy.data.images.load(str(OUTPUT/(role+".png")));tex.image.pack()
        px=graph.nodes["Surface"]
        for sock in ("Base Color","Roughness","Metallic"):
            for l in list(px.inputs[sock].links):graph.links.remove(l)
        px.inputs["Base Color"].default_value=(.0028,.0038,.0042,1)
        px.inputs["Roughness"].default_value=.62;px.inputs["Metallic"].default_value=0
        px.inputs["Specular IOR Level"].default_value=.06
        strength=px.inputs["Emission Strength"];strength.driver_remove("default_value")
        d=strength.driver_add("default_value").driver
        v=d.variables.new();v.name="power";v.targets[0].id_type="SCENE";v.targets[0].id=scene
        v.targets[0].data_path='["ground_power"]';d.expression=("1.18","1.08","1.12")[i]+"*power"
        right=(coordinates[1]-coordinates[0]).normalized();up=(coordinates[3]-coordinates[0]).normalized()
        width=(coordinates[1]-coordinates[0]).length;height=(coordinates[3]-coordinates[0]).length
        glass_spacer(glass,center,right,up,normal,width,height,.55 if i==0 else .40)
        local_emitter(glass,"LCD exitance "+role,center-normal*.251,right,up,normal,width-2.2,height-2.2,
                      (18200,5300,4400)[i],((.66,.82,.90),(.69,.87,.75),(.65,.84,.89))[i],(66,50,50)[i])
        if i==0:
            panel_owner=bpy.data.objects["flight-cassette"]
            for idx,slot in enumerate(panel_owner.material_slots):
                if not slot.material.name.startswith("Ground state | backlit"):continue
                fs=[face for face in panel_owner.data.polygons if face.material_index==idx]
                if not fs:continue
                vs={v for face in fs for v in face.vertices}
                points=[panel_owner.matrix_world@panel_owner.data.vertices[v].co for v in vs]
                ctr=sum(points,Vector())/len(points)
                ctr+=normal*(max(normal.dot(p-ctr) for p in points)+.035)
                amber="amber" in slot.material.name
                local_emitter(panel_owner,"annunciator "+str(idx),ctr,right,up,normal,6.25,2.25,
                              60 if amber else 52,(1,.61,.23) if amber else (.41,.89,.63),13)
    winds=bpy.data.objects["Transparency | front laminated pane"]
    pane=coated("Optics | formed flightdeck laminate",(.982,.991,.995),.009,.033)
    for obj in (winds,*(o for o in scene.objects if o.name.startswith("Side transparency |"))):
        obj.material_slots[0].material=pane
        # Same optical profile across the three panes. A narrow embedded border terminates under the seal.
        uv=obj.data.uv_layers.active or obj.data.uv_layers.new(name="Laminate")
        for loop in obj.data.loops:uv.data[loop.index].uv=((0,0),(1,0),(1,1),(0,1))[loop.vertex_index]
    corner=[winds.matrix_world@v.co for v in winds.data.vertices]
    edge_mask(pane,(corner[1]-corner[0]).length,(corner[3]-corner[0]).length,.39)
    install_panel_wash(scene)


def install_panel_wash(scene):
    """An inset reading slit below each wing display brow reaches the switch shelf.

    The glass at the bottom of a side display sits below the top of the gauges.
    Horizontal emission there cannot wash the top of the controls. Place a real
    source in the existing *upper* return, at its measured 2.75-cm projection.
    """
    import bpy
    import numpy as np
    from mathutils import Vector
    from detail_measure import deck, frame
    housing=bpy.data.materials["E2 | black anodised alloy"]
    frost=bpy.data.materials.new("Optics | frosted panel-wash diffuser")
    frost.use_nodes=True
    node=next(n for n in frost.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    node.inputs["Base Color"].default_value=(.36,.45,.48,1)
    node.inputs["Roughness"].default_value=.67
    node.inputs["Emission Color"].default_value=(.60,.80,.96,1)
    def powered(driver,watts):
        v=driver.variables.new();v.name="power";v.targets[0].id_type="SCENE";v.targets[0].id=scene
        v.targets[0].data_path='["ground_power"]'
        driver.expression=f"{watts}*power"
    powered(node.inputs["Emission Strength"].driver_add("default_value").driver,.8)
    for side,name in ((-1,"mfd-1-systems"),(1,"mfd-2-nav")):
        panel=bpy.data.objects[name]
        center,ax=frame(panel);group=panel.users_collection[0]
        def at(x,y,z):return Vector(center+np.array((x,y,z))@ax)
        # Two recessed ends, a folded front cutoff and a narrow, canted lens.
        section=((20.56,1.48),(20.66,2.45),(20.53,2.90),(20.16,2.94),
                 (20.05,2.76),(20.17,2.61),(20.27,1.87),(20.32,1.47))
        vs=[at(x,y,z) for x in (-14.,14.) for y,z in section]
        n=len(section);fs=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        fs.extend((tuple(range(n-1,-1,-1)),tuple(range(n,n*2))))
        me=bpy.data.meshes.new("Folded brow channel")
        me.from_pydata(vs,[],fs);me.materials.append(housing);me.materials.append(frost)
        me.polygons[5].material_index=1;me.update()
        feature=bpy.data.objects.new("Brow | panel lamp under lip",me);group.objects.link(feature)
        origin=at(0,20.07,2.85)
        base,axes=deck(side)
        target=Vector(base+np.array((0,52,119.1))@axes)
        lamp=bpy.data.lights.new("Optics | hooded panel flood","AREA")
        lamp.shape="RECTANGLE";lamp.size=27.;lamp.size_y=.32;lamp.spread=1.38
        lamp.color=(.58,.80,.95);lamp.use_custom_distance=True;lamp.cutoff_distance=124
        lamp.specular_factor=.25
        ob=bpy.data.objects.new(lamp.name,lamp);group.objects.link(ob)
        ob.location=origin;ob.rotation_euler=(target-origin).to_track_quat("-Z","Y").to_euler()
        # These sister lights use the same optical isolation as the LCDs.
        proxy=bpy.data.objects["Optics | LCD exitance attitude"]
        ob.light_linking.receiver_collection=proxy.light_linking.receiver_collection
        powered(lamp.driver_add("energy").driver,12800)
    receivers=sample_receivers(scene)
    for ob in scene.objects:
        if ob.type=="LIGHT" and ob.name.startswith("Optics |"):
            ob.light_linking.receiver_collection=receivers


if __name__=="__main__":
    import sys
    if "--faces" in sys.argv:
        draw_faces()
    else:
        import bpy
        build()
        bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT/"optics.blend"),compress=True)
