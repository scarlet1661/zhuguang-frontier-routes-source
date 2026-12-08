"""CPU plots of native collision/movement observations, never gameplay screenshots."""
import math,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Vessel453'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
run=read(E/'native-current.json');assert run['passed'];result=read(Path(run['folder'])/'native.json')
scene=read(E/'scene.json');routes={r['id']:r for r in read(E/'routes.json')['routes']};walks={w['route']:w for w in result['walks']}
OUT=E/'figures';OUT.mkdir(exist_ok=True)
def font(n):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
def base(title,sub):
    im=Image.new('RGB',(1500,900),'#12212b');d=ImageDraw.Draw(im)
    d.text((40,25),title,font=font(32),fill='#e5eff0');d.text((40,78),sub,font=font(21),fill='#acc2cb');return im,d
def path(w):return [routes[w['route']]['points'][0]]+[s['feet'] for s in w['trace']]+[w['finalFeet']]
im,d=base('MAIN453  雪鸮舱内通路已走通','CPU 原生碰撞 / CharacterMovement 轨迹 · 非游戏实拍 · 角色半径 32 cm、高 178 cm')
def xy(p):return (80+(p[0]+1600)*.49,505-p[1]*.33)
for b in scene['boxes']:
    a,z=b['min'],b['max']
    if a[2]>=160 or z[2]<=-30:continue
    p=xy(a);q=xy(z);d.rectangle((min(p[0],q[0]),min(p[1],q[1]),max(p[0],q[0]),max(p[1],q[1])),fill='#2c414b',outline='#48616c')
for p in scene['convex']:
    if p['part'] or 'stair' not in p['id']:continue
    v=p['vertices'];a=[min(t[k] for t in v) for k in range(3)];b=[max(t[k] for t in v) for k in range(3)]
    q,r=xy(a),xy(b);d.rectangle((q[0],r[1],r[0],q[1]),outline='#9aacb5',width=1)
colors={'boarding':'#e9b45e','pilot':'#e9b45e','port_transfer_aisle':'#bda8ea'}
for id,w in walks.items():
    color=colors.get(id,'#6fd0b8');d.line([xy(p) for p in path(w)],fill=color,width=3)
    x,y=xy(w['finalFeet']);d.ellipse((x-5,y-5,x+5,y+5),fill=color)
for label,p in [('登船',[160,800,0]),('驾驶座',[780,-145,0]),('备件 / 机器人',[20,-370,0]),('左舷转运通道',[-700,-360,0]),('右舷检修通道',[-650,270,0]),('推进检修',[-1475,0,0])]:
    x,y=xy(p);d.text((x-12,y-26),label,font=font(18),fill='#e4e9ea')
for i in range(4):
    x,y=xy([-220-260*i,-10,0]);d.text((x-20,y-10),str(i+1),font=font(24),fill='#bac8d0')
d.text((40,790),'通过：登船、驾驶座、备件点、机器人停放点、两制冷柜、两推进工位及四货位检修面。',font=font(23),fill='#dbe9e8')
d.text((40,834),'只验证角色通行；机器人轮速/派工、搬运车、机构安全联锁及完整游戏实拍仍待接入。',font=font(21),fill='#acc2cb')
im.save(OUT/'walk-routes.png')
im,d=base('MAIN453  登船阻挡已在工程碰撞层修正','原生胶囊移动轨迹 · 作者船壳与冻结包未改 · 灰色为原提案封住门洞的碰撞区域')
def yz(p):return (150+(820-p[1])*1.72,690-(p[2]+260)*.80)
old=read(E/'native/20261111-125213-380850/native.json');before=next(w for w in old['walks'] if w['route']=='boarding')
pa,pb=yz([0,682.2,-30]),yz([0,382.2,370]);d.rectangle((pa[0],pb[1],pb[0],pa[1]),fill='#493f43',outline='#b17b7b',width=2)
d.text((pa[0]+10,pb[1]+12),'原碰撞盒：门洞也被封住',font=font(20),fill='#e7b3b3')
d.line([yz([0,820,-260]),yz([0,200,-260])],fill='#72848c',width=3)
d.line([yz([0,438,-30]),yz([0,200,-30])],fill='#72848c',width=3)
d.line([yz(p) for p in path(before)],fill='#ed8a85',width=5)
walk=walks['boarding'];d.line([yz(p) for p in path(walk)],fill='#74d3b8',width=5)
p=before['finalFeet'];x,y=yz(p);t=yz([p[0],p[1],p[2]+178]);d.rounded_rectangle((x-32*.80,t[1],x+32*.80,y),radius=25,outline='#ed8a85',width=2)
d.ellipse((x-7,y-7,x+7,y+7),fill='#ed8a85');d.text((x-112,y+12),'修正前停住',font=font(19),fill='#edaaa4')
samples=path(walk)
for j in [2,len(samples)//2,len(samples)-2]:
    p=samples[j];foot=yz(p);top=yz([p[0],p[1],p[2]+178]);rad=32*.95
    d.rounded_rectangle((foot[0]-rad,top[1],foot[0]+rad,foot[1]),radius=rad,outline='#7ccdbb',width=2)
for value in (-260,-30,100,212):
    y=yz([0,820,value])[1];d.text((40,y-12),f'Z {value}',font=font(18),fill='#b7c7cf')
d.text((200,722),'地面 → 38°登船坡道 → 外气闸 → 打开的内门 → 主甲板',font=font(26),fill='#e3edeb')
d.text((40,790),'按 keepOpen 的实际门洞裁分静态碰撞；活动门板关闭时仍能挡住角色，打开后可通行。',font=font(23),fill='#dbe9e8')
d.text((40,836),'绿色：修正后实际移动；红色：修正前停在坡道中途。不是 GPU 或玩家客户端验收。',font=font(21),fill='#acc2cb')
im.save(OUT/'boarding-profile.png')
write(E/'figures.json',dict(type='CPU plots from native physics reports; not gameplay images',images=[dict(path=str(p),sha256=sha(p)) for p in sorted(OUT.glob('*.png'))]))
print(str(OUT))
