"""Grey-model plate for the four verified whole-shell FBXs, with matched component isolation."""
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

FAMILY=Path(__file__).resolve().parent
LAB=FAMILY.parents[1]
OUT=LAB/"Automation/Evidence/K01ShellMatch830/review"
FONT=LAB/"SourceData/FreightArt132/fonts/HarmonyOS_Sans_SC"


def render():
    import bpy
    import numpy as np
    from mathutils import Vector
    sys.path.insert(0,str(LAB/"Tools/K01FacetedShell828"))
    from review_model import fbx,load,tri_data
    sys.argv.append("--stern-r1")
    rows,parts,*_=load()
    bases=defaultdict(set)
    for k,r in rows.items():
        if r["kind"]=="visual" and (
                r["sourcePath"].startswith(("Kestrel/LandingMechanisms/","Kestrel/BoardingPressureDoor/",
                 "Kestrel/ShipBoarding/","Kestrel/AirlockCollar/","Kestrel/HullArmor/"))
                or k in {"part_01821","part_01822","part_01823","part_01838","part_01839"}
                or "part_02452"<=k<="part_02466" or "part_01114"<=k<="part_01128"):
            bases[r["fbx"]].add(k)
    for b,ids in bases.items():parts.update(fbx.batch_models(LAB/"SourceData/FBX"/b,ids))
    art=LAB.parent/"Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1"
    parts.update(fbx.batch_models(art/"candidate-hood-surface-p6/fbx/part_02463.fbx"))
    specs={}
    for key in ("part_01138","part_01139","part_02473","part_02474","part_02477"):
        parts.pop(key,None)
    areas=["shoulder","stern","forward","gear"]
    if "--extra" in sys.argv:areas.append(sys.argv[sys.argv.index("--extra")+1])
    for area in areas:
        manifest=json.loads((FAMILY/area/"manifest.json").read_bytes())
        for key in manifest.get("hideVisualIds",[]):parts.pop(key,None)
        for key,spec in manifest["parts"].items():
            path=FAMILY/area/spec["fbx"]
            assert hashlib.sha256(path.read_bytes()).hexdigest()==spec["sha256"]
            if area=="forward" and "--forward-sha" in sys.argv:
                assert spec["sha256"].startswith(sys.argv[sys.argv.index("--forward-sha")+1])
            parts.update(fbx.batch_models(path,{key}))
            specs[key]=spec
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    materials={}
    def mat(v):
        if v not in materials:
            m=bpy.data.materials.new("Grey "+str(v))
            m.use_nodes=True
            bs=m.node_tree.nodes["Principled BSDF"]
            bs.inputs["Base Color"].default_value=(v,v,v,1);bs.inputs["Roughness"].default_value=.64
            materials[v]=m
        return materials[v]
    shades={"mat_0237":.085,"mat_0238":.21,"mat_0239":.52,"mat_0240":.12,"mat_0241":.34,
            "mat_k01port":.48,"mat_k01starboardhull":.48,"mat_k01stern":.15,
            "K01_Sage":.32,"K01_SageFrame":.25,"K01_Plenum":.055,"K01_CastSlate":.175,"K01_TrimSteel":.32,
            "K01_Ivory":.51,"K01_Graphite":.095,"K01_Amber":.37,"K01_GrilleSteel":.17,
            "K01_FootSteel":.35,"K01_SkirtMetal":.19,"K01_VentWell":.035,"mat_0236":.37,
            "K01_SafetyOchre":.41,"K01_PanelPaint":.50,"mat_0192":.07,"mat_0193":.085}
    for k,p in parts.items():
        pivot=specs.get(k,{}).get("pivot",rows[k]["origin"] if k in rows else [0,0,0])
        vertices=p["V"]+np.asarray(pivot)*[.01,-.01,.01]
        faces,ci=tri_data(p)
        slotids=np.repeat(p["mat"],p["sizes"]-2)
        added=np.zeros(len(faces),bool)
        if k in specs:
            if k=="part_02484":added[specs[k]["baseTriangles"]:]=True
            elif k in {"part_02487","part_02488"}:added=slotids>=2
            else:added[:]=True
        for new,group in [(False,~added),(True,added)]:
            if not np.any(group):continue
            mesh=bpy.data.meshes.new(k)
            mesh.from_pydata(vertices.tolist(),[],faces[group].tolist());mesh.update()
            for sl in p["slots"]:mesh.materials.append(mat(shades.get(sl,.29)))
            mesh.polygons.foreach_set("material_index",slotids[group].astype(np.int32))
            if p["N"] is not None:
                mesh.polygons.foreach_set("use_smooth",np.ones(np.count_nonzero(group),dtype=bool))
                mesh.normals_split_custom_set(p["N"][ci[group]].reshape(-1,3).tolist())
            ob=bpy.data.objects.new(k,mesh);scene.collection.objects.link(ob);ob["isolated"]=new
    def lamp(loc,energy,size):
        l=bpy.data.lights.new("Light","AREA");l.energy=energy;l.size=size
        ob=bpy.data.objects.new("Light",l);scene.collection.objects.link(ob);ob.location=loc
        ob.rotation_euler=(Vector((0,0,1))-ob.location).to_track_quat("-Z","Y").to_euler()
    lamp((9,-10,18),9500,10);lamp((-12,-10,8),5600,8);lamp((-14,9,11),7800,9)
    scene.world=bpy.data.worlds.new("Studio");scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value=(.095,.10,.105,1);bg.inputs[1].default_value=.63
    cam=bpy.data.objects.new("Camera",bpy.data.cameras.new("Ortho"));scene.collection.objects.link(cam)
    scene.camera=cam;cam.data.type="ORTHO"
    scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=8;scene.cycles.use_denoising=True
    scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=1000,500,100
    OUT.mkdir(exist_ok=True,parents=True)
    for name,aim,vec,width in [("boarding",(-.98,-1.15,1.35),(.30,-1,.27),26.7),
                               ("stern",(-2.55,-.15,.85),(-1,-.69,.53),25.4)]:
        cam.location=Vector(aim)+Vector(vec).normalized()*40
        cam.rotation_euler=(Vector(aim)-cam.location).to_track_quat("-Z","Y").to_euler()
        cam.data.ortho_scale=width
        for iso in (False,True):
            for ob in scene.objects:
                if ob.type=="MESH":ob.hide_render=iso and not ob["isolated"]
            scene.render.filepath=str(OUT/("grey-"+name+("-parts" if iso else "-ship")+".png"))
            bpy.ops.render.render(write_still=True)


