"""One formed surround: an uninterrupted land from each nose cheek over the crown."""
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from K01Retainer855.model import build as prior
from K01Glazing856.model import build as previous

# Corresponding outer and glazing-side corners, in ship centimetres. The nose
# ends deliberately run across the section, where the pressed sill meets the nose.
OUTER=np.array([(887.7,283.7,89.8),(738.3,308.6,183.8),(727.8,274.3,232.1),
                (733.2,245.7,252.9),(745.,168.,263.4),(751.,0.,265.3)])
INNER=np.array([(906.2,286.1,109.),(783.5,300.3,192.3),(773.7,264.2,226.8),
                (777.4,247.1,235.8),(790.,168.,241.3),(799.3,0.,245.8)])
NORMAL=np.array([(0.,1.,0.),(0.,1.,0.),(0.,.86,.51),(0.,.49,.87),
                 (0.,.07,1.),(0.,0.,1.)])
F=np.array([0.,.017,.039,.073,.16,.34,.56,.76,.89,.948,.973,.989,1.])
HEIGHT=np.array([-.27,.08,.55,.87,.99,1.04,1.04,1.04,.98,.71,.21,-.27,-.6])
SLOTS=[prior.RUBBER,prior.RUBBER]+[prior.METAL]*8+[prior.RUBBER]*2


def land():
    positive=np.stack((OUTER,INNER,NORMAL),axis=1)
    mirrored=positive[-2::-1].copy()
    mirrored[:,:,1]*=-1.
    cage=np.concatenate((positive,mirrored))
    # Straight pressings joined by small tangent radii. Both edges share the
    # same stations, including the heel; there is no seam at the bottom corner.
    rows=[]
    for i,p in enumerate(cage):
        if i in (0,len(cage)-1):
            rows.append(p)
            continue
        prev,nxt=cage[i-1],cage[i+1]
        if i==len(positive)-1:
            rows.append(p)
            continue
        radius=3.3 if i in (1,len(cage)-2) else 3.8
        a=p+(prev-p)*min(.23,radius/np.linalg.norm(p[0]-prev[0]))
        b=p+(nxt-p)*min(.23,radius/np.linalg.norm(nxt[0]-p[0]))
        rows.extend((1-t)**2*a+2*t*(1-t)*p+t*t*b for t in np.linspace(0,1,6))
    dense=[]
    for a,b in zip(rows,rows[1:]):
        n=max(1,int(np.ceil(np.linalg.norm(b[0]-a[0])/2.)))
        dense.extend(a+(b-a)*t for t in np.arange(n)/n)
    dense.append(rows[-1])
    out,inside,directions=np.moveaxis(np.asarray(dense),1,0)
    return out,inside,prior.norm(directions)


