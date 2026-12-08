"""Register the player's screen crop against the last two-column photo plate."""
from pathlib import Path
import numpy as np
from PIL import Image
import json
root=Path('Automation/Evidence/K01CowlSeam882')
src=root/'player-crop.png'
q=Image.open(src).convert('L')
base=Image.open('Automation/Evidence/K01CowlFair881/review/joint.jpg').convert('L')
# The right column starts at (496,44) on the displayed 1080p board.
a=np.asarray(base.crop((496,140,845,360)),float)
def match(w):
    h=round(w*q.height/q.width)
    t=np.asarray(q.resize((w,h),Image.Resampling.LANCZOS),float);mean=t.mean()
    k=t-mean;H,W=a.shape
    cross=np.fft.irfft2(np.fft.rfft2(a)*np.conj(np.fft.rfft2(k,s=(H,W),axes=(0,1))),s=(H,W),axes=(0,1))[:H-h+1,:W-w+1]
    def box(m):
        cs=np.pad(m,((1,0),(1,0))).cumsum(0).cumsum(1)
        return cs[h:,w:]-cs[:-h,w:]-cs[h:,:-w]+cs[:-h,:-w]
    var=np.maximum(box(a*a)-box(a)**2/(h*w),1e-9)
    scores=cross/np.sqrt(var*(k*k).sum())
    y,x=np.unravel_index(np.argmax(scores),scores.shape)
    return scores[y,x],(x+496,y+140,w,h)
score,(x,y,w,h)=max(match(w) for w in range(49,166))
print(round(float(score),5),[x,y,w,h], '1080 rectangle',[(x-496)/2.6+659,(y-44)/2.6+535,w/2.6,h/2.6])


(root/'registration.json').write_text(json.dumps(dict(correlation=float(score),matchedReviewRectangle=list(map(int,(x,y,w,h))),frame1080=[(x-496)/2.6+659,(y-44)/2.6+535,w/2.6,h/2.6]),indent=2))
