"""Review the built B flask under neutral lighting: profile and three-quarter."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]/"Automation/Evidence/K01BeddingStudy/galley-dining-b/mess-wall-flask"
VIEWS = (("profile",(0,.75,.04),"正侧面"), ("oblique",(.45,.65,.37),"斜上方"))


def render():
    import bpy
    from mathutils import Matrix, Vector

    bpy.ops.wm.open_mainfile(filepath=str(ROOT/"K01-Dining-Flask-B.blend"))
    s = bpy.context.scene
    for obj in s.objects:
        obj.matrix_world = Matrix.Scale(.01,4) @ obj.matrix_world
    for name,grey,metal,rough in (("mat_0002",.46,.65,.36),("mat_0238",.35,.72,.38),
                                  ("mat_0000",.07,0,.67),("mat_0241",.18,.06,.4)):
        mat=bpy.data.materials[name]
        mat.use_nodes=True
        bsdf=next(node for node in mat.node_tree.nodes if node.type=="BSDF_PRINCIPLED")
        for k,v in (("Base Color",(grey,grey,grey,1)),("Roughness",rough),("Metallic",metal)):
            bsdf.inputs[k].default_value=v
    s.world=bpy.data.worlds.new("Grey studio")
    s.world.use_nodes=True
    next(n for n in s.world.node_tree.nodes if n.type=="BACKGROUND").inputs[0].default_value=(.23,.235,.24,1)
    s.render.engine="CYCLES"
    s.cycles.device="CPU"
    s.cycles.samples=12
    s.cycles.use_denoising=True
    s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=500,500,100
    target=Vector((3.430,-2.23,.995))
    camera=bpy.data.objects.new("Flask form study",bpy.data.cameras.new("Orthographic"))
    s.collection.objects.link(camera)
    s.camera=camera
    camera.data.type="ORTHO"
    camera.data.ortho_scale=.313
    camera.data.clip_start=.002
    for vec,pow_,size in (((-.25,.28,.3),10,.29),((.25,.25,.03),4,.23),((.21,-.28,.27),11,.22)):
        data=bpy.data.lights.new("Broad studio panel","AREA")
        data.energy=pow_
        data.size=size
        light=bpy.data.objects.new(data.name,data)
        s.collection.objects.link(light)
        light.location=target+Vector(vec)
        light.rotation_euler=(-Vector(vec)).to_track_quat("-Z","Y").to_euler()
    for name,vec,_ in VIEWS:
        camera.location=target+Vector(vec)
        camera.rotation_euler=(-Vector(vec)).to_track_quat("-Z","Y").to_euler()
        s.render.filepath=str(ROOT/f"{name}.png")
        bpy.ops.render.render(write_still=True)


def sheet():
    from PIL import Image,ImageDraw,ImageFont

    board=Image.new("RGB",(1002,540),(232,230,224))
    font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
    pen=ImageDraw.Draw(board)
    for i,(name,_,label) in enumerate(VIEWS):
        with Image.open(ROOT/f"{name}.png") as im:
            board.paste(im.convert("RGB"),(502*i,0))
        pen.text((502*i+16,504),label+"  ·  保温壶及桌面固定座",font=font,fill=(35,37,38))
    board.save(ROOT/"flask-two-angle-grey.jpg",quality=95)


if __name__=="__main__":
    if "sheet" in sys.argv:
        sheet()
    else:
        render()
