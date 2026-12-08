"""Screen out low-value pad supports using existing normal-view evidence only."""
import hashlib,json,sys,itertools
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Surface577'
sys.path.insert(0,str(L/'Tools/Rock568'))
import mesh_delta as fbx
read=lambda p:json.loads(p.read_bytes());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
source=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-14-belt-environment-v1/candidate-foundation-p0/fbx/SM_W14_MotherRock.fbx'
assert sha(source)=='4ddf9133f6f76f7835e820ba371a47283d08b53734d5a83412895f7a47ab736b'
tri=fbx.arrays(fbx.k.read(source))['triangles'][:,:,[1,0,2]]
def hit(origin,point):
 d=point-origin;length=np.linalg.norm(d);d=d/length
 a=tri[:,0];e1=tri[:,1]-a;e2=tri[:,2]-a;h=np.cross(d,e2);det=np.sum(e1*h,axis=1)
 inv=np.divide(1,det,out=np.zeros_like(det),where=np.abs(det)>1e-9)
 s=origin-a;u=inv*np.sum(s*h,axis=1);q=np.cross(s,e1);v=inv*(q@d);t=inv*np.sum(e2*q,axis=1)
 valid=(np.abs(det)>1e-9)&(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(t>.001)&(t<length-.01)
 if valid.any():return 'mother-rock'
 # Existing opaque runtime pad; slab entry before the proposed support point.
 lo=np.array([-7000,-6000,-215]);hi=np.array([7000,6000,-165])
 near=np.divide(lo-origin,d,out=np.full(3,-np.inf),where=np.abs(d)>1e-10)
 far=np.divide(hi-origin,d,out=np.full(3,np.inf),where=np.abs(d)>1e-10)
 enter=np.minimum(near,far).max();leave=np.maximum(near,far).min()
 if max(enter,.001)<min(leave,length-.01):return 'runtime-pad'
 return None
views=read(E/'views.json')['views'];rows=[]
for view in views:
 if view['height']!=720:continue
 eye=np.array(view['siteEyeCm']);forward=np.array(view['siteForward']);right=np.array(view['siteRight']);up=np.array(view['siteUp'])
 focal=640/np.tan(np.radians(view['horizontalFov']/2))
 for x,y in itertools.product((-5500,5500),(-5200,5200)):
  points=np.array([[x+dx,y+dy,z] for dx,dy,z in itertools.product((-75,0,75),(-75,0,75),(-590,-400,-216))])
  delta=points-eye;depth=delta@forward;screen=np.c_[640+focal*(delta@right)/depth,360-focal*(delta@up)/depth]
  visible=(depth>0)&(screen[:,0]>=0)&(screen[:,0]<1280)&(screen[:,1]>=0)&(screen[:,1]<720)
  hits=[hit(eye,p) if v else 'offscreen' for p,v in zip(points,visible)]
  rows.append(dict(view=view['name'],centreXYcm=[x,y],samples=len(points),unoccludedSamples=sum(h is None for h in hits),
   occluders={k:hits.count(k) for k in set(hits) if k},screenWidthHeightPx=(screen.max(0)-screen.min(0)).tolist()))
result=dict(task='MAIN577-stage3-preflight',source=dict(path=str(source),sha256=sha(source)),views=dict(path=str(E/'views.json'),sha256=sha(E/'views.json')),
 scope='Four hypothetical 1.5 m wide short supports below the pad. No geometry made. Two known normal viewpoints, 27 point samples per support, double-sided rock triangles plus the opaque runtime pad.',
 rows=rows,allSampledPointsOccluded=all(r['unoccludedSamples']==0 for r in rows),
 limitations='Finite sampled points, not full continuous visibility. Additional scenery can hide more. Not an engineering strength assessment or proof that the existing 3.17–3.85 m gap is closed.',
 next='Do not commission these four supports solely for the sampled views if all points are hidden; need a normal view demonstrating an exposed gap first.',modelChanged=False,gpuVerified=False)
p=E/'pad-support-visibility.json';assert not p.exists();p.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
print([(r['view'],r['centreXYcm'],r['unoccludedSamples'],r['occluders']) for r in rows])
