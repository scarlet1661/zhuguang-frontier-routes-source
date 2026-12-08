"""Bonded flight instrument glazing and the right-side selector reading lamp, in cm."""
import math

import bpy
from mathutils import Matrix, Vector
from k01_bridge_displays import SCREENS


def surface(name, color, roughness, metallic=0):
    mat=bpy.data.materials.new("K01 optical bench | "+name)
    mat.diffuse_color=(*color,1);mat.use_nodes=True
    p=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Roughness"].default_value=roughness
    p.inputs["Metallic"].default_value=metallic
    return mat,p


def coating(title,base,coarse):
    # Single polished soda-lime pane. The optical adhesive at its rear has
    # nearly the same IOR, so the rear surface gives no duplicate bright line.
    # Very small variation in the outer hardcoat is visible principally in
    # specular reflections, never painted into the display itself.
    mat=bpy.data.materials.new("K01 optical bench | "+title)
    mat.use_nodes=True;tree=mat.node_tree;n=tree.nodes;link=tree.links.new;n.clear()
    out=n.new("ShaderNodeOutputMaterial")
    gloss=n.new("ShaderNodeBsdfGlossy");gloss.inputs["Color"].default_value=(.95,.98,1.,1)
    transmit=n.new("ShaderNodeBsdfRefraction");transmit.inputs["IOR"].default_value=1.51
    transmit.inputs["Color"].default_value=(.99,.997,.995,1);transmit.inputs["Roughness"].default_value=.005
    glassf=n.new("ShaderNodeFresnel");glassf.inputs["IOR"].default_value=1.51
    response=n.new("ShaderNodeValToRGB");response.color_ramp.interpolation="EASE"
    stops=response.color_ramp.elements
    for p,v in ((.040,base),(.16,.10),(.48,.36),(1,.78)):
        node=stops[0] if p==.040 else stops[-1] if p==1 else stops.new(p)
        node.position=p;node.color=(v,v,v,1)
    link(glassf.outputs[0],response.inputs[0])
    tex=n.new("ShaderNodeTexCoord");noise=n.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=.105
    noise.inputs["Detail"].default_value=2.0;link(tex.outputs["Object"],noise.inputs["Vector"])
    spread=n.new("ShaderNodeMapRange");spread.inputs["To Min"].default_value=coarse*.62
    spread.inputs["To Max"].default_value=coarse*1.24;link(noise.outputs[0],spread.inputs[0]);link(spread.outputs[0],gloss.inputs["Roughness"])
    mix=n.new("ShaderNodeMixShader");link(response.outputs[0],mix.inputs[0]);link(transmit.outputs[0],mix.inputs[1]);link(gloss.outputs[0],mix.inputs[2])
    # Clear shadow sampling avoids dark caustic ghosts on the buried polariser.
    light_path=n.new("ShaderNodeLightPath");transparent=n.new("ShaderNodeBsdfTransparent")
    shadow=n.new("ShaderNodeMixShader");link(light_path.outputs["Is Shadow Ray"],shadow.inputs[0])
    link(mix.outputs[0],shadow.inputs[1]);link(transparent.outputs[0],shadow.inputs[2]);link(shadow.outputs[0],out.inputs["Surface"])
    return mat


def powered(socket,prop,scene,amount):
    f=socket.driver_add(prop).driver;v=f.variables.new();v.name="p"
    v.targets[0].id_type="SCENE";v.targets[0].id=scene;v.targets[0].data_path='["ground_power"]'
    f.expression=f"{amount}*p"


def link_berth_glass_to_real_reading_lens():
    # In the berth-monitor sightline the glazed headliner fitting at (621,
    # +134,241.5) is visible by reflection. Its co-located area sampler is
    # only needed to illuminate the room. Do not image it twice in this pane.
    lamp=bpy.data.objects["Liner | reading practical.002"]
    pane=bpy.data.objects["K01 berth | anti-reflective protective window"]
    destination="K01 berth glass | real headliner reflection"
    prior=lamp.light_linking.receiver_collection
    if prior and prior.name==destination:return
    group=prior.copy() if prior else bpy.data.collections.new(destination)
    group.name=destination
    if pane.name not in group.objects:group.objects.link(pane)
    group.collection_objects[group.objects.find(pane.name)].light_linking.link_state="EXCLUDE"
    lamp.light_linking.receiver_collection=group


