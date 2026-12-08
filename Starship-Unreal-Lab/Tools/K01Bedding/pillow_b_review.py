"""Clay turnarounds and same-camera plates for the chosen K-01 pillow."""
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[2]/"Automation/Evidence/K01BeddingStudy"
OUT = BASE/"turned-back-b/pillow-b-fit"
FORM = OUT
if "--panel" in sys.argv:
    OUT = FORM.parent/"pillow-b-finish"
R2 = OUT.parent/"level-head-r2"


def grey_views():
    import bpy
    from mathutils import Vector

    bpy.ops.wm.open_mainfile(filepath=str(OUT/"K01-Bunk-Pillow-B.blend"))
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 14
    scene.cycles.use_denoising = True
    scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage = 780,470,100
    scene.view_settings.view_transform = "AgX"
    scene.world = bpy.data.worlds.new("Cloth turntable")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (.28,.29,.31,1)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .31
    case = {"part_01297","part_01298"}
    mats = {}
    for role,value in (("pillow",.45),("bunk",.22)):
        mat = bpy.data.materials.new("Review "+role)
        mat.use_nodes = True
        shader = mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (value,value,value,1)
        shader.inputs["Roughness"].default_value = .84
        mats[role] = mat
    meshes = [o for o in scene.objects if o.type=="MESH"]
    for ob in meshes:
        ob.scale = (.01,)*3
        for slot in ob.material_slots:
            slot.material = mats["pillow" if ob.name in case else "bunk"]
    def cm(x,y,z):
        return Vector((x/100,-y/100,z/100))
    target = cm(133,-240,86)
    for name,loc,energy,size in (("Raking key",(-1.15,-.84,.63),108,.69),
                                 ("Soft edge",(.85,1.40,1.05),60,.92)):
        lamp = bpy.data.lights.new(name,"AREA")
        lamp.energy,lamp.size = energy,size
        obj = bpy.data.objects.new(name,lamp)
        scene.collection.objects.link(obj)
        obj.location = target+Vector(loc)
        obj.rotation_euler = (target-obj.location).to_track_quat("-Z","Y").to_euler()
    data = bpy.data.cameras.new("Pillow review")
    data.type = "ORTHO"
    camera = bpy.data.objects.new("Pillow review",data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    folder = OUT/"clay"
    folder.mkdir(exist_ok=True)
    for name,eye,width,assembled in (("assembled",(215,-99,150),1.18,True),
                                      ("case-same-angle",(215,-99,150),1.18,False),
                                      ("wall-side",(60,-293,143),1.08,False)):
        for ob in meshes:
            ob.hide_render = not assembled and ob.name not in case
        camera.location = cm(*eye)
        camera.rotation_euler = (target-camera.location).to_track_quat("-Z","Y").to_euler()
        data.ortho_scale = width
        scene.render.filepath = str(folder/(name+".png"))
        bpy.ops.render.render(write_still=True)


def plates():
    from PIL import Image,ImageDraw,ImageFont
    import json
    import numpy as np

    def comparison(name,panels,size):
        w,h = size
        img = Image.new("RGB",(w*len(panels),h+46),(25,31,33))
        draw = ImageDraw.Draw(img)
        font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",23)
        for i,(path,label,crop) in enumerate(panels):
            with Image.open(path) as original:
                frame = original.convert("RGB")
                if crop:
                    frame = frame.crop(crop)
                img.paste(frame.resize(size,Image.Resampling.LANCZOS),(w*i,0))
            draw.text((i*w+13,h+5),label,font=font,fill=(240,241,239))
        img.save(OUT/name,optimize=True)

    crop = (220,262,1116,766)
    concept = BASE/"pillow-options-r1/B-slept-in.png"
    close = "shipping/1080/blanket-fold.png"
    comparison("B-concept-and-shipping.png",[(concept,"选定 B · 概念图",None),
               (OUT/close,"隔离客户端 · 1080p 实拍局部",crop)],(896,504))
    aisle = "shipping/720/aisle-toward-bunk.png"
    comparison("aisle-before-after.png",[(R2/aisle,"原枕 · 通道实拍",None),
               (OUT/aisle,"B 版 · 相同通道机位",None)],(800,450))
    clay = FORM/"clay"
    comparison("pillow-clay.png",[(clay/(key+".png"),title,None) for key,title in (
        ("assembled","床上 · 枕侧斜视"),("case-same-angle","同角度 · 单独枕体"),
        ("wall-side","反向斜视 · 枕窝与侧褶"))],(585,352))
    # All samples are inside the cloth in every version. Colour and tonal range
    # describe this particular view, not a general similarity or quality score.
    region = [(195,321),(282,265),(410,181),(480,144),(549,146),(642,158),
              (600,216),(545,282),(474,344),(423,352),(325,339)]
    mask = Image.new("L",(896,504))
    ImageDraw.Draw(mask).polygon(region,fill=255)
    mask = np.asarray(mask)>0
    readings = {}
    for key,path,cropped in (("original",R2/close,True),("guide",concept,False),("shipping",OUT/close,True)):
        with Image.open(path) as raw:
            pic = raw.convert("RGB")
            pic = pic.crop(crop) if cropped else pic.resize((896,504),Image.Resampling.LANCZOS)
            pixels = np.asarray(pic)[mask]
            y = pixels@[.2126,.7152,.0722]
        readings[key] = dict(medianSrgb=np.rint(np.median(pixels,axis=0)).astype(int).tolist(),
                             lumaP10MedianP90=np.round(np.percentile(y,[10,50,90]),1).tolist())
    receipt = OUT/"photo-review.json"
    data = json.loads(receipt.read_bytes())
    data["designComparison"] = dict(reference=str(concept.relative_to(BASE)),crop1080=crop,
                                    pillowRegion=region,values=readings)
    receipt.write_text(json.dumps(data,indent=2),encoding="utf8")
    print("Cloth-only centre sample",readings)


if __name__=="__main__":
    if "bpy" in sys.modules or "--background" in sys.argv:
        grey_views()
    else:
        plates()
