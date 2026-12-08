"""Explain reused native measurements without presenting them as game captures."""
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Cold474'
N=L/'Automation/Evidence/Cold473/native/20261111-230735-232917'
read=lambda p:json.loads(p.read_text('utf-8-sig'))
a=read(L/'Automation/Evidence/Cold470/native/20261111-213059-974288/C03-standby-result.json')
b=read(N/'C03-standby-result.json')
font=lambda size:ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size)
bg='#152029';fg='#e0e9ed';muted='#97aab5';cyan='#5dc6ce';amber='#e4b264'
def base(title,subtitle):
    im=Image.new('RGB',(1160,660),bg);d=ImageDraw.Draw(im)
    d.text((48,32),title,font=font(32),fill=fg)
    d.text((48,85),subtitle,font=font(19),fill=muted)
    d.text((48,603),'MAIN474 代码候选 · 复用 MAIN473 原生数据 · 非游戏实拍',font=font(18),fill=muted)
    return im,d
im,d=base('备用冷却限速：自动导航也承担代价','同一独立档，12 U 冷链货物，启明港 → 远望站，途中主冷却故障。')
x0=242;scale=8
for i,(label,row) in enumerate([('修正前',a),('当前候选',b)]):
    y=190+i*120;total=row['navigationSeconds'];q=row['quantumSeconds']
    d.text((48,y+11),label,font=font(26),fill=fg)
    d.rectangle((x0,y,x0+q*scale,y+64),fill=cyan)
    d.rectangle((x0+q*scale,y,x0+total*scale,y+64),fill=amber)
    d.text((x0+total*scale+15,y+15),f'{total:.2f} 秒',font=font(22),fill=fg)
    d.text((x0+12,y+20),f'量子 {q:.2f} s',font=font(18),fill=bg)
d.text((48,459),f'全程增加 {b["navigationSeconds"]-a["navigationSeconds"]:.2f} 秒；量子段保持 {b["quantumSeconds"]:.2f} 秒。',font=font(25),fill=fg)
d.text((48,509),'限速作用于常规飞行；X 制动、C 恢复与保存恢复已通过原生检查。',font=font(20),fill=muted)
im.save(E/'native-navigation-change.png')
im,d=base('这趟货保住了，故障仍需维修','备用冷却自动接管后，柜温不超过 6°C；卸货与重进不会清除故障。')
x0,x1,y0,y1=100,1020,425,160
px=lambda t:x0+(t-10)/70*(x1-x0)
py=lambda v:y0-(v-3)/6*(y0-y1)
for val in (4,6,8):
    y=py(val);d.line((x0,y,x1,y),fill='#394a56',width=1)
    d.text((44,y-13),f'{val}°C',font=font(20),fill=muted)
for t in (10,20,40,60,80):
    x=px(t);d.text((x-14,y0+12),str(t),font=font(18),fill=muted)
d.text((1030,y0+12),'秒',font=font(18),fill=muted)
pts=[(px(r['seconds']),py(r['temperatureC'])) for r in b['samples']]
d.line(pts,fill=cyan,width=4)
for x,y in pts:d.ellipse((x-5,y-5,x+5,y+5),fill=cyan)
fault=px(b['faultAtSeconds']);d.line((fault,y1,fault,y0),fill=amber,width=2)
d.text((fault+10,y1),f'{b["faultAtSeconds"]:.2f}s 故障',font=font(20),fill=amber)
d.text((760,py(8)-27),'货损温度边界 8°C',font=font(19),fill=muted)
d.text((48,500),f'到港品质 {b["arrivalQuality"]:.0f}%     净收 {b["settledNet"]} CR     常规推进上限 135 m/s',font=font(25),fill=fg)
d.text((48,548),'曲线连结 10 秒间隔原生样本；实际客户端画面仍待 GPU 空闲验收。',font=font(18),fill=muted)
im.save(E/'native-cold-protection.png')
print('Two labelled native-data illustrations, no rendering workload or new runtime tests.')
