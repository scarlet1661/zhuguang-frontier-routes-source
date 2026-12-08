"""Render grey drape views and compare unchanged player cameras over the B pillow."""
import json
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01BeddingStudy/turned-back-b"
RELAXED="--relaxed" in sys.argv
if RELAXED:
    OUT,PRIOR=BASE/"blanket-relaxed",BASE/"blanket-wool-finish"
else:
    OUT=BASE/("blanket-wool-finish" if "--tailored" in sys.argv else "blanket-drape")
    PRIOR=BASE/"pillow-b-finish"


def grey():
    import bpy
    from mathutils import Vector

    bpy.ops.wm.open_mainfile(filepath=str(OUT/"K01-Bunk-Wool-Drape.blend"))
    scene=bpy.context.scene
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=14
    scene.cycles.use_denoising=True
    scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=780,470,100
    scene.view_settings.view_transform="AgX"
    scene.world=bpy.data.worlds.new("Wool turntable")
    scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value=(.30,.33,.35,1.)
    bg.inputs["Strength"].default_value=.34
    meshes=[ob for ob in scene.objects if ob.type=="MESH"]
    for ob in meshes:
        ob.scale=(.01,)*3
        mat=bpy.data.materials.new("Turntable "+ob.name)
        mat.use_nodes=True
        s=mat.node_tree.nodes.get("Principled BSDF")
        value=.49 if ob.name=="part_01296" else .255
        s.inputs["Base Color"].default_value=(value,value,value,1.)
        s.inputs["Roughness"].default_value=.91
        for slot in ob.material_slots:
            slot.material=mat

    def cm(x,y,z):
        return Vector((x/100,-y/100,z/100))

    target=cm(239,-236,79)
    for name,delta,power,size in (("Soft key",(-1.65,-1.05,.84),138.,1.12),
                                 ("Edge",(.8,1.45,1.10),110.,1.05)):
        light=bpy.data.lights.new(name,"AREA")
        light.energy,light.size=power,size
        obj=bpy.data.objects.new(name,light)
        scene.collection.objects.link(obj)
        obj.location=target+Vector(delta)
        obj.rotation_euler=(target-obj.location).to_track_quat("-Z","Y").to_euler()
    data=bpy.data.cameras.new("Wool inspection")
    data.type="ORTHO"
    camera=bpy.data.objects.new("Wool inspection",data)
    scene.collection.objects.link(camera)
    scene.camera=camera
    folder=OUT/"clay"
    folder.mkdir(exist_ok=True)
    for name,at,eye,span,assembled in (
            ("bed",(226,-237,75),(112,-38,165),2.66,True),
            ("isolated",(226,-237,75),(112,-38,165),2.66,False),
            ("reverse",(244,-235,79),(330,-389,218),2.25,False)):
        for ob in meshes:
            ob.hide_render=not assembled and ob.name!="part_01296"
        camera.location=cm(*eye)
        camera.rotation_euler=(cm(*at)-camera.location).to_track_quat("-Z","Y").to_euler()
        data.ortho_scale=span
        scene.render.filepath=str(folder/(name+".png"))
        bpy.ops.render.render(write_still=True)


def plates():
    from PIL import Image,ImageDraw,ImageFont
    import numpy as np

    def strip(name,sources,size):
        w,h=size
        board=Image.new("RGB",(w*len(sources),h+46),(27,32,34))
        draw=ImageDraw.Draw(board)
        font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",23)
        for i,(file,title,box) in enumerate(sources):
            with Image.open(file) as src:
                frame=src.convert("RGB")
                if box:
                    frame=frame.crop(box)
                board.paste(frame.resize(size,Image.Resampling.LANCZOS),(i*w,0))
            draw.text((i*w+14,h+6),title,font=font,fill=(240,241,239))
        board.save(OUT/name)

    stats={}
    for height,view,file,crop,size in ((720,"aisle-toward-bunk","aisle-before-after.png",None,(864,486)),
                                       (1080,"blanket-fold","bedside-before-after.png",(720,332,1912,1002),(894,503))):
        ref=PRIOR/"shipping"/str(height)/(view+".png")
        new=OUT/"shipping"/str(height)/(view+".png")
        left,right=("上一版 · 游戏实拍","放松翻边 · 同机位实拍") if RELAXED else ("原格毯 · 游戏实拍","新格毯 · 相同机位与曝光")
        strip(file,[(ref,left,crop),(new,right,crop)],size)
        with Image.open(ref) as a,Image.open(new) as b:
            delta=np.abs(np.asarray(a.convert("RGB"),dtype=int)-np.asarray(b.convert("RGB"),dtype=int))
            stats[view]={"wholeFrameChangedOver18":int((delta.max(2)>18).sum())}
    strip("blanket-clay.png",[(OUT/"clay"/(key+".png"),title,None) for key,title in (
        ("bed","床上斜视"),("isolated","同角度 · 单独被体"),("reverse","反向俯视 · 翻边与褶皱"))],(515,310))
    receipt=OUT/"photo-review.json"
    r=json.loads(receipt.read_bytes())
    r["comparison"]=stats
    receipt.write_text(json.dumps(r,indent=2),encoding="utf8")
    print(stats)


if __name__=="__main__":
    grey() if "--background" in sys.argv else plates()
