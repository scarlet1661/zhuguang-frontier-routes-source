"""Draw the integral frame into its existing seat on each cheek, retaining the glazing footprint."""
from pathlib import Path
import json
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from K01Fold858.model import build as last

integral = last.previous
OUT = HERE.parents[2] / 'Automation/Evidence/K01Seat859/review'


def clearances(carrier, grid, axes):
    # Positive distance is the space behind the pressing, along the local outward axis.
    clearance = np.full(grid.shape[:2], np.nan)
    for i, row in enumerate(grid):
        n = axes[i]
        for j, p in enumerate(row):
            start = p + 36. * n
            hit = carrier.ray_cast(start, -n, 90.)[0]
            if hit is not None:
                clearance[i,j] = (p - np.asarray(hit)) @ n
    return clearance


def smoothstep(value):
    t = np.clip(value, 0., 1.)
    return t*t*(3.-2.*t)


def side_fit(mesh, grid, hints, arc, joints, slots, carrier, *, finish=None):
    axes = hints[:,0]
    center = grid[:,6].copy()
    sill = smoothstep((207. - center[:,2])/25.)
    skirt = np.array([0.,.30,.79,.97,1.,.86,.62,.37,.22,.105,.035,0.,0.])
    old = grid + 3.5*sill[:,None,None]*skirt[None,:,None]*axes[:,None]
    room = clearances(carrier, old, axes)
    # Preserve the roof centre and nose joint. Seat the metal along the existing
    # side recess; the gasket follows only where a backed contact remains.
    sides = smoothstep((abs(center[:,1])-221.)/49.) * smoothstep((900.-center[:,0])/31.)
    margins = np.array([.38,.55,.90,1.15,1.3,1.4,1.45,1.3,1.1,.9,.72,.52,.4])
    available = np.maximum(0., np.nan_to_num(room) - margins)
    safe = np.minimum(available, available[::-1])
    # Sink the broad land as a single plane. Bending each strip separately to
    # the carrier leaves a swollen highlight even when the metal sits lower.
    target = np.minimum(13.*sides[:,None], safe)
    # Hold the same developed land width on the two sides.
    base = 3.5*sill[:,None]*skirt[None,:]
    # Remove the previous raised bead while keeping a shallow bevel at its foot.
    bead = .72 * base
    land_cut = np.min(safe[:,3:9] - bead[:,3:9],axis=1)
    run = np.clip(land_cut, 0., 11.)[:,None]
    cut = np.minimum(target,run + bead)
    # Use a fair lower envelope: bumps on the buried carrier constrain the
    # entire neighbouring bend without printing their individual facets.
    travel = abs(arc[:,None]-arc[None,:])
    for j in range(cut.shape[1]):
        cut[:,j] = np.min(cut[:,j][None,:] + .40*travel,axis=1)
    cross = np.c_[np.zeros(len(arc)),np.cumsum(np.linalg.norm(np.diff(old,axis=1),axis=2),axis=1)]
    across = abs(cross[:,:,None]-cross[:,None,:])
    cut = np.min(cut[:,None,:] + .44*across,axis=2)
    weights = np.exp(-.5*(travel/4.5)**2)*np.gradient(arc)[None,:]
    fair = (weights@cut)/weights.sum(axis=1)[:,None]
    cut = np.minimum(safe, np.minimum(fair,cut)) * sides[:,None]
    # Use one cutting plane across the broad face at each station. The two
    # surrounding micro-bevels can still turn onto the painted shell and glass.
    floor = np.min(cut[:,3:9] - bead[:,3:9]*sides[:,None],axis=1)
    cut[:,3:9] = np.maximum(0.,floor[:,None] + bead[:,3:9]*sides[:,None])
    grid[:] = old - cut[:,:,None]*axes[:,None]
    if finish is not None:
        return finish(mesh, grid, hints, arc, joints, slots, sides, carrier)
    last.formed_skin(mesh,grid,hints,arc,joints,slots,shoulder_rise=0.,flat_land=sides)

    OUT.mkdir(parents=True,exist_ok=True)
    records = []
    for side in (1,-1):
        active = (side*center[:,1]>283.) & (center[:,2]>165.) & (center[:,2]<232.)
        c = cut[active,2:9]; r = room[active,2:9]
        finite = np.isfinite(r)
        records.append(dict(side=int(side),metalSamples=int(finite.sum()),
                            medianSetbackCm=float(np.median(c[finite])),
                            maxSetbackCm=float(c.max()),beforeMedianCm=float(np.median(r[finite])),
                            afterMedianCm=float(np.median((r-c)[finite]))))
    assert np.all(cut<=available+1.e-6) and not cut[sides==0].any()
    (OUT/'side-sections.json').write_text(json.dumps(records,indent=2),encoding='utf-8')


def make(mesh, grid, sills, carrier):
    def fit(*args):
        return side_fit(*args,carrier)
    return integral.make(mesh,grid,sills,carrier,form_skin=fit)


if __name__ == '__main__':
    integral.prior.build(HERE,last.HERE,make)