def plate():
    from PIL import Image,ImageDraw,ImageFont
    page=Image.new("RGB",(1848,1088),(25,28,30));d=ImageDraw.Draw(page)
    def font(name,px):
        return ImageFont.truetype(str(FONT/("HarmonyOS_Sans_SC_"+name+".ttf")),px)
    h1=font("Bold",33);h2=font("Medium",21);body=font("Regular",18)
    d.text((22,10),"红隼 K-01　整船外壳",font=h1,fill=(242,242,237))
    d.text((1823,24),"MAIN830　·　离线灰模审阅",anchor="ra",font=h2,fill=(211,218,214))
    for row,(key,label,details) in enumerate([
            ("boarding","登船舷","整片动力肩、检修湾与前舷壳面"),
            ("stern","右后上方","分段机背、散热口与双推力器托座")]):
        y=66+row*502
        for j,(suffix,section) in enumerate([("ship","整船装配"),("parts","隔离外壳构件")]):
            x=20+j*914
            crop=Image.open(OUT/f"grey-{key}-{suffix}.png").convert("RGB")
            crop=crop.resize((895,448),Image.Resampling.LANCZOS)
            page.paste(crop,(x,y+35))
            d.text((x,y+1),label+"　/　"+section,font=h2,fill=(233,235,230))
            if j==0:d.text((x+890,y+4),details,font=body,anchor="ra",fill=(177,185,184))
    page.save(OUT/"grey-assembly.jpg",quality=93,subsampling=0)


if __name__=="__main__":
    plate() if "--plate" in sys.argv else render()
