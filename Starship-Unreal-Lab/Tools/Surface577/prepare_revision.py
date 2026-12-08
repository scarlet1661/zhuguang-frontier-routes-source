"""Admit the texture-only last attempt; duplicate the verified native mesh."""
import ast,copy,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from prepare_release import L,T,E,read,write,sha,handoff

def main():
 p=handoff.ART/'ART-WORLD-14-belt-environment-v1/candidate-surface-p2';h=sha(p/'SHA256SUMS.txt')
 registry=handoff.record(p,h);b=read(p/'binding.json');old=read(E/'main-review.json');r=copy.deepcopy(old)
 assert b['mesh']['changed'] is False and b['mesh']['fbxSha256']==old['parts'][0]['sourceSHA']
 assert b['mesh']['sha256sums']==read(E/'frozen-adoption.json')['packageSha256sums']
 assert not list(p.rglob('*.fbx'))
 r['packages']=[dict(package=str(p),SHA256SUMS=h)]
 r['snapshotSources']=[];r['draftSnapshotPinned']=False
 for t in r['textures']:
  row=b['textures'][t['name']+'.png'];src=p/row['file'];assert sha(src)==row['sha256']
  t.update(path=str(src),sha256=sha(src))
 mi=r['materialInstances']['MI_W14_RockFace'];mi['path']=mi['path'].replace('/Surface577/','/Surface577R1/')
 mi['textures']={k:v.replace('/Surface577/','/Surface577R1/') for k,v in mi['textures'].items()}
 for part in r['parts']:
  part['duplicateFrom']=part['candidate'];part['candidate']=part['candidate'].replace('/Surface577/','/Surface577R1/')
  part['materials'][0]=mi['path']
 r['boundary']='Frozen texture-only revision; verified native mesh duplicated without FBX reimport. Separate binding/readback required. No desktop publication until visual acceptance.'
 out=E/'revision';write(out/'main-review.json',r)
 write(out/'admission.json',dict(passed=True,package=str(p),packageSha256sums=h,registry=str(registry),
  reusedMesh=dict(path=old['parts'][0]['source'],sha256=old['parts'][0]['sourceSHA']),geometryRebuilt=False,
  nativeBaseline=str(E/'native-r1/reload.json')))
 native=(T/'native_main.py').read_text('utf8').replace("E=L/'Automation/Evidence/Surface577'","E=L/'Automation/Evidence/Surface577/revision'").replace("F='/Game/World428/Surface577'","F='/Game/World428/Surface577R1'")
 a=native.index('        opt=u.FbxImportUI()');z=native.index('    mesh=load(path)',a)
 native=native[:a]+'''        mesh=lib.duplicate_asset(item['duplicateFrom'],path);assert mesh
        for i,m in enumerate(item['materials']):mesh.set_material(i,materials[m])
        save(mesh)
'''+native[z:]
 importer=(T/'import_main.py').read_text('utf8').replace("E = L / 'Automation/Evidence/Surface577'","E = L / 'Automation/Evidence/Surface577/revision'").replace('Content/World428/Surface577','Content/World428/Surface577R1').replace('/Game/World428/Surface577/','/Game/World428/Surface577R1/').replace("with_name('native_main.py')","with_name('native_revision.py')")
 for name,source in [('native_revision.py',native),('import_revision.py',importer)]:
  q=T/name;assert not q.exists();ast.parse(source);q.write_bytes(source.encode())
 print('Frozen texture revision',h,'prepared; verified geometry reused.')
if __name__=='__main__':main()
