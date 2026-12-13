"""Mill and press the lower pallets, high deck guides and the back of the live status strip.
Dimensions are measured from the existing five gantries in the candidate K01."""
from pathlib import Path
import math,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dock_press import Die,export,report,SHELL,FIELD,INOX,TIN,RUB,BUSH,PAD,ALARM,TREAD,SKID,CLAMP,ROUND,NUMBER,TRAY,STEP,LAMP

EDGE=ROUND
class Bench(Die):
    def tab(self,x,y,w,h,r,base,top,material,rim=.08,sub=2):
        self.returnlip(3,x,y,w,h,r,base,top,material,rim,sub)
    def rib(self,x,y,w,h,r,a,b):
        self.draw(3,x,y,w,h,r,[(a,0,RUB),(a+.17,0,BUSH),(b-.19,.4,TIN),
                    (b,.62,CLAMP),(b-.11,1.1,STEP),(b-.12,1.37,SKID)],2)
    def profile(self,x,y,w,h,r,seq,div=1):
        self.draw(3,x,y,w,h,r,seq,div)
    def relief(self,u,v,w,h,r,a,b,mat,sign=1,span=.076):
        # Local Y/Z on either face of the status saddle. Preserve winding.
        j=len(self.V)
        self.returnlip(3,u,v,w,h,r,a,b,mat,span,2)
        for i in range(j,len(self.V)):
            x,y,z=self.V[i]
            self.V[i]=(sign*(z if sign>0. or z<1.75 else 1.75+(z-1.75)*.62),sign*x,y)

def pallet(upper=False):
    d=Bench()
    z=1.1 if upper else 6.6
    # The rollers of the transfer trolley clear the lower traveller.
    # The top of each uninterrupted stainless runner is the old datum.
    for x in [-49.,0.,49.]:
        if upper:
            d.profile(x,0,10.,118.,1.21,[(0,0,RUB),(.46,0,TIN),(.57,.27,SKID),(.83,1.,CLAMP),(1.1,1.42,INOX)],3)
            continue
        d.profile(x,0,10.,118.,1.22,[(0,0,RUB),(.77,0,BUSH),(.99,.14,TIN),(1.38,.63,EDGE),
                   (1.55,1.4,TRAY),(3.67,1.57,STEP),(4.25,.51,TRAY),(4.67,.48,SKID),(4.95,.71,TIN)],2)
        d.rib(x,0.,9.58,117.53,1.21,4.81,5.97)
        d.tab(x,0.,6.47,98.76,1.24,5.79,z,INOX,.176)
        for k in [-1.,1.]:
            d.tab(x,53.37*k,5.82,7.86,.59,z-.82,z,PAD,.174)
            # Replaceable slide inserts, seated on the stepped die flange.
            for y in [-49.,-18.2,18.2,49.]:
                d.tab(x+3.81*k,y,1.9,6.2,.46,1.27,4.43,BUSH,.155)
    if not upper:
        # Two stamped catches between the longitudinal bearers. Material index
        # TREAD uses a dedicated baked-in press shading and abrasion sheet.
        for s in (-1.,1.):
            x=s*24.5
            d.profile(x,0.,38.38,127.,2.41,[(0,0,RUB),(.43,0,BUSH),(.71,.37,TIN),(.91,.88,TRAY),
                      (1.,1.19,INOX),(.93,1.71,TIN),(.54,1.98,SKID),(.51,2.44,TREAD)],3)
            for j in (-1.,1.):
                for k in (-1.,1.):
                    d.screw(3,x+13.1*j,k*56.3,.47,1.16)
                for k in (0.,42.,-42.):
                    d.profile(x+j*12.9,k,3.65,32.27,.98,[(.427,0,TREAD),(.69,.32,TRAY),(.99,.67,TIN)],2)
            for k in (-51.,51.):
                d.tab(x,k,13.,6.4,1.65,.4,.736,PAD)
                d.tab(x,k,11.84,4.55,1.24,.69,.825,RUB)
                d.tab(x,k,10.92,1.64,.55,.809,1.04,INOX)
            for k in (-27.,0.,27.):
                d.tab(x,k,12.71,24.46,1.3,.46,.72,STEP)
                for i in range(-2,3):
                    d.tab(x,k+i*4.,9.6,1.04,.45,.68,.93,SKID)
    for s in (-1.,1.):
        x=60.*s
        # Keep bearing crown and the entire C02 hold-down feet at their
        # original heights. Gaps in the wear strip admit the fitted lock.
        g=z+4.
        d.profile(x,0.,4.5,130.,.91,[(0,0,RUB),(.44,0,PAD),(.69,.26,TIN),
                    (g-2.36,.42,TRAY),(g-1.09,.42,TIN),(g-.56,.008,CLAMP),(g,.097,EDGE)],2)
        for a,b in [(-56.48,-33.14),(-26.86,26.86),(33.14,56.48)]:
            d.tab(x,(a+b)*.5,1.9,b-a,.32,g-.09,g+.5,INOX,.13)
        for t in (-1.,1.):
            y=t*48.
            final=z+5.8
            d.profile(x,y,9.,14.,1.48,[(0,0,RUB),(.64,0,PAD),(.97,.27,TRAY),
                        (1.72,.72,CLAMP),(final-3.63,.91,SKID),(final-2.74,.16,TRAY),
                        (final-1.18,.15,TIN),(final-.93,.29,EDGE)],3)
            d.tab(x,y,8.28,13.34,1.42,final-1.24,final-.52,SHELL,.25)
            for i in [-1.,1.]:
                d.screw(3,x-1.69*s,y+4.62*i,final-.579,.83)
            d.tab(x,y,6.14,6.14,3.,final-.65,final-.20,BUSH,.14,4)
            d.tab(x,y,4.9,4.9,2.39,final-.23,final,INOX,.13,4)
            # The rotating latch levers keep their game pivots.
        d.tab(x,64.,9.,4.,.97,g-.1,g+.82,BUSH)
        d.tab(x,64.,7.91,3.42,.72,g+.76,g+1.2,ALARM)
    # Return end is always on the wall side. The second copy is rotated
    # 180 degrees about Z (including the return buffers).
    h=z+3.2
    d.profile(0.,-65.,88.,5.5,.74,[(0.,0,BUSH),(.53,0,PAD),(1.,.41,TIN),(h-2.16,.41,TRAY),
               (h-1.7,.0,CLAMP),(h-.53,0,SKID),(h-.34,.19,PAD)],2)
    for j in (-33.,-11.,11.,33.):
        d.tab(j,-65.,17.5,4.59,.61,h-.85,h,ROUND)
    return d

