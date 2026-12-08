"""Paint four patches in physical centimetres. RG slopes, B finish, A contact."""
import numpy as np
from PIL import Image

W,H=1024,512

def ease(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)

def make(dest):
    bounds=[(130,661,52,304),(-254,254,-1148,-995),(-215,332,-34,82),(-104,104,341,550)]
    cells=[]
    for i,(u0,u1,v0,v1) in enumerate(bounds):
        u,v=np.meshgrid(u0+(np.arange(W)+.5)*(u1-u0)/W,v0+(np.arange(H)+.5)*(v1-v0)/H)
        def oval(x,y,rx,ry,skew=0):
            return np.exp(-((u-x)/rx)**2-((v-y-skew*(u-x))/ry)**2)
        # Finish grain varies in size; its amplitude collapses in lower mips.
        rng=np.random.default_rng(947+i)
        grain=rng.normal(0,1,(H,W))
        pulp=np.asarray(Image.fromarray(rng.normal(0,1,(185,367)).astype('f')).resize((W,H),Image.Resampling.BICUBIC))
        patch=ease(np.minimum.reduce([(u-u0)/8,(u1-u)/8,(v-v0)/5,(v1-v)/5]))
        contact=np.zeros_like(u)
        if i==0:
            span=ease((u-149)/64)*ease((650-u)/58)*ease((v-64)/24)*ease((284-v)/18)
            center=161-.049*(u-365)+6*np.sin((u-188)/136)
            z=v-center
            h=span*(5.4*np.exp(-((z-26)/45)**2)-2.1*np.exp(-((z+42)/31)**2))
            finish=span*(.12*np.tanh((z-6)/53)+.075*pulp+.04*grain)
        elif i==1:
            # One rolled crown and its short end returns, not alternating ribs.
            edge=ease((230-abs(u))/58)
            h=edge*(3.65*np.exp(-((v+1102-.00015*u*u)/24)**2)
                    -1.50*np.exp(-((v+1132)/10)**2))*ease((v+1147)/9)
            finish=(.22*np.tanh((v+1113)/18)+.055*pulp+.025*grain)*edge
            contact=.28*oval(100,-1130,45,7,-.018)+.16*oval(-145,-1129,20,5)
        elif i==2:
            crest=-1.+.29*np.maximum(abs(u)-109,0)
            dist=v-crest
            edge=np.exp(-((dist-1.5)/5.5)**2)
            # Isolated short rubs near the two fixed ends and the adjoining rail.
            rub=edge*(.82*np.exp(-((u-158)/38)**2)+.55*np.exp(-((u+150)/22)**2))
            rub+=.40*oval(192,24,40,4,.29)+.24*oval(120,-3,17,4)
            scratches=(.69*oval(156,13.8,16,1.2,.27)+.52*oval(184,22.5,8.5,1.1,.24)
                       +.47*oval(-153,14,13,1.5,-.27)+.32*oval(139,7,5.7,1.1,.22))
            contact=np.clip(.37*rub+scratches*(.93+.10*pulp),0,1)
            h=-.12*rub
            finish=-.62*rub+.055*pulp*rub
        else:
            # The walking path bends from the stairs at +X toward the doorway.
            line=10+.00235*(v-362)**2
            walk=np.exp(-((u-line)/(29+.05*(v-360)))**2)
            rubbed=walk*(.40+.6*np.exp(-((v-373)/23)**2))
            lip=np.exp(-((v-351.8)/3.8)**2)*np.exp(-((u-12)/58)**2)
            scratches=np.sin(.46*u+.21*v+.8*np.sin(v/5))+.7*pulp
            contact=np.clip(.27*rubbed+.65*lip+.45*lip*ease((scratches-.2)/1.3),0,1)
            finish=-.57*rubbed-.26*lip+.038*pulp*rubbed
            h=-.13*rubbed
        h=h*patch
        dv,du=np.gradient(h,(v1-v0)/H,(u1-u0)/W)
        result=np.stack([.5-du,.5-dv,.5+.5*finish*patch,contact*patch],axis=-1)
        cells.append(np.uint8(np.clip(result,0,1)*255+.5))
    image=Image.fromarray(np.vstack((np.hstack(cells[:2]),np.hstack(cells[2:]))))
    image.save(dest/"T_K01_FormedFinish.png")
    return bounds
