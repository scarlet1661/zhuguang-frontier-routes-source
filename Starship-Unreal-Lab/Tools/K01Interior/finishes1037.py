"""PBR channels in the same ship-scale UV chart as the pressed panel tool."""
import numpy as np
from anodize1031 import png

def bake(folder,key):
    sheet=key=='Liner1037'
    assert sheet or key=='Tread1037'
    n=1024 if sheet else 512
    gen=np.random.default_rng(30137)
    y,x=np.indices((n,n),dtype=np.float32)/n
    def field(nx,ny):
        g=gen.standard_normal((ny,nx),dtype=np.float32)
        u=x*nx;v=y*ny;i=u.astype(int);j=v.astype(int)
        u-=i;v-=j
        u=u*u*(3-2*u);v=v*v*(3-2*v)
        return (1-v)*((1-u)*g[j,i]+u*g[j,(i+1)%nx])+v*((1-u)*g[(j+1)%ny,i]+u*g[(j+1)%ny,(i+1)%nx])
    micro=field(n,n); orange=field(n//3,n//3)
    soft=field(7,9)+.3*field(35,32)
    if sheet:
        # Long, low contrast wiping arcs primarily scatter reflected light.
        t=y+.112*np.sin(2*np.pi*x+.4)+.015*soft
        faint=np.power(np.maximum(0,np.cos(t*np.pi*12)),26)*np.clip(.8*soft,0,1)
        flecks=np.clip(-micro-2.24,0,1)
        h=.095*orange+.042*micro+.005*soft-.14*flecks
        r=146+5*orange+4*micro+10*soft-17*faint-9*flecks
        rgb=[184,185,170]+(3.2*soft+2.2*orange+1.8*micro-12*flecks)[...,None]
    else:
        knurl=np.cos(x*np.pi*96)*np.cos(y*np.pi*96)
        h=.084*knurl+.066*orange+.062*micro
        r=181+12*soft+8*orange-14*knurl
        rgb=[58,65,67]+(2.1*soft+4*orange+5*micro+2*knurl)[...,None]
    dy,dx=[.5*(np.roll(h,-1,i)-np.roll(h,1,i)) for i in [0,1]]
    nrm=np.stack((-dx,dy,np.ones_like(dx)),axis=-1)
    nrm=127.5+127.5*nrm/np.linalg.norm(nrm,axis=-1,keepdims=True)
    for ch,data in [('BaseColor',rgb),('ORM',np.stack((x*0+255,r,x*0),axis=-1)),('Normal',nrm)]:
        png(folder/('T_'+key+'_'+ch+'.png'),np.clip(data,0,255))

