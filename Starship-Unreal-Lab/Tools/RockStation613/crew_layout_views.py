"""Two labelled orthogonal views of the single MAIN628 isolated layout."""
from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from drift_views import render

lab=Path(__file__).resolve().parents[2]
ev=lab/'Automation/Evidence'
out=ev/'CrewLayout628'
def read(p):return json.loads(p.read_bytes())
def font(sz):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',sz)
spec=read(ev/'Transfer622/clear/blockout.json')
with np.load(spec['siteFile']) as a: old={k:a[k] for k in a}
old['foundation574/rock00']=np.load(ev/'Rim621/candidate-rim.npy')
old['northWall']=np.array(spec['vertices'])[spec['faces']]
old['berth'][:,:,2]=-1.655
layout=read(out/'layout.json')
new=old.copy()
rows=read(lab/'Content/World428/Data/assembly.json')['pieces']
for k,row in layout['rows'].items():
    orig=next(v for v in rows if v['id']==row['id'])
    basis=lambda r:np.array([r[c+'AxisUe'] for c in 'xyz'])
    new[k]=(old[k]-np.array(orig['locationUeCm'])/100)@basis(orig).T@basis(row)+np.array(row['locationUeCm'])/100
cam=read(ev/'Mouth624/terminal/shipping/720/phase-108.json')['presentationMetrics']['samples'][-1]
assert cam['file']=='berth-wide.png'
board=Image.new('RGB',(1280,840),'#151c21')
d=ImageDraw.Draw(board)
d.text((25,14),'砾环矿站   /   泊位看向北侧采面',font=font(27),fill='white')
d.text((25,58),'同一机位与灰模示意光。下列标点只在对应测量位置可见时绘制。',font=font(18),fill='#b6c8cf')
orbit=read(ev/'Workface626/orbit-study/orbit.json')['reference']
for i,(sc,visible,title) in enumerate([(old,[not t for t in orbit['blockers']],'现装布局'),(new,layout['visible'],'值班舱移至东端')]):
    img,_=render(sc,cam)
    # Enlarge the same area in each view; also save the full uncropped frame.
    img.save(out/('berth-after.png' if i else 'berth-before.png'))
    draw=ImageDraw.Draw(img)
    for (x,y),v in zip(orbit['pixels'],visible):
        if v:draw.ellipse((x-1.8,y-1.8,x+1.8,y+1.8),fill='#ffbf55')
    yoff=94+i*365
    d.text((25,yoff),f'{title}    {sum(visible)} / 61 点可见',font=font(23),fill='#f4d298')
    board.paste(img.crop((190,114,900,299)).resize((1194,311),Image.Resampling.LANCZOS),(25,yoff+40))
board.save(out/'泊位灰盒对照.png')

plan=Image.new('RGB',(1100,550),'#18232a');d=ImageDraw.Draw(plan)
def xy(p):return (60+(p[0]+105)*4,490-(p[1]-56)*4)
for key,col in [('009','#344c54'),('004','#655e54'),('002','#91a09d'),('001','#91a09d'),('000','#bfa676'),('reuse01','#94a9b0')]:
    for tri in old[key]:d.polygon([xy(p) for p in tri],fill=col)
for sc,cols in [(old,['#976d60','#ac897a']),(new,['#4ebea8','#86d9c9'])]:
    for k,col in zip(['reuse00','reuse03'],cols):
        for tri in sc[k]:d.polygon([xy(p) for p in tri],fill=col)
d.text((25,505),'站点坐标，北向上。门架、破碎机和平台按同一装配投影。',font=font(18),fill='#c9d4d1')
d.rectangle((0,0,1100,100),fill='#18232a')
d.text((25,17),'北平台俯视   /   值班舱与连廊',font=font(26),fill='white')
d.text((25,65),'棕色为旧位置，绿色为本次灰盒；右上灰色斜臂为现有服务桁架。',font=font(20),fill='#c9d4d1')
plan.save(out/'北平台平面.png')
