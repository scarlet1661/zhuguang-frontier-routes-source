"""One unwarped three-way comparison; the selected image defines the crop."""
from pathlib import Path
import json
import sys
import math
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01RoofTurret842R1 import review as before

p=before.photo
case=p.EVIDENCE/HERE.name
ref=p.picture(before.CONCEPT).resize((650,480),Image.Resampling.LANCZOS)
selected=p.read(case/'selected-assets.json')
oldfolder=p.EVIDENCE/'K01RoofTurret842R2/shipping'/Path(selected['previous']).name/'1080'
folder=case/'shipping'/Path(selected['directory']).name/'1080'
old,cam,a=p.shipping(oldfolder,'roof-service.png')
new,cam2,b=p.shipping(folder,'roof-service.png')
assert cam==cam2 and old.size==new.size==(1920,1080)
p.OUT=case/'review'
panels=[('选定概念',ref),('上一版 · 实拍',old.crop(before.ROOF)),('本版 · 实拍',new.crop(before.ROOF))]
p.board('comparison.jpg',panels,550,406,3)
area=(109,150,430,417)
p.board('support-base.jpg',[(l,i.crop(area)) for l,i in panels],430,358,3)
# Visible edges traced on the selected reference in the original 650 x 480 crop.
# The same pixel coordinates are used on all images; no per-image registration.
arm_edges=[[(208,217),(186,245),(163,273),(142,300),(139,308),(139,325),
            (139,336),(149,344),(169,354),(246,324)],
           [(278,212),(264,228),(249,262),(238,294),(237,306),(240,317),(246,324)]]
base_edges=[[(170,352),(228,361),(305,358),(370,332),(387,316),(393,299)],
            [(128,365),(143,376),(163,383),(186,386),(229,388),(305,385),(378,357)]]


def dashed(draw, trace, colour):
    phase=0.
    for (x,y),(xx,yy) in zip(trace,trace[1:]):
        length=math.hypot(xx-x,yy-y)
        for step in range(math.ceil(length*3)):
            t=step/3
            if (phase+t)%7<4.2:
                u=3*(x+(xx-x)*t/length);v=3*(y+(yy-y)*t/length)
                draw.ellipse((u-1.5,v-1.5,u+1.5,v+1.5),fill=colour)
        phase+=length


traced=[]
for label,im in panels:
    large=im.resize((1950,1440),Image.Resampling.LANCZOS)
    draw=ImageDraw.Draw(large)
    for line in arm_edges: dashed(draw,line,'#f5a85c')
    for line in base_edges: dashed(draw,line,'#52d7df')
    region=tuple(3*v for v in area)
    traced.append((label,large.crop(region)))
p.board('trace-overlay.jpg',traced,430,358,3)
q=p.OUT/'clay'
p.board('grey.jpg',[(l,p.picture(q/(n+'.png'))) for l,n in [
    ('原机位 · 灰模','roof'),('大臂外侧 · 灰模','near'),('反侧 · 灰模','reverse')]],440,325,3)
(p.OUT/'comparison.json').write_text(json.dumps(dict(before=a,after=b,reference=str(before.CONCEPT),
    referenceSHA256=p.sha(before.CONCEPT),crop=before.ROOF,detail=area,camera=cam),indent=2),encoding='utf8')
