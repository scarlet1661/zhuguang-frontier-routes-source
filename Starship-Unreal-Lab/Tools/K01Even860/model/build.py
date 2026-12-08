"""Fair the upper land and set a constant crosswise glazing-bead width on the seated surround."""
from pathlib import Path
import json
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from K01Seat859.model import build as seated

OUT = HERE.parents[2]/'Automation/Evidence/K01Even860/review'


def bead_width(grid, tangent):
    gap = grid[:,10]-grid[:,12]
    return np.linalg.norm(gap - (gap*tangent).sum(axis=1)[:,None]*tangent,axis=1)


def even_skin(mesh, grid, hints, arc, joints, slots, sides, carrier, *, finish=None):
    old = grid.copy()
    axes = hints[:,0]
    y = grid[:,6,1]
    roof = seated.smoothstep((253.-abs(y))/42.) * seated.smoothstep((grid[:,6,2]-234.)/12.)
    # A single symmetric crown carries the long border. Keep the selected
    # corner flats, the seated jamb and the cut at the nose outside this fit.
    for j in range(10):
        row = old[:,j]
        transverse = row[:,1]/215.
        design = np.column_stack((np.ones(len(y)), transverse**2))
        top = abs(row[:,1]) < 221.
        curve = design @ np.linalg.lstsq(design[top],row[top][:,[0,2]],rcond=None)[0]
        weight = roof*(1. if j<9 else .45)
        grid[:,j,0] += weight*(curve[:,0]-row[:,0])
        grid[:,j,2] += weight*(curve[:,1]-row[:,2])
    # An even rolled edge may touch the carrier at an isolated high point.
    # Clear it with a common allowance across the upper land.
    depth = seated.clearances(carrier,grid,axes)
    centre = roof>.98
    required = np.maximum(0.,.45-depth[centre,2:9])
    allowance = float(np.clip(np.nanmax(required),0.,3.))
    grid[:,:10] += (allowance*roof[:,None,None] *
                    np.array([1.]*9+[.45])[None,:,None] * axes[:,None])
    # Use the existing geometric glass edge as the datum, including the nose
    # cap. Only the outer boundary of the bead moves; the glass never moves.
    tangent = seated.last.norm(np.gradient(old[:,6],arc,axis=0))
    before = bead_width(old,tangent)
    target = 1.85
    nose = seated.smoothstep((901.-old[:,6,0])/19.)
    ratio = 1. + nose*(target/np.maximum(before,.01)-1.)
    for j in (10,11):
        grid[:,j] = old[:,12] + ratio[:,None]*(old[:,j]-old[:,12])
    # Carry the last metal bevel with the rubber foot to avoid a wide bright
    # patch appearing where the dark bead was narrowed at the corner.
    grid[:,9] += .43*(grid[:,10]-old[:,10])
    if finish is not None:
        return finish(mesh,grid,hints,arc,joints,slots,sides,carrier)
    seated.last.formed_skin(mesh,grid,hints,arc,joints,slots,shoulder_rise=0.,flat_land=sides)
    corner = (abs(y)>260.) & (old[:,6,2]>181.)
    width = bead_width(grid,tangent)
    check = dict(cornerRows=int(corner.sum()), beforeWidthCm=[float(f(before[corner])) for f in (np.min,np.max)],
                 afterWidthCm=[float(f(width[corner])) for f in (np.min,np.max)],upperClearanceAllowanceCm=allowance,
                 changeToGlassEdgeCm=float(np.abs(grid[:,12]-old[:,12]).max()))
    assert np.allclose(width[corner],target) and check['changeToGlassEdgeCm']==0.
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'section-check.json').write_text(json.dumps(check,indent=2),encoding='utf-8')


def make(mesh, grid, sills, carrier):
    def fit(*args):
        return seated.side_fit(*args,carrier,finish=even_skin)
    return seated.integral.make(mesh,grid,sills,carrier,form_skin=fit)


if __name__=='__main__':
    seated.integral.prior.build(HERE,seated.HERE,make)

