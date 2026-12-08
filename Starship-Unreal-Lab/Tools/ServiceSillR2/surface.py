"""Make a private, mipmapped PBR atlas. All four bands use the same ship-space UV."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
out=Path(__file__).resolve().parents[2]/'Automation/Evidence/ServiceSillR2'
w,h=1024,128
rng=np.random.default_rng(1965)
y=np.linspace(-76,76,w)[None,:]
x=np.linspace(21,-21,h)[:,None]
traffic=np.exp(-((y+4)/36)**2)*(.62+.38*np.cos((x+10)/40))
def noise(sw,sh):
    return np.asarray(Image.fromarray(rng.integers(0,256,(sh,sw),dtype=np.uint8)).resize((w,h),Image.Resampling.BILINEAR),dtype=float)/255-.5
bc=[];orm=[];norm=[]
for i,(base,r,m) in enumerate([((178,132,65),.87,.02),((76,88,92),.56,.48),((122,132,132),.38,.83),((44,49,50),.77,.15)]):
    grains=noise(850,116)+.85*noise(400,79)
    finish=noise(135,34)
    if i==0:
        # Embedded aggregate. A little binder shows through along the walking line.
        v=(grains*39+finish*11)*(1-.30*traffic)+traffic*3
        bump=grains*.23
        rr=r+grains*.14-traffic*.09
    else:
        brushed=noise(310,6)
        v=grains*4+finish*5+brushed*(9 if i==2 else 5)+traffic*(4 if i in (1,2) else 0)
        bump=grains*(.018 if i!=3 else .035)
        rr=r+finish*.08-(traffic*.13 if i in (1,2) else 0)
    color=np.clip(np.array(base)[None,None,:]+v[:,:,None],0,255)
    gy,gx=np.gradient(bump);n=np.stack((-gx,gy,np.ones_like(gx)),axis=2)
    n/=np.linalg.norm(n,axis=2,keepdims=True)
    bc.insert(0,color);norm.insert(0,(n+1)*127.5)
    orm.insert(0,np.stack((np.ones((h,w)),np.clip(rr,0,1),np.full((h,w),m)),2)*255)
for name,data in [('BC',bc),('N',norm),('ORM',orm)]:
    Image.fromarray(np.concatenate(data).astype('uint8')).save(out/f'T_ServiceSill_{name}.png')
