"""Match photographed metal to mapped texture fields at native pixels; exclude the cast-shadow boundary."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

LAB=Path(__file__).resolve().parents[3]
EV=LAB/'Automation/Evidence/K01HelmIntegration'
WORK=EV/'craft-r20/foot-inspection'


def blur(a,rx,ry):
    # The selected samples are interior rectangles; reflect at their boundaries.
    margin=max(2,int(4*max(rx,ry)))
    p=np.pad(a,((margin,margin),(margin,margin)),mode='reflect')
    fy=np.fft.fftfreq(p.shape[0])[:,None];fx=np.fft.rfftfreq(p.shape[1])[None,:]
    k=np.exp(-2*np.pi**2*((fx*rx)**2+(fy*ry)**2))
    return np.fft.irfft2(np.fft.rfft2(p)*k,s=p.shape)[margin:-margin,margin:-margin]


def sample(img,u,v):
    h,w=img.shape[:2];x=u*w-.5;y=v*h-.5
    ix=np.floor(x).astype(int);iy=np.floor(y).astype(int);dx=x-ix;dy=y-iy
    return ((1-dx)*(1-dy)*img[iy%h,ix%w]+dx*(1-dy)*img[iy%h,(ix+1)%w]+
            (1-dx)*dy*img[(iy+1)%h,ix%w]+dx*dy*img[(iy+1)%h,(ix+1)%w])


def signal(a):
    return (blur(a,.55,.55)-blur(a,6,6))[5:-5,5:-5].ravel()


def analyze(folder, native):
    im=np.asarray(Image.open(folder/'heels-clean.png').convert('RGB')).astype(float)@np.array([.2126,.7152,.0722])
    table=json.loads((native/'native-surface-bindings.json').read_bytes())
    result={}
    for side,rect in ((1,(315,877,620,1035)),(-1,(1200,887,1392,1040))):
        x0,y0,x1,y1=rect
        grid=np.load(WORK/f'slide-pixel-to-uv-{side}.npy')
        grid=grid[(grid[:,0]>=x0)&(grid[:,0]<x1)&(grid[:,1]>=y0)&(grid[:,1]<y1)]
        x,y,u,v,_=grid.T;xx,yy=np.unique(x).astype(int),np.unique(y).astype(int)
        if len(x)!=len(xx)*len(yy): raise ValueError(('not all pixels hit metal',side))
        shape=(len(yy),len(xx))
        target=signal(im[np.ix_(yy,xx)])
        material=table[f'K01 pedals | worn heel slide {side}']
        fields={}
        for fname,field,ch in [('BaseColor','albedo',1),('ORM','roughness',1),('Normal','normalX',0),('Normal','normalY',1)]:
            tex=np.asarray(Image.open(native/'textures'/(material[fname]+'.png')).convert('RGB'),dtype=float)[:,:,ch]
            fields[field]=signal(sample(tex,u,v).reshape(shape))
        corr={k:round(float(np.corrcoef(t,target)[0,1]),3) for k,t in fields.items()}
        maps=np.array(list(fields.values())).T
        weights=np.linalg.lstsq(maps,target,rcond=None)[0]
        fitted=maps@weights
        first=signal(im[np.ix_(yy,xx)]).reshape(len(yy)-10,len(xx)-10)
        result[str(side)]={'litRectangle1080':rect,'samples':len(target),'mipBandRMS':float(np.std(target)),
                           'pearsonByTextureChannel':corr,'jointLinearModelR2':float(1-np.var(target-fitted)/np.var(target)),
                           'screenSpaceRMSGradient':[float(np.std(np.diff(first,axis=i)))for i in (0,1)]}
    return result


def contact_sheet(before,after):
    # Both columns are actual 1920x1080 source captures. All close-ups keep 1:1 pixels.
    photos=[Image.open(p/'heels-clean.png').convert('RGB') for p in (before,after)]
    if any(im.size!=(1920,1080) for im in photos):
        raise ValueError('Use the matching 1080p heels camera')
    crops=[(246,847,754,1079),(1193,847,1701,1079)]
    sheet=Image.new('RGB',(1036,832),(20,24,26));draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
    for i,(version,im) in enumerate(zip(('R19','R20'),photos)):
        x=6+i*516
        draw.text((x,2),f'{version} · 启明港驾驶脚舱',font=font,fill='white')
        sheet.paste(im.resize((508,286),Image.Resampling.LANCZOS),(x,26))
        for j,rect in enumerate(crops):
            y=316+j*258
            draw.text((x,y),('左脚跟托 · 原大','右脚跟托 · 原大')[j],font=font,fill='white')
            sheet.paste(im.crop(rect),(x,y+21))
    sheet.save(WORK/'heels-shipping-cut-pair.jpg',quality=95,subsampling=0)

    # The 102-degree seated workspace puts the two slides at the bottom of the frame.
    # These 1:1 seated-eye crops also show the original center separator and rubber pedals.
    seated=Image.new('RGB',(1060,312),(20,24,26));drawing=ImageDraw.Draw(seated)
    measure={}
    for i,(version,folder) in enumerate(zip(('R19','R20'),(before,after))):
        photo=Image.open(folder/'pilot-workspace-clean.png').convert('RGB')
        rect=(697,802,1221,1080)
        seated.paste(photo.crop(rect),(5+i*529,28))
        drawing.text((5+i*529,3),f'{version} · 驾驶座原机位，原大',font=font,fill='white')
        sampleRects={'left':(770,945,861,1019),'right':(1016,945,1062,1019)}
        sideValues={}
        for side,bounds in sampleRects.items():
            lum=np.asarray(photo.crop(bounds),dtype=float)@np.array([.2126,.7152,.0722])
            sideValues[side]={'rect':bounds,'lumaRMS':float(np.std(signal(lum))),'lumaMedian':float(np.median(lum))}
        measure[version]=sideValues
    seated.save(WORK/'seated-footplates-shipping-pair.jpg',quality=95,subsampling=0)
    (WORK/'seated-footplates-sampled-photo.json').write_text(json.dumps(measure,indent=1),encoding='utf8')


if __name__=='__main__':
    import sys
    native=EV/('native-'+sys.argv[1])
    out=analyze(Path(sys.argv[2]),native)
    (WORK/(sys.argv[1]+'-sampled-photo.json')).write_text(json.dumps(out,indent=1),encoding='utf8')
    if sys.argv[1]=='r20':
        contact_sheet(EV/'craft-r19/shipping/haven/1080',Path(sys.argv[2]))
    print(out)
