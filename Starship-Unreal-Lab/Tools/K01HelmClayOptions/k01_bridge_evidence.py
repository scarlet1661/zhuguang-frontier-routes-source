"""Produce same-camera comparison plates from the reopened, rendered masters."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

directory=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01HelmClayOptions/k01-freight-bridge"
base=directory/"before"
after=directory/"final"
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",26)
def comparison(shot,caption):
    old, new = [Image.open(d/(shot+".png")).convert("RGB") for d in (base,after)]
    cams=[json.loads((d/"cameras.json").read_text())[shot] for d in (base,after)]
    if old.size != new.size or cams[0]!=cams[1]:
        raise ValueError(f"Camera, settings or resolution mismatch: {shot}")
    width,height=old.size; border=48
    canvas=Image.new("RGB",(width,2*(height+border)),(22,27,28))
    draw=ImageDraw.Draw(canvas)
    for i,(label,img) in enumerate((("改前",old),("改后",new))):
        y=i*(height+border)
        draw.text((20,y+5),f"{label}　·　{caption}　　模型渲染",fill=(230,231,224),font=font)
        canvas.paste(img,(0,y+border))
    canvas.save(directory/(shot+"-comparison.jpg"), quality=94,subsampling=0)
for name,caption in (("look-down","驾驶员原眼点低头"),("over-shoulder","椅后看整个驾驶台"),("at-seat","正常驾驶视野")):
    comparison(name,caption)
