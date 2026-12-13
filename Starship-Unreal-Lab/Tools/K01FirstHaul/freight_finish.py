"""Powder-coated shell, replaceable elastomer, zinc, brushed catch and tamper tabs.
No labels on the material: both markings and their contents belong to the live consignment.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
import numpy as np

COLORS=(
    ('d2cdbc',.34,.085),('c5baa5',.47,.04),('b7b5a6',.29,.78),('797e7d',.46,.53),
    ('383f43',.55,.15),('242729',.68,.03),('41474a',.62,.03),('e48923',.41,.15),
    ('849499',.41,.36),('637f70',.44,.07),('3a554e',.53,.18),('9da982',.41,.18),
    ('e3e4d8',.58,.02),('818888',.35,.57),('6d7773',.69,.035),('151f24',.76,.01))

def finish(out):
    side=512
    pigment=np.zeros((side*4,side*4,3),np.uint8)
    physics=np.zeros_like(pigment)
    random=np.random.default_rng(535871)
    Y,X=np.mgrid[0:side,0:side]
    x=(X-256.)/233.
    y=(Y-256.)/233.
    border=np.minimum(1.-np.abs(x),1.-np.abs(y))
    for i,(hexcode,rough,metal) in enumerate(COLORS):
        stock=np.array([int(hexcode[k:k+2],16) for k in (0,2,4)],np.float32)
        def cloud(n,m=0):
            noise=random.normal(0,1,(m or n,n)).astype('float32')
            return np.array(Image.fromarray(noise).resize((side,side),Image.Resampling.BICUBIC))
        dots=cloud(490)
        streak=cloud(9,473)
        traces=cloud(18)
        blotch=cloud(6)
        grime=np.clip(.8-.38*blotch,0.,1.)
        cavity=(np.exp(-np.maximum(border,0.)*9.)*.65+np.exp(-np.maximum(border,0.)*58.)*.3)*grime
        patina=np.clip((.12-border)*9.+traces*.51+.21*dots,0.,1.)
        powder=2.2*dots+1.9*blotch+1.65*traces
        brush=1.8*dots+streak*6.2+cloud(187)*1.42
        field=powder if metal<.28 else brush
        if i==6:field+=np.cos(y*185)*8.+np.sin(y*370)*3.
        if i==7:
            # Reflective inlay only on handle lock witness, never a warning light.
            field+=np.where((np.abs(x)<.57)&(np.abs(y)<.11),14.,0.)
        scratch=Image.new('L',(side,side),0)
        d=ImageDraw.Draw(scratch)
        for _ in range(730):
            xx,yy=random.uniform(0,side,2)
            length=random.exponential(3.4)
            if random.random()<.4:
                yy=random.choice([25.+random.exponential(6),483.-random.exponential(6)])
                length*=1.7
            d.line((xx,yy,xx+length,yy+length*random.normal(0,.7)),int(random.uniform(35.,168.)),int(random.choice([1,1,1,2])))
        cut=np.asarray(scratch,dtype=np.float32)/255
        damage=np.clip(cut*(.48+patina)+np.maximum(0.,patina*traces-1.1)*.14,0.,.87)
        if i in (4,5,6,15):damage*=.32
        color=(stock[None,None,:]*(1.-.19*cavity[:,:,None])+field[:,:,None])
        color+=(168.-color)*damage[:,:,None]
        ao=.985-.27*cavity
        grain=rough+.041*traces+.028*dots-.06*damage+.057*cavity-.023*streak
        alloy=metal+damage*.24
        block=np.s_[(i//4)*side:(i//4+1)*side,(i%4)*side:(i%4+1)*side]
        pigment[block]=np.clip(np.round(color),8,248).astype('uint8')
        physics[block]=np.clip(np.rint(np.stack((ao,grain,alloy),-1)*255),0,255).astype('uint8')
    Image.fromarray(pigment).save(out/'T_Insulated.png')
    Image.fromarray(physics).save(out/'T_CrateResponse.png')
