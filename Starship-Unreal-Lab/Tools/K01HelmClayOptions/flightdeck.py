"""Cockpit finish pass. All dimensions are in hull centimetres; glazing follows the stock mullions."""
from pathlib import Path
import sys, math, json, os
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

sys.path.insert(0,str(Path(__file__).parent))
from detail_measure import pieces, bounds, frame

scene=bpy.context.scene
root=Path(bpy.data.filepath).parent.parent
dest=root/"flightdeck-reviewed"
dest.mkdir(exist_ok=True)
objects=bpy.data.objects
pilot=objects["K01 normal seated view"]
overview=objects["Above and behind original seat"]
screen=objects["mfd-0-attitude"]
origin, axes=frame(screen)
def loc(u,v,n): return Vector(origin+np.array([u,v,n])@axes)
def collection(name):
    c=bpy.data.collections.new(name);scene.collection.children.link(c);return c
hardware=collection("Flight deck | built-in hardware")
glazing=collection("Flight deck | laminated transparencies")
stage=collection("Photographic stage | hangar shell and practicals")

def material(name,col,rough=.5,metal=0,grain=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True
    nt=m.node_tree;nt.nodes.clear();p=nt.nodes.new("ShaderNodeBsdfPrincipled")
    p.name="Surface";out=nt.nodes.new("ShaderNodeOutputMaterial");nt.links.new(p.outputs[0],out.inputs[0])
    p.inputs["Base Color"].default_value=(*col,1)
    p.inputs["Roughness"].default_value=rough;p.inputs["Metallic"].default_value=metal
    if grain:
        tex=nt.nodes.new("ShaderNodeTexCoord");noise=nt.nodes.new("ShaderNodeTexNoise")
        nt.links.new(tex.outputs["Object"],noise.inputs[0]);noise.inputs["Scale"].default_value=grain
        noise.inputs["Detail"].default_value=2.5
        bump=nt.nodes.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.22
        bump.inputs["Distance"].default_value=.018;nt.links.new(noise.outputs["Fac"],bump.inputs["Height"])
        nt.links.new(bump.outputs[0],p.inputs["Normal"])
    return m

carbon=material("Glare shield | embossed charcoal urethane",(.027,.033,.034),.82,grain=11)
alloy=material("Frame | anthracite anodised aluminium",(.071,.083,.084),.37,.68,4)
seal=material("Rebate | EPDM",(.014,.017,.018),.65,grain=17)
lip=material("Retainer | hard satin edge",(.17,.179,.173),.31,.72)
olive=material("Sidewall | desaturated enamel",(.139,.161,.151),.51,.24,5)
felt=material("Side lining | graphite felt",(.055,.064,.066),.92,grain=14)
threadmat=material("Shroud | charcoal thread",(.081,.089,.086),.89)
lightmat=material("Maintenance bay | frosted work light",(.82,.89,.9))
lightmat.node_tree.nodes["Surface"].inputs["Emission Color"].default_value=(.82,.9,1,1)
lightmat.node_tree.nodes["Surface"].inputs["Emission Strength"].default_value=3

def mesh(name,verts,faces,mat,c=hardware,bevel=0):
    m=bpy.data.meshes.new(name);m.from_pydata(verts,[],faces);m.materials.append(mat);m.update()
    o=objects.new(name,m);c.objects.link(o)
    if bevel:
        b=o.modifiers.new("Tool radius","BEVEL");b.width=bevel;b.segments=3
        b.harden_normals=True;o.modifiers.new("Panel normals","WEIGHTED_NORMAL")
    return o
def box(name,center,dims,mat,c=hardware,r=0,basis=None):
    u,v,n=[Vector(a) for a in (basis if basis is not None else np.eye(3))]
    pts=[Vector(center)+i*dims[0]*u/2+j*dims[1]*v/2+k*dims[2]*n/2
         for k in (-1,1) for j in (-1,1) for i in (-1,1)]
    return mesh(name,pts,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)],mat,c,r)
