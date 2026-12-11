"""H19: measured-scale microrelief for the habitat. UE linear iron .56/.57/.58
as a conductor starting point, not a scan of this particular stainless grade.
https://dev.epicgames.com/documentation/en-us/unreal-engine/physically-based-materials-in-unreal-engine
"""
import json,os,hashlib,sys
from pathlib import Path
import numpy as np
from anodize1031 import png

BASE="H08R3DHab14F18K"
SHARED={'mat_0230':'Seal1038','mat_0032':'Seal1038','graphite':'Cast1038',
        'mat_0004':'Mould1038','mat_0232':'Mould1038'}
KEYS=('Satin1033','Basin1032','Coat1035','Glaze1035','Liner1037','Ivory1036',
      'Tin1035','Twill1036','Canvas1036','Seal1038','Cast1038','Mould1038','Percale1041','Walk1045','Touch1045')
def stage(root,zone):
    src=root/BASE
    dst=root/zone
    assert zone.startswith(BASE+'19') and zone.isalnum()
    cooked=json.loads((src/'cooked.json').read_bytes())
    assert hashlib.sha256((src/'K01-helm.glb').read_bytes()).hexdigest()==cooked['glb']
    dst.mkdir(exist_ok=True)
    # Immutable cook inputs only. Never export a new model into this folder.
    for f in ('changes.json','K01-helm.glb','runtime.json','source-map.json','materials-source.json',
              'degenerate-source.json','selection.json','screen-planes.json','source-lights.json'):
        if not (dst/f).exists():os.link(src/f,dst/f)
        if not (dst/f).samefile(src/f):raise ValueError(f)
    print(zone,cooked['glb'])

