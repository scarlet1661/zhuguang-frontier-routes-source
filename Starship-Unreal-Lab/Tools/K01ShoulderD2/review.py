"""Offline, multi-angle review of the exported D2 FBX in Kestrel coordinates."""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


ROOT = Path(__file__).resolve().parent
LAB = ROOT.parents[1]
OUT = LAB / "Automation/Evidence/K01ShoulderD2"
SRC = Path(sys.argv[sys.argv.index("--")+1]) if "--" in sys.argv else ROOT / "geometry/fbx/part_02479.fbx"
CLAY_ONLY = "--clay-dir" in sys.argv
if CLAY_ONLY:
    OUT = Path(sys.argv[sys.argv.index("--clay-dir")+1]).resolve()
sys.path.insert(0, str(LAB / "Tools/K01FacetedShell828"))
from review_model import load, tri_data, fbx


def material(name, color, rough, metallic=0, maps=None):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    tree=m.node_tree
    surface=tree.nodes.get("Principled BSDF")
    surface.inputs["Base Color"].default_value=(*color,1)
    surface.inputs["Roughness"].default_value=rough
    surface.inputs["Metallic"].default_value=metallic
    if maps:
        stock = maps=="Port"
        for suffix in (("BC","ORM") if stock else ("BC","ORM","N")):
            t=tree.nodes.new("ShaderNodeTexImage")
            if stock:
                path=LAB.parent/"Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-port-section-p0/textures"/f"T_K01Port_{suffix}.png"
            else:
                path=ROOT/f"textures/T_K01_D2_{maps}_{suffix}.png"
            t.image=bpy.data.images.load(str(path))
            if suffix=="BC":
                tree.links.new(t.outputs["Color"],surface.inputs["Base Color"])
            elif suffix=="ORM":
                t.image.colorspace_settings.name="Non-Color"
                separate=tree.nodes.new("ShaderNodeSeparateColor")
                tree.links.new(t.outputs["Color"],separate.inputs[0])
                tree.links.new(separate.outputs["Green"],surface.inputs["Roughness"])
                tree.links.new(separate.outputs["Blue"],surface.inputs["Metallic"])
            else:
                t.image.colorspace_settings.name="Non-Color"
                split=tree.nodes.new("ShaderNodeSeparateColor")
                pack=tree.nodes.new("ShaderNodeCombineColor")
                flip=tree.nodes.new("ShaderNodeMath");flip.operation="SUBTRACT"
                flip.inputs[0].default_value=1
                tree.links.new(t.outputs["Color"],split.inputs[0])
                tree.links.new(split.outputs["Green"],flip.inputs[1])
                tree.links.new(flip.outputs[0],pack.inputs["Green"])
                for component in ("Red","Blue"):
                    tree.links.new(split.outputs[component],pack.inputs[component])
                bump=tree.nodes.new("ShaderNodeNormalMap")
                tree.links.new(pack.outputs[0],bump.inputs["Color"])
                tree.links.new(bump.outputs["Normal"],surface.inputs["Normal"])
    return m


def add_object(name,part,origin,mask):
    vertices, corners=tri_data(part)
    slots=np.repeat(part["mat"],part["sizes"]-2)
    corners=corners[mask]
    if not len(corners):
        return None
    mesh=bpy.data.meshes.new(name)
    positions=part["V"]+origin*np.array([.01,-.01,.01])
    mesh.from_pydata(positions.tolist(),[],vertices[mask].tolist())
    mesh.update()
    for s in part["slots"]:
        use_stock=name in ("part_02479","part_02488") and s in ("mat_0237","mat_0239")
        mesh.materials.append(old_paint if use_stock else mats.get(s,white))
    mesh.polygons.foreach_set("material_index",slots[mask].astype(np.int32))
    mesh.polygons.foreach_set("use_smooth",np.ones(len(corners),bool))
    if part["N"] is not None:
        mesh.normals_split_custom_set(part["N"][corners].reshape(-1,3).tolist())
    uv=mesh.uv_layers.new(name="UV0")
    original=next(iter(part["UV"].values()))
    uv.data.foreach_set("uv",np.ascontiguousarray(original[corners].reshape(-1),dtype="float32"))
    ob=bpy.data.objects.new(name,mesh);scene.collection.objects.link(ob)
    return ob


