"""One formed pressure bow. The old welded-in toe and pressure band come out
together. Survey in hull cm, following both the glass tangent and the roof."""
from dataclasses import replace
from presswork import corner,loft,unit
import numpy as np

def components(s,mask=None,mm=.001):
 if mask is None: mask=np.ones(len(s.idx),bool)
 sel=np.flatnonzero(mask); v=s.xyz[sel]
 _,ix=np.unique(np.rint(v/mm).astype('i8').reshape(-1,3),return_inverse=True,axis=0)
 ix=ix.reshape(-1,3)
 d=np.arange(ix.max()+1)
 for i in range(110):
    row=d[ix].min(1)
    np.minimum.at(d,d[ix].ravel(),np.repeat(row,3))
    d=d[d]
    if np.all(d[ix]==d[ix][:,:1]):break
 else:raise ValueError('unmerged')
 roots,rev,counts=np.unique(d[ix[:,0]],return_inverse=True,return_counts=True)
 return [sel[rev==j]for j in counts.argsort()[::-1]]

def reduced(s):
    chunks = components(s)
    cut = [c for c in chunks if len(c)==16238 and
           np.array_equal(np.bincount(s.mat[c],minlength=9),[728,0,0,0,0,0,0,10148,5362])]
    if len(cut)!=1:
        raise ValueError("Forward pressure bow topology changed")
    keep=np.ones(len(s.mat),bool)
    keep[cut[0]]=False
    # The four wedges which used to hold up the end of the band
    # retire with it. Keep the common structural side wall and liner.
    toes=[c for c in chunks if len(c) in (166,184,198,206)
          and s.xyz[c][:,:,0].min()>633.9 and s.xyz[c][:,:,0].max()<689.
          and np.abs(s.xyz[c][:,:,1]).min()>314. and s.xyz[c][:,:,2].max()>=224.9]
    if sorted(map(len,toes))!=[166,184,198,206]:raise ValueError('Forward ring wedges moved')
    for t in toes:keep[t]=False
    return replace(s,idx=s.idx[keep],n=s.n[keep],mat=s.mat[keep])

# Station along the blank, body return xyz, glazing seat xyz, section up, fold.
# Follow the seal, then tuck the heel below the wing before the bonnet climbs.
ROWS=[
 [0,750.2,0,268.5,798.2,0,246.8,0,1,1],
 [30,749.4,59.4,268.1,796.9,59.5,246.1,.019,1,1],
 [60,746.9,118.8,266.8,793.3,118.5,244.2,.052,1,1],
 [90,742.9,176,264.7,788.3,176,242.4,.09,1,1],
 [106,740,208,263.2,783.2,208,240.2,.14,1,1],
 [115,737.6,226,261.4,780.2,226,238.1,.22,1,1],
 [125,733.7,245.2,255.6,778.7,243,234.1,.47,1,1],
 [135,730.9,259.3,245.9,778.9,255.4,226.7,.74,.95,1],
 [145,728.8,273.3,234.1,782.1,269.3,215.1,.96,.71,1],
 [155,730.5,288,221.5,787.6,280.6,203.9,1,.46,1],
 [165,734,305.7,206.3,795,286.7,194.6,1,.17,1],
 [175,738,310.9,188.6,805,288.2,185.8,1,.04,1],
 [185,747.8,307.5,177.9,817.7,286.7,175.9,1,0,1],
 [195,764.4,305.5,167.4,832.2,284.6,166.2,1,0,1],
 [205,781.1,304.9,156.9,846.5,283.1,157.4,1,0,1],
 [215,797.7,302.4,146.4,859.9,281.5,148.1,1,0,1],
 [225,814.4,299.2,135.9,872.2,279.6,139.8,1,0,.97],
 [235,831,295.9,125.4,885.8,276.8,131.2,1,0,.86],
 [245,847.7,291.4,115,894.2,274.8,125.9,1,0,.7],
 [255,864.4,288.1,104.5,903.8,272.1,119.3,1,0,.52],
 [263,876.2,283.2,95,909,267,111,1,0,.34],
 [274,889,277,87,912,259,100,1,0,.16],
 [285,897,270,77,915,253,94,1,0,.13]]
