"""Two small native-data diagrams; explicitly not game screenshots."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Vessel464'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from PIL import Image,ImageDraw,ImageFont
O=E/'figures';O.mkdir(exist_ok=True)
r=read(Path(read(E/'native-current.json')['folder'])/'native.json');assert r['passed']
states={x['id']:x for x in r['states'] if 'id' in x}
def font(n):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
def base(title):
 im=Image.new('RGB',(1300,820),'#10212a');d=ImageDraw.Draw(im)
 d.text((36,24),title,font=font(31),fill='#e2eef2')
 d.text((36,74),'MAIN464 · 原生数据说明图，非游戏实拍',font=font(23),fill='#9eb9c5')
 return im,d
im,d=base('雪鸮：柜内备件已能领用，并用于推进抢修')
for i,(id,title) in enumerate([('cabinet-stock','柜内备件'),('issue-failed','保存失败'),('issued','领用成功'),('repair-completed','临修完成')]):
 s=states[id];x=36+i*315
 d.rounded_rectangle((x,160,x+292,540),radius=12,fill='#193440',outline='#527382',width=2)
 d.text((x+18,190),title,font=font(29),fill='#e2eef2')
 d.text((x+18,268),f"柜内 {s['stock']} 件",font=font(27),fill='#73d0c4')
 d.text((x+18,322),f"随身 {int(s['held'])} 件",font=font(27),fill='#73d0c4')
 d.text((x+18,406),f"余额 {s['credits']} CR",font=font(24),fill='#ddb77a')
d.text((36,588),'右推进：67% → 隔离 → 83% 临修；完工消耗一件，不再扣款。',font=font(25),fill='#d5e4e9')
d.text((36,644),'拒写保持库存与原文件；原位重试一次，退出重进保持修复结果。',font=font(25),fill='#d5e4e9')
d.text((36,746),'严重损伤仍需港修。柜体保持封闭灰模，本轮未新增取物动画。',font=font(23),fill='#9eb9c5')
p=O/'kit-and-repair.png';im.save(p)
im,d=base('雪鸮舱内导览使用本船实际货位与工位')
deck=states['deck']['data'];x0,y0,x1,y1=deck['bounds'];scale=.245;left=520;top=152
def point(x,y):return (left+(y-y0)*scale,top+(x1-x)*scale)
d.rectangle((*point(x1,y0),*point(x0,y1)),fill='#17313b',outline='#527382',width=2)
for i,q in enumerate(deck['regions'],1):
 a=point(q['max'][0],q['min'][1]);b=point(q['min'][0],q['max'][1]);d.rectangle((*a,*b),fill='#2e6268',outline='#6dbfb7',width=2);d.text((a[0]+9,a[1]+6),str(i),font=font(23),fill='#e6f4f2')
for q in deck['markers']:
 px,py=point(*q['position'][:2]);d.ellipse((px-5,py-5,px+5,py+5),fill='#e8b971')
 labelx=295 if q['position'][1]<0 else 820;d.line((px,py,labelx-10 if labelx>px else labelx+160,py),fill='#527382',width=2)
 d.text((labelx,py-17),q['label'],font=font(25),fill='#d9eaed')
d.text((70,500),'四个货位\n左舷转运\n右舷检修',font=font(25),fill='#95b8c5',spacing=15)
d.text((820,640),'不再套用红隼房间名\n标点随船型坐标转换',font=font(24),fill='#95b8c5',spacing=14)
p=O/'c03-deck-guide.png';im.save(p)
write(O/'index.json',[dict(path=str(p),sha256=sha(p),kind='native-data CPU diagram, not gameplay') for p in sorted(O.glob('*.png'))])
