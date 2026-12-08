"""Locate the reviewer's crop in the existing unlabelled gameplay frames."""
from pathlib import Path
import json
import sys
from PIL import Image
import numpy as np

e=Path(__file__).resolve().parents[2]/"Automation/Evidence"
ref=Image.open(sys.argv[1]).convert("L")
before=e/"K01Access954"
frames=[before/"rail-and-feet/after/stair.png",before/"whole-flight/after/stair.png",
        before/"detail/4f16629360ea/1080/boarding-joint.png"]
frames+=list((before/"shipping/4f16629360ea/1080").glob("*.png"))


def search(img, scales, ratio):
    a=np.asarray(img.resize(tuple(round(v*ratio) for v in img.size)),dtype=float)
    h,w=a.shape
    spec=np.fft.rfft2(a)
    def integral(v):return np.pad(v.cumsum(0).cumsum(1),((1,0),(1,0)))
    a1,a2=integral(a),integral(a*a)
    best=(-1,None)
    for scale in scales:
        nx,ny=(int(round(v*scale*ratio)) for v in ref.size)
        if nx<4 or ny>h or nx>w:continue
        t=np.asarray(ref.resize((nx,ny)),dtype=float)
        t=t-t.mean()
        corr=np.fft.irfft2(spec*np.fft.rfft2(t,s=a.shape,axes=(0,1)).conjugate(),s=a.shape,axes=(0,1))[:h-ny+1,:w-nx+1]
        def area(u):return u[ny:,nx:]+u[:-ny,:-nx]-u[ny:,:-nx]-u[:-ny,nx:]
        score=corr/np.maximum(1.,np.sqrt(np.maximum(area(a2)-area(a1)**2/(nx*ny),0.)*(t*t).sum()))
        j,i=np.unravel_index(score.argmax(),score.shape)
        value=score[j,i]
        if value>best[0]:best=(value,[scale,int(i/ratio),int(j/ratio)])
    return best


if __name__=="__main__":
    best=(-1,None,None)
    for frame in frames:
        if not frame.is_file():continue
        image=Image.open(frame).convert("L")
        score,match=search(image,np.geomspace(.22,2.0,32),.15)
        if score>best[0]:best=(score,frame,match)
    score,frame,match=best
    image=Image.open(frame).convert("L")
    score,(scale,x,y)=search(image,np.linspace(match[0]*.94,match[0]*1.06,29),.40)
    result=dict(baseline=str(frame),similarity=score,region=[x,y,round(x+ref.width*scale),round(y+ref.height*scale)])
    print(result)
    (e/"K01Mast955/crop.json").write_text(json.dumps(result,indent=2))