def rod(name,start,end,width,height,mat,c=hardware,r=.09):
    a,b=Vector(start),Vector(end);u=(b-a).normalized()
    v=Vector((0,1,0)) if abs(u.y)<.93 else Vector((1,0,0))
    v=(v-u*u.dot(v)).normalized();n=u.cross(v)
    return box(name,(a+b)/2,((a-b).length,width,height),mat,c,r,(u,v,n))
def profiled(name,sections,mat,c=hardware,bevel=0):
    rings=len(sections);k=len(sections[0]);faces=[]
    for j in range(rings-1):
        for i in range(k):faces.append((j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i))
    faces += [tuple(reversed(range(k))),tuple(range((rings-1)*k,rings*k))]
    return mesh(name,[pt for row in sections for pt in row],faces,mat,c,bevel)
def camera(name,point,target,fov):
    data=bpy.data.cameras.new(name);o=objects.new(name,data);scene.collection.objects.link(o)
    o.location=point;o.rotation_euler=(Vector(target)-Vector(point)).to_track_quat("-Z","Y").to_euler()
    data.sensor_fit="HORIZONTAL";data.angle=math.radians(fov);data.clip_end=6500;return o
for o in (pilot,overview):o.data.clip_end=6500
down=camera("Pilot | original eye looking down",pilot.location,(850,0,116),76)

# Physical non-interactive hangar stage. Doors, structural webs and lit reveals
# share one set for the unaltered and rebuilt cockpit in every camera.
door=material("Stage | shutter eggshell",(.25,.30,.31),.59,.28)
beam=material("Stage | rolled beam",(.075,.095,.104),.46,.44)
concrete=material("Stage | floor and wall",(.24,.245,.233),.82)
stripe=material("Stage | ochre floor paint",(.43,.263,.074),.56)
box("Apron beyond cabin",(2660,0,-194),(3300,5200,21),concrete,stage)
box("Hangar bulkhead",(3110,0,376),(41,5500,1250),concrete,stage)
for s in (-1,1):
    box("Inset sliding leaf",(3055,s*560,307),(46,1106,975),door,stage,5)
    for k in range(5):
        box("Leaf pressed field",(3028,s*560,-64+183*k),(13,1010,166),door,stage,5)
    for x in (1220,1980,2720):box("Floor alignment stripe",(x,s*450,-182),(660,10,1),stripe,stage)
for y in (-2300,-1880,-1450,-1160,1160,1450,1880,2300):
    box("Portal web",(2990,y,347),(71,23,1090),beam,stage,3)
    for dx in (-1,1):box("Portal flange",(2990+dx*34,y,347),(6,45,1090),beam,stage,1)
    box("Apron strip on portal",(2948,y,380),(4,12,510),lightmat,stage,2)
for z in (774,845):
    box("Roof sill extrusion",(2940,0,z),(110,5050,22),beam,stage,2)
for y in range(-2330,2420,260):
    rod("Roof truss diagonal",(2910,y,774),(2910,y+240,845),14,14,beam,stage)
box("Ceiling",(2100,0,1000),(3200,5400,55),concrete,stage)

def area(name,pt,to,energy,size,tint,shape="DISK"):
    d=bpy.data.lights.new(name,"AREA"); o=objects.new(name,d);stage.objects.link(o)
    o.location=pt;o.rotation_euler=(Vector(to)-Vector(pt)).to_track_quat("-Z","Y").to_euler()
    d.energy=energy;d.shape=shape;d.size=size;d.color=tint;return o
for o in list(scene.objects):
    if o.type=="LIGHT":o.data.energy*=.42 if "Port" in o.name else .22
area("Cool daylight | through upper port",(1160,265,540),(797,0,110),4350000,290,(.84,.91,1))
area("Apron | reflected concrete",(905,-154,203),(796,24,94),180000,152,(1,.85,.66))
area("Bay | side door",(1745,-710,750),(3027,0,230),110000000,870,(.94,.96,1))
world=next(n for n in scene.world.node_tree.nodes if n.type=="BACKGROUND")
world.inputs[0].default_value=(.45,.52,.59,1);world.inputs[1].default_value=.33
scene.render.film_transparent=False
mode=os.environ.get("K01_STAGE","build")
if mode=="baseline":
    scene.camera=overview
