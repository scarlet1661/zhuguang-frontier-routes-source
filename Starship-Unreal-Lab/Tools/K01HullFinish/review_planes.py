"""Pair registered Shipping frames and mount only verified finished assets on the lane client."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import whole as w
from planes import ROOT,BASE,g

def read(p):return g.read(p)
def sheet(rows,file,layout):
    wide,h=layout
    img=Image.new('RGB',(wide*2,42+len(rows)*(h+30)),(20,26,30))
    draw=ImageDraw.Draw(img)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
    for i,label in enumerate(('改前','改后')):
        draw.text((wide*i+12,6),label,font=font,fill='white')
    for j,(name,a,b,box) in enumerate(rows):
        y=40+j*(h+30)
        draw.text((12,y),name,font=font,fill='white')
        for i,p in enumerate((a,b)):
            tile=Image.open(p).convert('RGB')
            if box:tile=tile.crop(box)
            tile.thumbnail((wide,h),Image.Resampling.LANCZOS)
            img.paste(tile,(i*wide+(wide-tile.width)//2,y+28+(h-tile.height)//2))
    img.save(ROOT/file,quality=94,subsampling=0)

def run():
    mount=Path(read(ROOT/'selected-assets.json')['directory'])
    old,new=(read(ROOT/(p.name+'-views.json')) for p in (BASE,mount))
    rows=[]; stats={}
    for n,title in zip(w.CASES,('登船侧','尾斜','另一舷与机鼻','机顶','舷侧下缘')):
        a,b=Path(old[n]),Path(new[n])
        x,y=[read(p.parent/'capture_summary.json') for p in (a,b)]
        assert all(x[k]==y[k] for k in ('localEye','localAim','fov','height','seedSha256','binarySha256'))
        assert x['samples']==y['samples']
        delta=abs(np.asarray(Image.open(a).convert('RGB'),dtype='i')-np.asarray(Image.open(b).convert('RGB'),dtype='i')).max(axis=2)
        stats[n]=dict(before=str(a),after=str(b),over8=int((delta>8).sum()))
        rows.append((title,a,b,None))
    under=[]
    for side,title in [('fore','离坪后 · 前下方'),('aft','离坪后 · 后下方')]:
        dirs=[ROOT/'shipping'/d.name/'underflight' for d in (BASE,mount)]
        a,b=[p/(side+'-092.png') for p in dirs]
        sample=[]
        for p in dirs:
            phase=read(p/'phase-110.json')
            sample.append(next(s for s in phase['presentationMetrics']['samples'] if s['file']==a.name))
        assert all(sample[0][k]==sample[1][k] for k in ('camera','rotation','fov','exposure','landing','inspectionLiftCm'))
        assert sample[0]['inspectionLiftCm']==1320.
        under.append((title,a,b,None))
    sheet(rows+under,'seven-views.jpg',(585,329))
    details=[('机顶斜视 · 漆面与折边',Path(old['roof-slope']),Path(new['roof-slope']),(260,315,770,602)),
             ('舷侧低位 · 防擦梁与船腹',Path(old['lower-hull']),Path(new['lower-hull']),(345,220,855,507))]
    sheet(details,'detail.jpg',(510,287))
    parts=read(ROOT/'model/planes.json')
    g.write(ROOT/'review.json',dict(base=BASE.name,mount=mount.name,views=stats,
        underside=[dict(before=str(a),after=str(b)) for _,a,b,_ in under],planes={k:len(v) for k,v in parts.items()},
        geometryChanged=False,originalUVs=True,corrected='imported corner normals on large connected painted planes only',
        verifiedMount=g.digest(mount/'mounted/files.json')))
if __name__=='__main__':run()

