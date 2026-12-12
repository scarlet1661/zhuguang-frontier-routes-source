"""Ship-space wear maps. Distances in cm; chroma changes kept below the roughness signal."""
import numpy as np
from anodize1031 import png

def bake(folder,key):
    cloth=key=="Linen1032"
    h,w=(2048,1024) if cloth else (2048,2048)
    rng=np.random.default_rng(3201)
    y,x=np.mgrid[0:h,0:w].astype('f4')
    x/=(w-1);y/=(h-1)
    sin,cos,exp,abs=np.sin,np.cos,np.exp,np.abs
    fine=rng.normal(size=x.shape).astype('f4')
    def warp(u,v,n):
        return sin(u*n+1.2*cos(v*9))+sin((u*.73+v*.67)*n*1.56)+.7*cos(v*n*2+.4*sin(5*u))
    def grain(size):
        return warp(x,y,size)+.55*warp(y,x,size*2.16)+.23*warp(x,y,size*5.73)
    def noise(k):
        # Bicontinuous, seeded stochastic variation with no directional repeats.
        ny,nx=h//k+2,w//k+2
        tile=rng.normal(size=(ny,nx)).astype("f4")
        ix=np.arange(w)//k;iy=np.arange(h)//k
        dx=(np.arange(w)%k/k).astype("f4");dy=(np.arange(h)%k/k).astype("f4")[:,None]
        dx=dx*dx*(3-2*dx);dy=dy*dy*(3-2*dy)
        tmp=tile[:,ix]*(1-dx)+tile[:,ix+1]*dx
        return tmp[iy,:]*(1-dy)+tmp[iy+1,:]*dy
    zero=np.zeros_like(x)
    if cloth:
        u=x*34.7;v=y*80.47
        edge=np.minimum(u,34.7-u);dy=np.minimum(v,80.47-v)
        # Herringbone selvages, woven borders and interrupted needles on both free ends.
        a=u*48+.51*sin(3*v)+.18*grain(3)
        b=v*48+.48*sin(2*u)
        yarn=.6*sin(a)+.5*cos(b)+.66*sin(a/2)*cos(b/2)
        stitch=exp(-((edge-.65)/.083)**2)+exp(-((dy-1.28)/.081)**2)
        seam=stitch*(.48+.49*sin(np.where(edge<1,v,u)*17))
        border=(.5+.5*np.tanh(16*(.66-edge)))+(.5+.5*np.tanh(16*(1.27-dy)))
        stripe=exp(-((dy-5.7)/.92)**10)+.91*exp(-((dy-7.29)/.22)**4)+.72*exp(-((dy-4.09)/.18)**4)
        salt=yarn*6+3.9*grain(16)+fine*4.1+seam*24-stitch*15-border*8
        col=np.array([178,163,136])+salt[:,:,None]-stripe[:,:,None]*np.array([112,77,53])
        z=.18*yarn+.051*fine+.63*seam-.31*stitch+.42*border
        if '47C' in folder.name:
            col+=np.array([13,15,17])*(1-.87*stripe[...,None])
        rough=206+fine*5-13*stripe
        if (folder/'changes.json').exists():
            import json
            if json.loads((folder/'changes.json').read_bytes()).get('napMap'):
                # The outer towel end is V=0 in the author UV. The return
                # has a second wear band; the fold grips the actual rail at
                # V=.56. V is inverted in the native export. All units cm.
                drift=.56*noise(64)+.30*noise(18)+.075*noise(6)
                flow=u+.078*(v-62)+drift
                palm=exp(-((flow-20)/7.3)**2-((v-64.1)/10.5)**2)
                stroke=exp(-((flow-13.2)/3.1)**2-((v-57.4)/8.6)**2)
                face=np.clip(.84*palm+.61*stroke,0,1)
                back=.39*exp(-((u+drift-19)/8)**2-((v-12.6)/7.5)**2)
                bar=.81*exp(-((v-35.41+.32*sin(.67*u)) / 1.39)**2)
                rub=np.clip(face+back+bar,0,1)*(1-np.minimum(1,stitch+stripe+.92*border))
                pile=.47*noise(3)+.39*noise(6)+.14*fine
                strands=sin(8.7*flow+.39*sin(.86*v)+.3*pile)
                shoulder=exp(-((flow-23.9)/4.)**2-((v-57.3)/9.2)**2)
                lay=np.clip(rub*(1+.17*strands+.1*drift),0,1)
                z=z*(1-.50*lay)+.17*pile*(1-.42*lay)+.024*strands*lay
                rough+=6.3*pile-49*lay+9*shoulder
                col+=(4.5*pile-9.5*lay+6*shoulder+2.5*drift*lay)[...,None]
                proof={k:float(np.mean(rough[mask])) for k,mask in {
                    'frequent':(lay>.57)&(v>47),'back':(v>10)&(v<20)&(edge>5),
                    'protected':(edge>1.5)&(edge<4.5)&(v>51)&(v<70),'rail':bar>.62}.items()}
                assert 16<proof['protected']-proof['frequent']<62
                (folder/'towel-contact.json').write_text(json.dumps(proof,indent=1))
        metal=zero
    elif key=="Enamel1032":
        X=x*156-143;Z=(1-y)*195+17
        oil=zero.copy();joint=zero.copy()
        for ax,az in ((-129,185),(2.3,185),(3.5,63)):
            r=np.hypot((X-ax)/5,(Z-az)/10)
            oil+=exp(-r*r)*(.94+.12*noise(26))
            joint+=exp(-((r-.52)/.18)**2)
        d=np.minimum(np.minimum(abs(Z-164.66),abs(Z-208.5)),np.minimum(abs(X+65),np.minimum(abs(X-10.4),abs(X+140.4))))
        worn=exp(-d/.59)*(Z>164)*(Z<209)
        # A folded return and shallow inner press with tangential highlights.
        def land(cx,cz,hw,hh):
            q= np.hypot(np.maximum(abs(X-cx)-hw+2,0),np.maximum(abs(Z-cz)-hh+2,0))-2
            return exp(-(q/.24)**2)
        press=land(-27.2,186.56,34.8,19.12)+land(-102.8,186.56,34.8,19.12)+land(-29.27,54.4,34.6,30.9)
        orange=.7*noise(2)+.75*fine
        wipe=noise(3)+noise(12)
        patina=.75*noise(85)+.82*orange+.75*noise(17)-6*oil-4*worn-9*press
        col=np.array([180,183,181])+patina[:,:,None]
        rough=144+3.1*orange+3*noise(18)-60*oil+6*wipe*oil-21*worn+7*press
        z=.021*orange-.67*press
        metal=zero
    else:
        X=x*178-154;Y=y*140+181
        # Water beads gather by mixer and draining area. The cutting surface stays clean.
        rim=zero.copy()
        irregular=noise(24)
        for cx,cy,r,angle in [(-30,252,6.6,1.2),(-29.9,290.4,5.9,-.9),(-1.7,221,3.8,.4)]:
            length=np.hypot(X-cx,(Y-cy)*1.04)
            arc=np.clip((cos(np.arctan2(Y-cy,X-cx)+angle)-.08)*1.35+.18*irregular,0,1)
            rim+=exp(-((length-r+.07*irregular)/.185)**2)*arc
        beads=zero.copy();outline=zero.copy()
        for cx,cy,count,span in [(-34,284,9,2.8),(-24,267,14,3.4),(-26,251,9,2.3),(-4,234,9,3.1),(3,254,4,2.2)]:
            for _ in range(count):
                sx,sy=rng.normal([cx,cy],span)
                i=int((sy-181)*h/140);j=int((sx+154)*w/178)
                box=np.s_[i-14:i+15,j-14:j+15]
                radius=.045+.246*rng.random()**2
                r=np.hypot(X[box]-sx,(Y[box]-sy)*rng.uniform(.71,1.22))/radius
                beads[box]+=exp(-r**2.6)
                outline[box]+=exp(-((r-1)/.25)**2)
        brushed=rng.standard_normal(h).astype('f4')[:,None]*.62+fine*.62
        age=.51*noise(18)+.41*noise(93)
        drag=np.zeros_like(x)
        for _ in range(89):
            ax,ay=rng.uniform(-47,-8),rng.uniform(225,273)
            st=rng.normal(.0,.42);dx=X-ax
            drag+=np.clip(1-abs(Y-ay-dx*st-.01*dx**2)/.079,0,1)*np.clip(1-abs(dx)/rng.uniform(1.5,8),0,1)
        col=np.array([157,159,158])+(brushed*1.7+age*1.4+rim*6+outline*9+beads*2+drag*5)[:,:,None]
        rough=142+brushed*4+age*5+rim*24+outline*18-beads*74+drag*21
        z=brushed*.011+rim*.065+beads*.46+outline*.08-drag*.1
        metal=zero+183-60*beads
    a,b=np.gradient(z)
    n=np.stack([-b,a,zero+1],-1)
    n=127.5+127.5*n/np.linalg.norm(n,axis=2,keepdims=True)
    orm=np.stack((zero+255,rough,metal),-1)
    for name,m in [('BaseColor',col),('Normal',n),('ORM',orm)]:
        png(folder/('T_'+key+'_'+name+'.png'),m)
