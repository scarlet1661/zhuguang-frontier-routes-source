"""Use grain, shoe polish, recessed dirt and edge chips in actual physical regions."""
from PIL import Image,ImageDraw
import numpy as np
from pathlib import Path
from freight_finish import finish

def atlas(root):
    p=Path(root)
    finish(p)
    a=np.asarray(Image.open(p/'T_Insulated.png')).copy()
    m=np.asarray(Image.open(p/'T_CrateResponse.png')).copy()
    rng=np.random.default_rng(528771)
    def patch(n):
        return np.s_[n//4*512:n//4*512+512,n%4*512:n%4*512+512]
    Y,X=np.indices((512,512),dtype=np.float32)
    x=(X-256.)/235.;y=(Y-256.)/235.
    edge=1.-np.maximum(np.abs(x),np.abs(y))
    def fog(w,h=None):
        return np.asarray(Image.fromarray(rng.normal(0.,1.,(h or w,w)).astype(np.float32)).resize((512,512),Image.Resampling.BICUBIC))
    def wear(dens,number,narrow=False):
        scuff=Image.new('L',(512,512));d=ImageDraw.Draw(scuff)
        for i in range(dens):
            u,v=rng.uniform(0.,512.,2)
            dx,dy=rng.uniform(-9.,9.,2)
            if rng.random()<.56:
                center=17.+abs(14.*rng.normal())
                if i%2:u=center if rng.random()<.5 else 512.-center;dy*=1.65
                else:v=center if rng.random()<.5 else 512.-center;dx*=1.88
            if narrow and rng.random()<.55:
                v=rng.choice([96.,416.])+rng.normal(0.,13.)
                dx*=6.;dy*=.26
            d.line((u,v,u+dx,v+dy),int(rng.uniform(22.,185.)),int(rng.choice([1,1,1,2,2,3])))
        return np.asarray(scuff).astype('f')/255.
    pq=np.zeros_like(a)
    for n in range(16):
        q=patch(n)
        if n==1:pq[q][...,0]=255
        if n in (0,8):pq[q][...,1]=255
        edge_rub=np.exp(-np.abs(edge)*22.)
        dirt=fog(7)
        scuff=wear(995,n)
        gain=1.+.06*dirt+.035*fog(33)-.14*np.exp(-np.maximum(0,edge)*12.)
        if n in (1,8,9,10,11,0):
            gain+=.11*edge_rub*(dirt<1.)-.064*np.maximum(0.,y-.09)
        grime=np.clip((fog(22)*.63+fog(40)*.31+edge_rub*.7-.98)*.53,0.,.4)
        brush=np.clip(scuff+grime*.47,0.,.8)[...,None]
        a[q]=np.clip(a[q]*gain[...,None]*(1.-brush)+np.array([142.,143.,129.])*brush-59.*grime[...,None],0,249).astype('uint8')
        m[q][...,1]=np.clip(m[q][...,1]+dirt*19.-scuff*68.,60.,232.)
        m[q][...,2]=np.clip(m[q][...,2]+scuff*135.+grime*59.,0.,235.)
    Image.fromarray(a).save(p/'T_Issue.png')
    Image.fromarray(m).save(p/'T_IssueORM.png')
    Image.fromarray(pq).resize((128,128),0).save(p/'T_Lacquer.png')
    for k in ['T_Insulated','T_CrateResponse']:(p/(k+'.png')).unlink()
    palette=['bbb7a7','b3afa2','a9a595','626962','36393b','44484b','434748','e49c37','585f61','353e42','8a887a','565952','aaa896','7f837b','444d4f','ece6da']
    rgh=[151,143,86,123,194,184,112,122,142,147,166,181,134,147,151,115]
    metal=[43,29,208,121,8,57,134,11,68,61,35,17,57,102,113,5]
    mats=np.zeros_like(a)
    for n,base in enumerate(palette):
        q=patch(n);bg=np.array([int(base[k:k+2],16)for k in (0,2,4)])
        scratches=wear(1035,n,n in (8,14))
        field=fog(8)*4.+fog(28)*2.6+fog(76)*2.05
        abrasion=np.clip((.046-edge)*18.7+.31*fog(75)+.18*fog(146)+.65*scratches,0,1)
        cap=np.clip(1.-edge*10,0.,1.)
        stain=np.clip((fog(15)+fog(9)*.61-.81)*.57,0,1)
        ground=np.exp(-np.maximum(0.,edge)*14.)*(.49+.24*fog(15)+.085*fog(265))
        rough=rgh[n]+field*.93+17*fog(127)-32*abrasion
        high=metal[n]+36.*abrasion
        if n in (8,14):
            # Parallel, worn wheel tracks. The worn paint exposes less specular
            # gravel inside each lozenge; the machining grain is transverse.
            x1=((X+Y*.56)%23)-11.5;y1=((Y*.98-X*.44)%12)-6.
            inner=np.maximum(np.abs(x1)-5.8,0.)**2+y1*y1
            rib=np.clip(4.5-inner,0,1)
            field+=rib*6.-np.clip(8.4-inner,0,1)*5.+np.clip(8.-(np.maximum(np.abs(x1)-5.8,0.)**2+(y1+1.1)**2),0,1)*8.
            wheel=np.exp(-((np.abs(y)-.688)/.08)**2)*(.65+.26*fog(4,244))
            field+=fog(5,348)*2.3+wheel*22. -5.*np.exp(-np.abs(x)*2.)
            rough-=wheel*58.
            high+=wheel*39.
            ground+=np.exp(-((np.abs(y)-.692)/.047)**2)*.8
        if n==13:
            # Die stamped hatch, contrasting grip recesses.
            field+=np.sin(1.65*Y)*4.2+5*fog(10,353)
            mask=(np.abs(x)<.32)&(np.abs(y)<.19)
            field-=mask*17
        if n in (6,10):
            field+=np.sin(Y*.4)*4.5+np.cos(Y*.2)*2.
            field+=np.exp(-((np.abs(x)-.83)/.014)**2)*15.
        if n==15:mats[q][...,2]=255
        grain=field+fog(512)*4.78-52.*np.maximum(ground,0.)-13.*stain
        pigment=bg+grain[...,None]
        alloy=np.clip(.39*abrasion+scratches*.9,0,1)[...,None]
        a[q]=np.clip(pigment*(1-alloy)+alloy*np.array([144.,141.,127.]),10.,247.)
        m[q]=np.clip(np.stack((252.-98.*ground-15.*cap,rough,high),axis=2),0.,255.)
    Image.fromarray(a).save(p/'T_Dockwork.png')
    Image.fromarray(m).save(p/'T_DockORM.png')
    Image.fromarray(mats).resize((128,128),0).save(p/'T_Indicator.png')
