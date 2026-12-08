"""Two CPU result diagrams from native receipts; never labeled gameplay images."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Vessel462'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from PIL import Image,ImageDraw,ImageFont
O=E/'figures';O.mkdir(exist_ok=True)
main=read(E/'native/20261111-165713-368084/native.json')
flight=read(E/'native/20261111-171304-328596/native.json')
old=read(E/'native/20261111-171016-915042/native.json')
assert main['passed'] and flight['passed']
def font(n):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
def base(title):
 im=Image.new('RGB',(1440,760),'#10212a');d=ImageDraw.Draw(im)
 d.text((42,30),title,font=font(32),fill='#e2eef2')
 d.text((42,83),'MAIN462 · 原生无图形运行数据说明图，非游戏实拍',font=font(23),fill='#a0b8c5')
 return im,d
im,d=base('雪鸮已接到完整地图的读档、换船与装货入口')
states={x['id']:x for x in main['states']}
for i,(key,label) in enumerate([('loaded-c03','读档：雪鸮'),('k01','换回红隼'),('c03-again','再换雪鸮'),('loaded-water','装入净水')]):
 x=42+i*347;s=states[key]
 d.rounded_rectangle((x,170,x+316,485),radius=12,fill='#193440',outline='#59727e',width=2)
 d.text((x+22,197),label,font=font(28),fill='#e2eef2')
 d.text((x+22,263),f"{s['bays']} 个实物货位",font=font(25),fill='#75d2c7')
 d.text((x+22,318),f"余额 {s['credits']} CR",font=font(25),fill='#e4b577')
 d.text((x+22,388),'搬运车已归位' if key=='loaded-water' else '钱包随玩家保留',font=font(22),fill='#d5e3e9')
 if i<3:d.text((x+320,300),'→',font=font(24),fill='#e4b577')
d.text((42,535),'拒写：保留原船和原档；重试成功后才替换船体。',font=font(27),fill='#d5e3e9')
d.text((42,589),'净水 1 U 花费 39 CR，实际完成货梯装载；重进仍保留货物。',font=font(27),fill='#d5e3e9')
d.text((42,674),'当前为隔离工程验证。桌面 MAIN448 未更新，雪鸮尚未向玩家开放。',font=font(23),fill='#a0b8c5')
p=O/'normal-map-handover.png';im.save(p)
im,d=base('切换港口时，同步船体与舱内人员的高度基准')
before=next(x for x in old['states'] if x['id']=='surface-ground')
after=next(x for x in flight['states'] if x['id']=='surface-ground')
for i,(s,label,color) in enumerate([(before,'修正前：仍沿用机库高度','#d89172'),(after,'修正后：按地表港基准','#75d2c7')]):
 x=70+i*700;floorY=490;gap=s['gearDatumCm']-s['floorCm'];top=floorY-gap*38
 d.text((x,158),label,font=font(28),fill=color)
 d.line((x,490,x+590,490),fill='#9aa9b0',width=4)
 d.rectangle((x+80,top-110,x+460,top-65),fill='#385566',outline=color,width=3)
 for dx in (150,390):
  d.line((x+dx,top-65,x+dx,top-8),fill=color,width=10)
  d.line((x+dx-30,top,x+dx+30,top),fill=color,width=8)
 d.line((x+515,top,x+515,floorY),fill=color,width=3)
 d.text((x+390,530),f'离地 {gap:.2f} cm',font=font(28),fill=color)
 d.text((x,583),f"地坪 Z = {s['floorCm']:.2f} cm",font=font(23),fill='#a0b8c5')
d.text((42,644),'玩家、机器人及缓存地面同步平移；不重置机器人，不把位移计入轮速。',font=font(25),fill='#d5e3e9')
d.text((42,694),'示意图放大了高度差，不表示真实画面比例。退出重进后的基准一致。',font=font(22),fill='#a0b8c5')
q=O/'port-height-reference.png';im.save(q)
write(O/'index.json',[dict(path=str(v),sha256=sha(v),kind='native receipt CPU diagram, not gameplay') for v in (p,q)])