def make(mesh,grid,sills,carrier,*,form_skin=prior.skin,outer_seat=None,inner_under=None):
    outer,inside,normals=land()
    # Follow the existing aperture at the lip. For every sample measure the
    # stock contact surface once, including the hidden inner liner at the corners.
    flat=outer[:,None]+F[None,:,None]*(inside-outer)[:,None]
    # The sill is cropped by two different planes at the painted nose and the
    # charcoal cheek. Carry their intersection through the end of the pressing.
    toe=np.clip(1.-(OUTER[0,0]-outer[:,0])/32.,0.,1.)**2
    end=np.interp(F,[0.,.76,1.],[0.,1.,0.])
    flat+=toe[:,None,None]*end[None,:,None]*np.array([10.4,0.,-6.2])
    depths=np.zeros(flat.shape[:2])
    for i,row in enumerate(flat):
        n=normals[i]
        for j,p in enumerate(row):
            hit=carrier.ray_cast(p+n*40.,-n,90.)[0]
            if hit is not None:
                depths[i,j]=np.clip((np.asarray(hit)-p)@n,-15.,16.)

    arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff((inside+outer)*.5,axis=0),axis=1))]
    # A shallow crowned cross-section clears the highest carrier point. Roll
    # into the original host at the two lips, leaving a narrow bonded edge.
    lift=np.max(depths[:,2:-2],axis=1)+.52
    # Fair the outward allowance without making the host's triangles visible.
    lift=np.max(lift[:,None]-.095*abs(arc[:,None]-arc[None,:]),axis=0)
    delta=(arc[:,None]-arc[None,:])/10.
    weights=np.exp(-.5*delta**2)
    fair=weights@lift/weights.sum(axis=1)
    lift=fair+np.max((lift-fair)[:,None]-.04*abs(arc[:,None]-arc[None,:]),axis=0)
    exterior=flat.copy()
    for i,row in enumerate(exterior):
        n=normals[i]
        height=np.full(len(F),lift[i])+HEIGHT
        row+=height[:,None]*n
    # Turn the inner edge of the same pressing onto the installed glass. The
    # lower glazing is higher than its drawn corner in A. Seating the bond on
    # the pane prevents a strip of the former ivory liner showing through.
    _,reference=prior.get_shape(grid,sills)
    edge=reference[:,-1]
    base=edge[:-1]
    span=np.diff(edge,axis=0)
    denom=np.maximum(np.einsum('ij,ij->i',span,span),1.e-9)
    for i,row in enumerate(exterior):
        guess=inside[i]
        t=np.clip(np.sum((guess-base)*span,axis=1)/denom,0.,1.)
        candidates=base+t[:,None]*span
        contact=candidates[np.linalg.norm(candidates-guess,axis=1).argmin()].copy()
        sign=1 if guess[1]>=0 else -1
        if outer[i,2]<193 and abs(outer[i,1])>276:
            sill=sills[sign]
            x=np.interp(guess[0],[783.5,906.2],[789.,903.4])
            bottom=np.array([np.interp(x,sill[:,7,0],sill[:,7,k]) for k in range(3)])
            mix=np.clip((197.-outer[i,2])/10.,0.,1.)
            contact=(1-mix)*contact+mix*bottom
        n=normals[i]
        start=row[8].copy()
        for j,w in zip(range(9,13),(.43,.80,.94,1.)):
            p=start+(contact-start)*w
            hit=carrier.ray_cast(p+36.*n,-n,78.)[0]
            if hit is not None:
                p+=n*max(0.,(np.asarray(hit)-p)@n+.46)
            row[j]=p
    hints=np.repeat(normals[:,None],len(F),axis=1)
    # Strip tangents are smoothed along the fold. Exact shared section vertices
    # and a narrow inner lip keep the upright and sill one physical surface.
    form_skin(mesh,exterior,hints,arc,[],SLOTS)
    backing=prior.old.door.frame.base.Forward.__new__(prior.old.door.frame.base.Forward)
    backing.mesh=mesh
    under=flat+(depths-.85)[:,:,None]*hints
    # Close directly under the new seal, on its own glazing footprint.
    under[:,-1]=exterior[:,-1]-1.45*normals
    if inner_under is not None:
        under[:,-1]=inner_under(exterior,under[:,-1],normals,arc)
    for j,neighbor in ((0,1),(-1,-2)):
        for i in range(len(arc)-1):
            if j==0 and outer_seat and outer_seat(backing,i,exterior,under,normals):
                continue
            p=exterior[i,j];q=exterior[i+1,j]
            slot=prior.RUBBER if j==-1 else prior.METAL
            backing.facet([p,q,under[i+1,j],under[i,j]],slot,p-exterior[i,neighbor])
    for i,k in [(0,1),(-1,-2)]:
        for j in range(len(F)-1):
            p=exterior[i,j]
            backing.facet([p,exterior[i,j+1],under[i,j+1],under[i,j]],prior.METAL,p-exterior[k,j])
    return dict(style='A integral folded surround',upperSawCuts=0,heelSawCuts=0,
                sharedHeelVertices=True,bandStations=len(arc),
                maximumSupportAllowanceCm=float(lift.max()))

if __name__=='__main__':
    prior.build(HERE,previous.HERE,make)

