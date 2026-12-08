"""Form one continuous gasket and rolled edge along the K-01 side pane."""
from pathlib import Path
import json
import sys
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from K01Heel863.model import build as old

OUT=HERE.parents[2]/'Automation/Evidence/K01Rim864/review'
EYE=np.array([1480.,580.,620.])
unit=old.norm


def weights(s,sigma):
    delta=s[:,None]-s[None,:]
    w=np.exp(-.5*(delta/sigma)**2)*np.gradient(s)[None,:]
    return w/w.sum(axis=1)[:,None]


def influence(s):
    return old.seated.smoothstep((370.-s)/35.)


def rim(mesh,grid,hints,arc,joints,slots,sides,carrier):
    before=grid.copy()
    indices=np.flatnonzero(arc<=395.)
    s=arc[indices]
    w=influence(s)
    rows=before[indices]
    projected=old.project(rows)
    edge=projected[:,12]
    toward=unit(edge-projected[:,5])
    def inward(points):
        tangent=unit(np.gradient(points,s,axis=0))
        v=np.c_[-tangent[:,1],tangent[:,0]]
        return v*np.where((v*toward).sum(1)>0.,1.,-1.)[:,None]
    direction=inward(edge)
    scene=old.lip.parts()
    old.overlay(scene,old.integral.prior.old.HERE)
    tree=old.integral.prior.old.geom.tre
    pane=tree([scene[k] for k in ('part_01821','part_01822')])
    stock=tree([scene[k] for k in ('part_01838','part_01839','part_02460','part_02462')])
    # Measure the exposed rebate below the corner. Stop before the mullion:
    # the mullion is a structural member, not an edge of the glass aperture.
    offsets=np.full(len(s),np.nan)
    for i in np.flatnonzero((s>13.)&(s<153.)):
        for step in np.arange(-10.,68.,.5):
            ray=old.camera_ray(edge[i]+step*direction[i])
            if pane.ray_cast(EYE,ray,2600.)[0] is not None and stock.ray_cast(EYE,ray,2600.)[0] is None:
                offsets[i]=max(0.,step+2.0)
                break
    measured=np.isfinite(offsets)
    if measured.sum()<60:raise ValueError('Missing lower glazing edge')
    offsets=np.interp(s,s[measured],offsets[measured])
    offsets*=old.seated.smoothstep((163.-s)/18.)
    # Smooth in physical distance. All metal and rubber edges are offsets of
    # this single tangent path, including the original short upper/lower joins.
    smooth=weights(s,16.)
    span=s[None,:]-s[:,None]
    m1=(smooth*span).sum(1)
    m2=(smooth*span**2).sum(1)
    # Local linear weights preserve the tangent right up to the cut end.
    # A truncated Gaussian pulls the bottom run back into a hooked tip.
    linear=smooth*(m2[:,None]-m1[:,None]*span)/(m2-m1**2)[:,None]
    edge=linear@(edge+offsets[:,None]*direction)
    direction=inward(edge)
    uv=projected.copy()
    for j,width in ((12,0.),(11,2.7),(10,6.2),(9,8.5),(8,12.7),(7,20.5)):
        uv[:,j]=edge-width*direction
    uv[:,6]=projected[:,5]*.42+uv[:,7]*.58
    depth=np.linalg.norm(rows-EYE,axis=2)
    glass_depth=depth[:,12].copy()
    valid=np.zeros(len(s),bool)
    for i in range(len(s)):
        pt=pane.ray_cast(EYE,old.camera_ray(edge[i]),2600.)[0]
        if pt is not None:
            distance=np.linalg.norm(np.asarray(pt)-EYE)
            if abs(distance-glass_depth[i])<45.:
                glass_depth[i]=distance-.3
                valid[i]=True
    if valid.sum()<130:raise ValueError('Glass footprint not supported')
    contact_depth=np.interp(s,s[valid],glass_depth[valid])
    first=np.flatnonzero(valid)[0]
    # Extend the pane plane through the fixed sill beneath its opaque end cap.
    if first:
        fit=valid & (s<s[first]+18.)
        slope,intercept=np.polyfit(s[fit],glass_depth[fit],1)
        contact_depth[:first]=slope*s[:first]+intercept
    glass_depth=linear@contact_depth
    # Use a smoothly graded cross-section as a depth datum. Do not copy the
    # individual steps and normal discontinuities of the concealed pressure skin.
    fair_depth=weights(s,12.)@depth
    for j,t in ((12,1.),(11,.87),(10,.68),(9,.52),(8,.34),(7,.18),(6,.07)):
        depth[:,j]=t*glass_depth+(1.-t)*fair_depth[:,j]
    for i in range(len(s)):
        for j in range(6,13):
            new=EYE+depth[i,j]*np.array(old.camera_ray(uv[i,j]))
            grid[i,j]=rows[i,j]+w[i]*(new-rows[i,j])
    # Keep the rigid nose-side land on its existing foundation. Only its
    # inward fold has to reach the deeper glazing rebate. This avoids turning
    # the end of the land into a projecting tab on the opposite jamb.
    sill=old.seated.smoothstep((154.-s)/42.)
    for i in range(len(s)):
        a=sill[i]
        grid[i,6:8]+=a*(rows[i,6:8]-grid[i,6:8])
        for j,t in ((8,.48),(9,.85)):
            bridge=(1.-t)*grid[i,7]+t*grid[i,10]
            grid[i,j]+=a*(bridge-grid[i,j])
    # Measure the remaining stock under the drawn sheet, including between its
    # vertices. Spread high points in arc length before seating the metal lip.
    p=grid[indices].copy()
    clearance=np.zeros((len(s),13))
    for i in range(len(s)):
        if not w[i]:continue
        for j in range(3,12):
            for t in (0.,.25,.5,.75,1.):
                x=p[i,j]*(1-t)+p[i,j+1]*t
                ray=unit(x-EYE)
                h=carrier.ray_cast(EYE,ray,2600.)[0]
                if h is None:continue
                amount=np.linalg.norm(x-EYE)-np.linalg.norm(np.array(h)-EYE)+.50
                if t<1.:clearance[i,j]=max(clearance[i,j],amount)
                if t>0.:clearance[i,j+1]=max(clearance[i,j+1],amount)
    ds=abs(s[:,None]-s)
    peak=np.max(clearance[None,:,:]-.18*ds[:,:,None],axis=1)
    lift=weights(s,6.)@peak+1.
    lift=np.maximum(lift,clearance)
    influence_floor=np.minimum(1.,w*8.)
    for i in range(len(s)):
        if w[i]==0:continue
        lw=lift[i].copy()
        lw[4:6]=0.
        lw[6:8]*=1.-sill[i]
        grid[i,4:]+=influence_floor[i]*lw[4:,None]*unit(EYE-grid[i,4:])
        # The rubber foot sits on the pane. The supporting metal and the
        # carrier behind it must not raise this contact off the glass.
        v=grid[i,12]
        hit,n,_,d=pane.find_nearest(Vector(v))
        if hit is not None and d<6.:
            n=np.asarray(n)
            if n@(EYE-v)<0.: n=-n
            grid[i,12]+=w[i]*(np.array(hit)+.14*n-v)
        grid[-1-i,4:]=grid[i,4:]*[1.,-1.,1.]
    old.seated.last.formed_skin(mesh,grid,hints,arc,joints,slots,shoulder_rise=0.,
            flat_land=sides,rolled_return=influence(np.minimum(arc,arc[-1]-arc))>0.)
    assert np.array_equal(grid[:,:4],before[:,:4])
    OUT.mkdir(exist_ok=True,parents=True)
    np.savez_compressed(OUT/'sections.npz',arc=arc,before=before,after=grid)
    (OUT/'construction.json').write_text(json.dumps(dict(stockWidthPx=offsets[measured].max(),
        reference='MAIN863',protectedOuterRails=4,changedStationsPerSide=int((w>0).sum())),indent=2),encoding='utf8')


def back(exterior,under,normals,arc):
    q=np.minimum(arc,arc[-1]-arc)
    foot=exterior[:,12]
    d=exterior[:,10]-foot
    tangent=unit(np.gradient(foot,arc,axis=0))
    n=unit(np.cross(tangent,d))
    n*=np.where((n*normals).sum(1)>0.,1.,-1.)[:,None]
    # Fold the back of the seal under the opposite lip. A flap extruded
    # along the hull datum projects a stepped second edge at the bottom.
    tucked=exterior[:,10]-1.1*n
    return under+influence(q)[:,None]*(tucked-under)


def make(mesh,grid,sills,carrier):
    return old.make(mesh,grid,sills,carrier,refine=rim,back_override=back)


if __name__=='__main__':
    old.integral.prior.build(HERE,old.HERE,make)

