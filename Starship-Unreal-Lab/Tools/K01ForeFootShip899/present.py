"""Show the verified Shipping photographs and the actual section separately."""
import json
from pathlib import Path

from PIL import Image,ImageDraw,ImageFont

out=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01ForeFootShip899'
key=Path(json.loads((out/'selected-assets.json').read_bytes())['directory']).name
live=out/'shipping'/key/'720'
review=out/'review'
review.mkdir(exist_ok=True)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',23)

def pair(filename,items,w):
    images=[]
    for path,_ in items:
        with Image.open(path) as img:
            images.append(img.convert('RGB').resize((w,round(img.height*w/img.width)),Image.Resampling.LANCZOS))
    board=Image.new('RGB',(w*2+14,images[0].height+45),'#1a2224')
    draw=ImageDraw.Draw(board)
    for i,(im,(_,label)) in enumerate(zip(images,items)):
        x=4+i*(w+6)
        draw.text((x+7,3),label,font=font,fill='#f1f1e8')
        board.paste(im,(x,40))
    board.save(review/filename,quality=95)

pair('whole.jpg',[(live/'ship-down.png','隔离实拍 · 登船侧展开'),(live/'ship-up.png','同机位 · 收到底')],720)
pair('belly.jpg',[(live/'belly-down.png','隔离实拍 · 低机位展开'),(live/'belly-up.png','同机位 · 舱门关闭')],740)
pair('section.jpg',[(out/'section-down.png','几何剖视 · 展开'),(out/'section-up.png','几何剖视 · 连杆向船首折叠')],710)
frames=[]
for i in range(21):
    with Image.open(live/f'side-{i:02d}.png') as im:
        frames.append(im.convert('RGB').resize((832,468),Image.Resampling.LANCZOS))
sample=Image.new('RGB',(416,234*4))
for i,f in enumerate((0,7,13,20)):sample.paste(frames[f].resize((416,234)),(0,234*i))
palette=sample.quantize(256)
anim=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames]
anim[0].save(review/'retraction.gif',save_all=True,append_images=anim[1:],duration=[850]+[80]*19+[1200],
             loop=0,optimize=False)
with Image.open(review/'retraction.gif') as im:assert im.is_animated and im.n_frames>=17
