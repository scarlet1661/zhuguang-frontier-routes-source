"""Prepare isolated native readback for the two already admitted connection parts."""
import ast,json,sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Surface577/connections'
sys.path.insert(0,str(T))
from prepare_release import read,write,sha,once

def main():
 r=read(E.parent/'connections-cpu.json');assert r['passed']
 parts=[]
 for row in r['pieces']:
  data=np.load(row['expected']['path']);ts=data['triangles']*np.array([1.,-1.,1.]);ns=data['normals']*np.array([1.,-1.,1.])
  uv=data['uv'].copy();uv[:,:,1]=1-uv[:,:,1]
  q=E/(row['name']+'-native-expected.npz');q.parent.mkdir(parents=True,exist_ok=True)
  np.savez_compressed(q,triangles=ts,normals=ns,uv=uv,slots=data['slots'])
  parts.append(dict(name=row['name'],source=row['candidate'],sourceSHA=row['sha256'],candidate='/Game/World428/Connections577/Meshes/'+row['name'],
   baseline='/Game/World428/Finish563/Meshes/'+row['name'],slots=row['slots'],materials=row['materials'],triangles=row['triangles'],fullPrecisionUV=True,
   nativeMin=ts.min((0,1)).tolist(),nativeMax=ts.max((0,1)).tolist(),expectedFile=str(q)))
 write(E/'main-review.json',dict(passed=True,packages=[dict(package=r['package'],SHA256SUMS=r['packageSha256sums'])],
  geometryReport=dict(path=str(E.parent/'connections-cpu.json'),sha256=sha(E.parent/'connections-cpu.json')),
  parts=parts,textures=[],materialInstances={},sharedDependencies=parts[0]['materials']))
 native=(L/'Tools/Mine563/native_main.py').read_text('utf8').replace("E=L/'Automation/Evidence/Mine563'","E=L/'Automation/Evidence/Surface577/connections'").replace("F='/Game/World428/Finish563'","F='/Game/World428/Connections577'")
 importer=(T/'import_main.py').read_text('utf8').replace("E = L / 'Automation/Evidence/Surface577'","E = L / 'Automation/Evidence/Surface577/connections'").replace('Content/World428/Surface577','Content/World428/Connections577').replace('/Game/World428/Surface577/','/Game/World428/Connections577/').replace("with_name('native_main.py')","with_name('native_connections.py')")
 checker=(T/'check_native.py').read_text('utf8').replace('from diagnose import E,read,write,ref',"from prepare_release import L,read,write\nE=L/'Automation/Evidence/Surface577/connections'")
 start=checker.index("    review=read(E/'main-review.json');geometry=");end=checker.index("    for phase in ('create','reload'):",start)
 checker=checker[:start]+"    review=read(E/'main-review.json');expected={}\n    for item in review['parts']:\n        data=np.load(item['expectedFile']);expected[item['name']]={k:data[k] for k in data.files}\n    results=[]\n"+checker[end:]
 for name,source in [('native_connections.py',native),('import_connections.py',importer),('check_connections.py',checker)]:
  p=T/name;assert not p.exists();ast.parse(source);p.write_bytes(source.encode())
 print('Two original-query-preserving visual meshes ready for isolated import.')
if __name__=='__main__':main()
