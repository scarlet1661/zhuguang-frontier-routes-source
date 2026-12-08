"""Assemble matched rendered frames without changing the camera crop."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

out=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01Stance913/review'
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',23)
def pair(view,file,legends,width):
    photos=[Image.open(out/(tag+'-'+view+'.png')).convert('RGB') for tag in ('before','after')]
    height=round(photos[0].height*width/photos[0].width)
    sheet=Image.new('RGB',(width*2+18,height+54),(30,36,39))
    draw=ImageDraw.Draw(sheet)
    for i,(photo,label) in enumerate(zip(photos,legends)):
        x=i*(width+18)
        sheet.paste(photo.resize((width,height),Image.Resampling.LANCZOS),(x,54))
        draw.text((x+14,10),label,fill=(237,238,232),font=font)
    sheet.save(out/file,quality=91,subsampling=0)
pair('symmetry','front-pair.jpg',['改前 · 右侧伸缩支架','改后 · 两侧承重，中间伸缩'],590)
pair('rear','side-pair.jpg',['MAIN912 · 原落地姿态','MAIN913 · 同机位落地姿态'],740)
frames=[Image.open(out/('cycle-%02d.png'%i)).convert('RGB') for i in range(31)]
order=[*range(31),*range(29,0,-1)]
frames[0].save(out/'fold-cycle.gif',save_all=True,append_images=[frames[i] for i in order[1:]],
               duration=[850 if i in (0,30) else 76 for i in order],loop=0,disposal=2,optimize=True)