else:
    # Remove precisely the two overhanging rails. Keep the original cassette,
    # annunciators, service structure and instrument cutouts intact.
    panel=objects["flight-cassette"];cut=[]
    for p in pieces(panel):
        center,span=bounds(p,(origin,axes))
        if span[0]>190 and center[1]>38 and p.mat in ("cushion","panelGrey"):cut.extend(p.faces)
    assert len(cut)==1616,len(cut)
    bm=bmesh.new();bm.from_mesh(panel.data);bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.faces[i] for i in cut],context="FACES")
    bm.to_mesh(panel.data);bm.free();panel.data.update()
    # A convex sandwich with a turned-down padded front lip. Ends shrink
    # both in height and depth as they return round the trunnions.
    def brow(u):
        t=max(0,(abs(u)-63)/33);t=t*t*(3-2*t)
        return 45.25-6.8*t-.65*(u/96)**2,2.9-14*t
    sections=[]
    for u in np.linspace(-96,96,65):
        y,z=brow(u)
        sections.append([loc(u,y+a,z+b) for a,b in
                         [(-4.6,-30),(-4.6,-4),(-4.9,-1),(-4.35,.85),(-2.4,1.5),
                          (-1,1.24),(-.35,.37),(0,-2),(-.18,-6),(-2.4,-26),(-3.6,-30)]])
    coaming=profiled("Shroud | moulded crown with wraparound brow",sections,carbon,bevel=.16)
    for p in coaming.data.polygons[:-2]:p.use_smooth=True
    for sign in (-1,1):
        for u in np.arange(2,88,.95):
            a=sign*u;b=sign*(u+.58);y,z=brow(a);yy,zz=brow(b)
            rod("Shroud lockstitch",loc(a,y-4.15,z+1.02),loc(b,yy-4.15,zz+1.02),.059,.05,threadmat,r=0)
    # Demist outlet carriers are pierced through. The dark recess and angled
    # vanes sit below the lip, mounted aft of the resilient front brow.
    for s in (-1,1):
        vent=[]
        for u in np.linspace(15,59,2):
            y,z=brow(u);vent.append([loc(s*u,y-1.66,z-18),loc(s*u,y-.80,z-9.1),
                                     loc(s*u,y-.91,z-8.9),loc(s*u,y-1.80,z-18)])
        profiled("Demist | dark well",vent,seal)
        for x in (15,59):
            y,z=brow(x);rod("Outlet | end bridge",loc(s*x,y-.53,z-9),loc(s*x,y-1.42,z-18),.41,.38,alloy)
        for d in (9.1,18):
            y,z=brow(32);rod("Outlet | rolled lip",loc(s*15,y+.47-d*.105,z-d),loc(s*59,y+.47-d*.105,z-d),.28,.29,lip)
        for u in np.arange(16,59,2.1):
            y,z=brow(u);rod("Demist | fixed angled fin",loc(s*u,y-.67,z-9.3),loc(s*(u+.51),y-1.5,z-17.7),.32,.35,alloy,r=.06)

    # Front glass lies in the aircraft's existing sloping windshield plane.
    # Interior profiles and flush retainer heads share the two stock bar axes.
    glass=bpy.data.materials.new("Windscreen | AR-coated laminate");glass.use_nodes=True
    nt=glass.node_tree;nt.nodes.clear()
    tr=nt.nodes.new("ShaderNodeBsdfTransparent");gl=nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value=.045
    layer=nt.nodes.new("ShaderNodeLayerWeight")
    ramp=nt.nodes.new("ShaderNodeValToRGB");ramp.color_ramp.elements[0].color=(.048,.048,.048,1)
    ramp.color_ramp.elements[1].color=(.005,.005,.005,1)
    nt.links.new(layer.outputs["Facing"],ramp.inputs[0])
    mix=nt.nodes.new("ShaderNodeMixShader");output=nt.nodes.new("ShaderNodeOutputMaterial")
    for a,b in [(ramp.outputs[0],mix.inputs[0]),(tr.outputs[0],mix.inputs[1]),(gl.outputs[0],mix.inputs[2]),(mix.outputs[0],output.inputs[0])]:nt.links.new(a,b)
    mesh("Transparency | front laminated pane",[(797.8,-179,247.1),(797.8,180,247.1),
         (911,165,151.8),(911,-165,151.8)],[(0,1,2,3)],glass,glazing)
    for s in (-1,1):
        near_y,far_y=(-84.018,-75.658) if s<0 else (86.526,78.166)
        a,b=Vector((796.643,near_y,245.449)),Vector((909.482,far_y,149.970))
        u=(b-a).normalized();v=Vector((0,1,0));v=(v-u*u.dot(v)).normalized();n=u.cross(v)
        # The channel depth points into the cabin. Its centreline is the stock bar.
        prof=[(-2.1,0),(-2.08,-.8),(-1.72,-1.02),(-1.57,-1.80),
              (-1.23,-2.24),(1.23,-2.24),(1.57,-1.80),(1.72,-1.02),(2.08,-.8),(2.1,0)]
        def bow_face(pt,x,depth):
            # Carry the inner section down the certified seat sight rays from
            # the retained stock adhesive flange, even near the forward foot.
            flange=pt+Vector((0,x,0))
            return flange+(pilot.location-flange).normalized()*depth
        profiled("Windshield bow | stepped inner extrusion",[[bow_face(pt,x,-z) for x,z in prof] for pt in (a,b)],alloy,bevel=.065)
        for off in (-1.9,1.9):
            rod("Bow | compression seal",bow_face(a,off,.83),bow_face(b,off,.83),.22,.18,seal,r=.045)
        for k in np.linspace(.035,.97,8):
            pos=bow_face(a.lerp(b,float(k)),0,2.23)
            box("Retainer | flush head",pos,(.77,.77,.11),lip,r=.18,basis=(u,v,n))
            box("Retainer | drive",pos-n*.060,(.39,.085,.012),seal,basis=(u,v,n))
        sill=box("Lower sill | folded shoe",b-n*.65-u*1.7,(5.6,4.25,2.8),alloy,r=.35,basis=(u,v,n))
        # Fixed inner return under side console, with individually removable
        # insulation bays. The upper lip follows the working deck's sweep.
        sections=[]
        for x,y,z in ((665,157,103),(724,171,112),(790,184,121),(858,203,134),(905,204,139)):
            sections.append([(x,s*y,z),(x,s*(y+5),z+1),(x,s*(y+9),z-3),
                             (x,s*(y+9),33),(x,s*(y+2),33),(x,s*(y-2),z-6)])
        profiled("Side console | formed cabin return",sections,olive,bevel=.7)
        for x in (716,769,822):
            y=157+(x-665)*.235
            box("Sidewall | inset acoustic lining",(x,s*(y+1),77),(49,2.6,54),felt,r=1.5)
    # Compress reflective differences to physical scales. No painted-on dirt.
    for name in ("part_00063","part_00065","part_00066","part_00067","part_00068"):
        o=objects.get(name)
        if o and o.material_slots:o.material_slots[0].material=bpy.data.materials["E2 | woven palm rest"]
    off_mat=material("Instrument glazing | charcoal, anti-reflection coating",(.012,.023,.026),.18,.20)
    display_mats={}
    for name,kind in [("mfd-0-attitude","attitude"),("mfd-1-systems","systems"),("mfd-2-nav","nav")]:
        o=objects[name];im=bpy.data.images.load(str(root/"flightdeck"/(kind+".png")));im.pack()
        mat=material("Ground power | "+kind,(.035,.052,.056),.19,.17)
        nt=mat.node_tree;p=nt.nodes["Surface"];tex=nt.nodes.new("ShaderNodeTexImage");tex.image=im
        nt.links.new(tex.outputs[0],p.inputs["Emission Color"]);p.inputs["Emission Strength"].default_value=1.3
        ctr,ax=frame(o);pts=np.array([o.matrix_world@v.co for v in o.data.vertices]);uv=(pts-ctr)@ax[:2].T
        uv=(uv-uv.min(0))/np.ptp(uv,axis=0)
        layer=o.data.uv_layers.active or o.data.uv_layers.new(name="Display glass")
        for loop in o.data.loops:layer.data[loop.index].uv=uv[loop.vertex_index]
        o.material_slots[0].material=off_mat;display_mats[o]=mat

    from flightdeck_finish import finish
    lamps=finish(globals())
    from flightdeck_surfaces import apply_finishes
    apply_finishes(globals())
    scene["ground_power"]=1.
    scene.id_properties_ui("ground_power").update(min=0.,max=1.,description="Preview lighting of displays and active annunciators")
    for mat in [*display_mats.values(),*lamps]:
        strength=mat.node_tree.nodes["Surface"].inputs["Emission Strength"]
        driver=strength.driver_add("default_value").driver
        var=driver.variables.new();var.name="pwr";var.targets[0].id_type="SCENE"
        var.targets[0].id=scene;var.targets[0].data_path='["ground_power"]'
        driver.expression=("1.3" if mat in display_mats.values() else ".65")+"*pwr"

