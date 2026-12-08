"""Resolve the diagonal light boundary on the installed liner using existing player frames."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from sun_paths import hits
from probe import L, ref, read, write
sys.path.insert(0, str(L / 'Tools/Foundation574'))
from check_views import ue_basis, xyz

ev = L / 'Automation/Evidence'
out = ev / 'Cabin632'
out.mkdir(exist_ok=True)
index = read(ev/'Cabin608/originals-for-claude.json')['images']
parts = read(ev/'Cabin608/native/reopen.json')
manifest = {p['id']:p for p in read(L/'SourceData/import-manifest.json')['parts']}
sun = np.array(read(ev/'Cabin606/sun-source-paths.json')['toSunShip'])
fill, = [a for a in read(ev/'Surface577/scene-lights-native/read.json')['lights'] if a['actor']=='DirectionalLight_1']
fill_dir = -ue_basis(fill['rotation'])[0]

def unit(v):
    return v / np.linalg.norm(v)

def measure(height):
    row, = [r for r in index if r['height']==height and r['state']=='left-after']
    path = Path(row['path'])
    assert ref(path)['sha256']==row['sha256']
    phase = read(path.parent/'phase-108.json')
    m = phase['presentationMetrics']
    sample, = [r for r in m['samples'] if r['file']==path.name]
    assert phase['passed'] and m['passed'] and sample['fov']==76
    eye = xyz(sample['camera'])
    assert np.allclose(eye,[725,0,187])
    axes = ue_basis(xyz(sample['rotation']))
    img = Image.open(path).convert('RGB')
    width = img.width
    assert img.size==(height*16//9,height)
    luma=np.asarray(img) @ [.2126,.7152,.0722]
    focal=(width/2)/np.tan(np.deg2rad(sample['fov']/2))
    # LOD follows the runtime observer's Parts array, never dict iteration order.
    models = {}
    for item,lod in zip(m['parts'],sample['lods'],strict=True):
        pid=item['id']
        part=parts[pid]['lods'][lod]
        indices=np.asarray(part['indices']).reshape(-1,3)
        models[pid]=(np.asarray(part['positions'])[indices]+manifest[pid]['origin'],
                     np.asarray(part['normals'])[indices])
    readings=[]
    for x in (390,400,410):
        # Survey both sides of the visible boundary; leave clearance from the
        # recessed grip and the bottom edge of the hatch.
        for delta in (-6,6):
            px=int(x*height/720)
            py=int((.50*x+45+delta)*height/720)
            ray=unit(axes[0]+axes[1]*(px+.5-width/2)/focal-axes[2]*(py+.5-height/2)/focal)
            choices=[(dist,face,pid) for pid,(t,_) in models.items() for face,dist in hits(eye,ray,t)]
            d,face,pid=min(choices)
            pos=eye+d*ray
            verts,normals=(m[face] for m in models[pid])
            # Interpolate the actual render vertex normals at the ray intersection.
            a,b=np.linalg.lstsq((verts[1:]-verts[0]).T,pos-verts[0],rcond=None)[0]
            normal=unit(np.array([1-a-b,a,b]) @ normals)
            readings.append(dict(pixel=[px,py],side='bright' if delta<0 else 'dark',part=pid,face=int(face),
                worldCm=pos.tolist(),normal=normal.tolist(),cameraFacing=float(normal@(-ray)),
                sunDot=float(normal@sun),mapFillDot=float(normal@fill_dir),
                luma=float(np.median(luma[py-1:py+2,px-1:px+2]))))
    # Add annotations in the margin only, leaving the physical hatch unobscured.
    board=Image.new('RGB',(width,height+64),'#172229')
    board.paste(img,(0,64))
    pen=ImageDraw.Draw(board)
    pen.text((12,8),f'北辰泊位 · 红隼左检修盖   /   {height}p 普通客户端原图定位',
             fill='white',font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21))
    pen.text((12,38),'青圈为亮侧取样，琥珀圈为暗侧取样',fill='#c3d2da',font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16))
    for r in readings:
        x,y=r['pixel'];y+=64
        pen.ellipse((x-3,y-3,x+3,y+3),outline='#68f1e1' if r['side']=='bright' else '#ffd17a')
    board.save(out/f'left-{height}.jpg',quality=94,subsampling=0)
    return dict(image=ref(path),phase=ref(path.parent/'phase-108.json'),readings=readings)

results={str(h):measure(h) for h in (720,1080)}
write(out/'boundary.json',dict(views=results,native=ref(ev/'Cabin608/native/reopen.json'),
    fill=fill,sunShipSpace=sun.tolist(),scope='Nearest of four replaced liner meshes; normals from reopened render LOD. Uses catalogue sun and map fill direction at outer_hub. Dot products bound direct Lambert shading only. No directional light isolated in game.'))
for k,v in results.items():
    print(k,[(r['face'],r['part'],round(r['luma']),round(r['sunDot'],3),round(r['mapFillDot'],3)) for r in v['readings']])
