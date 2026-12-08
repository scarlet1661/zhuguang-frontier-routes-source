"""Compare native frames from the same saved camera and the same takeover clock."""
import sys
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont

ev=Path(__file__).resolve().parents[2]/'Automation/Evidence'
old=ev/'VisorDeparture1004/shipping/helm-movie'
out=ev/'VisorFocus1005'
new=Path(sys.argv[1]) if len(sys.argv)>1 else out/'shipping/helm-movie'
def frame(root,n):
    with Image.open(root/f'frame-{n:04d}.png') as im:return im.convert('RGB')

rois={'display':(601,670,845,790),'crown':(820,54,1100,232),'sky':(1200,265,1400,410),'continue':(851,981,1040,1034)}
def sample(n):
    a,b=(np.asarray(frame(p,n)).astype(float) for p in (old,new))
    row={}
    for label,(x,y,r,s) in rois.items():
        A,B=a[y:s,x:r],b[y:s,x:r]
        def contrast(img):
            L=img@np.array([.2126,.7152,.0722]);return abs(np.diff(L,axis=1)).mean()+abs(np.diff(L,axis=0)).mean()
        row[label]={'meanAbsoluteDifference':round(abs(A-B).mean(),3),
                    'beforeEdgeContrast':round(contrast(A),3),'afterEdgeContrast':round(contrast(B),3)}
    return row

if __name__=='__main__':
    stats={n:sample(n) for n in (30,46,51,56,69,94)}
    (out/'review').mkdir(exist_ok=True,parents=True)
    im=Image.new('RGB',(1380,263),'#131b1d')
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
    panels=[(old,30,'原 B 版'),(new,30,'近景虚化'),(new,94,'接管后')]
    if all((p/f'frame-{f:04d}.png').is_file() for p,f,t in panels):
        for i,(p,f,t) in enumerate(panels):
            im.paste(frame(p,f).crop((572,657,1024,878)),(4+460*i,38))
            ImageDraw.Draw(im).text((6+460*i,7),t,font=font,fill='#ecf2ec')
        im.save(out/'review/helm-display.png')
    (out/'review/native-comparison.json').write_text(json.dumps({
        'source':'Matched ordinary Shipping frames from the same saved helm view',
        'regions1080':rois,'inputFrame':45,'frameRate':30,'samples':stats},indent=2),encoding='utf-8')
