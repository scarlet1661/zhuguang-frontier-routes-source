"""Independent FBX/box SAT at the known blockers; generate open-channel collision."""
import itertools,sys,math
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Vessel457';P=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
sys.path[:0]=[str(LAB/'Tools'),str(P/'candidate-p2-lift-support-r1/source')]
import numpy as np,fbx_raw
from Session370.capture import read,write,sha
def mesh(folder,name):
    m=fbx_raw.model_mesh(P/folder/'fbx'/f'{name}.fbx',name)
    return np.asarray(m['vertices'])*[1,-1,1],np.asarray([(f[0],f[i],f[i+1]) for f in m['polygons'] for i in range(1,len(f)-1)])
def contacts(tris,lo,hi):
    c=(lo+hi)/2;e=(hi-lo)/2;t=tris-c
    edges=np.stack([t[:,1]-t[:,0],t[:,2]-t[:,1],t[:,0]-t[:,2]],axis=1)
    axes=np.concatenate([np.broadcast_to(np.eye(3),(len(t),3,3)),np.cross(edges[:,0],edges[:,1])[:,None,:],np.cross(edges[:,:,None,:],np.eye(3)[None,None,:,:]).reshape(-1,9,3)],axis=1)
    norm=np.linalg.norm(axes,axis=2);axes/=np.where(norm[...,None]>1e-10,norm[...,None],1)
    projection=np.einsum('nvi,nai->nva',t,axes);radius=np.einsum('nai,i->na',np.abs(axes),e)
    outside=((projection.min(axis=1)>=radius-.0001)|(projection.max(axis=1)<=-radius+.0001))&(norm>1e-10)
    return int((~outside.any(axis=1)).sum())
boxes=[]
def add(lo,hi):boxes.append((np.asarray(lo),np.asarray(hi)))
add([-886,-440,-22.18],[-871,-240,-22])
add([-886,-440,-28.5],[-884.15,-240,-22.18])
add([-872.45,-440,-26.75],[-871,-240,-22.18])
for a,b in [(-440,-428.15),(-411.85,-348.15),(-331.85,-268.15),(-251.85,-240)]:add([-872.45,a,-28.5],[-871,b,-26.75])
for a,b in [(-440,-438.65),(-241.35,-240)]:add([-884.15,a,-28.5],[-872.45,b,-22.18])
add([-876.6,-438.65,-22.9],[-873.6,-241.35,-22.18])
left=list(boxes)
for lo,hi in left:add([-1520-hi[0],lo[1],lo[2]],[-1520-lo[0],hi[1],hi[2]])
v,ix=mesh('candidate-p2-lift-support-r1','SM_C03_CargoLift_Carriage');tri=v[ix]
# All changed geometry is axis-aligned; certify each grid cell's occupancy
# against a raw-FBX ray, rather than treating author boxes as their own oracle.
data=read(P/'candidate-p2-lift-support-r1/data/carriage-p2r1.json')['beam'];cells=0
def inside_raw(point):
    # +X intersections; merge two triangles on the same physical face.
    a=tri[:,0];e1=tri[:,1]-a;e2=tri[:,2]-a;d=np.array([1.,0,0]);h=np.cross(d,e2);det=np.einsum('ij,ij->i',e1,h)
    active=abs(det)>1e-9;f=np.divide(1.,det,out=np.zeros_like(det),where=active);s=point-a
    u=f*np.einsum('ij,ij->i',s,h);q=np.cross(s,e1);w=f*(q@d);t=f*np.einsum('ij,ij->i',e2,q)
    ts=t[active&(u>=0)&(w>=0)&(u+w<=1)&(t>1e-7)]
    return len(set(np.round(ts,5)))%2==1
for X,Y,Z in itertools.product(zip(data['leftXBreaks'][:-1],data['leftXBreaks'][1:]),zip(data['yBreaks'][:-1],data['yBreaks'][1:]),zip(data['zBreaks'][:-1],data['zBreaks'][1:])):
    p=np.array([a+(b-a)*.371 for a,b in [X,Y,Z]])
    for point in [p,np.array([-1520-p[0],p[1],p[2]])]:
        assert inside_raw(point)==any(np.all(point>lo)&np.all(point<hi) for lo,hi in boxes),point
        cells+=1