def build():
    scene=bpy.context.scene
    group=bpy.data.collections.new("K01 laminated central instruments")
    scene.collection.children.link(group)
    edge,_=surface("polished smoky glass edges",(.073,.124,.129),.21,.32)
    frit,_=surface("fired black ceramic underprint",(.006,.010,.013),.37,.05)
    liner,_=surface("crimped satin black retainer",(.092,.111,.117),.36,.68)
    gasket,_=surface("compressed silicone welt",(.017,.022,.023),.58)
    hatch,_=surface("reading lamp bead blasted foot",(.102,.113,.114),.47,.53)
    dark,_=surface("reading lamp socket dark interior",(.018,.024,.026),.72)
    white,p=surface("recessed opal silicone light guide",(.53,.56,.50),.40)
    p.inputs["Emission Color"].default_value=(1,.815,.605,1)
    powered(p.inputs["Emission Strength"],"default_value",scene,1.65)

    def object_mesh(name,coords,faces,mats,ids=None):
        data=bpy.data.meshes.new(name);data.from_pydata(coords,[],faces);data.update()
        for material in mats:data.materials.append(material)
        if ids:
            for poly,idx in zip(data.polygons,ids):poly.material_index=idx
        ob=bpy.data.objects.new("Bonded optics | "+name,data);group.objects.link(ob)
        return ob

    for role,info in SCREENS.items():
        ctr,w,h,W,H,az,el,*_=info
        a,b=math.radians(az),math.radians(el);C=Vector(ctr)
        U=Vector((-math.sin(a),-math.cos(a),0));V=Vector((math.cos(a)*math.sin(b),-math.sin(a)*math.sin(b),math.cos(b)))
        N=U.cross(V).normalized()
        def P(u,v,n):return C+u*U+v*V+n*N
        def loop(width,height,r,z):
            pts=[]
            for sx,sy,phase in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
                for i in range(11):
                    theta=math.radians(phase+i*9)
                    pts.append(P(sx*(width/2-r)+r*math.cos(theta),sy*(height/2-r)+r*math.sin(theta),z))
            return pts
        def skin(name,rings,mats,ids,cap=False):
            size=len(rings[0]);faces=[];indices=[]
            for j in range(len(rings)-1):
                for i in range(size):
                    q=(i+1)%size
                    faces.append((j*size+i,j*size+q,(j+1)*size+q,(j+1)*size+i));indices.append(ids[j])
            if cap:
                faces += [tuple(reversed(range(size))),tuple(range((len(rings)-1)*size,len(rings)*size))]
                indices+=ids[-2:]
            return object_mesh(role+" "+name,sum(rings,[]),faces,mats,indices)
        original=bpy.data.objects["K01 "+role+" | anti-reflective protective window"]
        # A transmitter associated with the original surface still keeps its
        # valid output and transforms. Replace the mesh in place with 3-D glazing.
        # Original has no material thickness; its narrow black seal is reused.
        cover=coating(role+" exterior hardcoat",.038 if role=="flight" else .032,.053 if role=="flight" else .075)
        # Give the exit face genuine refraction and a matched, coated interior.
        rear=bpy.data.materials.new("K01 optical bench | "+role+" adhesive exit")
        rear.use_nodes=True;nd=rear.node_tree.nodes;ln=rear.node_tree.links.new;nd.clear()
        output=nd.new("ShaderNodeOutputMaterial");ref=nd.new("ShaderNodeBsdfRefraction");ref.inputs["IOR"].default_value=1.51
        ref.inputs["Roughness"].default_value=.001;ln(ref.outputs[0],output.inputs[0])
        d=.30 if role=="flight" else .26
        glass=skin("optical cover",[
             loop(w+.06,h+.06,.69,-d-.07),loop(w+.12,h+.12,.71,-d),
             loop(w+.12,h+.12,.71,-.115),loop(w-.06,h-.06,.66,-.043)],
             [cover,rear,edge],[2,2,2,1,0],True)
        original.data=glass.data;bpy.data.objects.remove(glass,do_unlink=True)
        original["coverThicknessCm"]=d+.027
        # Only the small machined edge at the buried mounting land is bright.
        skin("rebate and floated glass seal",[
             loop(w+.56,h+.56,.87,-.155),loop(w+.22,h+.22,.71,-.048),
             loop(w+.05,h+.05,.68,-.035),loop(w-.12,h-.12,.63,-.063),
             loop(w-.18,h-.18,.62,-.145)],[liner,gasket,edge],[0,0,1,1])
        skin("black mask on inside optical bond",[
             loop(w+.06,h+.06,.66,-d-.072),loop(w-1.03,h-.97,.98,-d-.072)],
             [frit],[0])
        lcd=bpy.data.objects["K01 "+role+" | LCD on recessed bonded layer"]
        inv=lcd.matrix_world.inverted().to_3x3()
        for vtx in lcd.data.vertices:vtx.co+=inv@(N*(-.19 if role=="flight" else -.155))
        lcd["polariserDistanceFromFrontCm"]=d+.14
        # Reuse original panel artwork and its power control. A broad, mildly
        # tinted, satin polariser remains visible when the backlight is off.
        pm=lcd.active_material;pn=next(n for n in pm.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        pn.inputs["Base Color"].default_value=(.014,.021,.023,1) if role=="flight" else (.017,.022,.021,1)
        pn.inputs["Roughness"].default_value=.42
        pn.inputs["Specular IOR Level"].default_value=.17
        # Exitance is sampled on the cabin side of the closed pane. Its area
        # proxy must never be sampled through the glass or reflected a second
        # time. The true luminous artwork remains visible through ray paths.
        proxy=bpy.data.objects["Optics | K01 "+role+" aperture"]
        xf=proxy.matrix_world.copy();xf.translation=C+N*.025;proxy.matrix_world=xf
        proxy.visible_transmission=False;proxy.visible_glossy=False
        proxy.data.transmission_factor=0;proxy.data.specular_factor=0
        receiver=bpy.data.collections.new("K01 local LCD exitance | "+role)
        for item in scene.objects:
            if item.type!="MESH":continue
            if item.name.startswith(("Bridge |","K01 selector |","K01 console |","K01 "+role+" | bevel,","K01 "+role+" | captive bezel",
                                     "Original footwell |","K01 working station |")):
                receiver.objects.link(item)
        if receiver.objects:proxy.light_linking.receiver_collection=receiver
        # Legacy range/gear annunciator emitters belonged to the removed
        # old cassette. Their indicator lenses are gone in this assembly.
        for ob in scene.objects:
            if ob.type=="LIGHT" and ob.name.startswith("Optics | annunciator "):
                ob.hide_render=True;ob.hide_set(True)
        if role!="berth":continue
        # A replaceable selector flood sits at the upper bezel, just inside
        # the instrument screws, and points down at the right-hand work surface.
        # The top lip and louvred return prevent direct glare at pilot height.
        vbase=h/2+1.12;ubase=-2
        def rect(width,height,depth,voffset,r=.14):
            edge_pts=[]
            for sx,sy,phase in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
                for i in range(6):
                    t=math.radians(phase+i*18)
                    edge_pts.append(P(ubase+sx*(width/2-r)+r*math.cos(t),vbase+voffset+sy*(height/2-r)+r*math.sin(t),depth))
            return edge_pts
        # Recessed mouth held by a slender casting with rounded returns.
        socket=skin("right hand selector light case",[
            rect(15.1,1.72,.05,0,.44),rect(15.05,1.7,.28,0,.42),rect(14.68,1.43,.88,.07,.35),
            rect(12.85,.72,.88,.005,.25),rect(12.62,.56,.46,-.055,.20)],
            [hatch,dark],[0,0,0,1])
        lens=rect(12.7,.6,.48,-.055,.19)
        emitting=object_mesh("selector lens",lens,[tuple(range(len(lens)))],[white])
        # An integral upper overhang screens the optical guide from the eye.
        path=[(.29,.78),(.74,.80),(.70,1.76),(.30,1.92),(-.14,1.84),(-.10,1.60),(.18,1.26),(.25,.89)]
        skin("upper light cutoff",[[P(ubase+u,vbase+vv,nn) for vv,nn in path] for u in (-6.68,6.68)],
             [hatch,dark],[0],True)
        source=P(ubase,vbase-.06,.54)
        goal=Vector((780,-44,100))
        # Lower half of the original instrument rails and the input pod
        # receive sampled light. Actual source mesh supplies pane reflections.
        direction=(goal-source).normalized()
        ld=bpy.data.lights.new("K01 selector reading lamp","AREA");ld.shape="RECTANGLE";ld.size=12.35;ld.size_y=.46
        ld.color=(1,.858,.699);ld.energy=7200;ld.use_custom_distance=True;ld.cutoff_distance=140
        ld.spread=math.radians(70);ld.specular_factor=.55
        lamp=bpy.data.objects.new(ld.name,ld);group.objects.link(lamp)
        yy=(-direction).cross(U).normalized();xx=yy.cross(-direction).normalized()
        transform=Matrix([xx,yy,-direction]).transposed().to_4x4();transform.translation=source
        lamp.matrix_world=transform;powered(ld,"energy",scene,7200)
        receivers=bpy.data.collections.new("K01 reading lamp | glazing exclusion")
        for ob in scene.objects:
            if ob==emitting or ob.name.startswith(("Transparency | front","Side transparency |",
                    "mfd-1-systems","mfd-2-nav")) or "anti-reflective protective window" in ob.name:
                receivers.objects.link(ob)
        for item in receivers.collection_objects:item.light_linking.link_state="EXCLUDE"
        lamp.light_linking.receiver_collection=receivers
        lamp["physicalApertureCM"]=list(source);lamp["beamTargetCM"]=list(goal)
    link_berth_glass_to_real_reading_lens()
    return group
