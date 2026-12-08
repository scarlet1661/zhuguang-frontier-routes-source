"""Comparison plates for the native K-01 chair renders, without any image retouching."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

root=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01HelmClayOptions/seat-workshop"
out=root/"reviewed"
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",24)
def pair(name,a,b,labels,width,height):
    canvas=Image.new("RGB",(width*2+8,height+54),(31,35,36))
    d=ImageDraw.Draw(canvas)
    for col,(src,label) in enumerate(zip((a,b),labels)):
        with Image.open(src) as image:
            image=ImageOps.contain(image.convert("RGB"),(width,height),method=Image.Resampling.LANCZOS)
            left=col*(width+8)
            canvas.paste(image,(left+(width-image.width)//2,52+(height-image.height)//2))
            d.text((left+16,8),label,font=font,fill=(238,240,238))
    canvas.save(out/name,quality=95,subsampling=0)

pair("chair-before-after.jpg",root/"before/front.png",out/"studio/front.png",
     ("改前　红隼驾驶椅","改后　同机位、同光照"),770,875)
pair("cabin-before-after.jpg",root/"cabin-before/seat-from-console.png",out/"cabin/seat-from-console.png",
     ("改前　从驾驶台回看","改后　同机位、同舱内照明"),840,473)
pair("seat-hardware.jpg",out/"studio/rear-guides.png",out/"studio/rail-index.png",
     ("肩带越过椅背后接入销轴","滑架从上下扣住导轨，定位销穿入齿条孔"),820,573)
workspace=Path(__file__).resolve().parents[3]
cart=workspace/"Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/candidate-cart-operator-body-contact/door/da018.png"
pan=workspace/"交付包/Antigravity-逐光美术/机械样件-红隼双件原生材质验收/renders/seat_base_pan_oblique_no_normal_ablation.png"
pair("collaboration.jpg",cart,pan,("个人 Claude　听澜推车，第 18 帧","Gemini　红隼座盆，斜光材质对照"),500,292)
