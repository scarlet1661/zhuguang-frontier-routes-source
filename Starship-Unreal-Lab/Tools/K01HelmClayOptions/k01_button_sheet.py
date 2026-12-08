"""Show the same wide view and two hand-station crops for all three variants."""
from pathlib import Path
import json
import sys
from PIL import Image, ImageDraw, ImageFont

root=Path(sys.argv[1])
width,height=1514,1030
sheet=Image.new("RGB",(width,height),"#161f23")
d=ImageDraw.Draw(sheet)
def label(x,y,txt,size,colour="#ecf1ea"):
    d.text((x,y),txt,font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",size),fill=colour)
def panel(path,rectangle,xy,dimensions):
    image=Image.open(path).convert("RGB")
    if rectangle:image=image.crop(rectangle)
    sheet.paste(image.resize(dimensions,Image.Resampling.LANCZOS),xy)
labels=["A　左右分站","B　右手扇形","C　左台指拨"]
xs=(16,588,1046)
for x,t in zip(xs,("双手布局","左手 · 推力台前缘","右手 · 泊位滚轮前方")):
    label(x,7,t,22,"#b8c9c8")
cameras=[]
for i,k in enumerate("ABC"):
    folder=root/k
    cameras.append(json.loads((folder/"cameras.json").read_text(encoding="utf-8")))
    if any((folder/(name+".png")).stat().st_mtime < (folder/(k+".blend")).stat().st_mtime
           for name in ("button-layout","button-port","button-starboard")):
        raise ValueError(f"An image predates the current {k} geometry")
    y=45+i*327
    label(16,y,labels[i],24)
    panel(folder/"button-layout.png",(0,56,1440,755),(xs[0],y+42),(556,270))
    panel(folder/"button-port.png",(90,150,930,660),(xs[1],y+42),(445,270))
    panel(folder/"button-starboard.png",(200,0,1040,510),(xs[2],y+42),(445,270))
if not all(c==cameras[0] for c in cameras):
    raise ValueError("Different camera or sampling for one of the options")
sheet.save(root/"options.jpg",quality=95,subsampling=0)
