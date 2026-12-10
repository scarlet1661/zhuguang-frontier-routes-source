"""A straight fine pitch repeat, axial stock brushing with intermittent drag marks and finger polish."""
import numpy as np
from anodize1031 import png

def bake(folder):
    n=1024
    rng=np.random.default_rng(1033)
    y,x=np.mgrid[:n,:n].astype('f4')*(2*np.pi/n)
    grain=rng.normal(0,1,(n,n)).astype('f4')
    ridges=rng.normal(0,1,(n,1)).astype('f4')
    for i in range(6):
        grain=(grain+.5*np.roll(grain,2**i,1)+.5*np.roll(grain,-2**i,1))*.5
    groove=grain*1.1+ridges*.85
    touch=np.sin(x*3+y*5+np.sin(4*x))*np.cos(y*3-x*2)
    patina=.35*np.sin(7*x+5*y+np.sin(y*6))+touch*.42
    rough=112+groove*6+patina*3+rng.normal(0,2,(n,n))
    brightness=groove*1.88+patina*1.63
    base=np.array([209,210,207])+brightness[:,:,None]
    h=.012*groove+.009*rng.normal(0,1,(n,n))
    nx,ny=[.5*(np.roll(h,1,a)-np.roll(h,-1,a)) for a in (1,0)]
    normal=np.stack((nx,ny,np.ones_like(nx)),axis=-1)
    normal=127.5+127.5*normal/np.linalg.norm(normal,axis=-1,keepdims=True)
    orm=np.stack((np.full_like(x,255),rough,222+2*touch),axis=2)
    for key,tex in [('BaseColor',base),('ORM',orm),('Normal',normal)]:
        png(folder/('T_Satin1033_'+key+'.png'),tex)
