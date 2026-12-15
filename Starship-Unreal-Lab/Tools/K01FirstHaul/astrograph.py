"""Atlas marks. Produce translucent marker textures from analytic surfaces.
Reference positions and all selectable points stay live in the 3D plot.
This is a nautical chart, not a screenshot of the planet renderer.
"""
import numpy as np
from PIL import Image
from chart_art import sat,step,add,lerp,v,frame,negative,veil,dust,lookup,uneven
from burnish import PATH

STOCK=['AtlasNight','AtlasTide','AtlasAnvil','AtlasSun','AtlasRelay','AtlasMeadow']

def ground():
    rng=np.random.default_rng(202624)
    w=1536;h=1168
    a=veil(rng,w,h,1.05)
    dust(rng,a,1.72)
    x=(np.arange(w)[None,:]+.5)/w
    y=(np.arange(h)[:,None]+.5)/h
    a*=np.array([.58,.68,.74],'f')
    add(a,v('0c1c29'),.72*sat(1.03-(y-.4)**2*1.4))
    # Film density at the edges reduces the halo behind the chart keys.
    return negative(a*((.98-.26*((x-.45)*2)**2-.31*((y-.40)*2)**2))[...,None])

def body(kind,side=576):
    g=np.random.default_rng(1901+kind)
    r=(.419,.226,.193)[kind]
    y,x=np.mgrid[0:side,0:side].astype('f')
    x=(x+.5-side/2)/(r*side);y=(y+.5-side/2)/(r*side)
    u=x*.9537-.3007*y;v0=y*.9537+.3007*x
    q=np.hypot(x,y)
    theta=np.arctan2(v0,u)
    z=np.sqrt(sat(1.-q*q))
    def wav(m,n=None):return uneven(g,side,side,m,n if n else m)
    grain=wav(19)*.6+wav(6)*.36+wav(1.7)*.25
    alpha=sat(.5+(1.-q)*r*side)
    if kind==0:
        inc=sat(-.365*x-.84*y+.249*z)
        u1=8192*.641+1303.7973*np.arctan2(u,z+.003)
        w1=4096*.53+1303.7973*np.arcsin(np.clip(v0,-1,1))
        terrain=lookup(u1,w1)
        low,high,land=(terrain[:,:,j] for j in range(3))
        shade=lookup(u1-19,w1-9)[:,:,0]
        cloud=step(.105,.76,.94*low+.22*high+grain*.051)
        tex=lerp(v('144369'),v('828064'),step(.59,.62,land))
        tex*=((1.-.42*shade)*(.35+.73*inc))[...,None]
        sky=lerp(v('6b899b'),v('efffff'),sat(.55+grain*.11+(low-shade)*1.4))
        a=lerp(tex,sky,cloud)
        a*=step(-.36,.24,-.365*x-.84*y+.249*z)[...,None]
        add(a,v('081428'),1.-inc)
        add(a,v('5cabff'),np.exp(-6*z)*(.17+.69*inc))
        add(a,v('c7faff'),np.exp(-29*np.abs(q-1.))*inc)
        alpha=np.maximum(alpha,np.exp(-23*np.abs(q-1))*(.28+.69*inc))
    elif kind==1:
        # A ring in an inclined plane intersects the line of sight in front
        # of one hemisphere and disappears into the planet's actual shadow.
        inc=sat(-.568*x-.74*y+.21*z)
        lift=sat(.09+.99*inc)
        phi=np.arcsin(np.clip(v0*.967-.182*z,-1,1))+.008*wav(30)+.003*grain
        uprush=.31*np.sin(21*phi)+.16*np.cos(61*phi)+.08*np.sin(156*phi)+.05*grain
        a=lerp(v('895445'),v('ffe8ba'),sat(.65+uprush))
        a=a*lift[...,None]+v('0a1322')
        add(a,v('ffd6a1'),np.exp(-9*z)*inc)
        d=np.hypot(u,v0/.267)
        f=step(1.22,1.25,d)*step(2.065,2.04,d)*(.70+.14*np.cos(d*91)+.12*np.sin(198*d))
        f*=1.-.86*step(1.637,1.652,d)*step(1.717,1.702,d)
        f*=1.-.69*step(1.808,1.821,d)*step(1.852,1.84,d)
        f*=sat((v0>0).astype('f')+(1.-alpha))
        ring=v('efddc4')*(.35+.63*step(.50,1.,np.abs(u-.23*v0))+.031*grain)[...,None]
        mask=f+alpha*(1.-f)
        a=lerp(a,ring,sat(f/np.maximum(mask,.001)))
        alpha=mask
    else:
        ray=wav(28)*.047+.016*grain
        face=lerp(v('ffa84f'),v('fff9da'),sat(z+.31+ray))
        halo=np.exp(-2.14*sat(q-1)-.88*sat((q-1.)*.38))/.84
        strands=np.sin(theta*49)+.36*np.sin(theta*164)+.23*np.cos(theta*301)
        alpha=np.maximum(alpha,sat(halo*(.75+ray+.067*strands)*step(2.54,1.42,q)))
        a=lerp(v('ee8537'),face,step(1.12,.945,q))
    result=negative(a)
    result.putalpha(frame(alpha*255))
    return result

def printset(root):
    root.mkdir(parents=True,exist_ok=True)
    ground().save(root/'T_AtlasNight.png')
    for j,n in enumerate(STOCK[1:4]):body(j).save(root/('T_'+n+'.png'))
    for name in ('Relay','Meadow'):
        p=Image.open(PATH/(name.lower()+'.png'))
        p.resize((640,480),Image.Resampling.LANCZOS).save(root/('T_Atlas'+name+'.png'))
if __name__=='__main__':printset(PATH)
