"""Draw only native movement samples; no simulated images or invented end points."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont

out=Path(__file__).resolve().parents[2]/'Automation/Evidence/Dock287-20261101'
native=json.loads((out/'native.json').read_text('utf-8'))
canvas=Image.new('RGB',(1120,540),'#13212b')
draw=ImageDraw.Draw(canvas)
def txt(x,y,s,size=20,fill='#e8eff3'):
    draw.text((x,y),s,fill=fill,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size))
def xy(distance,speed):return (round(102+(90-distance)*10.4),round(412-speed*10.4))
txt(52,28,'远望站  |  最后 90 米的自动对位',32)
txt(52,82,'完整地图 · 合成货运存档 · 每 0.1 秒记录一次（CPU 实测）',17,'#a7b9c4')
for v in (0,6,12,18,24):
    y=xy(0,v)[1];draw.line((102,y,1038,y),fill='#354750',width=1);txt(62,y-13,str(v),16)
for d in (90,75,60,45,30,15,0):
    x=xy(d,0)[0];draw.line((x,412,x,418),fill='#8fa4ab');txt(x-8,423,str(d),16)
txt(46,126,'m/s',15);txt(883,460,'剩余距离（米）',17)
res={}
for label,color in [('before','#eaa867'),('after','#6ee8d6')]:
    raw=json.loads((Path(native['runs'])/label/'dock287-native.json').read_text('utf-8-sig'))
    rows=[v for v in raw['journey']['berthFrames'] if v['port']=='relay' and not v['docked'] and v['distance']<=90]
    assert len(rows)>25 and min(v['distance'] for v in rows)<2
    draw.line([xy(v['distance'],v['speed']) for v in rows],fill=color,width=4)
    res[label]=[min(rows,key=lambda v:abs(v['distance']-d)) for d in (35,20,10,5,1)]
for i,(s,c) in enumerate([('286  等速对位','#eaa867'),('287  提前刹停','#6ee8d6')]):
    x=53+i*255;draw.line((x,490,x+48,490),fill=c,width=4);txt(x+59,476,s,18)
canvas.save(out/'relay-speed.png',optimize=True)
(out/'relay-braking.json').write_text(json.dumps(res,indent=2),encoding='utf-8')
