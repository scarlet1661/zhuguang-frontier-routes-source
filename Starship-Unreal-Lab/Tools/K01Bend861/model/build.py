"""Form the local corner of the K-01 windshield pressing from continuous tangent runs."""
from pathlib import Path
import sys
import json
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from K01Even860.model import build as last

OUT=HERE.parents[2]/'Automation/Evidence/K01Bend861/review'
OUT.mkdir(parents=True,exist_ok=True)


def bend(mesh,grid,hints,arc,joints,slots,sides,carrier,*,finish=None):
    base=grid.copy()
    seated=last.seated
    norm=seated.last.norm
    q=np.minimum(arc,arc[-1]-arc)
    active=seated.smoothstep((q-125.)/21.)*seated.smoothstep((272.-q)/20.)
    delta=arc[:,None]-arc[None,:]
    ds=np.gradient(arc)
    # Let the outer fold retain its short flat. The more tightly turning
    # inside of the elbow needs a longer tangent blend, including the swept
    # metal return under the bead.
    for j,radius in enumerate((5.8,5.8,5.8,6.5,7.2,8.,8.8,9.5,10.,10.,10.,10.,10.)):
        w=np.exp(-.5*(delta/radius)**2)*ds[None,:]
        smooth=(w@base[:,j])/w.sum(axis=1)[:,None]
        grid[:,j]+=(smooth-base[:,j])*active[:,None]

    # The bead runs on its own curved path. Measuring across the broad face
    # instead let it nearly vanish where the two paths turn at different rates.
    tangent=norm(np.gradient(grid[:,12],arc,axis=0))
    across=grid[:,10]-grid[:,12]
    transverse=across-np.sum(across*tangent,axis=1)[:,None]*tangent
    direction=norm(transverse)
    edge=grid[:,12]+1.85*direction
    change=(edge-grid[:,10])*active[:,None]
    grid[:,10]+=change
    grid[:,11]+=.38*change
    grid[:,9]+=.40*change

    # Seat the glazing-side lip above the real contact surface without
    # copying single carrier triangles back into the fair curve.
    axes=hints[:,0]
    clear=seated.clearances(carrier,grid,axes)
    deficit=np.maximum(0.,.29-np.nan_to_num(clear[:,9:],nan=5.)).max(axis=1)*active
    deficit=np.maximum(deficit,deficit[::-1])
    spread=np.max(deficit[None,:]-.19*np.abs(delta),axis=1)
    w=np.exp(-.5*(delta/4.)**2)*ds[None,:]
    eased=(w@spread)/w.sum(axis=1)
    lift=np.maximum(eased,spread)*active
    for j,weight in enumerate((0.,0.,0.,0.,0.,0.,.12,.35,.65,.92,1.,1.,1.)):
        grid[:,j]+=weight*lift[:,None]*axes

    # The thin external edge of CockpitLowerPressureSkin cuts through the
    # original glazing return between stations sampled by perpendicular rays.
    # Bridge its measured high point with the return of the pressing. Keep
    # the bead lips together and preserve the lowered outside silhouette.
    heel=np.exp(-.5*((q-154.)/13.)**2)*active
    web=np.array([0.,0.,.03,.12,.28,.48,.68,.88,1.,1.,.52,.52,.52])
    grid+=3.15*heel[:,None,None]*web[None,:,None]*axes[:,None]
    # Clear the local stock cheek at the outer upright with a tangent fade.
    seat=np.exp(-.5*((q-184.)/10.)**2)*active
    grid+=.95*seat[:,None,None]*np.array([1.,1.,1.,1.,.94,.73,.48,.2,.05,0.,0.,0.,0.])[None,:,None]*axes[:,None]
    if finish is not None:
        return finish(mesh,grid,hints,arc,joints,slots,sides,carrier)
    seated.last.formed_skin(mesh,grid,hints,arc,joints,slots,shoulder_rise=0.,flat_land=sides)
    def metric(a):
        t=norm(np.gradient(a[:,12],arc,axis=0))
        chord=a[:,10]-a[:,12]
        width=np.linalg.norm(chord-t*np.sum(chord*t,axis=1)[:,None],axis=1)
        # Sharp changes of direction at the heel are visible even with an
        # equal-width gasket. Use tangents separated by a fixed travel length.
        roll=q>=152.
        roll &= q<=192.
        speed=norm(np.gradient(a[:,12],arc,axis=0))
        dot=np.sum(speed[1:]*speed[:-1],axis=1).clip(-1.,1.)
        return dict(heelWidthCm=[float(width[roll].min()),float(width[roll].max())],
                    worstDirectionChangeDegPerCm=float((np.degrees(np.arccos(dot))/ds[1:])[roll[1:]].max()))
    check=dict(before=metric(base),after=metric(grid),protectedMaximumDeltaCm=float(np.abs(grid[active==0]-base[active==0]).max()),
               largestLipLiftCm=float(lift.max()))
    assert check['protectedMaximumDeltaCm']==0.
    (OUT/'bend-check.json').write_text(json.dumps(check,indent=2),encoding='utf-8')


def make(mesh,grid,sills,carrier):
    def fair(*args):
        return last.even_skin(*args,finish=bend)
    def form(*args):
        return last.seated.side_fit(*args,carrier,finish=fair)
    return last.seated.integral.make(mesh,grid,sills,carrier,form_skin=form)


if __name__=='__main__':
    last.seated.integral.prior.build(HERE,last.HERE,make)