def render(stem,cam,pct=100,samples=32):
    selected=os.environ.get("K01_VIEWS","").split(",")
    if selected!=[""] and stem not in selected:return
    scene.camera=cam;scene.cycles.samples=samples;scene.cycles.use_denoising=True
    scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=pct
    scene.render.filepath=str(dest/(stem+".png"));bpy.ops.render.render(write_still=True)

if mode=="baseline":
    render("before-whole",overview);render("before-eye",pilot)
else:
    bpy.context.view_layer.update()
    visibility={}
    for o in display_mats:
        pts=[o.matrix_world@v.co for v in o.data.vertices]
        u,v=sorted([p-pts[0] for p in pts[1:]],key=lambda p:p.length)[:2];total=0
        for i in np.linspace(.03,.97,23):
            for j in np.linspace(.03,.97,13):
                ray=pts[0]+u*float(i)+v*float(j)-pilot.location
                hit=scene.ray_cast(bpy.context.evaluated_depsgraph_get(),pilot.location,ray.normalized(),distance=ray.length+.12)
                total+=int(hit[0] and hit[4]==o)
        visibility[o.name]=total
    (dest/"view-check.json").write_text(json.dumps(dict(clearSamplesOutOf299=visibility,eye=list(pilot.location),
        hfov=math.degrees(pilot.data.angle),render="Cycles; hangar lighting model; static displays",installed=False),indent=2))
    assert min(visibility.values())==299,visibility
    for o,mat in display_mats.items():o.material_slots[0].material=mat
    scene.camera=overview;scene.render.resolution_percentage=100;scene.cycles.samples=32
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest/"K01-E2-flightdeck.blend"),compress=True)
    deps=bpy.context.evaluated_depsgraph_get()
    power_check={}
    for state in (1,0,1):
        scene["ground_power"]=float(state);scene.update_tag();bpy.context.view_layer.update()
        power_check[str(state)]={}
        for ob,mat in display_mats.items():
            node=mat.evaluated_get(deps).node_tree.nodes["Surface"]
            level=round(node.inputs["Emission Strength"].default_value,3)
            power_check[str(state)][ob.name]=level
            assert level==1.3*state,(ob.name,state,level)
    (dest/"ground-power-check.json").write_text(json.dumps(power_check,indent=2))
    render("whole-live",overview);render("pilot-live",pilot);render("seated-look-down",down)
    scene["ground_power"]=0.;scene.update_tag();bpy.context.view_layer.update()
    render("whole-off",overview);render("pilot-off",pilot)
    scene["ground_power"]=1.;scene.update_tag();bpy.context.view_layer.update()
    render("port-work",objects["Port | entire working surface and wrist roll"])
    render("starboard-work",objects["Starboard | entire working surface and wrist roll"])
