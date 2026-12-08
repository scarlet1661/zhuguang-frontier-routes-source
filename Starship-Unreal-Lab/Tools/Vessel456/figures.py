"""Small diagrams of the recorded native route, not rendered gameplay."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Vessel456'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from PIL import Image,ImageDraw,ImageFont
cur=read(E/'native-current.json'); n=read(Path(cur['folder'])/'native.json')
prior=read(E/'native/20261111-141624-192196/native.json')
scene=read(LAB/'Automation/Evidence/Vessel455/repair-scene.json')
O=E/'figures';O.mkdir(exist_ok=True)
font=lambda s:ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',s)
def canvas(title):
 im=Image.new('RGB',(1400,860),'#101c27');d=ImageDraw.Draw(im);d.text((40,28),title,font=font(28),fill='#e2eef4');d.text((40,72),'MAIN456 · Unreal 原生记录的 CPU 数据图 · 非游戏实拍',font=font(19),fill='#88a7ba');return im,d
def xy(p):return (90+(p[0]+1500)*.61,140+(450-p[1])*.62)
im,d=canvas('雪鸮：机器人主甲板路线')
for box in scene['boxes']:
 a,b=box['min'],box['max']
 if b[2]<=-29 or a[2]>=155:continue
 p,q=xy([a[0],b[1]]),xy([b[0],a[1]])
 p=(max(35,p[0]),max(120,p[1]));q=(min(1355,q[0]),min(695,q[1]))
 if p[0]>=q[0] or p[1]>=q[1]:continue
 d.rectangle((*p,*q),fill='#273c4b',outline='#3b5362')
colors=['#49c5de','#a5da83','#edbd70','#d29de3','#e0e6ef']
route_rows=[(r,prior['trace']) for r in prior['routes'][:4]]+[(n['routes'][-1],n['trace'])]
for i,(r,trace) in enumerate(route_rows):
 points=[xy(t['feet']) for t in trace if r['startFrame']<=t['frame']<=r['endFrame']]
 if len(points)>1:d.line(points,fill=colors[i%5],width=4)
 p=xy(r['target']);d.ellipse((p[0]-7,p[1]-7,p[0]+7,p[1]+7),fill=colors[i%5]);d.text((p[0]+10,p[1]-8),str(i+1),font=font(18),fill='#ffffff')
labels=['制冷柜 A','制冷柜 B','右推进检修位','左推进检修位','让行后返回停放点']
for i,(r,_) in enumerate(route_rows):d.text((45+i%3*450,720+i//3*39),f'{i+1}  {labels[i]}  '+('到达' if r['passed'] else '受阻'),font=font(19),fill=colors[i%5])
d.text((45,814),'1–4 复用本轮已验路线；5 为归位修复后实测。到达工位不等于维修完成。',font=font(18),fill='#a7bac7')
im.save(O/'robot-route.png')
im,d=canvas('归位修复后：停放点定位容差 4 → 0.25 cm')
trace=n['trace'];last=max(t['frame'] for t in trace)
x=lambda f:85+f/last*1220
for y in [180,360,540,670]:d.line((85,y,1310,y),fill='#334955',width=1)
d.text((40,125),'收起 1 / 就绪 0',font=font(19),fill='#62d2e4')
d.line([(x(t['frame']),360-t['fold']*180) for t in trace],fill='#62d2e4',width=4)
d.text((40,395),'实际移动速度（cm/s）',font=font(19),fill='#edbd70')
speed=[]
for a,b in zip(trace,trace[1:]):
 dt=(b['frame']-a['frame'])*.1
 v=sum((a['feet'][k]-b['feet'][k])**2 for k in (0,1))**.5/dt
 speed.append((x(b['frame']),670-min(v,50)/50*200))
if speed:d.line(speed,fill='#edbd70',width=3)
d.text((85,680),'0 s',font=font(16),fill='#a7bac7');d.text((1190,680),f'{last*.1:.1f} s',font=font(16),fill='#a7bac7')
d.text((45,736),f"原生采样轮底差最大 {n['maxWheelGapCm']:.4f} cm；累计移动 {n['travelCm']/100:.1f} m。",font=font(22),fill='#e2eef4')
d.text((45,782),'本图为检修位往返及让行复测。保存写入次数：'+str(n['writes']),font=font(20),fill='#a7bac7')
im.save(O/'robot-motion.png')
write(O/'index.json',[dict(path=str(p),sha256=sha(p),type='CPU diagram from native engine telemetry; not a gameplay screenshot') for p in sorted(O.glob('*.png'))])
