"""Read-only delta check for the two new worksite connection meshes."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Surface577'
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/Workflow'),str(L/'Tools/Rock568')]
from Workflow import handoff
import mesh_delta as fbx
from Mine563.review import unpack
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=handoff.ART/'ART-WORLD-11-belt-mine-worksite-v1/candidate-connections-p1'
 identity=sha(p/'SHA256SUMS.txt');registry=handoff.record(p,identity)
 binding=read(p/'binding.json');rows=[]
 for item in binding['pieces']:
  old=L.parent/item['source']['path'];new=p/item['fbx']
  assert sha(old)==item['source']['sha256'] and sha(new)==item['fbxSha256']
  # Use the already accepted worksite parser: this atlas intentionally has
  # solid-colour point UVs. The rock-only parser rejects those source faces.
  ad,bd=fbx.k.read(old),fbx.k.read(new);a,b=unpack(old),unpack(new)
  a['triangles']=a['tris'];b['triangles']=b['tris'];n=len(a['triangles'])
  assert a['names']==b['names']==[x['slot'] for x in item['slots']]
  for kind in ('GlobalSettings',):
   assert fbx.fingerprint(next(x for x in ad['top'] if x.name==kind))==fbx.fingerprint(next(x for x in bd['top'] if x.name==kind))
  assert [fbx.fingerprint(x) for x in a['objects'].find('Model')]==[fbx.fingerprint(x) for x in b['objects'].find('Model')]
  for name in ('triangles','normals','uv','slots'):
   assert np.array_equal(a[name],b[name][:n]),(item['row'],name,'original faces changed')
  assert np.all(b['triangles'].min((0,1))>=a['triangles'].min((0,1))-1e-6)
  assert np.all(b['triangles'].max((0,1))<=a['triangles'].max((0,1))+1e-6)
  added=b['triangles'][n:];cross=np.cross(added[:,1]-added[:,0],added[:,2]-added[:,0])
  assert np.linalg.norm(cross,axis=1).min()>1e-8
  # Reflected source basis is checked by matching the source convention; the
  # native import/reopen will independently compare all actual corners.
  assert np.isfinite(b['uv']).all() and np.isfinite(b['normals']).all()
  out=E/(item['mesh']+'-connections-expected.npz')
  np.savez_compressed(out,triangles=b['triangles'],normals=b['normals'],uv=b['uv'],slots=b['slots'])
  rows.append(dict(id=item['row'],name=item['mesh'],source=str(old),sourceSHA=sha(old),candidate=str(new),sha256=sha(new),
   originalTriangles=n,triangles=len(b['triangles']),added=len(added),originalFacesUnchanged=True,boundsUnchanged=True,
   expected=dict(path=str(out),sha256=sha(out)),slots=b['names'],materials=[x['material'] for x in item['slots']]))
 assert sum(x['added'] for x in rows)<=1500
 result=dict(passed=True,package=str(p),packageSha256sums=identity,registry=str(registry),pieces=rows,
  originalQueriesPreserved=True,scope='Raw original face/normal/UV/slot and bounds identity; new triangles nondegenerate. No claim of native, full intersection or GPU acceptance.',
  unrealVerified=False,gpuVerified=False,installed=False)
 (E/'connections-cpu.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
 print(identity,[(x['id'],x['originalTriangles'],x['triangles']) for x in rows])
if __name__=='__main__':main()