def bake(folder,k):
    isdoor=k=='Coat1035'
    isbasin=k=='Basin1032'
    atlas=k in ('Tin1035','Glaze1035')
    n=2048 if isdoor or isbasin or atlas else 512 if k in SHARED.values() else 1024
    h=768 if atlas else n
    if k=='Walk1045':n,h=4096,1024
    y,x=np.indices((h,n),dtype='f4')
    y=1-y/h;x=x/n
    rng=np.random.default_rng(23171+KEYS.index(k))
    def field(nx,ny=None):
        ny=ny or nx
        m=rng.standard_normal((ny,nx),dtype='f4')
        u=x*nx;v=y*ny
        i=u.astype('i4');j=v.astype('i4')
        u=u-i.astype('f4');v=v-j.astype('f4')
        u=u*u*(3-2*u);v=v*v*(3-2*v)
        j%=ny;i%=nx
        a=(i+1)%nx;b=(j+1)%ny
        return (m[j,i]*(1-u)+m[j,a]*u)*(1-v)+(m[b,i]*(1-u)+m[b,a]*u)*v
    def varied(rgb,val):
        return np.array(rgb,dtype='f4')+val[...,None]
    z=x*0;metal=z
    fine=rng.standard_normal(x.shape,dtype='f4')
    large=field(6,8)*.67+field(13,16)*.33
    dust=field(n//3,h//3)
    grain=.7*field(n//6,h//6)+.30*dust
    if k in ('Walk1045','Touch1045'):
        from abrasion1045 import contact
        col,rough,d=contact(k,x,y,grain,large,fine,"25AB" in folder.name)
    elif k in ('Ivory1036','Liner1037','Coat1035'):
        # A wet powder coat levels slightly in the sprayer direction. The wide
        # scatter lobe breaks at grazing angles while the substrate stays opaque.
        peel=.39*field(n//4,h//3)+.25*grain+.29*dust+.14*fine
        pits=np.clip(-dust-1.96,0,1)
        ripple=field(22,6)
        coat={'Ivory1036':[198,197,183],'Liner1037':[185,186,172],'Coat1035':[174,177,172]}[k]
        col=varied(coat,1.6*large+1.4*peel-8*pits)
        rough={'Ivory1036':141,'Liner1037':157,'Coat1035':123}[k]+8*large+12*peel+4*ripple
        d=.112*peel+.185*grain+.07*ripple-.15*pits
        if isdoor:
            X=x*170-150;Z=y*202+14
            for cx,cz,w,t,hx,hz,span in [(-102.65,186.55,36.97,21.55,-72.5,183,6.4),(-27.35,186.55,36.97,21.55,-57.5,183,6.4),(-29.30,54.5,36.95,33.49,3.3,63,8.81)]:
                depth=np.maximum(abs(X-cx)-w,abs(Z-cz)-t)
                rolled=np.exp(-((depth+1.9)/.31)**2)
                palm=np.exp(-((X-hx+.15*(Z-hz))/4.4)**2-((Z-hz)/(span+3.5))**2)
                rough-=17*rolled+35*palm
                col-=(3*palm+5*rolled)[...,None]
                d-=.13*rolled
    elif k in ('Basin1032','Satin1033','Tin1035'):
        lay=field(14,h)*.64+field(4,h//3)*.36
        draw=field(31,h//18)
        steel=varied([196,198,200] if isbasin else [201,203,204],2.1*lay+1.7*large+1.3*draw)
        col=steel
        rough=(104 if isbasin else 78)+lay*18+draw*7+large*6+fine*3
        d=.081*lay+.053*draw+.009*fine
        metal=z+253
        if isbasin:
            # retain a broad secondary polishing direction independent of the roller
            streaks=field(180,9)
            rough+=.85*streaks+3*np.sin(7*x+4*y+large*.4)
        if atlas:
            j=np.minimum((x*4).astype('i4'),3)
            raw=(j==0)|(j==2)
            tint=np.array([[198,199,194],[49,78,85],[209,173,121],[117,137,141]],'f4')[j]
            col=tint+np.where(raw,3*lay+large,grain+large)[...,None]
            rough=np.where(raw,rough+9,151+8*grain+5*large)
            d=np.where(raw,d,.09*grain+.027*fine)
            metal=np.where(raw,253.,0.)
    elif k=='Glaze1035':
        j=np.minimum((x*4).astype('i4'),3)
        fleck=np.clip((grain-1.31)*3,0,1)
        turning=np.sin(y*287+.31*large)+.29*np.sin(y*587+.17*large)
        col=np.array([[222,210,186],[152,177,175],[215,220,212],[46,78,88]],'f4')[j]+(2*large+1.2*turning-47*fleck)[...,None]
        rough=51+4*turning+7*large+22*fleck
        d=.045*turning-.065*fleck+.032*grain
    elif k=='Percale1041':
        a=2*np.pi*(191*x+.021*large+.014*grain)
        b=2*np.pi*(182*y+.022*field(17,4)+.018*grain)
        over=.5+.5*np.cos((a+b)*.5)
        yarn=over*np.cos(a)+(1-over)*np.cos(b)
        col=varied([207,202,187],5.3*yarn+2.25*large+3.2*fine+1.7*field(18,62))
        rough=222+8*yarn+4*fine
        d=.156*yarn+.041*fine+.032*grain
    elif k in ('Twill1036','Canvas1036'):
        warp=2*np.pi*(197*x+.038*large+.014*grain)
        weft=2*np.pi*(208*y+.042*field(11,18)+.014*grain)
        crossing=.5+.5*np.cos(warp/2-weft)
        yarn=np.cos(warp)*crossing+np.cos(weft)*(1-crossing)
        cloud=field(22,3)+.35*field(4,37)
        d=.205*yarn+.063*grain+.044*fine
        col=varied([208,199,175] if k=='Canvas1036' else [153,140,118],7*yarn+3.4*large+3.7*cloud+3*fine)
        if k=='Canvas1036':
            def stripe(q):
                v=abs(q-.5)
                return np.clip((.017-v)*900,0,1)+.6*np.clip((.004-abs(v-.032))*750,0,1)
            col-=np.maximum(stripe(x),stripe(y))[...,None]*[109,85,60]
        rough=214+9*yarn+7*grain+4*cloud
        if '19B22C' in folder.name:
            col-=(2.8*cloud+2.3*large)[...,None]
            if k=='Twill1036':col+=[4,4,3]
    else:
        c,r,a={'Seal1038':([41,43,43],193,.079),'Cast1038':([54,67,72],139,.15),
               'Mould1038':([166,164,151],150,.11)}[k]
        valley=np.maximum(0,-grain-.45)
        col=varied(c,2*large+2.7*grain-4*valley)
        rough=r+10*grain+6*large+7*valley
        d=a*(grain+.36*dust+.21*fine-.6*valley)
    if folder.name.startswith(BASE+'19B'):
        if k in ('Coat1035','Ivory1036','Liner1037'):
            d*=.24 if isdoor else .53
            if isdoor:rough=146+.53*(rough-123)
        elif k in ('Basin1032','Satin1033','Tin1035'):
            d*=.26
            if atlas:rough=np.where(raw,106+.4*(rough-87),rough)
            elif isbasin:
                rough=134+.40*(rough-104)
                col+=9
                # Scattering from a satin abraded surface; retain a narrow specular streak.
                metal=z+208
            else:
                col+=7
                rough=111+.48*(rough-78)
                metal=z+222
    if '25A' in folder.name and (isdoor or isbasin):
        from abrasion1045 import scuff
        metal=metal.copy()
        scuff(k,x,y,col,rough,metal,d,grain,large,"25AB" in folder.name)
    dy,dx=[.5*(np.roll(d,-1,i)-np.roll(d,1,i)) for i in (0,1)]
    normal=np.stack([-dx,dy,z+1],axis=-1)
    normal=127.5+127.5*normal/np.linalg.norm(normal,axis=-1,keepdims=True)
    for chan,pix in [('BaseColor',col),('ORM',np.stack([z+255,rough,metal],-1)),('Normal',normal)]:
        assert np.isfinite(pix).all()
        png(folder/f'T_{k}_{chan}.png',pix)
if __name__=='__main__':
    from build import OUT
    stage(OUT,sys.argv[1])

