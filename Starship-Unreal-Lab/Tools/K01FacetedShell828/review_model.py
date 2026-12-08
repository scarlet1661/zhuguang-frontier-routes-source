"""Render the faceted aft structure and its actual exported detail surfaces in studio lighting."""
import json
import sys
from pathlib import Path

import numpy as np

LAB = Path(__file__).resolve().parents[2]
EVIDENCE = LAB / "Automation/Evidence"
ROOT = EVIDENCE / "K01FacetedShell828"
OUT = ROOT / "grey"
ART = LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1"
sys.path.insert(0,str(ART/"candidate-port-section-p0/source"))
import k1_fbx as fbx


def load():
    rows = {r["id"]:r for r in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
    ids = {k for k in rows if "part_02467"<=k<="part_02520" and rows[k]["kind"]=="visual"}
    parts = fbx.batch_models(LAB/"SourceData/FBX/batch_013.fbx",ids)
    def overlay(key,path):
        parts[key]=fbx.batch_models(path,{key})[key]
    for package,numbers in (("candidate-port-section-p0r1",[2487]),("candidate-engine-joints-p0",[2478,2479,2509,2510]),
                            ("candidate-drive-material-p3",[2511,2512]),("candidate-stern-surface-p4",[2484])):
        for number in numbers:
            key=f"part_{number:05d}"
            overlay(key,ART/package/"fbx"/(key+".fbx"))
    for path in (EVIDENCE/"Exterior748/fbx").glob("part_*.fbx"):
        overlay(path.stem,path)
    for path in (EVIDENCE/"K01HullOutlet827/model/fbx").glob("*.fbx"):
        overlay(path.stem[-10:],path)
    baseline=parts.copy()
    changed=set()
    stern="stern-r1" if "--stern-r1" in sys.argv else "stern"
    for package in ("roof",stern,"shoulders"):
        if "--roof-only" in sys.argv and package!="roof":continue
        meta=json.loads((ROOT/package/"geometry.json").read_bytes())["parts"]
        for key,d in meta.items():
            paths=list((ROOT/package/"fbx").glob(f"*{key}.fbx"))
            assert len(paths)==1,(package, key, paths)
            overlay(key,paths[0])
            changed.add(key)
    return rows,parts,baseline,changed


def tri_data(part):
    vi=fbx.triangles(part)
    return part["corners"][vi],vi


def triangle_keys(part):
    indices,_=tri_data(part)
    coordinates = np.rint(part["V"][indices]*10000.).astype(np.int64)
    return [tuple(sorted(map(tuple,f))) for f in coordinates]


VIEWS=[
    ("three-quarter","尾部装配 · 右后上方",(-835,25,190),(-1,.80,.58),18.1),
    ("detail-alone","同视角 · 本次新制与重做的面",(-835,25,190),(-1,.80,.58),18.1),
    ("shoulder","近看 · 右舷肩盖与检修位",(-738,507,196),(-.48,1,.52),8.75),
    ("roof","俯斜 · 散热器底座与屋面接缝",(-932,70,367),(-.72,.25,1.2),5.45),
]


def render():
    import bpy
    from mathutils import Vector
    rows,parts,baseline,changed=load()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    def mat(name,k):
        m=bpy.data.materials.new(name);m.diffuse_color=(k,k,k,1);m.use_nodes=True
        bs=m.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value=(k,k,k,1)
        bs.inputs["Roughness"].default_value=.53
        return m
    materials=[mat("Surrounding metal",.26),mat("Panel",.44),mat("New folds and seats",.49),mat("Deep recess",.15)]
    delta={}
    for key,p in parts.items():
        vi,corner=tri_data(p)
        verts=p["V"]+np.array(rows[key]["origin"])*[.01,-.01,.01]
        old=set(triangle_keys(baseline[key])) if key in changed else set()
        new=np.array([k not in old for k in triangle_keys(p)]) if key in changed else np.zeros(len(vi),bool)
        if key in changed:delta[key]=int(new.sum())
        slots=np.repeat(p["mat"],p["sizes"]-2)
        for add in (False,True):
            pick=new if add else ~new
            if not pick.any():continue
            faces=vi[pick];mesh=bpy.data.meshes.new(key)
            mesh.from_pydata(verts.tolist(),[],faces.tolist());mesh.update()
            for m in materials:mesh.materials.append(m)
            ids=[]
            for sl in slots[pick]:
                slot=p["slots"][sl]
                dark=slot in ("mat_k01stern","mat_0237","mat_0238")
                ids.append(3 if dark else (2 if add else (1 if key in changed else 0)))
            mesh.polygons.foreach_set("material_index",np.array(ids,dtype=np.int32))
            mesh.polygons.foreach_set("use_smooth",np.ones(len(faces),dtype=bool))
            if p["N"] is not None:mesh.normals_split_custom_set(p["N"][corner[pick]].reshape(-1,3).tolist())
            ob=bpy.data.objects.new(key+(".edit" if add else ".context"),mesh)
            ob["edit"]=add
            scene.collection.objects.link(ob)
    OUT.mkdir(parents=True,exist_ok=True)
    camera=bpy.data.objects.new("Review",bpy.data.cameras.new("Ortho"))
    camera.data.type="ORTHO";camera.data.clip_end=170;scene.collection.objects.link(camera);scene.camera=camera
    target=Vector((-8.,-1.,2.5))
    for name,loc,power,size in (("large softbox",(-20,-15,23),16500,13),("rim",(-1,15,14),9400,9),("fill",(5,-16,7),5200,8)):
        light=bpy.data.lights.new(name,"AREA"); light.energy=power;light.shape="DISK";light.size=size
        ob=bpy.data.objects.new(name,light);scene.collection.objects.link(ob);ob.location=loc
        ob.rotation_euler=(target-ob.location).to_track_quat("-Z","Y").to_euler()
    scene.world=bpy.data.worlds.new("Studio");scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.11,.13,.14,1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value=.50
    scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=18;scene.cycles.use_denoising=True
    scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=940,600,100
    for name,_,pos,direction,width in VIEWS:
        if "--roof-only" in sys.argv and name!="roof":continue
        aim=Vector(np.array(pos)*[.01,-.01,.01])
        camera.location=aim+Vector(np.array(direction)*[1,-1,1]).normalized()*30.
        camera.rotation_euler=(aim-camera.location).to_track_quat("-Z","Y").to_euler();camera.data.ortho_scale=width
        for ob in scene.objects:
            if ob.type=="MESH":ob.hide_render=(name=="detail-alone" and not ob["edit"])
        scene.render.filepath=str(OUT/(name+".png"));bpy.ops.render.render(write_still=True)
    print("New or re-cut triangles",delta)


def sheet():
    from PIL import Image,ImageDraw,ImageFont
    font=ImageFont.truetype(str(LAB/"SourceData/FreightArt132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_Regular.ttf"),23)
    board=Image.new("RGB",(1608,1126),"#20262a");draw=ImageDraw.Draw(board)
    for i,(stem,label,*_) in enumerate(VIEWS):
        x,y=(i%2)*804,(i//2)*563
        with Image.open(OUT/(stem+".png")) as im:
            board.paste(im.convert("RGB").resize((800,511),Image.Resampling.LANCZOS),(x+2,y+2))
        draw.text((x+13,y+520),label,font=font,fill="#f1f0e9")
    board.save(OUT/"faceted-shell-grey.jpg",quality=92)


if __name__=="__main__":
    sheet() if "--sheet" in sys.argv else render()
