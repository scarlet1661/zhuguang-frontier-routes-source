"""Read-only ART-GP-006 r3 preflight; no author scripts, renderer or importer.

Use the existing no-window Blender wrapper for its numpy runtime. Output is
fixed to MAIN169 evidence and refuses overwriting a previous report.
"""
from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import stellar_geometry as geo
import numpy as np

LAB=Path(__file__).resolve().parents[1];ROOT=LAB.parent
ART=ROOT/'Starship-Interior/artifacts/stellar-concepts-main165-r3'
OUT=LAB/'Automation/Evidence/StellarEnvironmentR3-20261026'
DEST=OUT/'geometry-review.json'
assert OUT.is_dir() and not DEST.exists(), 'Preserve previous review evidence'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
 b=p.read_bytes();return json.loads(b.decode('utf-16' if b.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig'))
hashes={}
for line in (ART/'SHA256SUMS.txt').read_text(encoding='utf-8-sig').splitlines():
 if not line.strip():continue
 h,n=line.split(maxsplit=1);n=n.lstrip('*').strip();p=(ART/n).resolve()
 assert p.is_relative_to(ART.resolve()) and sha(p)==h,n
 hashes[n]=h
assert len(hashes)==105
contract_path=LAB/'SourceData/StellarEnvironment168/contract.json';contract=read(contract_path)
assert contract['revision']==2
assert all(sha(LAB/n)==h for n,h in contract['sourceHashes'].items()), 'Runtime source changed'
snapshot=read(ART/'data/codex-interface-r1-snapshot.json')
for place in contract['places']:
 old=next(x for x in snapshot['places'] if x['id']==place['id'])
 for key in ('automaticDeparturePolylineBlenderM','hullBlenderM','systemOriginM','systemRight','systemUp','systemBack'):
  assert old[key]==place[key], (place['id'],key)
checks=geo.controls()
jobs=[('haven','haven_city',['haven_city_super.obj']),('relay','relay',['relay_super.obj']),
      ('meadow','meadow',['meadow_super.obj']),('agri_surface','agri',['agri_Depth_Structures.obj','agri_Depth_Terrain_r1500.obj']),
      ('mine_surface','mine',['mine_Depth_Structures.obj','mine_Depth_Terrain_r1500.obj'])]
places=[]
for id,prefix,files in jobs:
 place=next(x for x in contract['places'] if x['id']==id);hull=place['hullBlenderM']
 path=place['automaticDeparturePolylineBlenderM'];volumes=place['newSolidExclusionVolumesBlenderM']
 proxies=read(ART/'data'/f'proxies_{prefix}.json')
 row=dict(id=id,meshes=[],proxies=[],path=path)
 for proxy in proxies:
  static=[i for i,v in enumerate(volumes) if geo.obb_sweep(proxy,v['min'],v['max']) is not None]
  sweep=[dict(segment=i,interval=list(hit)) for i,(a,b) in enumerate(zip(path,path[1:]))
         if (hit:=geo.obb_sweep(proxy,hull['min'],hull['max'],a,b)) is not None]
  row['proxies'].append(dict(name=proxy['name'],keepoutHits=static,sweepHits=sweep))
 for name in files:
  vertices,tri=geo.load_obj(ART/'data'/name)
  part=dict(file=name,vertices=len(vertices),triangles=len(tri),bounds=[vertices.min(0).tolist(),vertices.max(0).tolist()],keepout=[],sweeps=[])
  part['degenerateTriangles']=int(np.count_nonzero(np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)<1e-10))
  for i,v in enumerate(volumes):
   ids,_,_=geo.triangle_sweep(tri,v['min'],v['max'])
   part['keepout'].append(dict(volume=i,kind=v['kind'],count=len(ids),sampleTriangleIds=ids[:8].tolist()))
  for i,(a,b) in enumerate(zip(path,path[1:])):
   ids,enter,leave=geo.triangle_sweep(tri,hull['min'],hull['max'],a,b)
   part['sweeps'].append(dict(segment=i,count=len(ids),sampleTriangleIds=ids[:8].tolist(),firstEntry=float(enter.min()) if len(enter) else None))
  if 'Terrain' not in name:
   missing=geo.uncovered_vertices(vertices,proxies)
   part['proposedBoxCoverageDiagnostic']=dict(verticesOutside=len(missing),examples=vertices[missing[:8]].tolist(),
      interpretation='Unmapped or under-covered vertices require author per-piece collision intent. Not proof of complete face coverage or actual installed collision.')
  row['meshes'].append(part)
 places.append(row)
passed=all(not h['count'] for p in places for m in p['meshes'] for h in m['keepout']+m['sweeps']) and all(not p['keepoutHits'] and not p['sweepHits'] for r in places for p in r['proxies'])
assert all(sha(ART/n)==h for n,h in hashes.items()), 'Delivery changed during review'
report=dict(task='MAIN-169',delivery='9777775',contractRevision=2,contractSha256=sha(contract_path),fileHashes=hashes,
    controls=checks,referenceSnapshotMatches=True,clearancePassed=passed,places=places,
    limitations=['Fixed-orientation whole-hull bounds translate continuously; no yaw/pitch rotation or runtime collision installation tested.',
                 'Surface terrain is the delivered 1.5km OBJ crop only, not full 578888-triangle author terrain.',
                 'Collision boxes are proposals. Coverage diagnostics cannot classify intentional non-solid decoration without per-piece intent.',
                 'No source generation, asset import, GPU, personal save or runtime change.'])
DEST.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(dict(clearancePassed=passed,files=len(hashes),controls=len(checks),places=[dict(id=p['id'],proxies=len(p['proxies']),
    triangles={m['file']:m['triangles'] for m in p['meshes']},keepoutHits=sum(h['count'] for m in p['meshes'] for h in m['keepout']),
    sweepHits=sum(h['count'] for m in p['meshes'] for h in m['sweeps']),
    uncovered={m['file']:m.get('proposedBoxCoverageDiagnostic',{}).get('verticesOutside') for m in p['meshes']}) for p in places]),ensure_ascii=False))
