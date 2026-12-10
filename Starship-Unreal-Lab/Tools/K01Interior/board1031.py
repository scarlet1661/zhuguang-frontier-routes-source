"""Quarter-sawn timber strip stock, knife scores and a routed perimeter channel."""
import numpy as np
from anodize1031 import png
def bake(folder):
    n=1024
    y,x=np.mgrid[0:n,0:n].astype('f4')/(n-1)
    rng=np.random.default_rng(2904)
    # Narrow laminated staves with independent phase, annual spacing and figure.
    u=x*7
    j=np.minimum(u.astype(int),6)
    stripe=rng.uniform(-1,1,7)[j]
    z=(u-j)+.048*np.sin(y*6+stripe*11)+.015*np.sin(y*13+stripe*7+u)
    wave=52*z+2*np.sin(z*5+stripe*8)+stripe*31+.44*np.sin(37*z+y*4)
    fibres=.45*np.sin(wave)+.38*np.sin(wave*2.06)+.21*np.sin(wave*4.34)
    fine=rng.normal(0,1,(n,n)).astype('f4')
    grain=np.interp(z*1200,np.arange(-200,1500),rng.normal(0,1,1700))
    join=np.clip(1-np.abs(u-np.round(u))*83,0,1)
    cuts=np.zeros_like(x)
    for _ in range(164):
        ax=rng.uniform(.21,.78);ay=rng.uniform(.19,.85)
        slope=rng.normal(0,.64)
        dx=x-ax
        cuts+=np.clip(1-abs(y-ay-dx*slope)/rng.uniform(.0005,.0021),0,1)*np.clip(1-abs(dx)/rng.uniform(.04,.29),0,1)
    q=np.hypot(np.maximum(abs(x-.5)-.419,0)*29,np.maximum(abs(y-.5)-.429,0)*33)
    groove=np.exp(-((q-1.25)/.165)**2)
    dark=7*stripe+6*fibres+4*grain+fine*1.7-13*join-19*groove
    col=dark[:,:,None]+np.array([123,87,51])+cuts[:,:,None]*17
    height=.06*fibres+.044*grain+.011*fine-.36*cuts-.1*join-3.4*groove
    a,b=np.gradient(height)
    normal=np.stack([-b,a,1+x*0],-1)
    normal=127.5+127.5*normal/np.linalg.norm(normal,axis=-1,keepdims=True)
    orm=np.stack([255-45*groove,152+4*grain+fine*4+32*cuts-24*y,np.zeros_like(x)],-1)
    for name,data in (('BaseColor',col),('ORM',orm),('Normal',normal)):
        png(folder/('T_Wood1031_'+name+'.png'),data)
