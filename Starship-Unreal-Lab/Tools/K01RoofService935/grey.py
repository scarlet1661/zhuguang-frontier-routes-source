"""Two independent views of the actual FBX geometry, including moving pieces at the open position."""
import sys,json
from pathlib import Path
import numpy as np
from mathutils import Vector,Quaternion
from mathutils.bvhtree import BVHTree
here=Path(__file__).resolve().parent;lab=here.parents[1];ev=lab/'Automation/Evidence';out=ev/here.name
sys.path.insert(0,str(lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-port-section-p0/source'))
import k1_fbx as fbx
read=lambda p:json.loads(p.read_bytes())
def unit(v):return np.asarray(v)/np.linalg.norm(v)
def vec(s):return np.array([float(i.split('=')[1]) for i in s.split()])
def rot(p,y,r):
 sp,sy,sr=np.sin(np.radians([p,y,r]));cp,cy,cr=np.cos(np.radians([p,y,r]))
 return np.array([[cp*cy,cp*sy,sp],[sr*sp*cy-cr*sy,sr*sp*sy+cr*cy,-sr*cp],[-(cr*sp*cy+sr*sy),cy*sr-cr*sp*sy,cr*cp]])
s=read(out/'model/route.json')
poses=read(Path(read(ev/'K01LadderRetract934/result.json')['directory'])/'phase-110.json')['presentationMetrics']['samples'][-1]['meshParts']
models={}
for folder in ['K01Port18Study/client-model-r1','K01ServiceLadder930/model','K01RoofLadder931/model','K01FlushLadder932/model','K01LadderRim933/model','K01LadderRetract934/model',here.name+'/model']:
 d=ev/folder
 for k,r in read(d/'manifest.json')['parts'].items():models[r['asset'].split('/')[-1]]=(d/r['fbx'],k,r['pivotCm'])
cache={};tri=[];shade=[]
def add(key,pose=None):
 f,k,p=models[key]
 if k not in cache:
  m=fbx.batch_models(f,{k})[k];cache[k]=(m['V']*[100,-100,100],m['corners'][fbx.triangles(m)])
 v,t=cache[k]
 if pose:v=(v*vec(pose['scale']))@rot(*vec(pose['rotation']))+vec(pose['location'])
 elif k.endswith(('935Cover','935Latch')):
  h=np.asarray(s['hinge']);ax=Vector(s['axis']);R=np.array(Quaternion(ax,np.radians(-78)).to_matrix())
  if k.endswith('Latch'):v=v@np.array(Quaternion(ax,np.radians(-50)).to_matrix()).T
  v=(v+np.array(p)-h)@R.T+h
 else:v=v+p
 xyz=v[t];keep=(xyz.max(1)>[-360,-470,215]).all(1)&(xyz.min(1)<[539,-125,425]).all(1)
 xyz=xyz[keep];tri.extend(xyz);shade.extend([192 if k.startswith('SM_K01_Roof935') else 168]*len(xyz))
for k in ('part_02484','SM_K01_Roof935Station','SM_K01_Roof935Cover','SM_K01_Roof935Latch'):add(k)
for key,m in poses.items():
 if key in ('Roof931HandR','Roof931GripStem2','Roof931GripStem3'):continue
 if key.startswith(('Roof931Grip','Roof931Mount','Roof931Step','Roof931Hand','Roof931Flight')):add(m['asset'].split('.')[-1],m)
for k in models:
 if k.startswith('batch_013_part_025') and k not in ('batch_013_part_02513','batch_013_part_02514'):add(k)
T=np.asarray(tri);scene=BVHTree.FromPolygons(T.reshape(-1,3).tolist(),np.arange(T.size//3).reshape(-1,3).tolist(),all_triangles=True)
root=out/'review';root.mkdir(exist_ok=True)
for name,center,direction,width in [('transfer',[319,-326,313],[.53,-.88,.86],241),('link',[-92,-227,324],[.35,-.91,.96],202)]:
 W,H=540,315;c=np.array(center);axis=unit(direction);across=unit(np.cross([0,0,1],axis));up=np.cross(axis,across);key=Vector(unit([-.36,-.43,.86]))
 im=np.empty((H,W,3),dtype=np.uint8);im[:]=[45,48,49]
 for y in range(H):
  origin=c+axis*1250+up*((H/2-y)*width/W)-across*(width/2)
  for x in range(W):
   hit,n,idx,_=scene.ray_cast(origin+across*(x*width/W),-axis,1550)
   if hit is None:continue
   if n.dot(Vector(axis))<0:n=-n
   diffuse=max(0.,n.dot(key))
   if diffuse and scene.ray_cast(hit+n*.09,key,110)[0] is not None:diffuse*=.36
   val=int(shade[idx]*(.48+.52*diffuse))
   im[y,x]=[val,val,val]
 with (root/(name+'.ppm')).open('wb') as fp:fp.write(f'P6\n{W} {H}\n255\n'.encode()+im.tobytes())
