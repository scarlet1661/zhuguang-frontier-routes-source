"""Taper the exterior metal rail against the two unchanged straight runs of the K-01 frame."""
from pathlib import Path
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from K01Bend861.model import build as before

even = before.last
seated = even.seated
integral = seated.integral
OUT = HERE.parents[2] / 'Automation/Evidence/K01Outer862/review'


def project(points):
    # The chosen Shipping oblique camera. Only the near side is used to fit
    # the drawn silhouette; the finished section is mirrored in ship space.
    yaw, pitch = np.radians([-144.811257, -25.390811])
    front = np.array([np.cos(pitch)*np.cos(yaw), np.cos(pitch)*np.sin(yaw), np.sin(pitch)])
    right = np.array([-np.sin(yaw), np.cos(yaw), 0.])
    up = np.cross(front, right)
    d = points - [1480., 580., 620.]
    scale = 960. / np.tan(np.radians(25.)) / (d @ front)
    return np.stack((960. + scale*(d @ right), 540. - scale*(d @ up)), axis=-1)


def closest(point, edge, arc):
    seg = np.diff(edge, axis=0)
    t = np.clip(np.sum((point-edge[:-1])*seg,axis=1) / np.sum(seg*seg, axis=1), 0., 1.)
    dist = np.linalg.norm(point-edge[:-1]-t[:,None]*seg, axis=1)
    i = dist.argmin()
    return dist[i], arc[i] + t[i]*(arc[i+1]-arc[i])


def make(mesh, base_grid, sills, carrier):
    taper = {}

    def narrow(mesh, grid, hints, arc, joints, slots, sides, carrier):
        original = grid.copy()
        mid = len(grid)//2 + 1
        edge = project(grid[:mid,10])
        a = arc[:mid]
        before_px = np.array([closest(p,edge,a) for p in project(grid[:mid,2])])
        side_width = np.interp(115.,a,before_px[:,0])
        top_width = np.interp(328.,a,before_px[:,0])

        def target(station):
            mix = seated.smoothstep((station-115.)/213.)
            return side_width + (top_width-side_width)*mix

        fraction = np.zeros(len(a))
        for i in np.flatnonzero((a>107.) & (a<335.)):
            start, finish = grid[i,[2,10]]
            lo, hi = 0., .44
            for _ in range(15):
                f = (lo+hi)*.5
                width, station = closest(project(start+(finish-start)*f),edge,a)
                if width > target(station):
                    lo = f
                else:
                    hi = f
            fraction[i] = lo
        # Fair the outer rail along the actual curved surface so neighbouring
        # stations share a tangent, even at the corners of the original cage.
        kernel = np.exp(-.5*((a[:,None]-a[None,:])/8.)**2)*np.gradient(a)[None,:]
        fraction = (kernel@fraction)/kernel.sum(axis=1)
        fraction *= seated.smoothstep((a-100.)/28.)*seated.smoothstep((340.-a)/26.)
        fraction = np.interp(np.minimum(arc,arc[-1]-arc),a,fraction)
        # Move the complete rolled outer margin with the land. Span the
        # original inner bevel with successively shorter offsets; the
        # interface to glass and both black bead strips remain exactly fixed.
        span = (original[:,10]-original[:,2])*fraction[:,None]
        profile = np.array([1.,1.,1.,.99,.94,.76,.52,.27,.085,0.,0.,0.,0.])
        grid += span[:,None,:]*profile[None,:,None]
        taper['fraction'] = fraction
        taper['arc'] = arc
        seated.last.formed_skin(mesh,grid,hints,arc,joints,slots,shoulder_rise=0.,flat_land=sides)
        after_px = np.array([closest(p,edge,a) for p in project(grid[:mid,2])])
        OUT.mkdir(parents=True,exist_ok=True)
        selected = (a>135.) & (a<292.)
        bands = {}
        for name, values in [('before',before_px),('after',after_px)]:
            excess = values[:,0]-target(values[:,1])
            bands[name] = dict(maxAboveTransitionPx=float(excess[selected].max()),
                               meanAbsErrorPx=float(np.abs(excess[selected]).mean()))
        assert np.array_equal(grid[:,9:],original[:,9:])
        assert bands['after']['meanAbsErrorPx'] < bands['before']['meanAbsErrorPx']
        np.savez_compressed(OUT/'sections.npz', before=original, after=grid, arc=arc)
        (OUT/'outer-width.json').write_text(json.dumps(dict(
            outerRailMaxShiftCm=float(np.linalg.norm(span,axis=1).max()),
            sealDisplacementCm=0., nearSideTargetEndWidthsPx=[side_width,top_width],projection=bands),
            indent=2),encoding='utf-8')

    def seat_return(backing,i,grid,under,normals):
        # Close the released land with a painted extension of the adjacent
        # hull, backed by the original seat. Terminate the metal at its new lip.
        f=taper['fraction'][i:i+2]
        if np.max(f)<1.e-5:
            return False
        if 'lip' not in taper:
            t = seated.smoothstep(taper['fraction']/.04)[:,None]
            base = under[:,0]
            lip = base + t*(grid[:,0]-.5*normals-base)
            feather = np.linalg.norm(lip-base,axis=1)<.1
            lip[feather] = base[feather]
            # One smooth normal at each shared rim station, with the same
            # cylindrical UV orientation across both triangles of the land.
            travel = taper['arc']
            tangent = np.gradient((base+lip)*.5, travel, axis=0)
            normal = np.cross(lip-base,tangent)
            normal *= np.where((normal*normals).sum(1)>0,1.,-1.)[:,None]
            kernel = np.exp(-.5*((travel[:,None]-travel[None,:])/6.)**2)*np.gradient(travel)[None,:]
            taper['normal'] = integral.prior.norm(kernel@normal)
            taper['lip'] = lip
        p=grid[i:i+2,0]
        root=under[i:i+2,0]
        lip=taper['lip'][i:i+2]
        for lo,hi,slot in ((root,lip,0),(lip,p,integral.prior.METAL)):
            if np.array_equal(hi,lo):
                continue
            vertices=np.array([hi[0],hi[1],lo[1],lo[0]])
            ids=np.array([i,i+1,i+1,i])
            keep=[0,1,2,3]
            if np.linalg.norm(vertices[-1]-vertices[0])<1.e-6:
                keep=[0,1,2]
            elif np.linalg.norm(vertices[1]-vertices[2])<1.e-6:
                keep=[0,1,3]
            vertices,ids=vertices[keep],ids[keep]
            if slot==0:
                uv=np.column_stack((taper['arc'][ids],vertices[:,0]))/70.
                backing.mesh.add(np.column_stack((vertices,taper['normal'][ids],uv,uv)),slot)
            else:
                backing.facet(vertices,slot,normals[i])
        return True

    def fair(*args):
        return before.bend(*args,finish=narrow)
    def finish(*args):
        return even.even_skin(*args,finish=fair)
    def form(*args):
        return seated.side_fit(*args,carrier,finish=finish)
    return integral.make(mesh,base_grid,sills,carrier,form_skin=form,outer_seat=seat_return)


if __name__ == '__main__':
    integral.prior.build(HERE,before.HERE,make)

