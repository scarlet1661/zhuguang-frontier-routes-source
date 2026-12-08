"""Two diagrammatic port plans for discussion. All dimensions are illustrative."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

out=Path(__file__).resolve().parents[2]/'Automation/Evidence/PortConcept632'
out.mkdir(exist_ok=True)
img=Image.new('RGB',(1440,800),'#14222b')
d=ImageDraw.Draw(img)
ivory='#eef0e7'; dim='#a9bfca'; teal='#72d8c2'; amber='#f1bd71'
blue='#334c5a'; edge='#67808c'
def label(at,s,n=20,color=ivory):
    d.text(at,s,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n),fill=color)
def box(rect,fill=blue,stroke=edge,width=2):
    d.rounded_rectangle(rect,8,fill=fill,outline=stroke,width=width)
def arrow(points,color):
    d.line(points,fill=color,width=4)
    x,y=points[-1];dx,dy=x-points[-2][0],y-points[-2][1]
    length=(dx*dx+dy*dy)**.5
    ux,uy=dx/length,dy/length
    d.polygon([(x,y),(x-ux*15-uy*6,y-uy*15+ux*6),(x-ux*15+uy*6,y-uy*15-ux*6)],fill=color)
def parked(x,y,color):
    d.polygon([(x,y-40),(x+11,y-24),(x+16,y+7),(x+30,y+25),(x+28,y+32),(x+9,y+27),
               (x+7,y+37),(x-7,y+37),(x-9,y+27),(x-28,y+32),(x-30,y+25),
               (x-16,y+7),(x-11,y-24)],fill=color)
label((40,22),'如果玩家只是今天进港的其中一艘船',36)
label((42,83),'泊位布局概念  /  俯视，无比例。青色为本次分配的航路，琥珀色为其他船舶占用。',20,dim)
for x in (32,733): box((x,132,x+675,764),'#1b2d37','#48606d')
label((57,152),'石脊矿港   /   开放作业坪',28)
label((758,152),'北辰补给站   /   分布式机库',28)
label((57,206),'三处泊位共用后方的货运线，船从开阔侧进出。',19,dim)
label((758,206),'库门分布在站体不同侧面，各有独立进近方向。',19,dim)
box((108,282,631,350));label((269,300),'矿料转运站',21)
for x in (196,370,544):d.line((x,350,x,384),fill=edge,width=10)
for x,txt,tint in [(196,'01  装矿',amber),(370,'02  待靠',teal),(544,'03  待装',dim)]:
    box((x-66,384,x+66,516),'#293e48',tint,3)
    d.line((x-38,516,x+38,516),fill='#293e48',width=5)
    label((x-47,392),txt,18,tint)
parked(196,462,amber)
arrow([(487,659),(370,586),(370,453)],teal)
label((488,637),'进坪',19,teal)
label((58,707),'停着的货船、转运站和空泊位共同交代这里的用途。',19,dim)
box((986,360,1214,491));label((1021,403),'公共服务大厅',23)
for a,b in [((986,426),(937,426)),((1214,426),(1265,426)),((1100,360),(1100,335))]:
    d.line([a,b], fill=edge,width=18)
box((817,380,937,474),'#283b45',teal,3)
box((1265,380,1377,474),'#283b45',amber,3)
box((1025,256,1175,335),'#283b45',edge,3)
label((837,409),'A  短停',19,teal);label((1278,409),'C  货运',19,amber);label((1055,282),'B  补给',19,dim)
d.line((817,408,817,447),fill='#283b45',width=5)
arrow([(761,568),(781,479),(781,427),(828,427)],teal)
label((782,589),'获配 A 库',19,teal)
label((758,707),'下船后沿各自气闸进入同一服务大厅。',19,dim)
img.save(out/'泊位布局概念.png')
