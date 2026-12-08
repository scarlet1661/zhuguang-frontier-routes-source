"""Small CPU diagrams from actual native layout output, not gameplay screenshots."""
import sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Vessel449'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
run=read(E/'native-current.json');assert run['passed'];native=Path(run['folder'])
OUT=E/'figures';OUT.mkdir(exist_ok=True)
font_path=Path('C:/Windows/Fonts/msyh.ttc')
def font(size):return ImageFont.truetype(str(font_path),size)
def base(title,subtitle):
 im=Image.new('RGB',(1440,760),'#101d26');d=ImageDraw.Draw(im)
 d.text((48,30),title,font=font(34),fill='#eef5f4');d.text((48,85),subtitle,font=font(21),fill='#aabdc8')
 return im,d
def arrow(d,points,color='#79d1c1',width=5):
 d.line(points,fill=color,width=width);x,y=points[-1];x0,y0=points[-2];dx,dy=x-x0,y-y0
 import math
 t=math.atan2(dy,dx);s=12
 d.polygon([(x,y),(x-s*math.cos(t-.5),y-s*math.sin(t-.5)),(x-s*math.cos(t+.5),y-s*math.sin(t+.5))],fill=color)
im,d=base('MAIN449  ·  货位从固定索引改为船型定义','CPU 原生规划结果 · 非游戏实拍 · 雪鸮尚未安装或开放购买')
old=read(native/'legacy-comparison.json');assert old['passed'] and old['comparisons']==24
d.text((48,150),'红隼 K-01：保持现有装载顺序',font=font(27),fill='#e5eaea')
for i,(units,label) in enumerate([(8,'货位 1'),(8,'货位 2'),(8,'货位 4'),(4,'货位 3'),(4,'货位 5')]):
 x=48+i*266;d.rounded_rectangle((x,207,x+242,330),12,fill='#263e4c',outline='#6c8fa2',width=2)
 d.text((x+18,220),label,font=font(22),fill='#d8e5e8');d.text((x+18,260),f'{units} U',font=font(30),fill='#a8dbc9')
d.text((48,350),'通用 24 / 28 / 32 U；冷链 20 / 24 / 28 U。24 组装载结果与旧实现一致。',font=font(22),fill='#b5c9d4')
d.text((48,420),'雪鸮 C-03：四个完整冷藏货位',font=font(27),fill='#e5eaea')
samples=read(native/'snowowl-layouts.json')['samples'];full=next(x['packed']['bays'] for x in samples if x['units']==32)
for i,bay in enumerate(full):
 x=48+i*333;d.rounded_rectangle((x,478,x+308,610),12,fill='#1d514f',outline='#88cec2',width=2)
 d.text((x+18,491),f'冷藏位 {i+1}',font=font(22),fill='#eef2eb');d.text((x+18,537),f"{bay['units']} U",font=font(30),fill='#c2f0d4')
d.text((48,640),'第 3 个货位不再继承红隼“上层 4 U”的规则；32 U 仅为灰模试件容量。',font=font(22),fill='#b5c9d4')
d.text((48,706),'依据：legacy-comparison.json / snowowl-layouts.json',font=font(17),fill='#8298a6');im.save(OUT/'cargo-layout.png')
im,d=base('MAIN449  ·  委托货与自营货仍各有归属','CPU 原生混装输出 · 非游戏实拍 · 本图不代表已验证的实体装卸通路')
bays=read(native/'snowowl-mixed.json')['bays'];contract=trade=0
for i,bay in enumerate(bays):
 x=55+i*345;d.text((x,171),f'冷藏位 {i+1}',font=font(25),fill='#e8edeb')
 for j,cell in enumerate(bay['cells']):
  is_contract=cell.get('role')=='contract';contract+=is_contract;trade+=cell.get('role')=='trade'
  xx=x+(j%2)*143;yy=227+(j//2)*68
  d.rounded_rectangle((xx,yy,xx+129,yy+54),7,fill='#d2a65d' if is_contract else '#4faca1')
  d.text((xx+23,yy+11),'委托' if is_contract else '自营',font=font(20),fill='#11212a')
assert (contract,trade)==(20,12)
d.text((55,539),'20 U 委托货 + 12 U 自营货 = 32 U；数量、标签和所有权保持。',font=font(26),fill='#e8edeb')
d.text((55,600),'几何交给 Claude：固定冷藏柜留船，货箱经内部通道与自带货梯进出。',font=font(22),fill='#b5c9d4')
d.text((55,648),'下一关：灰模装配、净空、实际装卸；尚未提供新船可玩入口。',font=font(22),fill='#b5c9d4')
d.text((55,706),'依据：snowowl-mixed.json / ART-SHIP-C03-greybox-main449.json',font=font(17),fill='#8298a6');im.save(OUT/'cargo-ownership.png')
write(E/'figures.json',dict(type='CPU diagrams generated from native reports; not GPU/player snapshots',images=[dict(path=str(p),sha256=sha(p)) for p in sorted(OUT.glob('*.png'))]))
print(str(OUT))
