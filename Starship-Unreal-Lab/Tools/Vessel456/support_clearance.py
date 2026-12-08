"""Independent triangle/box probes for the two newly reported beam issues."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Vessel456'
P=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
sys.path[:0]=[str(LAB/'Tools'),str(P/'candidate-p2-lift-support/source')]
from Session370.capture import read,write,sha
import numpy as np,fbx_raw
def mesh(folder,name):
 m=fbx_raw.model_mesh(P/folder/'fbx'/f'{name}.fbx',name)
 v=np.asarray(m['vertices'])*[1,-1,1];ix=[(f[0],f[i],f[i+1]) for f in m['polygons'] for i in range(1,len(f)-1)]
 return v,np.asarray(ix),m
def contacts(tris,lo,hi):
 c=(lo+hi)/2;e=(hi-lo)/2;t=tris-c
 edges=np.stack([t[:,1]-t[:,0],t[:,2]-t[:,1],t[:,0]-t[:,2]],axis=1)
 axes=np.concatenate([np.broadcast_to(np.eye(3),(len(t),3,3)),np.cross(edges[:,0],edges[:,1])[:,None,:],np.cross(edges[:,:,None,:],np.eye(3)[None,None,:,:]).reshape(-1,9,3)],axis=1)
 norm=np.linalg.norm(axes,axis=2);axes/=np.where(norm[...,None]>1e-10,norm[...,None],1)
 projection=np.einsum('nvi,nai->nva',t,axes);radius=np.einsum('nai,i->na',np.abs(axes),e)
 outside=((projection.min(axis=1)>=radius-.0001)|(projection.max(axis=1)<=-radius+.0001))&(norm>1e-10)
 return np.flatnonzero(~outside.any(axis=1))
carriage,_,_=mesh('staging-p0','SM_C03_CargoLift_Carriage')
beams=[([-886,-440,-30],[-871,-240,-22]),([-649,-440,-30],[-634,-240,-22])]
for lo,hi in beams:
 for x in (lo[0],hi[0]):
  for y in (lo[1],hi[1]):
   for z in (lo[2],hi[2]):assert np.min(np.max(abs(carriage-[x,y,z]),axis=1))<.001
result=[]
for folder,name in [('candidate-p1-mechanisms','SM_C03_Hull'),('candidate-p1-mechanisms-r1','SM_C03_Interior')]:
 v,ix,_=mesh(folder,name);tri=v[ix];hits=[];trim=[]
 for step in range(101):
  t=step*.005;dy=-260*min(1,t*2)
  for b,(a,z) in enumerate(beams):
   lo=np.asarray(a,dtype=float)+[0,dy,0];hi=np.asarray(z,dtype=float)+[0,dy,0]
   got=contacts(tri,lo,hi)
   if len(got):hits.append(dict(t=t,beam=b,triangles=got.tolist(),zRange=[float(tri[got,:,2].min()),float(tri[got,:,2].max())]))
   lo[2]=-28.5
   got2=contacts(tri,lo,hi)
   if len(got2):trim.append(dict(t=t,beam=b,triangles=got2.tolist()))
 result.append(dict(mesh=name,sourceSha256=sha(P/folder/'fbx'/f'{name}.fbx'),originalBeamHits=hits,proposedBottomTrimHits=trim))
assert all(r['originalBeamHits'] and not r['proposedBottomTrimHits'] for r in result)
data=read(P/'candidate-p2-lift-support/data/lift-support.json');rows=[]
for name,p in data['parts'].items():
 v,ix,_=mesh('candidate-p2-lift-support',name);T=np.asarray(p['shipSpace']['0.750']);tri=(v@T[:3,:3].T+T[:3,3])[ix]
 n=0
 for a,z in beams:n+=len(contacts(tri,np.asarray(a)+[0,-260,0],np.asarray(z)+[0,-260,0]))
 if n:rows.append(dict(part=name,intersectingTriangles=n))
assert rows
write(E/'support-clearance.json',dict(passed=True,scope='Independent raw-FBX triangle/AABB SAT for actual rectangular carriage beams, 101 slide positions. Proposed local trim only, no authored geometry changed.',
 beamCrossing=result,supportPiercesClosedBeamAt075=rows,proposal=dict(carriageBottomZMin=-28.5,old=-30,topUnchanged=-22),
 limitation='Sampled proof of these blockers and trim proposal; not full-scene continuous clearance or structural strength.'))
print(dict(blockersReproduced=2,trimHits=sum(len(r['proposedBottomTrimHits']) for r in result),supportPiecesCrossingBeam=len(rows)))
