"""K-01 clean, in-service cockpit finishes and motivated daylight/berth lighting.

Scene units are hull centimetres. No camera, colour transform or panel image
is changed. Wear is attached to ship structure and to the existing wing UVs.
"""
import bpy
import numpy as np
from mathutils import Vector
import math


DATUM = "K01 working finish | coating datum"
DAY = {
    "Cool daylight | through upper port": 3950000,
    "Apron | reflected concrete": 97000,
    "Bay | side door": 110000000,
    "Dock | broad doorway bounce": 2600000,
}
EVENING = {
    "Cool daylight | through upper port": 160000,
    "Apron | reflected concrete": 9000,
    "Bay | side door": 5400000,
    "Dock | broad doorway bounce": 115000,
}


def environmental_light(values, background):
    for name, energy in values.items():
        bpy.data.objects[name].data.energy = energy
    world = bpy.context.scene.world.node_tree
    node = next(n for n in world.nodes if n.type == "BACKGROUND")
    node.inputs["Strength"].default_value = background
    bpy.context.view_layer.update()


def set_hangar_evening():
    """Dim only the hangar and the light entering the windshield; keep shore power."""
    environmental_light(EVENING, .045)


class Coating:
    def __init__(self, material, datum):
        self.tree = material.node_tree
        self.surface = next(n for n in self.tree.nodes if n.type == "BSDF_PRINCIPLED")
        coord = self.node("ShaderNodeTexCoord", "Hull-fixed finishing coordinates")
        coord.object = datum
        self.pos = coord.outputs["Object"]

    def node(self, kind, name):
        node = self.tree.nodes.new(kind)
        node.label = name
        return node

    def link(self, output, input_socket):
        self.tree.links.new(output, input_socket)

    def set(self, socket, value):
        if hasattr(value, "is_output"):
            self.link(value, socket)
        else:
            socket.default_value = value

    def noise(self, frequency, detail, name, coords=None):
        node = self.node("ShaderNodeTexNoise", name)
        node.inputs["Scale"].default_value = frequency
        node.inputs["Detail"].default_value = detail
        self.link(self.pos if coords is None else coords, node.inputs["Vector"])
        return node.outputs["Fac"]

    def value(self, kind, a, b, name):
        n = self.node("ShaderNodeMath", name)
        n.operation = kind
        self.set(n.inputs[0], a)
        self.set(n.inputs[1], b)
        return n.outputs[0]

    def rescale(self, source, low, high, start, end, name):
        n = self.node("ShaderNodeMapRange", name)
        n.interpolation_type = "SMOOTHERSTEP"
        for key, val in (("Value", source), ("From Min", low), ("From Max", high),
                         ("To Min", start), ("To Max", end)):
            self.set(n.inputs[key], val)
        return n.outputs["Result"]

    def blend(self, mix, a, b, name):
        n = self.node("ShaderNodeMixRGB", name)
        for i, value in enumerate((mix, a, b)):
            if i and isinstance(value, (int, float)):
                value = (value,) * 3 + (1,)
            self.set(n.inputs[i], value)
        return n.outputs[0]

    def zone(self, center, radii):
        n = self.node("ShaderNodeVectorMath", "Handling area centre")
        n.operation = "SUBTRACT"
        self.link(self.pos, n.inputs[0])
        n.inputs[1].default_value = center
        q = self.node("ShaderNodeVectorMath", "Handling footprint radii in cm")
        q.operation = "DIVIDE"
        self.link(n.outputs["Vector"], q.inputs[0])
        q.inputs[1].default_value = radii
        v = self.node("ShaderNodeVectorMath", "Distance from contact")
        v.operation = "LENGTH"
        self.link(q.outputs["Vector"], v.inputs[0])
        return self.rescale(v.outputs["Value"], .12, 1, 1, 0, "Feathered run-out")

    def zones(self, footprints):
        masks = [self.zone(center, radii) for center, radii in footprints]
        mask = masks[0]
        for other in masks[1:]:
            mask = self.value("MAXIMUM", mask, other, "Combined contact")
        return mask

    def bump(self, height, distance, strength):
        bump = self.node("ShaderNodeBump", "Submillimetre surface relief")
        bump.inputs["Distance"].default_value = distance
        bump.inputs["Strength"].default_value = strength
        self.link(height, bump.inputs["Height"])
        self.link(bump.outputs[0], self.surface.inputs["Normal"])


