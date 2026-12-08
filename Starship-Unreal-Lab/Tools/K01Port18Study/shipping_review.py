"""Lay out unretouched Shipping frames and locate the exhausts using the recorded eyes."""
from pathlib import Path
import json
import re
import numpy as np
from PIL import Image, ImageDraw, ImageFont

out=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01Port18Study'
def read(path):
    return json.loads(path.read_bytes())

bundle=Path(read(out/'selected-assets.json')['directory']).name
src=out/'shipping'/bundle
dest=src/'review'
dest.mkdir(exist_ok=True)
baseline=Path(read(src/'original/settings.json')['before'])
body_sha=read(out/'assets'/bundle/'recipe.json')['rows']['part_02484']['sha256']
model=next(p for p in out.glob('client-model*') if
           read(p/'manifest.json')['parts']['part_02484']['sha256']==body_sha)
sites=read(model/'stations.json')
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
paper=(22,28,31)

def frame(path):
    return Image.open(path).convert('RGB')

def stack(rows,path,width):
    photos=[]
    for label,photo in rows:
        pic=photo.resize((width,round(width*photo.height/photo.width)),Image.Resampling.LANCZOS)
        photos.append((label,pic))
    board=Image.new('RGB',(width+20,sum(pic.height+52 for _,pic in photos)+8),paper)
    y=0
    for label,pic in photos:
        ImageDraw.Draw(board).text((12,y+7),label,font=font,fill=(232,234,231))
        board.paste(pic,(10,y+45))
        y+=pic.height+52
    board.save(dest/path,quality=95,subsampling=0)

old=frame(baseline/'fore-000.png')
new=frame(src/'original/fore-000.png')
box=(12,205,1772,786)
stack([('改前 · MAIN921',old.crop(box)),('改后 · 肩部侧喷口',new.crop(box))],'fore-pair.jpg',1080)

def point(pixel_sample,world):
    eye=np.array([float(v) for v in re.findall(r'=([-\d.]+)',pixel_sample['camera'])])
    pitch,yaw,_=np.radians([float(v) for v in re.findall(r'=([-\d.]+)',pixel_sample['rotation'])])
    forward=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    right=np.array([-np.sin(yaw),np.cos(yaw),0])
    up=np.cross(forward,right)
    off=np.array(world)-eye
    assert off@forward>0
    scale=960/np.tan(np.radians(pixel_sample['fov']/2))/(off@forward)
    return np.rint([960+scale*(off@right),540-scale*(off@up)]).astype(int)

layout=src/'layout-r2'
samples={s['file']:s for s in read(layout/'phase-110.json')['presentationMetrics']['samples']}
rows=[]
positions={}
for fname,ending,title in [('fore-000.png','upper','船背 · 四只朝上'),('aft-092.png','lower','船腹 · 四只朝下')]:
    photo=frame(layout/fname)
    draw=ImageDraw.Draw(photo)
    for site in sites:
        if not site['name'].endswith(ending):
            continue
        x,y=point(samples[fname],site['exit'])
        assert 35<x<1885 and 35<y<1045
        positions[site['name']]=[int(x),int(y)]
        # Four open corners mark the location without covering the nozzle or its lip.
        for sx,sy in [(-1,-1),(-1,1),(1,-1),(1,1)]:
            cx,cy=x+sx*38,y+sy*28
            draw.line([(cx-sx*11,cy),(cx,cy),(cx,cy-sy*8)],fill=(255,190,73),width=3)
    rows.append((title,photo))
stack(rows,'upper-lower.jpg',1000)
(dest/'points.json').write_text(json.dumps(positions,indent=2))

side=Image.new('RGB',(1050,365),paper)
brush=ImageDraw.Draw(side)
for i,(mode,label) in enumerate([('cheek','左舷 · 朝左'),('starboard','右舷 · 朝右')]):
    photo=frame(src/mode/'fore-000.png')
    photo=photo.crop((652,349,1250,705)).resize((511,304),Image.Resampling.LANCZOS)
    side.paste(photo,(10+i*521,48))
    brush.text((12+i*521,8),label,font=font,fill=(232,234,231))
side.save(dest/'side-close-pair.jpg',quality=95,subsampling=0)
groups={}
for name,axis in [('rise',[0,0,-1]),('descend',[0,0,1]),
                  ('translatePort',[0,1,0]),('translateStarboard',[0,-1,0])]:
    groups[name]=[s['name'] for s in sites if s['axis']==axis]
assert [len(v) for v in groups.values()]==[4,4,1,1]
passes={}
for mode in ('original','original720','layout-r2','cheek','starboard'):
    phase=read(src/mode/'phase-110.json')
    assert phase['passed'] and phase['actualPackagedClient'] and not phase['personalSaveAccessed']
    passes[mode]=phase['presentationMetrics']['samples'][0]['vpHeight']
(dest/'layout-review.json').write_text(json.dumps(dict(bundle=bundle,
    intendedFiringGroups=groups,shippingResolutions=passes,ignitionHookedUp=False),indent=2))
if model.name=='client-model-r1':
    old_root=out/'shipping/2d2adf916f74'
    def compare(rows,filename):
        w,h=470,270
        page=Image.new('RGB',(2*w+30,(h+42)*len(rows)+8),paper)
        pen=ImageDraw.Draw(page)
        for row,(mode,fname,box,label) in enumerate(rows):
            old_phase=read(old_root/mode/'phase-110.json')['presentationMetrics']['samples']
            new_phase=read(src/mode/'phase-110.json')['presentationMetrics']['samples']
            a,b=[next(s for s in phase if s['file']==fname) for phase in (old_phase,new_phase)]
            assert all(a[k]==b[k] for k in ('camera','rotation','fov','exposure','landing','vpHeight','vpWidth'))
            for col,(path,title) in enumerate(((old_root,'改前'),(src,'修后'))):
                p=(10+(w+10)*col,(h+42)*row)
                shot=frame(path/mode/fname).crop(box).resize((w,h),Image.Resampling.LANCZOS)
                pen.text((p[0],p[1]+4),label+' · '+title,font=font,fill=(232,234,231))
                page.paste(shot,(p[0],p[1]+38))
        page.save(dest/filename,quality=96,subsampling=0)
    compare([('cheek','fore-000.png',(732,400,1202,670),'左舷'),
             ('starboard','fore-000.png',(718,400,1188,670),'右舷')],'repair-side-pair.jpg')
    compare([('layout-r2','aft-092.png',(414,290,649,425),'船腹前肩')],'repair-belly-pair.jpg')
print(dest)
