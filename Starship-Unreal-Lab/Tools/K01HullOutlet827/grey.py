"""Show the exported repair fairing with its fixed neighbours and from the reverse."""
import json
import sys
from collections import defaultdict
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
ROOT = LAB / "Automation/Evidence/K01HullOutlet827"
OUT = ROOT / "grey"
ART = LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1"
sys.path.insert(0, str(ART / "candidate-port-section-p0/source"))


def render():
    import bpy
    import numpy as np
    from mathutils import Vector
    import k1_fbx as fbx

    rows = {r["id"]:r for r in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
    target = "part_02476"
    reference = "--stock" in sys.argv
    candidate = ROOT / f"model/fbx/batch_013_{target}.fbx"
    source = LAB/"SourceData/FBX"/rows[target]["fbx"] if reference else candidate
    replacement = fbx.batch_models(source,{target})[target]
    stock = defaultdict(set)
    neighbours = (2479, 2484, 2488, 2492, 2494, 2510, 2512, 2514, 2516, 2518, 2520)
    for ident in neighbours:
        key = f"part_{ident:05d}"
        stock[rows[key]["fbx"]].add(key)
    meshes = {}
    for batch,ids in stock.items():
        meshes.update(fbx.batch_models(LAB/"SourceData/FBX"/batch,ids))
    for key,dirname in (("part_02484","candidate-stern-surface-p4"),
                        ("part_02479","candidate-starboard-section-p0"),
                        ("part_02488","candidate-starboard-surface-p0")):
        meshes[key] = fbx.batch_models(ART/dirname/"fbx"/(key+".fbx"))[key]
    meshes[target] = replacement
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    def clay(name, k):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (k,k,k,1)
        bsdf.inputs["Roughness"].default_value = .51
        return mat
    context_mat,ring_mat = clay("Surrounding assembly", .23),clay("Exit fairing", .48)
    origin = np.array([-1117.,470.,78.])
    for key,part in meshes.items():
        vertices = part["V"] + (np.array(rows[key]["origin"])-origin)*[.01,-.01,.01]
        triangles = fbx.triangles(part)
        indices = part["corners"][triangles]
        mesh = bpy.data.meshes.new(key)
        mesh.from_pydata(vertices.tolist(),[],indices.tolist())
        for poly in mesh.polygons:
            poly.use_smooth = True
        normals = part["N"]
        if normals is not None:
            mesh.normals_split_custom_set(normals[triangles].reshape(-1,3).tolist())
        mesh.materials.append(ring_mat if key==target else context_mat)
        mesh.update()
        scene.collection.objects.link(bpy.data.objects.new(key,mesh))
    camera=bpy.data.objects.new("Part review",bpy.data.cameras.new("Orthographic"))
    scene.collection.objects.link(camera)
    camera.data.type,camera.data.clip_start,camera.data.clip_end = "ORTHO", .01,140.
    scene.camera = camera
    centre = Vector((-.06,0.,.42))
    for name,location,energy,size in (("Large softbox",(-4.4,-3.2,6.7),720.,4.0),
                                      ("Backlight",(2.8,2.5,4.6),560.,3.2),
                                      ("Fill",(-2.5,4.3,-.1),190.,4.0)):
        data = bpy.data.lights.new(name,"AREA")
        data.energy,data.shape,data.size = energy,"DISK",size
        obj = bpy.data.objects.new(name,data)
        scene.collection.objects.link(obj)
        obj.location = location
        obj.rotation_euler = (centre-obj.location).to_track_quat("-Z","Y").to_euler()
    scene.world = bpy.data.worlds.new("Charcoal studio")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.14,.15,.16,1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .65
    scene.render.engine,scene.cycles.device,scene.cycles.samples = "CYCLES","CPU",16
    scene.cycles.use_denoising = True
    scene.render.resolution_x,scene.render.resolution_y = 760,570
    scene.render.resolution_percentage=100
    OUT.mkdir(exist_ok=True,parents=True)
    for name,direction,width in (("assembled",(-.74,-.63,.35),4.95),
                                 ("same-angle",(-.74,-.63,.35),4.95),
                                 ("rear-face",(-1.,-.095,.18),4.15),
                                 ("inside",(.84,-.52,-.08),4.35)):
        if reference and name != "assembled":
            continue
        for obj in scene.objects:
            if obj.type=="MESH":
                obj.hide_render = name!="assembled" and obj.name!=target
        camera.location = centre+Vector(direction).normalized()*11.
        camera.rotation_euler = (centre-camera.location).to_track_quat("-Z","Y").to_euler()
        camera.data.ortho_scale = width
        scene.render.filepath = str(OUT/(("stock-" if reference else "")+name+".png"))
        bpy.ops.render.render(write_still=True)


def sheet():
    from PIL import Image,ImageDraw,ImageFont
    studio=[("assembled","装配 · 右舷后斜"),("same-angle","同视角 · 单独外环"),
            ("rear-face","从船尾看 · 三段护板"),("inside","从舱罩一侧看 · 搭接内侧")]
    path=LAB/"SourceData/FreightArt132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_Regular.ttf"
    font=ImageFont.truetype(str(path),22)
    board=Image.new("RGB",(1280,1048),"#222427")
    draw=ImageDraw.Draw(board)
    for i,(file,label) in enumerate(studio):
        x,y=(i%2)*640,(i//2)*524
        with Image.open(OUT/(file+".png")) as pic:
            board.paste(pic.convert("RGB").resize((632,474),Image.Resampling.LANCZOS),(x+4,y+4))
        draw.text((x+15,y+481),label,font=font,fill="#f0eee5")
    board.save(OUT/"outlet-fairing-grey.jpg",quality=93)


if __name__=="__main__":
    sheet() if "--sheet" in sys.argv else render()