def coating(material, datum, rgb, rough, touch, lip=(), grained=False):
    g = Coating(material, datum)
    p = g.surface
    # Painted aluminium is a dielectric. Only exposed lands receive a metal
    # response. Existing UV-mapped tool witness marks on the wing are kept.
    original_colour = p.inputs["Base Color"]
    metal = next((n for n in g.tree.nodes if n.type == "SEPARATE_COLOR"
                  and n.inputs[0].is_linked and n.inputs[0].links[0].from_node.type == "TEX_IMAGE"), None)
    p.inputs["Specular IOR Level"].default_value = .24 if grained else .37
    p.inputs["IOR"].default_value = 1.39 if grained else 1.47
    p.inputs["Sheen Weight"].default_value = .035 if grained else 0
    fine = g.noise(8.5 if grained else 13.0, 1.5, "Mould texture" if grained else "Coalesced baked paint")
    broad = g.noise(.21, 2.5, "Long-wavelength coating variation")
    base = g.blend(broad, (*[x*.79 for x in rgb], 1), (*[x*1.19 for x in rgb], 1), "Base film")
    r = g.rescale(fine, .20, .81, rough-.09, rough+.08, "Dry finish roughness")
    metallic = 0.
    mask = g.zones(touch) if touch else 0.
    if touch:
        pressure = g.blend(broad, .63, 1., "Unequal glove pressure")
        mask = g.value("MULTIPLY",mask,pressure,"Glove-to-surface transfer")
        base = g.blend(mask, base, (*[x*(.92 if grained else .68) for x in rgb],1), "Compressed or burnished film")
        r = g.blend(mask,r,rough*(.87 if grained else .52),"Rubbed contact")
    if grained:
        cells = g.node("ShaderNodeTexVoronoi","Shallow moulded grain valleys")
        cells.feature = "DISTANCE_TO_EDGE"
        cells.inputs["Scale"].default_value = 5.8
        g.link(g.pos,cells.inputs["Vector"])
        valleys = g.rescale(cells.outputs["Distance"],.008,.18,.0,.9,"Soft pore shoulders")
        grain = g.blend(.36,fine,valleys,"Pressed grain and microtexture")
        g.bump(grain,.034,.31)
    else:
        g.bump(fine,.016,.19)
    if lip:
        cut = g.zones(lip)
        cut = g.value("MULTIPLY",cut,g.rescale(g.noise(2.7,2,"Tiny finish breaks"),.38,.64,.12,1,"Intermittent contact"),"Lip contact")
        primer = g.rescale(cut,.17,.70,0,.86,"Exposed conversion primer")
        alloy = g.rescale(cut,.71,.95,0,.9,"High spot through primer")
        base = g.blend(primer,base,(.185,.157,.111,1),"Warm primer under topcoat")
        base = g.blend(alloy,base,(.31,.33,.32,1),"Burnished aluminium land")
        metallic = g.value("MULTIPLY",alloy,.91,"Only exposed substrate is metal")
        r = g.blend(primer,r,.37,"Exposed edge sheen")
    if metal:
        base = g.blend(metal.outputs[0],base,(.38,.392,.349,1),"Retain developed wing tool marks")
        metallic = g.blend(metal.outputs[0],metallic,.92,"Edge metal from developed wing UV")
        r = g.blend(metal.outputs[2],r,.31,"Developed panel hand contact")
    g.link(base,original_colour)
    g.link(r,p.inputs["Roughness"])
    metallic_input=p.inputs["Metallic"]
    if isinstance(metallic,(int,float)):
        for link in list(metallic_input.links):
            g.tree.links.remove(link)
    g.set(metallic_input,metallic)


