"""Publish the matched exterior-light inspection images at their original framing."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

base=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01HelmClayOptions"
out=base/"in-service"; old=base/"full-cabin/photographs"
rev=out/"joint-final"; other=out/"final"
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",23)

def comparison(name,shots):
    w,h=898,505
    canvas=Image.new("RGB",(2*w+8,len(shots)*(h+44)),(26,31,32))
    draw=ImageDraw.Draw(canvas)
    for j,(shot,label) in enumerate(shots):
        new=next(folder for folder in (out/"calibrated",rev,other) if (folder/(shot+".png")).is_file())
        camera=json.loads((new/"cameras.json").read_text())[shot]
        prev=json.loads((old/"cameras.json").read_text())[shot]
        assert camera["matrix"]==prev["matrix"] and camera["horizontalFov"]==prev["horizontalFov"],shot
        for i,(folder,title) in enumerate(((old,"上版"),(new,"本版"))):
            x=i*(w+8);y=j*(h+44)
            with Image.open(folder/(shot+".png")) as im:
                assert im.size==(1920,1080),shot
                canvas.paste(im.convert("RGB").resize((w,h),Image.Resampling.LANCZOS),(x,y+40))
            draw.text((x+12,y+3),title+"  ·  "+label,font=font,fill=(229,228,220))
    canvas.save(out/name,quality=95,subsampling=0)

comparison("helm-same-camera.jpg",[("entry-quarter","椅后看主屏和两翼"),("left-hand","左手操纵台")])
comparison("lining-same-camera.jpg",[("port-lining","左舷文件袋与窗柱收口"),("threshold","低头看后门与门槛")])
