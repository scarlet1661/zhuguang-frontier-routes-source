"""Re-use MAIN934 measured moving poses. Only test contact with the new station and new path."""
from pathlib import Path
import sys,json,importlib.util
import numpy as np
here=Path(__file__).resolve().parent;lab=here.parents[1];ev=lab/'Automation/Evidence';out=ev/here.name
read=lambda p: json.loads(p.read_bytes())
spec=importlib.util.spec_from_file_location('mesh_reader',next((lab.parent/'交付包').rglob('check_932_interference.py')))
q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
models=q.build_asset_map(lab);cache={}
for d in ('K01LadderRim933','K01LadderRetract934',here.name):
 for k,r in read(ev/d/'model/manifest.json')['parts'].items():models[k]=(ev/d/'model'/r['fbx'],k,r['pivotCm'])
def load(k):
 f,k,p=models[k];return q.load_fbx_local(f,k,cache)
s=read(Path(read(ev/'K01LadderRetract934/result.json')['directory'])/'phase-110.json')['presentationMetrics']['samples']
v,t=load('SM_K01_Roof935Station');fixed=q.make_bvh(v,t);tri=v[t]
hits={}
for i,frame in enumerate(s[:121]):
 for n,m in frame['meshParts'].items():
  if n in ('Roof931HandR','Roof931GripStem2','Roof931GripStem3'):continue
  k=m['asset'].split('.')[-1]
  if not n.removeprefix('Roof931').startswith(('Cover','Step','Hand','GripStem','Flight','Standoff')):continue
  v,t=load(k);pos=q.transform_mesh(v,*[q.parse_vec(m[j]) for j in ('location','rotation','scale')])
  if pos[:,2].max()<285:continue
  count=len(fixed.overlap(q.make_bvh(pos,t)))
  if count and i==62:print(n,tri[[a for a,b in fixed.overlap(q.make_bvh(pos,t))]].mean(1).round(1).tolist(),flush=True)
  if count:hits.setdefault(n,[]).append([i,count])
s=read(out/'model/route.json');points=np.array(s['ascent']+s['walk'][1:]);positions=[]
for a,b in zip(points,points[1:]):
 positions.extend(a+(b-a)*k for k in np.linspace(0,1,int(np.ceil(np.linalg.norm(b-a)))+1))
pos=np.array(positions);upper=pos[pos[:,2]>245]
nozzle=read(ev/'K01Port18Study/client-model-r1/stations.json')[1]['exit']
gap=np.linalg.norm(upper[:,:2]-nozzle[:2],axis=1)-30.25-32
hold=[]
for x,y in [(329,-309),(230,-339),(202,-339)]:
 hold.append(float(np.linalg.norm(upper[:,:2]-[x,y],axis=1).min()-32-1.95))
report=dict(stationVsLadderContacts=hits,nozzleCircumscribedRadiusCm=30.25,capsuleRadiusCm=32,
 minimumNozzleHorizontalClearanceCm=float(gap.min()),closestFeet=upper[gap.argmin()].tolist(),
 minimumExistingAndNewHandrailPostClearanceCm=hold,
 upperRouteLengthCm=float(np.linalg.norm(np.diff(np.array(s['walk']),axis=0),axis=1).sum()))
(out/'clearances.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report)[:1300],flush=True)
