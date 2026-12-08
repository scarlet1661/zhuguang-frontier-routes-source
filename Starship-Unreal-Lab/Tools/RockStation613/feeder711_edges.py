"""Measure contrast at projected equipment edges on the existing Shipping frames."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from left_face699 import first_hits, ue_basis, xyz, unpack
from playable_study import digest, read, write, lab

out=lab/'Automation/Evidence/Feeder711'


def project_parts():
    obj=out/'north-wall-feeder.obj'
    assert digest(obj)==read(out/'input.json')['obj']['sha256']
    verts=[]; groups={}
    for line in obj.read_text('ascii').splitlines():
        key,*args=line.split()
        if key=='g': name=args[0]
        elif key=='v': verts.append([float(v) for v in args])
        elif key=='f': groups.setdefault(name,[]).append([verts[int(i)-1] for i in args])
    return {name:np.asarray(tris) for name,tris in groups.items()}


def main(captures=out, *, fall_only=False):
    scene=project_parts()
    sources=read(lab/'Automation/Evidence/Bench706/north-wall710-review.json')['basis']
    for name,record in sources.items():
        path=Path(record['file'])
        assert digest(path)==record['sha256']
        scene[name]=unpack(path)['tris'][...,[1,0,2]]*.01
    results={}
    if fall_only:
        board=Image.new('RGB',(660,280),'#182025')
        draw=ImageDraw.Draw(board)
        font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
        draw.text((10,8),'落料口局部放大　灰蓝点后方是岩壁，琥珀点后方是斗壁',font=font,fill='white')
    for h in (720,1080):
        record=read(captures/str(h)/'captures.json')
        img=captures/str(h)/'berth-wide.png'
        assert digest(img)==record['images'][img.name]
        s=next(s for s in record['samples'] if s['file']==img.name)
        axes=ue_basis(xyz(s['rotation']))@ue_basis(xyz(s['siteRoot'].split('|')[1])).T
        eye=xyz(s['siteCameraCm'])/100
        focal=h*8/9/np.tan(np.deg2rad(s['fov']/2))
        x,y,X,Y=np.rint(np.array((754,158,865,214))*h/720).astype(int)
        # Discard triangles wholly behind the camera. A triangle crossing the near plane
        # is relevant only if it intersects one of the rays through our small rectangle.
        front={}; crossing=[]
        for name,t in scene.items():
            z=(t-eye)@axes[0]
            front[name]=t[(z>0).all(axis=1)]
            crossing.extend(t[(z.min(axis=1)<=0)&(z.max(axis=1)>0)])
        xs=np.arange(x,X)+.5; ys=np.arange(y,Y)+.5
        d,owners,_=first_hits(front,eye,axes,focal,xs,ys,h)
        for t in crossing:
            rays=axes[0]+(xs[None,:,None]-h*8/9)*axes[1]/focal-(ys[:,None,None]-h/2)*axes[2]/focal
            a,b,c=t; e1,e2=b-a,c-a; p=np.cross(rays,e2); det=p@e1
            inv=np.divide(1.,det,out=np.zeros_like(det),where=abs(det)>1e-10)
            origin=eye-a; q=np.cross(origin,e1)
            u=p@origin*inv; v=rays@q*inv; near=(q@e2)*inv
            assert not np.any((u>=0)&(v>=0)&(u+v<=1)&(near>0)&(near<d))
        with Image.open(img) as im: luma=np.asarray(im.convert('L'),dtype=float)[y:Y,x:X]
        if fall_only:
            # A second ray through the same pixel identifies the surface behind the airborne ore.
            mask=owners==list(front).index('stream')
            behind={k:v for k,v in front.items() if k!='stream'}
            _,second,_=first_hits(behind,eye,axes,focal,xs,ys,h)
            control=lab/'Automation/Evidence/Bench706/baseline'/str(h)
            original=read(control/'captures.json')
            stock=next(r for r in original['samples'] if r['file']==img.name)
            assert all(s[k]==stock[k] for k in ('siteCameraCm','rotation','siteRoot','fov','exposure'))
            assert digest(control/img.name)==original['images'][img.name]
            with Image.open(control/img.name) as im: stock_luma=np.asarray(im.convert('L'),dtype=float)[y:Y,x:X]
            layers={}
            with Image.open(img) as im: marked=np.array(im.convert('RGB'))[y:Y,x:X].copy()
            plain=marked.copy()
            for index in np.unique(second[mask]):
                name=list(behind)[index] if index>=0 else 'outside-projected-meshes'
                selected=mask & (second==index)
                yy,xx=np.nonzero(selected)
                entry=dict(pixels=len(xx),bounds=[int(xx.min()+x),int(yy.min()+y),int(xx.max()+x),int(yy.max()+y)],
                           medianInFrame=float(np.median(luma[selected])))
                if name in sources:
                    # At exposed rock pixels the original scene supplies a no-machine control.
                    delta=luma[selected]-stock_luma[selected]
                    entry.update(medianOriginal=float(np.median(stock_luma[selected])),medianSignedDifference=float(np.median(delta)),
                                 medianAbsoluteDifference=float(np.median(abs(delta))))
                layers[name]=entry
                marked[selected]=(110,205,238) if name in sources else (245,177,71)
            rect=tuple(round(v*h/720) for v in (833,175,858,199))
            cut=(rect[0]-x,rect[1]-y,rect[2]-x,rect[3]-y)
            for col,a in enumerate((plain,marked)):
                enlarged=Image.fromarray(a).crop(cut).resize((100,96),Image.Resampling.NEAREST)
                board.paste(enlarged,(12+col*116,38+(0 if h==720 else 116)))
            draw.text((245,60+(0 if h==720 else 116)),f'{h}p　岩壁前 {sum(v["pixels"] for k,v in layers.items() if k in sources)} 像素，斗壁前 {layers.get("binWall",{}).get("pixels",0)} 像素',font=font,fill='white')
            results[h]=dict(imageSHA=digest(img),originalSHA=original['images'][img.name],
                            occupiedPerScanline=[int(n) for n in mask.sum(axis=1) if n],surfaces=layers)
            continue
        rows={}
        for name in ('drum','stream','lip','binWall','belt'):
            mask=owners==list(front).index(name)
            differences=[]
            for axis in (0,1):
                v=np.diff(mask.astype(int),axis=axis)!=0
                differences.extend(np.abs(np.diff(luma,axis=axis))[v])
            rows[name]=dict(pixels=int(mask.sum()),medianLuma=float(np.median(luma[mask])),
                adjacentPairs=len(differences),medianEdgeDelta=float(np.median(differences)))
        results[h]=dict(image=img.name,sha=digest(img),groups=rows)
    if fall_only:
        board.save(captures/'fall-backdrop.png')
        write(captures/'fall-backdrop.json',dict(method='Modelled second hit through ore; luma from Shipping. Original-scene luma comparison only for underlying rock. No render with ore alone removed.',measurements=results))
    else:
        write(captures/'edge-readback.json',dict(method='Nearest two-sided projected feeder triangles against the two north wall meshes; grayscale differences across adjacent pixel centres in real Shipping images, after antialiasing. No human visibility threshold.',measurements=results))


if __name__=='__main__': main()