# A section reaches the rear frame at x=650. The change of slope lines
# up with the cabin pressure ring, well clear of the thruster mouth. Values
# describe the outer galvanic skin, including the fold back to the window.
RETURN=[
 (0,0.,283.2,0.,270.2),(30,61.,283.2,60.,270.1),
 (60,121.,283.2,120.,269.9),(90,176.,283.1,174.,269.8),
 (106,212.,282.9,202.,269.5),(115,230.,282.8,217.,269.2),
 (125,242.,280.8,239.,265.1),(135,258.,270.8,257.,252.2),
 (145,278.,258.3,273.7,239.9),(155,297.,246.5,291.,227.3),
 (165,306.,240.8,302.7,218.5),(175,325.1,220.9,314.2,205.5),
 (185,326.6,163.,318.1,179.8)]
def pressure_rows():
    # Straight sections have a shared gradient. Deliberately soften only
    # the two corners that have to be drawn round the windscreen bead.
    p=np.hstack((np.array(ROWS[:len(RETURN)]),np.array(RETURN)[:,1:]))
    other=p[:0:-1]*[-1,1,-1,1,1,-1,1,-1,1,1,-1,1,-1,1]
    track=np.vstack([other,p])
    return corner(track,[1.54 if abs(a[0]) in (115,125,165,175) else 4.4 for a in track],5)

def blend(lo,hi,x):
    x=min(max((x-lo)/(hi-lo),0.),1.)
    return x*x*(3.-2.*x)

def cheek(x,z):
    """Outside datum of the press tool. mm clearance from the cabin liner.
    Extend this plane below the quarterlight; the hard return is in sill()."""
    return 310.81-.208*(x-780.)-.164*(z-160.)

def crown():
    rails=[]
    for row in pressure_rows():
        start,end=row[1:4],row[4:7]
        up=unit(np.array([0.,row[7],row[8]]))
        sign=1. if up[1]>=0. else -1.
        level=abs(row[0])
        a,b,c,e=row[-4:]
        aft=np.array([648.-1.3*blend(163.,177.,level),a,b])
        hinge=np.array([start[0],c,e])
        # Bridge between the bevelled pressure ring, the foredeck and
        # the aperture. At the foot the skin tucks below the sill.
        toe=blend(173.,185.,level)
        aft[1]-=sign*toe*2.05
        hinge[1]-=sign*toe*.61
        shoulder=blend(.14,.46,abs(up[1]))*(1.-blend(.75,.98,abs(up[1])))
        plane=blend(219.,186.,end[2])
        seat=end+up*(4.42*blend(.65,.95,abs(up[1]))**2+1.92*shoulder)
        head=seat.copy()
        head[1]+=sign*(cheek(end[0],end[2])-abs(head[1]))*plane
        falls=blend(188.,179.,end[2])
        head[1]-=sign*falls*1.21
        rim=unit(head-hinge)
        low=unit(np.array([0.,a,b-113.])+np.array([0.,-sign*min(188.,abs(a)),0.]))
        top=aft+np.array([8.,0.,-1.28])+low*.84
        # Narrow edge break, pressed forward land, dark gasket seat.
        # Fold the skin down *after* the cabin head rail. Previously
        # the rail emerged as a second dark brow along the roof.
        drip=1.-blend(82.,123.,level)
        bend=head-4.85*rim+up*(.32+6.68*drip)
        glass=seat-4.1*rim-1.28*up
        bead=seat-1.21*rim-.65*up
        rails.append([aft-low*8.,aft,top,hinge,bend,glass,bead,
                    seat-3.2*rim-1.73*up,seat-11.6*rim-6.9*up,hinge-9*up])
    return loft('GlazingLand',rails,['web','primer','primer','primer','primer','rim',
                 'deep','deep','web','web'],ends=['primer']*2,rad=[.5,1.2,.62,2.56,1.15,.39,.22,.26,.47,.5])
