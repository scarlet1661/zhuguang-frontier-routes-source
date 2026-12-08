"""Two CPU evidence charts, not game screenshots."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]; E=LAB/'Automation/Evidence/Vessel457'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from PIL import Image,ImageDraw,ImageFont
O=E/'figures';O.mkdir(exist_ok=True)
def font(s):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',s)
def canvas(title):
 im=Image.new('RGB',(1400,840),'#101c27');d=ImageDraw.Draw(im)
 d.text((40,25),title,font=font(30),fill='#e1edf4')
 d.text((40,75),'MAIN457 · Unreal 原生记录的 CPU 数据图 · 非游戏实拍',font=font(20),fill='#8aaabc')
 return im,d
n=read(E/'native/20261111-144900-987110/native.json')
im,d=canvas('雪鸮：保留港口地面，按船型计算停泊高度')
c=n['ports'][0]['cases'][0]
def yz(y,z):return (700+y*.19,630-(z-c['floorCm'])*.19)
# Actual whole-vessel bounds are deliberately shown as an envelope, not a model.
for key,color,title in [('navigation','#3d6b7e','收拢包络'),('expanded','#e0b86d','门梯 / 货梯展开包络')]:
 a,b=c[key+'Min'],c[key+'Max']; p,q=yz(a[1],b[2]),yz(b[1],a[2]);d.rectangle((*p,*q),outline=color,width=4)
 d.text((900,500 if key=='navigation' else 545),title,font=font(20),fill=color)
floor=c['floorCm'];d.line((150,630,1250,630),fill='#a1b7c4',width=3)
d.text((150,650),'机库原生地面 Z −163.50 cm',font=font(22),fill='#c7d7df')
d.text((150,220),'船体原点抬高 98.50 cm',font=font(25),fill='#e1edf4')
d.text((150,265),'部署最低点保留 2 cm 地面余量',font=font(22),fill='#e0b86d')
d.text((150,315),'闭门阻挡；开门后，两端各 120 m 进出路径通过',font=font(22),fill='#85d3bd')
d.text((40,735),'三个机库：启明 / 远望 / 麦穗。五个港坪：青禾 / 石脊 / 北辰 / 矿带 / 寂静中继。',font=font(20),fill='#bed0db')
d.text((40,782),'港坪验证现行允许地面范围的两端；仍待完整游戏按实际港口高度接入。',font=font(19),fill='#8aaabc')
im.save(O/'port-berth.png')
n=read(E/'native/20261111-145658-958189/native.json');tr=n['trace'];last=n['frames']
im,d=canvas('货梯联动：8 U 装入 → 卸出 → 归位')
x=lambda f:110+f/last*1170
for y in [190,360,510,680]:d.line((110,y,1280,y),fill='#354b59',width=1)
d.text((40,125),'货梯 t（0 收拢 / 1 落地）',font=font(21),fill='#5bcde0')
for y,s in [(190,'1'),(360,'0'),(510,'8'),(680,'0')]:d.text((75,y-12),s,font=font(17),fill='#9eb6c5')
d.line([(x(t['frame']),360-170*t['platform']) for t in tr],fill='#5bcde0',width=4)
d.text((40,415),'卸货待入库 U（只显示卸货段）',font=font(21),fill='#e6bd76')
pts=[(x(t['frame']),680-170*t['pending']/8) for t in tr if t['outbound']]
if len(pts)>1:d.line(pts,fill='#e6bd76',width=4)
d.text((110,690),'0 s',font=font(17),fill='#9eb6c5');d.text((1180,690),f'{last/30:.1f} s',font=font(17),fill='#9eb6c5')
d.text((40,740),f"原生铰点最大差 {n['supportJointMaxCm']:.4f} cm；采样轮底差最大 {n['maxWheelGapCm']:.4f} cm。",font=font(21),fill='#e1edf4')
d.text((40,787),'已复用完整卸货实测；装货目标货位断言更正后，仅补测装入段。',font=font(19),fill='#8aaabc')
im.save(O/'lift-cycle.png')
write(O/'index.json',[dict(path=str(p),sha256=sha(p),type='CPU evidence chart, not gameplay screenshot') for p in sorted(O.glob('*.png'))])
