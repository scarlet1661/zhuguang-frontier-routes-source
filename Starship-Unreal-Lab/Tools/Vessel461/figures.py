"""Small CPU evidence figure based on the real native movement trace."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Vessel461'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from PIL import Image,ImageDraw,ImageFont
R=read(E/'player-results.json');assert R['passed']
O=E/'figures';O.mkdir(exist_ok=True)
im=Image.new('RGB',(1460,850),'#10212a');d=ImageDraw.Draw(im)
def f(n):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
d.text((32,25),'雪鸮：从登船梯走到驾驶座，再安全离座',font=f(32),fill='#e2eef2')
d.text((32,78),'MAIN461 · 原生角色行走轨迹的 CPU 说明图，非游戏实拍',font=f(22),fill='#a0b8c5')
def project(p):return (90+(p[0]-100)*1.45,590-(p[1]+100)*.48)
pts=[project(x['feet']) for x in R['trace']]
d.rectangle((45,140,1240,665),outline='#4a687a',width=2)
if len(pts)>1:d.line(pts,fill='#65cec5',width=5)
for p,label,dx,dy in [([160,800,-260],'登船起点',20,-20),([160,200,-30],'进入主甲板',20,-30),([440,0,-30],'七级台阶',-40,20),([830,-72,100],'驾驶座侧方',-165,25)]:
    x,y=project(p);d.ellipse((x-7,y-7,x+7,y+7),fill='#e4b577');d.text((x+dx,y+dy),label,font=f(24),fill='#e2eef2')
d.text((1260,230),'船头',font=f(25),fill='#a0b8c5');d.text((1260,275),'→',font=f(42),fill='#e4b577')
d.text((45,702),'入座：看向且可达；外视返回保持座位；暂停时不执行交互。',font=f(25),fill='#d8e9f0')
d.text((45,752),'离座：原站位有障碍则留在座位，移开后恢复站立；不写存档。',font=f(25),fill='#d8e9f0')
p=O/'boarding-and-seat.png';im.save(p)
author=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p5-window-liner/views/pair-2-head-left.png'
write(O/'index.json',[dict(path=str(p),sha256=sha(p),kind='native movement CPU diagram, not gameplay'),dict(path=str(author),sha256=sha(author),kind='Claude CPU before/after, not gameplay')])