# Local origin is still the base of the original plate. The graph of
# capacity cells on its front is an existing game-owned display.
def register(short):
    d=Bench()
    d.relief(0.,16.5,110.,33.,2.17,-1.75,1.75,TIN,span=.49)
    d.relief(0.,16.,108.21,28.1,1.45,1.68,1.86,BUSH,span=.065)
    d.relief(0.,19.3,104.,19.,1.43,1.835,2.13,TRAY)
    d.relief(0.,19.3,98.,15.,1.36,2.07,2.31,STEP)
    for s in (-1.,1.):
        for u in (1.,-1.):
            d.relief(49.88*u,16.32,4.66,29.,1.01,1.58,2.93,CLAMP,s)
            d.relief(49.88*u,16.09,2.11,21.72,.76,2.9,3.09,BUSH,s)
            for h in (3.6,28.5):d.relief(49.88*u,h,1.71,1.71,.8,2.81,3.18,INOX,s)
            # Pressed dog-bone reinforcing ribs rear and ventilation
            # reveals on the front, not a second floating number plate.
            d.relief(23.16*u,18.,44.,19.,2.09,1.65,2.49,CLAMP,s)
            d.relief(23.16*u,18.,40.2,15.,1.43,2.42,2.63,TRAY,s)
            d.relief(23.16*u,18.,38.,13.69,1.12,2.59,2.704,BUSH,s)
            if s<0.:
                d.relief(23.16*u,18.,36.2,12.84,1.,2.66,2.88,FIELD,s)
                d.relief(23.16*u,18.,32.72,9.54,1.18,2.83,3.11,STEP,s)
                for j in (-2.,1.9):d.relief(23.16*u,18.+j,30.,1.71,.58,3.06,3.29,SKID,s)
            else:
                for j in range(-5,6):
                    d.relief(23.16*u+j*3.07,18.,1.07,9.68,.4,2.69,2.92,SKID,s)
        d.relief(0.,30.83,107.,3.7,1.,1.69,2.8,FIELD,s)
        d.relief(0.,31.3,90.,.68,.22,2.78,2.91,INOX,s)
        d.relief(0.,4.61,90.3,5.16,1.,1.69,1.825,PAD,s,.036)
    # Status strip recess. Live emitters occupy x=1.85..2.55 on this
    # backing, and never intersect the ribs or end straps.
    for i in range(4 if short else 8):
        mid=(i-(1.5 if short else 3.5))*10.5
        d.relief(mid,5.,9.62,3.46,.59,1.78,1.843,SKID,1,.02)
    return d

def models():
    return dict(SM_Bearer=pallet(),SM_TopShelf=pallet(True),
                SM_Register8=register(False),SM_Register4=register(True))

if __name__=='__main__':
    for n,c in models().items():
        print(n,report(c))
        if '--' in sys.argv:
            target=Path(sys.argv[sys.argv.index('--')+1])
            assert target.is_absolute() and target.name=='tray105'
            export(target,n,c)
