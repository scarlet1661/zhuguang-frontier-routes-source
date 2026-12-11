"""Compare the before/after fixture frames in actual player views under the original cabin lights."""
from collections import defaultdict
from itertools import product
from pathlib import Path
import math,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from accept1038 import root,read,take,sha

def measure(zone):
    p=root/zone
    assert zone.endswith('55B57A')
    source=zone[:-3]
    bef,keys,exe,old=take('optics57',source)
    aft,newkeys,newexe,new=take('optics57',zone)
    assert keys==newkeys and exe==newexe and len(keys)==12
    m=read(p/'changes.json')
    groups=defaultdict(list)
    for r in m['changes']:
        if r['object'].startswith('H20 |'):
            groups[r['group']].append(r)
    assert set(groups)==set(m['ceilingOptics']['groups'])
    package=root.parents[3]/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-h20-ceiling-optics'
    views=read(package/'cameras.json')['frames']
    inside=views.pop('from-helm-in')
    views['from-helm']=dict(eye=[485,-18,162],pitch=-6.221127,yaw=-175.577928,fov=88)
    before_in,keys_in,exe_in,_=take('optics57in',source)
    after_in,new_keys_in,new_exe_in,_=take('optics57in',zone)
    assert keys_in==new_keys_in and exe_in==new_exe_in==exe
    views['from-helm-in']=inside
    measures={}
    for key,v in views.items():
        old_dir,new_dir=(before_in,after_in) if key=='from-helm-in' else (bef,aft)
        with Image.open(old_dir/(key+'.png')) as im: a=np.asarray(im.convert('RGB'),dtype='int16')
        with Image.open(new_dir/(key+'.png')) as im: b=np.asarray(im.convert('RGB'),dtype='int16')
        assert a.shape==b.shape==(1080,1920,3)
        if 'aim' in v:
            direction=np.array(v['aim'])-v['eye']
            forward=direction/np.linalg.norm(direction)
        else:
            yaw,pitch=np.radians([v['yaw'],v['pitch']])
            forward=np.array([np.cos(yaw)*np.cos(pitch),np.sin(yaw)*np.cos(pitch),np.sin(pitch)])
        right=np.cross([0,0,1],forward); right/=np.linalg.norm(right)
        up=np.cross(forward,right)
        focal=960/math.tan(math.radians(v['fov']/2))
        mask=np.zeros((1080,1920),bool)
        for rows in groups.values():
            for r in rows:
                corners=np.array(list(product(*zip(r['boundsMin'],r['boundsMax']))))-v['eye']
                depth=corners@forward
                if (depth<=1).any():continue
                projected=np.array([960+focal*(corners@right)/depth,540-focal*(corners@up)/depth])
                x,y=np.floor(projected.min(1)-2).astype(int)
                u,w=np.ceil(projected.max(1)+3).astype(int)
                if max(0,x)<min(u,1920) and max(0,y)<min(w,1080):mask[max(0,y):min(w,1080),max(0,x):min(u,1920)]=True
        delta=abs(a-b).max(2)
        # Bounding rectangles include occluders and adjacent wall. They are not object-ID masks.
        measures[key]=dict(projectedBoxPixels=int(mask.sum()),pixelsOver20=int((delta>20).sum()),
                            boxPixelsOver20=int((mask&(delta>20)).sum()),
                            clippedBefore=int(((a.min(2)>=245)&mask).sum()),clippedAfter=int(((b.min(2)>=245)&mask).sum()))
    assert sum(v['boxPixelsOver20'] for v in measures.values())>0
    choice=[('overhead','站在生活舱过道，抬头看顶灯与内衬'),('trough-end','向上看灯槽端头和扩散板'),
            ('downlight','近看筒灯内环与灯口'),('entry-light','从过道看入口灯与门楣')]
    w,h=640,360
    canvas=Image.new('RGB',(2*w+32,(h+59)*len(choice)+44),'#171d20')
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19); draw=ImageDraw.Draw(canvas)
    for j,title in enumerate(('改前 · 55B 隔离实拍','改后 · 57A 同机位实拍')):
        draw.text((8+j*(w+16),6),title,font=font,fill='white')
    for i,(key,title) in enumerate(choice):
        with Image.open(bef/(key+'.png')) as ia,Image.open(aft/(key+'.png')) as ib:
            diff=np.abs(np.asarray(ia.convert('RGB'),dtype='int16')-np.asarray(ib.convert('RGB'),dtype='int16')).max(2)
            # Frame the small area of greatest visible change using integrated difference.
            cells=diff.reshape(18,60,32,60).sum((1,3))
            from numpy.lib.stride_tricks import sliding_window_view
            sums=sliding_window_view(cells,(4,6)).sum((-1,-2)); yy,xx=np.unravel_index(sums.argmax(),sums.shape)
            for j,im in enumerate((ia,ib)):
                x=8+j*(w+16);y=38+i*(h+59)
                canvas.paste(im.convert('RGB').resize((w,h),Image.Resampling.LANCZOS),(x,y))
                if sums.max()>0:draw.rectangle((x+20*xx,y+20*yy,x+20*(xx+6),y+20*(yy+4)),outline='#ffd17b',width=2)
            draw.text((8,y+h+7),title,font=font,fill='white')
    canvas.save(root/'review/H19-H22/ceiling57.jpg',quality=94,subsampling=0)
    import json
    result=dict(executable=exe,baseline=source,model=m['modelSHA256'],groups=m['ceilingOptics'],
                cameras=sha(aft/'player-camera.json'),baselineCameras=sha(bef/'player-camera.json'),frames=measures)
    (p/'trial57.json').write_text(json.dumps(result,indent=1),encoding='utf8')
    print(measures)
if __name__=='__main__':measure(sys.argv[1])
