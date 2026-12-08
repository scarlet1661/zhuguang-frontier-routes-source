"""CPU plots of native trace output; neither screenshots nor accepted ship layout."""
import sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Cargo451'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
current=read(E/'native-current.json');assert current['passed'];run=Path(current.get('journeyFolder',current['folder']));out=E/'figures';out.mkdir(exist_ok=True)
def font(n):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
def base(title):
    im=Image.new('RGB',(1440,850),'#101e27');d=ImageDraw.Draw(im)
    d.text((42,25),title,font=font(32),fill='#eff4ed')
    d.text((42,80),'MAIN451 · 原生测试数据 / CPU 示意；不是游戏实拍，也不是雪鸮最终布局',font=font(21),fill='#a9becb')
    return im,d
routes=read(run/'synthetic-routes.json')['routes'];im,d=base('货位和搬运路径可随船型配置')
def point(p):return 115+(p[0]+650)*.75,635+(p[1]+1900)*-.21
colors=['#e9b96c','#6ac8c0','#a4b8f8','#de98b4']
for r,color in zip(routes,colors):
    keys=r['keys'];pts=[point(k['roverCm']) for k in keys]
    d.line(pts,fill=color,width=4)
    for x,y in pts:d.ellipse((x-4,y-4,x+4,y+4),fill=color)
    x,y=point(keys[-1]['caseCm']);d.rounded_rectangle((x-48,y-35,x+48,y+35),8,fill='#263f4b',outline=color,width=3)
    d.text((x-35,y-20),f"{r['slot']+1}：8 U",font=font(20),fill='#ffffff')
    d.line([pts[-1],(x,y)],fill=color,width=2)
d.text((88,167),'四个完整货位 · 顶视',font=font(23),fill='#d5e4e9')
d.text((540,684),'泊位侧收货点 / 搬运车归位点',font=font(20),fill='#c8d9df')
for j,line in enumerate(['现在：四个货位连续装卸','路径、升降高度按配置读取','沿用现有货箱与搬运车资产','人员进入通道时暂停作业','仍待：实船门梯与净空核对']):
    d.text((875,220+j*72),line,font=font(24),fill='#d4e8e3' if j<4 else '#e9b96c')
d.text((42,785),'本图来自合成路径夹具；未批准尺寸、性能、泊位适配或新船可玩状态。',font=font(21),fill='#a9becb')
im.save(out/'cargo-paths.png')
im,d=base('卸货计数与最后归位分开，收货后仍要等车回来')
trace=read(run/'transfer-trace.json')['frames'];unload=[r for r in trace if r['phase']!=0]
t0=unload[0]['time'];t1=unload[-1]['time'];x0=110;x1=1330;y0=650;y1=175
def xy(t,v):return x0+(t-t0)/(t1-t0)*(x1-x0),y0-v/32*(y0-y1)
for v in (0,8,16,24,32):
    y=xy(t0,v)[1];d.line((x0,y,x1,y),fill='#304854',width=1);d.text((45,y-12),str(v),font=font(19),fill='#aec2cc')
for key,color,label in [('pending','#e9b96c','待卸货量'),('received','#6ac8c0','已入库')]:
    d.line([xy(r['time'],r[key]) for r in unload],fill=color,width=4)
    d.text((110+(0 if key=='pending' else 230),128),label,font=font(23),fill=color)
returning=[r for r in unload if r['phase']==5 and r['pending']==0]
if returning:
    x=xy(returning[0]['time'],0)[0];d.line((x,y1,x,y0),fill='#db9dbb',width=2)
    d.text((max(110,x-310),690),'货已入库：搬运车仍在归位',font=font(23),fill='#db9dbb')
d.text((110,738),f"横轴：本次合成卸货过程 {t1-t0:.1f} 秒；不是雪鸮正式装卸时长",font=font(21),fill='#a9becb')
d.text((42,800),'拒写不出货；重试一次；跨进程恢复后继续作业。',font=font(22),fill='#d4e8e3')
im.save(out/'unload-stages.png')
write(E/'figures.json',dict(kind='CPU plots of native synthetic-path results; not GPU screenshots',images=[dict(path=str(p),sha256=sha(p)) for p in out.glob('*.png')]))
