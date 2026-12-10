"""Five seamless, reproducible materials; period in cm is set by the mesh UVs."""
import numpy as np
from anodize1031 import png

def bake(folder,key):
    rng=np.random.default_rng(1036)
    n=1024
    y,x=np.indices((n,n),dtype='f4')/n
    a,b=x*2*np.pi,y*2*np.pi
    def noise(m):
        grid=rng.normal(size=(m,m)).astype('f4')
        i,j=(x*m).astype(int),(y*m).astype(int)
        u,v=x*m-i,y*m-j
        u=u*u*(3-2*u);v=v*v*(3-2*v)
        c,d=(i+1)%m,(j+1)%m
        return (1-v)*((1-u)*grid[i,j]+u*grid[c,j])+v*((1-u)*grid[i,d]+u*grid[c,d])
    fine=noise(1024);grain=noise(360);broad=noise(11)+.42*noise(38)
    z=x*0;metal=z
    if key=='Deck1036':
        # Molded anti-slip coins on offset rows with shallow dished centres.
        u=(x*12+.25*np.cos(np.pi*np.floor(14*y)))%1-.5;v=14*y%1-.5
        r=np.sqrt((u*1.08)**2+v*v)
        rib=np.clip((.39-r)*24,0,1)
        d=.93*rib-.36*np.exp(-45*r*r)+.053*grain+.025*fine
        color=np.array([64,74,78])+(4*broad+rib*10+3*fine+4*grain)[...,None]
        rough=191-18*rib+8*grain+5*broad
    elif key in ('Canvas1036','Twill1036'):
        linen=key.startswith('Canvas')
        warp=a*198+.21*grain+.2*broad;weft=b*208+.3*grain
        twine=np.sin(warp*.5-weft)*.48+.53*np.cos(warp)+.64*np.cos(weft)
        d=.14*twine+.046*grain+.026*fine
        stains=2.9*broad+8*twine+4.35*grain+4.13*fine
        if linen:
            def stripe(v):
                w=abs(v%1-.5)
                return np.clip((.017-w)*900,0,1)+.60*np.clip((.004-abs(w-.032))*750,0,1)
            g=np.maximum(stripe(x),stripe(y))
            color=np.array([209,199,175])+(stains-10*np.cos(b*2)**8)[...,None]-g[...,None]*[109,85,60]
        else:
            color=np.array([154,141,120])+(stains+2.32*np.cos(a*8+b*2))[...,None]
        rough=213+10*twine+5*grain
    elif key=='Ivory1036':
        d=.049*grain+.028*fine+.027*broad
        color=np.array([200,198,182])+(1.8*broad+2.05*grain+1.4*fine)[...,None]
        rough=124+6*broad+7*grain+3*fine
    else:
        assert key=='Anodic1036'
        turn=rng.normal(size=(n,1))+.21*grain
        d=.049*turn+.027*grain+.02*fine
        color=np.array([89,100,103])+(4.69*turn+2.27*broad+1.5*grain)[...,None]
        rough=126+7*turn+6*broad+4*fine;metal=z+183
    v,u=(.5*(np.roll(d,-1,i)-np.roll(d,1,i)) for i in (0,1))
    norm=np.stack([-u,v,z+1],-1)
    norm=127.5+127.5*norm/np.linalg.norm(norm,axis=2,keepdims=True)
    for channel,pixels in [('BaseColor',color),('Normal',norm),('ORM',np.stack([z+255,rough,metal],-1))]:
        png(folder/('T_'+key+'_'+channel+'.png'),np.clip(pixels,0,255))