def selector_skin(datum):
    """Unwrapped service witness on the actual pressed removable cover.

    Red follows primer breaches, green worn topcoat and blue the few crests
    through to metal. These marks follow actual fasteners and the rolled lips.
    """
    width,height=1000,640
    y,x=np.mgrid[:height,:width]
    x=767.5+(x+.5)*23/width
    y=-7.5+(y+.5)*15/height
    noise=np.random.default_rng(1984).random(x.shape)
    primer=np.zeros(x.shape); bare=np.zeros_like(primer)
    def ellipse(cx,cy,rx,ry):
        return np.exp(-2*((x-cx)**2/rx**2+(y-cy)**2/ry**2))
    rub=.43*ellipse(775.9,.35,3.5,1.6)+.51*ellipse(785.4,-3.1,2.2,1.8)
    for cx,cy,angle,sweep in [(769.15,-5.6,1.65,.99),(769.15,5.6,-.54,.61),(788.8,-5.6,-2.35,.82),(788.8,5.6,2.30,1.22)]:
        dx,dy=x-cx,y-cy
        a=np.arctan2(dy,dx)
        delta=np.arctan2(np.sin(a-angle),np.cos(a-angle))
        radius=np.hypot(dx,dy)
        arc=np.exp(-((radius-(.439+.018*np.sin(4*a)))/.037)**2-(delta/sweep)**4)
        primer=np.maximum(primer,.88*arc*(.68+.32*noise))
        bare=np.maximum(bare,.48*arc*np.maximum(0,np.sin(7*a-.3)))
        rub+=.29*np.exp(-((radius-.55)/.22)**2-(delta/(sweep+.15))**4)
    # The top crest of each pressed guard takes routine wrist and glove contact.
    for cy,cx,amplitude,run in [(6.35,780.7,.83,4.2),(-6.35,782.4,.63,3.4)]:
        apex=.031*np.sin(x*3.6+.6)+.020*np.sin(x*11.5+2.)
        mark=np.exp(-((y-cy-apex)/.052)**2-((x-cx)/run)**4)
        broken=np.clip(.32+.57*np.cos(2.3*x+cy)+.35*np.sin(5.7*x),0,1)
        primer=np.maximum(primer,amplitude*mark*(.35+.65*broken))
        bare=np.maximum(bare,.68*mark*broken*noise)
        rub+=.91*np.exp(-((y-cy)/.26)**2-((x-cx)/(run+.65))**4)
    # A few short interruptions at the thumbwheel cut-out. The printed legends
    # outside the hand path retain their original clean surface.
    for cx,cy,dx,dy in [(774.02,1.65,.77,.055),(781.97,1.97,.35,.055),(784.76,-5.36,.41,.035)]:
        arc=ellipse(cx,cy,dx,dy)
        primer=np.maximum(primer,.54*arc*(.42+.58*noise))
    rgba=np.stack((primer,np.clip(rub,0,1),bare,np.ones_like(primer)),axis=2)
    image=bpy.data.images.new("K01 works | developed selector handling",width,height,alpha=False,is_data=True)
    image.colorspace_settings.name="Non-Color"
    image.pixels.foreach_set(rgba.astype(np.float32).ravel())
    image.pack()
    mat=bpy.data.materials["K01 hand | fine-grain cabinet enamel"]
    uvname="K01 service cover | developed witness"
    for o in bpy.context.scene.objects:
        if o.type!="MESH" or mat.name not in o.data.materials:continue
        uv=o.data.uv_layers.new(name=uvname)
        for loop in o.data.loops:
            p=o.matrix_world@o.data.vertices[loop.vertex_index].co
            uv.data[loop.index].uv=((p.x-767.5)/23,(p.y+41.5+.137*(p.x-772)+7.5)/15)
    g=Coating(mat,datum)
    uv=g.node("ShaderNodeUVMap","Shipyard developed sheet")
    uv.uv_map=uvname
    tex=g.node("ShaderNodeTexImage","Physical wear recorded on the removable skin")
    tex.image=image;tex.extension="CLIP"
    g.link(uv.outputs["UV"],tex.inputs["Vector"])
    channels=g.node("ShaderNodeSeparateColor","Primer / polished coating / exposed metal")
    g.link(tex.outputs[0],channels.inputs[0])
    p=g.surface
    colour=p.inputs["Base Color"].links[0].from_socket
    rough=p.inputs["Roughness"].links[0].from_socket
    colour=g.blend(channels.outputs[0],colour,(.235,.194,.128,1),"Conversion primer at tool run-out")
    colour=g.blend(channels.outputs[2],colour,(.39,.4,.37,1),"Small bare high points")
    g.link(colour,p.inputs["Base Color"])
    r=g.blend(channels.outputs[1],rough,.28,"Changes to sheen under the glove")
    g.link(g.blend(channels.outputs[2],r,.31,"Bare cut sheen"),p.inputs["Roughness"])
    g.link(channels.outputs[2],p.inputs["Metallic"])


