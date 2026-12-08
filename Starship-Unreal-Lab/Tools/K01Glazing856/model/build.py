"""Form the roof return, exposed carrier and pressure face as one backed window surround."""
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from K01Retainer855.model import build as prior

PAINT, GRAPHITE, STEEL=0,3,5
BANDS=[PAINT,PAINT,PAINT,STEEL,GRAPHITE,prior.METAL,prior.METAL,
       prior.METAL,prior.METAL,prior.METAL,prior.RUBBER,prior.RUBBER]


def form(mesh,sections,sills,carrier):
    def shape(grid,side_sills):
        arc,base=prior.get_shape(grid,side_sills)
        out,inside=base[:,0].copy(),base[:,-1].copy()
        station=abs(base[:,6,1])
        upright=np.interp(station,[218,253,276,292],[0.,.30,.86,1.])
        # The fixed skin turns into the opening. Its rear foot is feathered
        # into the stock shell; the exposed metal carrier sits on the next ledge.
        setback=14.+14.*upright
        rear=out.copy()
        rear[:,0]-=setback
        surface=np.empty_like(base)
        for i,(foot,glass) in enumerate(zip(rear,inside)):
            n=prior.old.datum(out[i,1])
            span=glass[0]-out[i,0]
            w=upright[i]
            xs=out[i,0]+np.array([-setback[i],-setback[i]*.47,-setback[i]*.27,
                                   -setback[i]*.22,-.7,span*(.16+.035*w),span*.245,
                                   span*.49,span*.78,span*.90,span*.954,span*.985,span])
            # The glazing lip follows the verified glass. The rear-facing upright
            # has a planar land; the top face turns at the shoulder of the roof.
            roof=1.-np.interp(station[i],[213.,255.,291.],[0.,.24,1.])
            xs[:5]+=roof*np.array([-30.,4.,7.3,10.,7.0])
            # Carry the shell forward over the outer corners of the front pane.
            # This tapers the white return into the crown instead of leaving a step
            # against the sky when the observer looks across the far shoulder.
            wing=np.interp(station[i],[0.,115.,190.,220.,250.,280.],[0.,.08,.82,1.,.51,0.])
            xs+=span*wing*np.array([0.,.42,.56,.56,.53,.49,.42,.27,.09,.04,.01,0.,0.])
            frac=(xs-out[i,0])/span
            p=out[i]+frac[:,None]*(glass-out[i])
            p[:,0]=xs
            join=[]
            for j in range(7):
                hit=carrier.ray_cast(p[j]+68*n,-n,165.)[0]
                offset=(np.array(hit)-p[j])@n if hit is not None else 0.
                join.append(offset if j==0 else np.clip(offset,-10.,9.))
            offsets=np.zeros(len(xs))
            offsets[:3]=np.array(join[:3])+[-.35,2.4,2.0]
            offsets[1:3]+=roof*(1.-.78*wing)*np.array([7.5,8.5])
            seat=max(join[3]+.35,join[4]+.35,join[5]+.25)
            offsets[3:5]=[max(join[3]+.40,seat-.4),seat]
            offsets[5]=seat+.25
            land=max(seat+2.5,join[6]+1.35)
            offsets[6:]=np.interp(frac[6:],[frac[6],.75,.90,.954,.985,1.],
                                  [land,land*.63,land*.42,.45,-.18,0.])
            # The upper inside edge is backed by the same fair liner as the
            # metal face. Keep the white return above that liner on the wings.
            if wing>0.:
                for j in (1,2):
                    ref=np.array([np.interp(xs[j],base[i,:,0],base[i,:,k]) for k in range(3)])
                    offsets[j]=max(offsets[j],(ref-p[j])@n+2.5*roof)
            p+=offsets[:,None]*n
            # Keep the top trim outside the curved inner liner, up to the glass.
            for j in range(6,11):
                baseline=np.array([np.interp(xs[j],base[i,:,0],base[i,:,k]) for k in range(3)])
                p[j]+=n*max(0.,(baseline-p[j])@n+.12)*np.interp(station[i],[240.,280.],[1.,0.])
            # Square the upper jamb into the shoulder; keep the inner glass-side lip seated.
            corner=np.interp(station[i],[225.,253.,271.,290.],[0.,1.,.75,0.])
            p[:10,2]+=corner*np.array([0.,2.,3.5,4.,5.,5.,5.,4.,2.,.5])
            # A single plane through the original boarding-camera crease, unfolded
            # symmetrically at the centreline. This gives one straight shell fold
            # up to the shoulder in the reference perspective.
            crown=np.clip((278.-station[i])/32.,0.,1.)
            crown=crown*crown*(3.-2.*crown)
            if crown:
                yy=station[i]
                front=np.interp(yy,[0.,105.,195.,228.,250.,275.],
                                 [760.,761.,763.,756.,747.,732.])
                crease=262.32+.408737*(front-760.)+.0198915*yy
                target=p.copy()
                target[:6,0]=front+np.array([-52.,-3.6,0.,-1.3,3.0,7.5])
                target[:6,2]=crease+np.array([0.,7.0,0.,-1.4,-1.35,-.8])
                mount=carrier.ray_cast((target[0,0],target[0,1],345.),(0,0,-1),145.)[0]
                if mount is not None:
                    target[0,2]=mount.z-.45
                for j in range(6,11):
                    t=(prior.F[j]-prior.F[5])/(1.-prior.F[5])
                    target[j]=(1.-t)*target[5]+t*glass
                    target[j,2]+=np.sin(np.pi*t)*2.1
                    lower=np.array([np.interp(target[j,0],base[i,:,0],base[i,:,k]) for k in range(3)])
                    target[j]+=n*max(0.,(lower-target[j])@n+.25)
                p[:11]+=(target[:11]-p[:11])*crown
            surface[i]=p
        # Fair the rear rebate across the triangulated host. The clearance
        # allowance is measured normal to the surface and shared by both sides.
        for j in range(1,10):
            for sign in (-1,1):
                ids=np.flatnonzero(base[:,6,1]*sign>=0)
                points=surface[ids,j].copy()
                weight=np.exp(-.5*((arc[ids,None]-arc[None,ids])/5.5)**2)
                smooth=weight@points/weight.sum(axis=1)[:,None]
                delta=smooth-points
                normals=np.array([prior.old.datum(p[1]) for p in points])
                # Tangential fairing does not alter the common glass boundary.
                normal_change=(delta*normals).sum(1)
                surface[ids,j]+=delta-np.minimum(normal_change,0.)[:,None]*normals
        return arc,surface

    def seat_lower(strip,travel,sign,socket):
        # Bring the outside edge onto the sloping cheek. A deep return viewed
        # tangentially casts a false wedge if it stops above the actual shell.
        for section,t in zip(strip,travel):
            if t==0.:
                continue
            blend=np.clip(t/.12,0.,1.)
            blend=blend*blend*(3.-2.*blend)
            for j in range(6):
                p=section[j]
                h=socket.ray_cast((p[0],sign*365.,p[2]),(0,-sign,0),110.)[0]
                if h is None or abs(abs(h.y)-abs(p[1]))>27.:
                    continue
                relief=(-.6,-.12,.12,.32,.65,1.12)[j]
                p[1]+=blend*(sign*(abs(h.y)+relief)-p[1])
        return [PAINT,PAINT,PAINT,PAINT,prior.METAL,*prior.BANDS[5:]]

    return prior.make_retainer(mesh,sections,sills,carrier,shape=shape,bands=BANDS,
                               sill_end=(905.,907.),heel_raise=8.,toe_sink=.9,finish_sill=seat_lower)

if __name__=='__main__':
    prior.build(HERE,prior.HERE,form)

