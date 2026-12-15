"""Removable afterdeck fairing. Coordinates in cm, original R34 signed frame retained."""
from dataclasses import replace
from brow import components
from forming import *

# Cuts in the afterdeck are dimensioned on the inclined service bed.
# t points up/forward over the two heat cores. Positive w faces out of the ship.
H=2**-.5
# Straight pressing between radiused folds. Outer side follows the real
# supporting saddle. The cover ends short of the removable heat core at X -1013.
LAND=((2.,2.2),(10.,8.45),(48.,18.55),(85.,17.20),(127.,2.02),
      (141.,-7.75),(145.6,-16.1),(145.6,-24.65),(130.,-14.6),(109.,-5.24),
      (78.,4.68),(55.,7.42),(26.,4.17),(2.,-.41))
def remove_pad(g):
    ids=[c for c in components(g) if len(c)==1899 and
         np.array_equal(np.bincount(g.mat[c],minlength=9),[0]*6+[1769,0,130])]
    if len(ids)!=1:raise ValueError('Old slope changed')
    keep=np.ones(len(g.mat),dtype=bool)
    keep[ids[0]]=False
    return replace(g,idx=g.idx[keep],n=g.n[keep],mat=g.mat[keep])

def lid():
    d=D('RecuperatorCowling')
    # Access halves can come off independently. The outer scallop leaves the
    # white shoulder exposed, and the rim slopes back into its carrier.
    rows=[]
    for y,droop in ((.48,0.),(98.,0.),(110.,.23),(198.,6.66),(223.,8.85),(254.,12.44)):
        rows.append([[t,y,w-droop]for t,w in LAND])
    ribs=loft('Pressing',rows,['jade']*6+['rim']*7+['toolGrip'],
        rad=[.67,1.75,2.82,2.6,2.,1.41,.8,.4,.6,.6,.5,.5,.5,.4],
        ends=['toolBand','toolBand'],parts=4)
    skin=d.stamp(ribs)
    # Trimming dies run outboard rather than leaving vertical ears at the ends.
    def trim(profile,slope,coat):
        frame=align([0,0,0],[1,0,0],[0,1,0],[0,slope,1])
        return d.die(frame(prism(poly(profile),-90.,60.)),coat)
    # Survey points (t, y + 1.33*w) on the underlay. This single clipping
    # plane per segment runs continuously to the shoulder. Its far limit is
    # below the centre line even at the most negative w: no notch at the seam.
    side=corner([[-3.,148.],[14.,181.],[37.,212.],[54.,222.7],[98.,235.2],
                 [114.,230.5],[130.,214.3],[142.,188.],[149.,158.]],5.6)
    skin^=trim([(-3.,-135.),(149.,-135.),*list(side[::-1])],-1.33,'jade')
    # Hand well and two sets of captive retainers. Kept fully within the two
    # adjoining press flats and defined relative to the local metal, not a decal.
    def frame(i,y,fall=0.,datum=0.):
        a,w=LAND[i];b,q=LAND[i+1];rate=(q-w)/(b-a)
        t=(a+b)*.5
        return align([t,y,w+(t-a)*rate-datum],[0,1.,-fall],unit(np.array([-1.,0.,-rate])),unit(np.array([-rate,fall,1.])))
    T=frame(1,52.)
    skin=paddle(d,skin,T,0.,1.,0.,23.,8.6)
    for panel,x in ((1,17.),(3,17.),(1,158.),(3,198.)):
        fall=(6.66-.23)/88. if x>=110 else 0.
        T=frame(panel,x,fall,.23+(x-110.)*fall if fall else 0.)
        skin=quarter(d,skin,T,0.,0.,1.98,0.,flat=True,tone='toolSteel')
    # One shallow reverse-pressed stiffener on the broad centre flat.
    # Ends stop before the first transverse change of slope.
    T=frame(2,49.)
    groove=poly([(-39,-4.),(29.,-4.),(38.,1.),(38.,3.8),(-32.,3.8),(-39.,.3)])
    skin-=d.die(T(prism(groove,-1.16,.3)),'toolBand')
    d.land(T(spun(inset(groove,.45),-1.16,-.66,.34)),'jade')
    d.land(skin)
    v=d.result()
    # Equivalent rigid change of basis for every sub-piece and its corner normals.
    R=np.array([[H,0,-H],[0,1,0],[H,0,H]])
    return replace(v,p=v.p@R.T+[-1142.,0.,274.],n=v.n@R.T)