def illuminate_wing_trays():
    """Front reading strips carry actual directional reflector distributions."""
    for lamp in bpy.context.scene.objects:
        if lamp.type!="LIGHT" or not lamp.name.startswith("Liner | reading practical") or lamp.location.x<650:
            continue
        side=1 if lamp.location.y>0 else -1
        target=Vector((849,side*85,111))
        # Preserve the full width of the physical, fore-and-aft diffuser. A
        # rotation only tracking -Z would rotate the 36cm emitter across it.
        axis=(lamp.location-target).normalized()
        long=Vector((1,0,0));long=(long-axis*long.dot(axis)).normalized()
        from mathutils import Matrix
        matrix=Matrix((long,axis.cross(long),axis)).transposed().to_4x4()
        matrix.translation=lamp.location
        lamp.matrix_world=matrix
        lamp.data.energy=188000
        lamp.data.spread=math.radians(108)
        lamp["aimPointHullCm"]=list(target)
        # Actual physical emitting panes remain in the windscreen reflections.
        receiver=bpy.data.collections.get("K01 working lights | only physical emitters reflected")
        if not receiver:
            receiver=bpy.data.collections.new("K01 working lights | only physical emitters reflected")
            for ob in bpy.context.scene.objects:
                if (ob.name.startswith(("Transparency | front","Side transparency |"))
                    or "anti-reflective protective window" in ob.name):
                    receiver.objects.link(ob)
            for item in receiver.collection_objects:item.light_linking.link_state="EXCLUDE"
        lamp.light_linking.receiver_collection=receiver
    tint=bpy.data.materials.get("K01 working finish | console reading lens")
    if tint:
        p=next(n for n in tint.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        p.inputs["Emission Strength"].default_value=2.5*188000/104000
    group=bpy.data.collections.get("K01 | instrument and pressure-shell junctions")
    if not group:return
    targets=[o for o in bpy.context.scene.objects if o.type=="LIGHT"
             and o.name.startswith(("Optics | hooded panel flood","Optics | LCD exitance systems","Optics | LCD exitance nav","Optics | K01 flight aperture"))]
    for lamp in targets:
        receivers=lamp.light_linking.receiver_collection
        for ob in group.objects:
            if ob.type not in ("MESH","CURVE") or ob.name in receivers.objects:continue
            if ob.name.startswith("Instrument joint | removable demist shelf"):continue
            receivers.objects.link(ob)
    coating_mat=bpy.data.materials["Instrument joint | satin olive chromate internal pressing"]
    p=next(n for n in coating_mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value=(.278,.290,.216,1)
    p.inputs["Metallic"].default_value=.35
    rubber=bpy.data.materials["Instrument joint | extruded EPDM"]
    grommet=next(n for n in rubber.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    grommet.inputs["Roughness"].default_value=.46
    # The shielded data lead has an abrasion sleeve. Both plug boots and the
    # two ordinary insulated leads retain their vulcanised rubber material.
    sleeve=bpy.data.materials.get("K01 working finish | waxed braid over screened lead")
    if not sleeve:
        sleeve=rubber.copy();sleeve.name="K01 working finish | waxed braid over screened lead"
        graph=Coating(sleeve,bpy.data.objects[DATUM]);p=graph.surface
        grain=graph.noise(15.2,1.25,"Woven filaments, submillimetre")
        color=graph.blend(grain,(.051,.061,.056,1),(.089,.100,.085,1),"Olive graphite fibre")
        graph.link(color,p.inputs["Base Color"])
        graph.link(graph.rescale(grain,.18,.83,.37,.62,"Satin fibre sheen"),p.inputs["Roughness"])
        p.inputs["Sheen Weight"].default_value=.24
        p.inputs["Sheen Roughness"].default_value=.56
        graph.bump(grain,.023,.23)
    for ob in group.objects:
        if "shielded data service loop" in ob.name:
            ob.data.materials[0]=sleeve
    bpy.context.view_layer.update()


def build():
    if bpy.data.objects.get(DATUM):
        raise RuntimeError("Working finish already installed in this assembly")
    mesh_anchor = bpy.data.objects["Reference rack, pedal shaft and side stations"]
    datum = bpy.data.objects.new(DATUM,None)
    bpy.context.scene.collection.objects.link(datum)
    datum.parent=mesh_anchor
    datum.matrix_parent_inverse=mesh_anchor.matrix_world.inverted()
    datum.empty_display_size=1
    m = bpy.data.materials
    coating(m["Binnacle | deep green-grey grained glare skin"],datum,(.036,.050,.045),.76,
            [((868.6,48,141),(1.9,11,2.6)),((867.1,-62,129),(1.9,5,2.5))],grained=True)
    coating(m["Binnacle | charcoal short-pile glare shelf"],datum,(.017,.023,.022),.87,[],grained=True)
    coating(m["Binnacle | black elastomer welt"],datum,(.018,.024,.022),.65,
            [((868,51,140),(4,14,3)),((866,-49,129),(5,10,4))],grained=True)
    for sign, side in [(1,"-1"),(-1,"1")]:
        coating(m["Field | pore-finished service console "+side],datum,(.080,.112,.100),.57,
                [((751,sign*81,119),(14,7,3)),((773,sign*89,119),(11,4.5,2.2))],
                [((762.5,sign*78.7,119),(3.2,.63,.43))])
    coating(m["Deck finish | grey-green baked enamel, service polish"],datum,(.104,.138,.119),.59,
            [((766,105,118),(11.5,5,2)),((769,-100,118.5),(10,6,2.2)),
             ((797,-113,116.8),(6.8,5.5,2.3))],
            [((769.2,-99.0,118.6),(2.6,.6,.3)),((749,105,118.2),(2.4,.45,.35))])
    coating(m["K01 hand | fine-grain cabinet enamel"],datum,(.101,.130,.119),.54,
            [((781,-40.6,105),(8,5,2)),((788,-47,106),(3.9,4.6,2))])
    selector_skin(datum)
    coating(m["K01 selector | ceramic grey baked enamel"],datum,(.137,.155,.139),.51,
            [((859,80,99),(4,4,9)),((854,-81,94),(4,5,6))])
    coating(m["K01 selector | satin petrol grey powdercoat"],datum,(.066,.093,.091),.56,
            [((798,-45,101),(8,6,2))])
    # Unmounted portrait fills above the pilot used to put an unrelated
    # highlight on the binnacle. Light now comes from the door and visible lenses.
    for name in ("Diffuse face illumination","Axial rim","Port roof softbox",
                 "Starboard fill","Reflected sill light"):
        bpy.data.objects[name].data.energy = 0
    headliner=m["Cabin | warm diffusing glass"]
    lens_tints={}
    for ob in bpy.context.scene.objects:
        if ob.type == "LIGHT" and ob.name.startswith("Liner | reading practical"):
            # Rear pair remains for the aisle, forward pair for lap/checklist.
            ob.data.energy=38000 if ob.location.x < 650 else 74000
        if ob.type == "MESH" and ob.name.startswith("Headliner | frosted lens"):
            x=ob.matrix_world@ob.data.vertices[0].co
            front=x.x>650
            if front not in lens_tints:
                tint=headliner.copy()
                tint.name="K01 working finish | "+("console reading lens" if front else "aisle reading lens")
                bsdf=next(n for n in tint.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
                bsdf.inputs["Emission Strength"].default_value=2.5*(74000 if front else 38000)/104000
                lens_tints[front]=tint
            ob.data.materials[0]=lens_tints[front]
    lamp=bpy.data.objects["K01 selector reading lamp"].data
    next(f for f in lamp.animation_data.drivers if f.data_path=="energy").driver.expression="13800*p"
    emitter=bpy.data.objects["K01 production glass | selector lens"] if "K01 production glass | selector lens" in bpy.data.objects else next(
        o for o in bpy.context.scene.objects if o.type=="MESH" and o.name.endswith("| selector lens"))
    lens_tree=emitter.data.materials[0].node_tree
    next(f for f in lens_tree.animation_data.drivers if "Emission Strength" in f.data_path or "default_value" in f.data_path).driver.expression="3.16*p"
    illuminate_wing_trays()
    environmental_light(DAY, .29)
