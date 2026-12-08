"""Compare the actual retraction poses with the ship skin, landing wall and adjacent moving parts."""
from pathlib import Path
from collections import defaultdict
from itertools import combinations
import json,sys,importlib.util
import numpy as np
from mathutils.bvhtree import BVHTree
here=Path(__file__).resolve().parent
lab=here.parents[1]; ev=lab/'Automation/Evidence'; out=ev/here.name
sys.path.insert(0,str(here.parent))
from K01Port18Study import shoulder_site as site
spec=importlib.util.spec_from_file_location('prior_sweep',next((lab.parent/'交付包').rglob('check_932_interference.py')))
q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
after='--after' in sys.argv
dense='--dense' in sys.argv
predict='--predict' in sys.argv or dense
if predict:after=True
base=ev/'K01LadderRim933'
capture=Path(json.loads(((out if after and not predict else base)/'result.json').read_bytes())['directory'])
samples=json.loads((capture/'phase-110.json').read_bytes())['presentationMetrics']['samples']
sys.path.insert(0,str(here))
from prediction import pose
models=q.build_asset_map(lab);cache={}
def addrow(folder,k):
 row=json.loads((folder/'manifest.json').read_bytes())['parts'][k]
 models[row['asset'].split('/')[-1]]=(folder/row['fbx'],k,np.array(row['pivotCm']))
addrow(base/'model','SM_K01_FlushSkin')
for d,k in [('K01AftWell929/model','SM_K01_ForwardShell829'),('K01KeelEdge928/model','batch_013_part_02483')]:
 addrow(ev/d,k)
if after:
 for k in json.loads((out/'model/manifest.json').read_bytes())['parts']:addrow(out/'model',k)
meshes={};stock=defaultdict(list); vmin=np.array([225,-490,-225]);vmax=np.array([411,-258,405])
def inside(a,b):return np.all(a<=vmax) and np.all(vmin<=b)
def fixed(k,v,t):
 tri=v[t];sel=np.all(tri.min(1)<=vmax,1)&np.all(tri.max(1)>=vmin,1)
 if sel.any():meshes[k]=q.make_bvh(v,t[sel])
for k,row in site.rows.items():
 if row['kind']=='visual' and inside(row['boundsMin'],row['boundsMax']) and k not in ['part_02484','part_02483','part_02473','part_02474','part_02477']:
  stock[row['fbx']].append(k)
for fn,ids in stock.items():
 raw=site.src.batch_models(lab/'SourceData/FBX'/fn,set(ids))
 for k,m in raw.items():fixed(k,m['V']*[100,-100,100]+np.asarray(site.rows[k]['origin']),m['corners'][site.src.triangles(m)])
for asset in models:
 fp,k,pivot=models[asset]
 if k in ['part_02484','batch_013_part_02483','SM_K01_ForwardShell829']:
  v,t=q.load_fbx_local(fp,k,cache);fixed(k,v+pivot,t)
records=defaultdict(list)
poses=enumerate(samples[:121])
if dense:
 poses=((i,dict(samples[62],ladder=1-i/512.,meshParts=samples[62]['meshParts'].copy())) for i in range(513))
for i,s in poses:
 if not after and i<62:continue
 nodes={}
 if predict:
  for j in range(4):s['meshParts']['Roof931GripStem'+str(j)]=s['meshParts']['Roof931StepPin0']
 for n,m in s['meshParts'].items():
  fp,k,_=models[m['asset'].split('.')[-1]]
  v,t=q.load_fbx_local(fp,k,cache)
  pos=pose(n.removeprefix('Roof931'),s,q) if predict else None
  xyz=q.transform_mesh(v,*(pos if pos is not None else [q.parse_vec(m[j]) for j in ('location','rotation','scale')]))
  nodes[n.removeprefix('Roof931')]=q.make_bvh(xyz,t)
 def check(n,m,a,b):
  pairs=a.overlap(b)
  if pairs:records[n+' / '+m].append((i,len(pairs)))
 for n,tree in nodes.items():
  if not n.startswith(('Flight','Hand','Step','Cover','Standoff','GripStem','Mounts')):continue
  for k,b in meshes.items():check(n,k,tree,b)
 for (n,a),(m,b) in combinations(nodes.items(),2):
  if not any(k.startswith(('Flight','Hand','Step','Cover','Standoff','GripStem')) for k in (n,m)):continue
  check(n,m,a,b)
name='subframes' if dense else 'predicted' if predict else 'after' if after else 'before'
(out/(name+'-contacts.json')).write_text(json.dumps(records))
for k, rec in sorted(records.items()):
 print(k, min(v[0] for v in rec),max(v[0] for v in rec),max(v[1] for v in rec))
if after:
 designed={'Mounts / part_02484'}  # Fixed landing rails and bay mouth share the skin.
 designed.update('Flight0 / Standoff'+str(i) for i in range(4))
 designed.update('Mounts / Standoff'+str(i) for i in range(4))
 designed.update('Mounts / StepPin'+str(i) for i in range(8))
 designed.update(f'Step{i//2} / StepPin{i}' for i in range(8))
 designed.update(f'Hand{"LR"[i//2]} / GripStem{i}' for i in range(4))
 assert not (records.keys()-designed),sorted(records.keys()-designed)
