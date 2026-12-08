"""Small result diagrams from native receipts, explicitly not game screenshots."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Vessel463'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from PIL import Image,ImageDraw,ImageFont
O=E/'figures';O.mkdir(exist_ok=True)
ui=read(E/'native/20261111-173512-743873/native.json');assert ui['passed']
service=read(E/'native/20261111-174813-704764/native.json')
assert [x['name'] for x in service['checks'] if not x['passed']]==['service executor reaches C03 diagnostic station without authorization']
robot=read(E/'native/20261111-175141-364512/native.json');assert robot['passed']
def font(n):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
def base(title):
 im=Image.new('RGB',(1440,760),'#10212a');d=ImageDraw.Draw(im)
 d.text((42,28),title,font=font(32),fill='#e2eef2')
 d.text((42,82),'MAIN463 · 原生运行数据说明图，非游戏实拍',font=font(23),fill='#a0b8c5')
 return im,d
im,d=base('建造与换船已经有正常 F2 入口')
states=[('yard:tab:build','建造完成','接收飞船'),('build:collect','确认接收','保存后登记所有权'),('fleet:quote','船队选择','确认换船'),('shipyard:confirm','雪鸮已换装','保留玩家钱包')]
for i,(_,title,tail) in enumerate(states):
 x=42+i*347
 d.rounded_rectangle((x,175,x+316,475),radius=12,fill='#193440',outline='#59727e',width=2)
 d.text((x+22,204),title,font=font(29),fill='#e2eef2')
 d.text((x+22,280),'雪鸮 C-03',font=font(26),fill='#75d2c7')
 d.text((x+22,365),tail,font=font(22),fill='#e4b577')
 if i<3:d.text((x+320,306),'→',font=font(24),fill='#e4b577')
d.text((42,530),'写盘失败保留报价与原船；重试只提交一次，Esc 可取消报价。',font=font(26),fill='#d5e3e9')
d.text((42,585),'已用实际 Slate 按钮回调与独立存档验证，退出重进恢复雪鸮。',font=font(26),fill='#d5e3e9')
d.text((42,681),'尚未发布普通客户端；桌面仍为 MAIN448。',font=font(24),fill='#a0b8c5')
p=O/'shipyard-flow.png';im.save(p)
im,d=base('雪鸮舱内服务按实际船型定位')
rows={x['station']:x for x in service['states'] if 'station' in x}
names={'engineering':'系统诊断台','pump':'冷却泵组','equipment':'备件柜'}
for i,key in enumerate(names):
 x=42+i*465;s=rows[key];v=s['pointCm']
 d.rounded_rectangle((x,162,x+435,505),radius=12,fill='#193440',outline='#59727e',width=2)
 d.text((x+22,192),names[key],font=font(31),fill='#75d2c7')
 d.text((x+22,260),'看向设备 → E 打开',font=font(25),fill='#e2eef2')
 d.text((x+22,313),'远离设备后不可操作',font=font(25),fill='#e2eef2')
 d.text((x+22,371),f"X {v[0]:.1f} / Y {v[1]:.1f} cm",font=font(22),fill='#a0b8c5')
 d.text((x+22,429),'实际库存：泵芯 0 件' if key=='equipment' else '复用现有设备屏',font=font(24),fill='#e4b577')
d.text((42,557),'机器人使用雪鸮工位；换回红隼后恢复红隼坐标。',font=font(27),fill='#d5e3e9')
d.text((42,615),'只验证交互、定位和库存读数；屏幕清晰度仍需真实客户端验收。',font=font(25),fill='#d5e3e9')
d.text((42,681),'图中坐标为本次启明港原生测试的世界坐标。',font=font(23),fill='#a0b8c5')
q=O/'cabin-service-binding.png';im.save(q)
write(O/'index.json',[dict(path=str(v),sha256=sha(v),kind='native receipt diagram; not gameplay capture') for v in (p,q)])
