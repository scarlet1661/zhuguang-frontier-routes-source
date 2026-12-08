"""Fold the depth-tested design into the berth photo and draw the local feed sequence."""
from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont

ev=Path(__file__).resolve().parents[2]/'Automation/Evidence'
out=ev/'FeedPocket629'
data=json.loads((out/'study.json').read_bytes())
photo=Image.open(ev/'Mouth624/terminal/shipping/720/berth-wide.png').convert('RGBA')
with np.load(out/'berth-wide.npz') as a: layer=Image.fromarray(a['rgba'])
assert layer.size==photo.size
combined=Image.alpha_composite(photo,layer).convert('RGB')
def label(draw,pos,words,size=20,color='#e5e8e7'):
    draw.text(pos,words,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size),fill=color)
bg='#182026'
panel=Image.new('RGB',(1280,782),bg)
panel.paste(combined,(0,62))
d=ImageDraw.Draw(panel)
label(d,(18,10),'砾环泊位  /  台脚接料口',26)
label(d,(668,17),'MAIN624 实拍底图  +  CPU 设备示意，无引擎照明',19,'#b6c6c9')
panel.save(out/'泊位接料概念.jpg',quality=95,subsampling=0)

verts=[];facets=[];group=None
for row in (out/'feed-pocket-concept.obj').read_text('ascii').splitlines():
    tok=row.split()
    if tok[0]=='v':verts.append(list(map(float,tok[1:])))
    elif tok[0]=='g':group=tok[1]
    elif tok[0]=='f':facets.append((group,np.array([verts[int(k)-1] for k in tok[1:]])))
diagram=Image.new('RGB',(1060,620),bg);d=ImageDraw.Draw(diagram)
label(d,(30,18),'采面脚下的第一道装料工序',31)
label(d,(32,71),'站点几何示意　 /　岩侧导料槽 → 受料斗 → 短输送带 → 矿箱',19,'#aebfc5')
colors={'chute':(154,133,93),'pocket':(183,149,100),'frame':(116,139,144),
        'belt':(109,108,102),'rail':(185,160,111),'skip':(159,129,90),'sleeve':(108,125,129)}
def pt(v):
    x,y,z=v
    return (120+(x+176)*28+(y-107)*11,331-z*24-(y-107)*12+(x+176)*1.6)
view=np.array([11,-28,16.])
for g,t in sorted(facets,key=lambda pair:float(pair[1].mean(0)@view)):
    face=np.cross(t[1]-t[0],t[2]-t[0])
    face/=np.linalg.norm(face)
    rgb=tuple(np.uint8(np.array(colors[g])*(.55+.45*abs(face@np.array([.5,-.55,.67])))))
    d.polygon([pt(v) for v in t],fill=rgb)
for xyz,x,y,word in [(data['lip'][1],102,131,'贴岩入口'),([-171,107,1.4],89,441,'受料斗'),([-160,107,.7],480,195,'上行输送带'),(data['skipLip'],779,455,'可卸矿箱')]:
    pos=pt(xyz)
    d.line([pos,(x+32,y+29)],fill='#c2cdd1',width=1)
    d.ellipse((pos[0]-2,pos[1]-2,pos[0]+2,pos[1]+2),fill='#f9dc9b')
    label(d,(x,y),word,19)
label(d,(33,523),'短带斜长 %.1f m，导料套筒跨过带端与箱口之间 %.1f m 的高差。'%(data['beltMetres'],data['dropToSkipM']),21)
label(d,(33,566),'矿箱到破碎机顶斗仍有 %.1f m 水平距离、%.1f m 高差，后续运输待设计。'%(data['remainingHorizontalM'],data['remainingRiseM']),18,'#b4c3c5')
diagram.save(out/'台脚装料工序.png')
