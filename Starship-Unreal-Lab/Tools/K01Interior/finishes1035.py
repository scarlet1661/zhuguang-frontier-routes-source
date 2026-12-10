"""Cabinet powder coat and two original multi-finish sheets in authored UV space."""
import numpy as np
from anodize1031 import png
def bake(folder,key):
    door=key=='Coat1035'
    h,w=(2048,2048) if door else (768,2048)
    rng=np.random.default_rng({'Coat1035':1,'Glaze1035':2,'Tin1035':3}[key])
    def random(shape):return rng.standard_normal(shape,dtype='f4')
    def soft(k):
        a=random((h//k+2,w//k+2))
        i=np.arange(w)//k;j=np.arange(h)//k
        u=(np.arange(w)%k/k).astype('f4');v=(np.arange(h)%k/k).astype('f4')[:,None]
        u=u*u*(3-2*u);v=v*v*(3-2*v)
        tmp=a[:,i]*(1-u)+a[:,i+1]*u
        return tmp[j,:]*(1-v)+tmp[j+1,:]*v
    y,x=np.mgrid[:h,:w].astype('f4')
    y=1-y/(h-1);x/=w-1
    zero=x*0;f=random(x.shape)
    if door:
        X=x*170-150;Z=y*202+14
        wipe=zero.copy();shadow=zero.copy();edge=zero.copy();scuff=zero.copy()
        for cx,cz,w0,h0,hx,hz,span in [(-102.65,186.55,36.97,21.55,-72.5,183,6.4),(-27.35,186.55,36.97,21.55,-57.5,183,6.4),(-29.30,54.5,36.95,33.49,3.3,63,8.81)]:
            dx=X-hx;dz=Z-hz
            wipe+=np.exp(-((dx+.18*dz)/4.9)**2-(dz/(span+3.9))**2)
            for s in [-1,1]:
                shadow+=np.exp(-((dx/2.22)**2+((dz-s*span)/2.32)**2))
            d=np.maximum(abs(X-cx)-w0,abs(Z-cz)-h0)
            edge+=np.exp(-((d+1.92)/.26)**2)+.54*np.exp(-((d+.71)/.32)**2)
            for _ in range(14):
                u0,v0=rng.uniform(-4,4),rng.uniform(-span-3,span+3)
                v=dz-v0;u=dx-u0
                scuff+=np.maximum(0,1-abs(v-.13*u**2+.26*u)/.118)*np.maximum(0,1-abs(u)/rng.uniform(.45,2.6))
        peel=.55*soft(2)+.45*soft(4)+.51*f
        field=.94*soft(63)+.58*soft(22)+.26*soft(10)
        tone=field*1.53+peel*2.0-wipe*4.5-shadow*14-edge*8+scuff*14
        color=np.array([171,173,169],dtype='f4')+tone[:,:,None]
        rough=162+8*peel+4*field-wipe*(50+6*soft(8))-edge*21+scuff*38
        metal=zero;depth=.05*peel-.145*edge-.17*scuff
    else:
        j=np.minimum((x*4).astype(int),3)
        phase=soft(32);spin=np.sin(245*y+.59*phase)+.61*np.sin(468*y+.5*phase)
        if key=='Glaze1035':
            tones=[[222,210,186],[152,177,175],[215,220,212],[46,78,88]]
            freckles=np.clip((soft(2)+f*.31-1.92)*1.52,0,1)
            tone=2.37*phase+1.91*spin+.64*f-49*freckles
            rough=73+6*spin+6*phase+11*freckles
            depth=spin*.099+.008*f-.072*freckles
            metal=zero
        else:
            tones=[[151,155,148],[49,78,85],[186,155,112],[117,137,141]]
            grain=random((h,1))+.45*f
            brushed=(j==0)|(j==2)
            tone=np.where(brushed,grain*4.45+phase*2.62,soft(3)*1.41+phase*2.81+f*1.3)
            rough=np.where(brushed,111+grain*9+phase*9,163+f*4+phase*6)
            metal=np.where(brushed,182.,7.)
            depth=np.where(brushed,grain*.037,f*.019)
        color=np.array(tones,dtype='f4')[j]+tone[:,:,None]
    a,b=np.gradient(depth)
    n=np.stack([-b,a,zero+1],-1)
    n=127.5+127.5*n/np.linalg.norm(n,axis=2,keepdims=True)
    orm=np.stack((zero+255,rough,metal),-1)
    for channel,t in [('BaseColor',color),('Normal',n),('ORM',orm)]:
        png(folder/('T_'+key+'_'+channel+'.png'),t)
