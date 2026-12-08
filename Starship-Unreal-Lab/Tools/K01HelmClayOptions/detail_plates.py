"""Lay out actual Blender renders; independently compare the pilot aperture masks."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

root=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01HelmClayOptions"
out=root/"detail-machined"
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",23)

def board(path,panels,width):
    height=round(width*9/16)
    canvas=Image.new("RGB",(width*len(panels),height+45),(25,31,32))
    labels=ImageDraw.Draw(canvas)
    for i,(file,label) in enumerate(panels):
        with Image.open(out/file) as img:
            assert img.width*9==img.height*16
            tile=img.convert("RGB").resize((width,height),Image.Resampling.LANCZOS)
        canvas.paste(tile,(i*width,45))
        labels.text((i*width+14,7),label,font=font,fill=(237,238,230))
    canvas.save(out/path,quality=95,subsampling=0)

board("compare.jpg",[("before-whole.png","上版灰模 · 原椅后机位"),
                     ("whole.png","本版精修 · 同机位、同灯光")],1000)
board("controls.jpg",[("quadrant.png","左手 · 推力杆、行程槽与断路器"),
                      ("starboard.png","右手 · 起落架选择杆、数字键与调节轮")],1080)
board("shaft.jpg",[("service-cutaway.png","检修分解视图 · 握把、双臂与共用横轴"),
                   ("service-cutaway-opposite.png","同一组件 · 从另一侧看销轴")],840)
frame=np.asarray(Image.open(root/"stock-foreground.png").getchannel("A"))>127
deck=np.asarray(Image.open(out/"aperture.png").getchannel("A"))>127
assert frame.shape==deck.shape==(810,1440)
boundary=np.minimum(np.where(frame.any(0),frame.argmax(0),frame.shape[0]),574)
added=int(np.count_nonzero(deck & (np.arange(frame.shape[0])[:,None] < boundary)))
data=json.loads((out/"geometry.json").read_bytes())
data["apertureExtraPixels"]=added
data["apertureResolution"]=[1440,810]
data["model"]="K01-E2-machined.blend"
data["evidenceType"]="Offline Blender/Cycles, static model and geometry sweep"
data["throttleSweep"]=json.loads((out/"throttle-sweep.json").read_bytes())
data["sourceRevision"]="https://github.com/Eray114514/Deep-Space/tree/fc049633b00e5e95c8bdb8e6646a80817f08a23b"
data["reviewTickets"]=["ZG-ART-HELM-FINISH-01","ZG-ART-HELM-FINISH-02","ZG-ART-HELM-FINISH-03"]
data["installed"]=False
(out/"inspection.json").write_text(json.dumps(data,indent=2),encoding="utf8")
print("Additional pixels in protected windshield aperture:",added)
