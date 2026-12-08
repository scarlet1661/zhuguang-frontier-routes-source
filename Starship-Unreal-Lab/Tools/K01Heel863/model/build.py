"""Roll the local glazing return on the approved wide pressing and seat its foot on the pane."""
from pathlib import Path
import json
import sys
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from K01Bend861.model import build as baseline
from K01Brow852 import lip
from K01Recess854.visibility import overlay
from K01Outer862.model.build import project

even=baseline.last
seated=even.seated
integral=seated.integral
norm=integral.prior.norm
OUT=HERE.parents[2]/'Automation/Evidence/K01Heel863/review'


def camera_ray(pixel):
    yaw,pitch=np.radians([-144.811257,-25.390811])
    front=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    right=np.array([-np.sin(yaw),np.cos(yaw),0.])
    return Vector(norm(front+(right*(pixel[0]-960)+np.cross(front,right)*(540-pixel[1]))*np.tan(np.radians(25))/960))


def heel(mesh,grid,hints,arc,joints,slots,sides,carrier,*,refine=None):
    original=grid.copy()
    out_axis=hints[:,0]
    q=np.minimum(arc,arc[-1]-arc)
    working=seated.smoothstep((q-84.)/54.)*seated.smoothstep((267.-q)/59.)
    near=np.flatnonzero((arc>=76.) & (arc<=276.))
    scene=lip.parts()
    overlay(scene,integral.prior.old.HERE)
    tree=integral.prior.old.geom.tre
    pane=tree([scene['part_01821']])
    edges=tree([scene[k] for k in ('part_01838','part_01839','part_02460','part_02462')])
    eye=Vector((1480.,580.,620.))
    uv=project(original[:,10])
    tangent=norm(np.gradient(uv,arc,axis=0))
    interior=np.column_stack((-tangent[:,1],tangent[:,0]))
    interior*=np.where((interior*(uv-project(original[:,5]))).sum(1)>0,1.,-1.)[:,None]
    offsets=[]
    for i in near:
        # Follow the first clear part of the pane, including the stock trim
        # that would otherwise show through the glass beyond its cut edge.
        for step in np.arange(1.,58.,.5):
            ray=camera_ray(uv[i]+interior[i]*step)
            if pane.ray_cast(eye,ray,2500.)[0] is not None and edges.ray_cast(eye,ray,2500.)[0] is None:
                offsets.append(step)
                break
        else:
            raise ValueError(('No clear glazing under return',arc[i]))
    distance=arc[near,None]-arc[near]
    kernel=np.exp(-.5*(distance/9.)**2)*np.gradient(arc[near])[None,:]
    kernel/=kernel.sum(1)[:,None]
    measured=np.array(offsets)
    # Enclose the hard V of the stock glazing with a continuous tangent seam.
    # Permit a shallow, fair overlap instead of copying the individual teeth.
    above=np.max(measured[None,:]-.19*abs(distance),axis=1)
    fitted=kernel@above+1.5
    feet=[];pane_normals=[]
    for i,offset in zip(near,fitted):
        point,n,_,_=pane.ray_cast(eye,camera_ray(uv[i]+interior[i]*offset),2500.)
        if point is None: raise ValueError(('Missing glass seat',arc[i]))
        n=np.array(n)
        if n@out_axis[i]<0:n=-n
        feet.append(np.array(point));pane_normals.append(n)
    # Smooth depth as well as the plan-view seam. The glass edge is a cut,
    # while its broad faces on both sides of that cut are locally almost flat.
    xyz=np.asarray(feet)
    polished=kernel@xyz
    normals=norm(kernel@np.asarray(pane_normals))
    foot=original[:,12].copy()
    for i,p,n in zip(near,polished,normals):
        h=pane.ray_cast(Vector(p+n*6.),Vector(-n),14.)[0]
        if h is None:raise ValueError(('Glass contact not supported',arc[i]))
        pos=np.array(h)+.13*n
        foot[i]=pos
        foot[-1-i]=pos*[1.,-1.,1.]
    T=norm(np.gradient(foot,arc,axis=0))
    normal=norm(np.cross(original[:,6]-original[:,3],np.gradient(original[:,6],arc,axis=0)))
    normal*=np.where(np.sum(normal*out_axis,axis=1)>0,1.,-1.)[:,None]
    cross=norm(np.cross(T,normal))
    cross*=np.where(np.sum(cross*(original[:,4]-foot),axis=1)>0,1.,-1.)[:,None]
    land=np.sum((original[:,6]-foot)*normal,axis=1)
    # A narrow, constant-width gasket and one rolled metal bead. Carry the
    # deeper reveal inside the glass rebate, leaving a single highlight outside.
    depth=np.clip(land,3.3,6.2)
    desired=original.copy()
    for j,reach,rise in ((12,0.,0.),(11,.65,.38),(10,1.8,.75),(9,2.9,2.25),(8,5.2,3.55)):
        desired[:,j]=foot+reach*cross+rise*normal
    # Relieve the wide, pinched dome with one nearly planar landing leading
    # into the rolled edge. Longitudinal endpoints and the outboard rail are fixed.
    shoulder=foot+9.8*cross+depth[:,None]*normal
    desired[:,7]=shoulder
    desired[:,6]=original[:,5]*.40+shoulder*.60
    grid[:]=original+working[:,None,None]*(desired-original)
    # The original pressure skin has a high return behind the gasket. Support
    # the new roll above that measured surface instead of bridging below it.
    support_scene=scene.copy()
    overlay(support_scene,baseline.HERE)
    support=tree(list(support_scene.values()))
    eye_xyz=np.array(eye)
    for i in near:
        for j,width in ((10,6.),(11,2.6)):
            xy=project(desired[i,12])-width*interior[i]
            depth=np.linalg.norm(desired[i,j]-eye_xyz)
            candidate=eye_xyz+depth*np.array(camera_ray(xy))
            grid[i,j]=original[i,j]+working[i]*(candidate-original[i,j])
            if working[i]>0:
                grid[-1-i,j]=grid[i,j]*[1.,-1.,1.]
    points=grid[near].copy()
    clearance=np.zeros(points.shape[:2])
    for k,i in enumerate(near):
        for j in range(5,12):
            for ratio in (0.,.25,.5,.75,1.):
                pt=points[k,j]*(1.-ratio)+points[k,j+1]*ratio
                hit=support.ray_cast(eye,Vector(norm(pt-eye_xyz)),2500.)[0]
                if hit is None:continue
                lack=np.linalg.norm(pt-eye_xyz)-np.linalg.norm(np.array(hit)-eye_xyz)+.75
                if ratio<1.:clearance[k,j]=max(clearance[k,j],lack)
                if ratio>0.:clearance[k,j+1]=max(clearance[k,j+1],lack)
    spread=np.max(clearance[None,:,:]-.24*np.abs(distance)[:,:,None],axis=1)
    reach=np.c_[np.zeros(len(points)),np.cumsum(np.linalg.norm(np.diff(points,axis=1),axis=2),axis=1)]
    spread=np.maximum(spread,np.max(clearance[:,None,:]-.65*np.abs(reach[:,:,None]-reach[:,None,:]),axis=2))
    lift=np.maximum(spread,kernel@spread+.30)
    lift[:,:6]=0.
    lift[:,11]=np.minimum(lift[:,11],1.8)
    lift[:,12]=np.minimum(lift[:,12],.28)
    # Clearance is measured on the already blended surface. Applying the
    # blend twice let the old pressure ring break through at the lower join.
    local_arc=arc[near]
    fade=seated.smoothstep((local_arc-84.)/8.)*seated.smoothstep((267.-local_arc)/8.)
    lift=np.maximum(working[near,None]*lift,clearance*fade[:,None])
    lift[:,:6]=0.
    for k,i in enumerate(near):
        grid[i]+=lift[k,:,None]*norm(eye_xyz-grid[i])
        if working[i]>0:
            grid[-1-i,6:]=grid[i,6:]*[1.,-1.,1.]
    if refine is not None:
        return refine(mesh,grid,hints,arc,joints,slots,sides,carrier)
    seated.last.formed_skin(mesh,grid,hints,arc,joints,slots,shoulder_rise=0.,flat_land=sides,
                            rolled_return=working>0.)
    OUT.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(OUT/'heel-sections.npz',arc=arc,before=original,after=grid)
    assert np.array_equal(grid[:,:6],original[:,:6])
    assert np.array_equal(grid[working==0],original[working==0])
    (OUT/'heel.json').write_text(json.dumps(dict(
        scope='Original MAIN861 pressing; strips 0-5 and straight runs held',
        inputCrop1080=[486,639,630,761], protectedMaximumDeltaCm=0.,
        maxGlassOffsetPx=float(fitted.max()),innerContactAllowanceCm=.13),indent=2),encoding='utf8')


def make(mesh,grid,sills,carrier,*,refine=None,back_override=None):
    def roll(*args):
        return heel(*args,refine=refine)
    def fair(*args):
        return baseline.bend(*args,finish=roll)
    def finish(*args):
        return even.even_skin(*args,finish=fair)
    def form(*args):
        return seated.side_fit(*args,carrier,finish=finish)
    def seat_back(exterior,under,normals,arc):
        # Tuck the backing behind the gasket. A square return can show through
        # the glass as a second dark edge just above the tightest bend.
        q=np.minimum(arc,arc[-1]-arc)
        w=seated.smoothstep((q-84.)/54.)*seated.smoothstep((267.-q)/59.)
        toward_metal=exterior[:,10]-exterior[:,12]
        along_pane=norm(toward_metal-np.sum(toward_metal*normals,axis=1)[:,None]*normals)
        return under+3.2*w[:,None]*along_pane
    return integral.make(mesh,grid,sills,carrier,form_skin=form,inner_under=back_override or seat_back)

if __name__=='__main__':
    integral.prior.build(HERE,baseline.HERE,make)

