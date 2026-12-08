"""Measure the right-hand manoeuvring outlets at the ordinary Haven berth distance."""
from collections import Counter
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from berth_panels653 import L, read, ref, surfaces, ue_basis, write, xyz
sys.path.insert(0,str(L/'Tools/RockStation613'))
from left_face699 import first_hits

part_ids={'base':'part_02526','outlets':'part_02528','cover':'part_02530'}
out=L/'Automation/Evidence/Counter716/kestrel-rcs'

def measure(height,tri,ids,slots):
    folder=L/f'Automation/Evidence/Access698/normal/shipping/{height}/haven'
    receipt=read(folder/'captures.json')
    cam,=receipt['samples']
    path=folder/cam['file']
    assert receipt['images'][path.name]==ref(path)['sha256'] and not receipt['testOnly']
    image=Image.open(path).convert('RGB')
    eye=xyz(cam['eye']);axes=ue_basis(xyz(cam['rotation']))
    focal=height*8/9/np.tan(np.deg2rad(cam['fov']/2))
    camera=(tri-eye)@axes.T
    assert np.all(camera[:,:,0]>0)
    uv=camera[:,:,1:]*[focal,-focal]/camera[:,:,:1]+[height*8/9,height/2]
    selected=np.isin(ids,list(part_ids.values()))
    x0,y0=np.floor(uv[selected].min((0,1))-3).astype(int)
    x1,y1=np.ceil(uv[selected].max((0,1))+3).astype(int)
    near=np.all(uv.min(1)<[x1,y1],1)&np.all(uv.max(1)>[x0,y0],1)
    pieces={'other':tri[near&~selected],'base':tri[ids==part_ids['base']],
            'outletMetal':tri[(ids==part_ids['outlets'])&(slots=='mat_0238')],
            'outletDark':tri[(ids==part_ids['outlets'])&(slots=='mat_0244')],
            'cover':tri[ids==part_ids['cover']]}
    assert all(len(t) for t in pieces.values())
    xs=np.arange(x0,x1,.25)+.125;ys=np.arange(y0,y1,.25)+.125
    def cast(scene):
        _,owner,_=first_hits(scene,eye,axes,focal,xs,ys,height)
        return np.asarray([*scene,'background'])[owner]
    stock=cast(pieces)
    behind=cast({k:v for k,v in pieces.items() if k!='cover'})
    def areas(names):
        return {k:n/16 for k,n in Counter(names.ravel().tolist()).items()}
    report=dict(frame=ref(path),camera=cam,crop=[int(i) for i in (x0,y0,x1,y1)],
                visibleAreasPx=areas(stock),beneathCoverPx=areas(behind[stock=='cover']))
    colors={'cover':'#79b5dc','outletMetal':'#dd9138','outletDark':'#fff090','base':'#69be9e','other':'#44484b','background':'#44484b'}
    from PIL import ImageColor
    rgb=np.zeros((*stock.shape,3),dtype=np.uint8)
    for name,c in colors.items():rgb[stock==name]=ImageColor.getrgb(c)
    # Show both the normal-size source and a magnification for attribution.
    crop=image.crop(report['crop'])
    tile=Image.fromarray(rgb).resize(crop.size,Image.Resampling.BOX)
    zoom=4
    board=Image.new('RGB',(max(450,crop.width*zoom*2+32),crop.height*zoom+102),'#22292e')
    draw=ImageDraw.Draw(board); font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
    draw.text((8,4),f'{height}p 实拍原大',font=font,fill='white'); board.paste(crop,(124,3))
    w=crop.width*zoom
    for i,(img,label) in enumerate([(crop,'实拍局部 ×4'),(tile,'表面归属 ×4')]):
        x=8+i*(w+10);board.paste(img.resize((w,crop.height*zoom),Image.Resampling.NEAREST),(x,40))
        draw.text((x,44+crop.height*zoom),label,font=font,fill='white')
    draw.text((8,71+crop.height*zoom),'蓝：外罩　绿：底座　橙 / 黄：喷口两材质',font=font,fill='white')
    board.save(out/f'ownership-{height}.png')
    return report

if __name__=='__main__':
    out.mkdir(parents=True,exist_ok=True)
    tris,ids,slots,sources=surfaces()
    result={str(h):measure(h,tris,ids,slots) for h in (720,1080)}
    meshes={k:ref(L/f'Content/Wayfarer/Meshes/batch_013_{v}.uasset') for k,v in part_ids.items()}
    write(out/'sightline.json',dict(views=result,sourceMeshes=meshes,inputs=sources,
        scope='Source triangle projection, four samples per pixel axis. Removing the cover in the query only determines what lies immediately behind it. No material or mesh changed.'))
    for h,d in result.items():print(h,d['visibleAreasPx'],d['beneathCoverPx'])
