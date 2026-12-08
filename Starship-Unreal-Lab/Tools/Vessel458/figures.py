"""Native motion evidence diagrams, no rendered gameplay claim."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Vessel458';O=E/'figures';O.mkdir(exist_ok=True)
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from PIL import Image,ImageDraw,ImageFont
n=read(E/'native/20261111-151646-934182/native.json')
font=lambda s:ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',s)
def base(title):
 im=Image.new('RGB',(1400,820),'#101c27');d=ImageDraw.Draw(im);d.text((40,25),title,font=font(29),fill='#e0ecf3');d.text((40,75),'MAIN458 · 原生动作记录的 CPU 数据图 · 非游戏实拍',font=font(20),fill='#8eaebf');return im,d
im,d=base('两处制冷柜：同一动作，按实际工位对准')
for i,s in enumerate(n['sites']):
 x=100+i*680;y=210
 d.rectangle((x+355,y,x+410,y+340),fill='#3d5966',outline='#8eaebf',width=3)
 d.rectangle((x+355,y+85,x+368,y+170),fill='#91b4bd')
 d.rounded_rectangle((x+20,y+170,x+180,y+340),radius=18,fill='#2b444f',outline='#68cad8',width=3)
 d.line((x+145,y+195,x+225,y+160,x+290,y+150,x+348,y+150),fill='#d4b77e',width=8)
 d.ellipse((x+337,y+139,x+359,y+161),outline='#e7d7b2',width=3)
 d.text((x,y-55),'制冷柜 '+('A' if i==0 else 'B'),font=font(26),fill='#e0ecf3')
 d.text((x+5,y+385),f"站位：({s['stand'][0]:.0f}, 226.8) cm",font=font(21),fill='#b7cedb')
 d.text((x+5,y+425),f"探头距面板：{s['panelGapCm']:.2f} cm",font=font(21),fill='#e7d7b2')
d.text((40,725),'示意结构不按比例；数值取自 Unreal 中实际骨骼变换和接触见证点。',font=font(20),fill='#91acbd')
d.text((40,767),'机器人站位按现有挂点向柜体靠近 6.8 cm；柜体、骨架和动作均未重做。',font=font(20),fill='#91acbd')
im.save(O/'service-contact.png')
im,d=base('玩家接手：先收臂，再离开工位')
t=[x for x in n['trace'] if x['site']=='cooling_a']
begin=next(x['frame'] for x in t if x['work']>.999)
release=next(x['frame'] for x in t if x['frame']>begin and x['releasing'])
end=next(x['frame'] for x in t if x['frame']>release and x['fold']>.999)
rows=[x for x in t if begin<=x['frame']<=end]
# Navigation samples use0.1s; work samples use1/30s. Plot frame index explicitly.
x=lambda f:100+(f-begin)/(end-begin)*1200
for y in [190,390,530,680]:d.line((100,y,1300,y),fill='#354b59')
d.text((40,130),'伸臂量（1 完全伸出 / 0 收妥）',font=font(21),fill='#e0b86d')
d.line([(x(q['frame']),390-200*q['work']) for q in rows],fill='#e0b86d',width=4)
d.text((40,455),'离开工位的水平距离',font=font(21),fill='#64cddd')
origin=rows[0]['feet'];dist=lambda q:sum((q['feet'][k]-origin[k])**2 for k in (0,1))**.5
mx=max(dist(q) for q in rows);d.line([(x(q['frame']),680-150*dist(q)/mx) for q in rows],fill='#64cddd',width=4)
d.line((x(release),175,x(release),685),fill='#8aa6b6',width=2)
d.text((x(release)+10,410),'接手触发',font=font(20),fill='#c5d7e2')
d.text((100,690),'接触保持',font=font(17),fill='#9bb3c1');d.text((1170,690),'返回收起',font=font(17),fill='#9bb3c1')
d.text((40,745),'横轴为原生采样帧顺序。收臂期间原地停稳；完整往返未改维修进度或写入存档。',font=font(19),fill='#a6bfce')
im.save(O/'takeover-return.png')
write(O/'index.json',[dict(path=str(p),sha256=sha(p),type='CPU diagram from native transforms and telemetry, not gameplay') for p in sorted(O.glob('*.png'))])
