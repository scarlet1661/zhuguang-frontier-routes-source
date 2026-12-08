"""Present the complete assembly and the longitudinal section at the same two poses."""
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

out=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01ForeFootLock897'
old=out.parent/'K01ForeFootA896'
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',23)
def plate(name,items):
    w,h=620,371
    img=Image.new('RGB',(1260,h+50),'#1b2426')
    d=ImageDraw.Draw(img)
    for i,(path,label) in enumerate(items):
        x=6+i*630
        d.text((x+7,6),label,font=font,fill='#eeeee6')
        with Image.open(path) as im:img.paste(im.convert('RGB').resize((w,h),Image.Resampling.LANCZOS),(x,43))
    img.save(out/name,quality=94)
plate('boarding-side.jpg',[(old/'mounted.png','A1 · 展开止挡'),(out/'mounted.png','A2 · 前连杆增设横向落地锁')])
plate('downlock-section.jpg',[(out/'bore-engaged.png','落地锁住 · 锁销穿过铜套'),(out/'bore-withdrawn.png','解锁到位 · 锁销退出，脚仍在地面')])
frames=[]
for i in range(41):
    with Image.open(out/f'cycle-{i:02}.png') as im: frames.append(im.convert('RGB'))
sample=Image.new('RGB',(360,645))
for j,i in enumerate([0,16,40]):sample.paste(frames[i].resize((360,215)),(0,215*j))
pal=sample.quantize(256)
palframes=[im.quantize(palette=pal,dither=Image.Dither.NONE) for im in frames]
seq=[*range(41),*range(39,0,-1)]
palframes[0].save(out/'downlock-cycle.gif',save_all=True,append_images=[palframes[i] for i in seq[1:]],
                  duration=[750 if i in (0,40) else 260 if i==11 else 55 for i in seq],loop=0,optimize=False)
with Image.open(out/'downlock-cycle.gif') as im:assert im.is_animated and im.n_frames>=68
print('PREVIEWS',len(frames),'source poses')