def shoot(label, aim, direction, width, isolated=False, fit=None):
    for ob in context:
        ob.hide_render=isolated
    if fit is not None:
        rotation=(-Vector(direction)).to_track_quat("-Z","Y")
        horizontal=np.asarray(rotation@Vector((1,0,0)));vertical=np.asarray(rotation@Vector((0,1,0)))
        dx=(fit-np.asarray(aim))@horizontal;dy=(fit-np.asarray(aim))@vertical
        aim+=Vector(horizontal*(dx.min()+dx.max())*.5+vertical*(dy.min()+dy.max())*.5)
        width=max(np.ptp(dx),np.ptp(dy)*960/660)*1.13
    for lamp,v in lights:
        lamp.location=aim+v
        lamp.rotation_euler=(aim-lamp.location).to_track_quat("-Z","Y").to_euler()
    camera.location=aim+Vector(direction).normalized()*20
    camera.rotation_euler=(aim-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.ortho_scale=width
    scene.render.filepath=str(OUT/(label+".png"))
    bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    sys.argv.append("--stern-r1")
    rows,parts,*_=load()
    board=fbx.batch_models(SRC,{"part_02479"})["part_02479"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU";scene.cycles.samples=20;scene.cycles.use_denoising=True
    scene.render.resolution_x=960;scene.render.resolution_y=660
    scene.render.resolution_percentage=100
    world=bpy.data.worlds.new("Studio")
    world.use_nodes=True;scene.world=world
    world.node_tree.nodes["Background"].inputs[0].default_value=(.18,.20,.22,1)
    world.node_tree.nodes["Background"].inputs[1].default_value=.72
    white=material("Surrounding painted shoulders",(.29,.33,.32),.50)
    dark=material("Structural section",(.065,.080,.085),.65)
    metal=material("Exhaust",(.21,.22,.22),.36,.90)
    grey=material("Clay",(.29,.31,.32),.49)
    old_paint=material("Existing K01 shoulder paint",(.188,.242,.220),.57,maps="Port")
    mats={"K01_D2_Cheek":material("Corner shoe",(.19,.24,.22),.57,maps="Cheek"),
          "K01_D2_Liner":material("Turned liner",(.33,.36,.39),.35,1,maps="Liner"),
          "mat_0237":dark,"mat_0239":white,"mat_0240":metal,"mat_0238":metal,"mat_0243":dark}
    context=[]
    for key in ["part_02476","part_02484","part_02488","part_02512","part_02479"]:
        p=board if key=="part_02479" else parts[key]
        slots=np.repeat(p["mat"],p["sizes"]-2)
        changed=np.array([p["slots"][n].startswith("K01_D2_") for n in slots])
        origin=np.array(rows[key]["origin"])
        if (~changed).any():
            context.append(add_object(key,p,origin,~changed))
        if changed.any():
            add_object(key+"-D2",p,origin,changed)
    camera=bpy.data.objects.new("Design camera",bpy.data.cameras.new("Camera"))
    camera.data.type="ORTHO";scene.collection.objects.link(camera);scene.camera=camera
    lights=[]
    for loc,power,size in [((-4,-5,7),760,5),((1,-2,7),430,2.5),((-5,4,3),560,4)]:
        light=bpy.data.lights.new("Review softbox","AREA")
        light.energy=power;light.shape="DISK";light.size=size
        ob=bpy.data.objects.new("Softbox",light);scene.collection.objects.link(ob)
        lights.append((ob,Vector(loc)))
    archive=SRC.parent.parent/"new-only.npz"
    with np.load(archive) as f:
        new=f["triangles"][f["owners"]==2479].reshape(-1,3)*[.01,-.01,.01]
        fastener=f["triangles"][(f["owners"]==2479)&(f["groups"]=="latch-paddle")].reshape(-1,3)*[.01,-.01,.01]
    aim=Vector((-10.70,-4.97,2.23))
    if not CLAY_ONLY:
        shoot("texture-oblique",aim.copy(),(-.77,-.70,.65),4.45)
        if len(fastener):
            shoot("texture-catch",Vector(fastener.mean(axis=0)),(-.48,-1,.45),1.16)
    scene.view_layers[0].material_override=grey
    shoot("clay-together",aim.copy(),(-.77,-.70,.65),4.45,fit=new)
    shoot("clay-alone",aim.copy(),(-.77,-.70,.65),4.45,True,fit=new)
    shoot("clay-face",aim.copy(),(-1,-.16,.16),4.35,True,fit=new)