assert all(np.count_nonzero(abs(np.cross(t[1]-t[0],t[2]-t[0]))>1e-7)==1 for t in tri)
volume=sum(np.prod(hi-lo) for lo,hi in left);assert round(volume,2)==5212.93,volume # author volume is printed to two decimals
support=read(P/'candidate-p2-lift-support/data/lift-support.json')['parts'];supportmesh={n:mesh('candidate-p2-lift-support',n) for n in support}
def transform(n,t):
    d=support[n]['motion'];u=max(0,min(1,(t-.5)*2));h=2.2+115*u;w=(190**2-h*h)**.5;w0=(190**2-2.2**2)**.5
    theta=math.asin(h/190)-math.asin(2.2/190);T=np.eye(4)
    if d['kind'].startswith('turns'):
        angle=theta*(-1 if d['angleRad'].startswith('-') else 1);c,s=math.cos(angle),math.sin(angle);T[:3,:3]=[[1,0,0],[0,c,-s],[0,s,c]]
        pivot=np.array([0,*d['pivotYZUECm']]);T[:3,3]=pivot-T[:3,:3]@pivot
    elif d['kind'].startswith('slides'):T[1,3]=w-w0
    parent=support[n]['parent']
    if parent in support:return transform(parent,t)@T
    base=np.eye(4);base[1,3]=-260*min(1,2*t)
    if parent.endswith('_Platform'):base[2,3]=-230*u
    return base@T
hits=[];oldhits=0
old=[(np.array([-886,-440,-30.]),np.array([-871,-240,-22.])),(np.array([-649,-440,-30.]),np.array([-634,-240,-22.]))]
for t in np.linspace(0,1,101):
    shift=np.array([0,-260*min(1,2*t),0])
    for n,(v0,ix0) in supportmesh.items():
        if n.endswith('Mount'):continue # declared fixed hanger joint only
        T=transform(n,t);tris=(v0@T[:3,:3].T+T[:3,3])[ix0]
        for lo,hi in boxes:
            k=contacts(tris,lo+shift,hi+shift)
            if k:hits.append(dict(t=float(t),part=n,count=k))
        if abs(t-.75)<1e-7:oldhits+=sum(contacts(tris,lo+shift,hi+shift) for lo,hi in old)
assert oldhits>0 and not hits,hits[:4]
sill=[]
for folder,n in [('candidate-p1-mechanisms','SM_C03_Hull'),('candidate-p1-mechanisms-r1','SM_C03_Interior')]:
    v0,ix0=mesh(folder,n);tris=v0[ix0];count=0
    for t in np.linspace(0,.5,101):
        shift=np.array([0,-520*t,0]);count+=sum(contacts(tris,lo+shift,hi+shift) for lo,hi in boxes)
    assert count==0;(sill.append(dict(part=n,intersectionCount=count)))
scene=read(LAB/'Automation/Evidence/Vessel455/repair-scene.json')
for row in scene['meshes']:
    if row['id']=='SM_C03_CargoLift_Carriage':row['path']='/Game/Wayfarer/Inspection457/C03Carriage/'+row['id']
scene['convex']=[x for x in scene['convex'] if x['id'] not in ['lift_beam_0','lift_beam_1']]
for j,(lo,hi) in enumerate(boxes):scene['convex'].append(dict(id=f'lift_channel_{j}',part='SM_C03_CargoLift_Carriage',vertices=[list(x) for x in itertools.product(*zip(lo.tolist(),hi.tolist()))]))
write(E/'carriage-scene.json',scene)
write(E/'carriage-clearance.json',dict(passed=True,gridCellsMatched=cells,collisionBoxes=len(boxes),beamVolumeCm3=volume,
    supportSamples=101,unintendedIntersections=hits,oldSolidBeamIntersectionsAt075=oldhits,threshold=sill,
    sourceSha256sums=sha(P/'candidate-p2-lift-support-r1/SHA256SUMS.txt'),scene=str(E/'carriage-scene.json'),
    scope='Raw-FBX triangle/box SAT for changed carriage channels and known blockers; mesh-derived occupancy validates collider decomposition. Sampling is not a continuous-distance proof.',
    loadCapacityVerified=False,installed=False,gpuVerified=False))
print(dict(passed=True,cells=cells,collisionBoxes=len(boxes),oldSolidHits=oldhits))
