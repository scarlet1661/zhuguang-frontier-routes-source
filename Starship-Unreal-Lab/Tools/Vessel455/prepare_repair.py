"""Three changed FBX only. Existing cargo/interior results are not rerun."""
import sys,math
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Vessel455'
P=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p1-mechanisms-r1'
OLD=P.parent/'candidate-p1-mechanisms'
sys.path[:0]=[str(LAB/'Tools'),str(OLD/'source')]
from Session370.capture import read,write,sha
import fbx_raw
assert read(LAB/'Automation/ArtHandoffs/ART-SHIP-C03-playable-v1--candidate-p1-mechanisms-r1.json')['manifest']==sha(P/'SHA256SUMS.txt')
parts={}
for name,item in read(P/'manifest.json')['fbx'].items():
 assert sha(P/item['fbx'])==item['sha256']
 m=fbx_raw.model_mesh(P/item['fbx'],name);v=[(x,-y,z) for x,y,z in m['vertices']]
 assert m['materials']==item['slots'] and len(m['uvs'])==2
 assert sum(len(f)-2 for f in m['polygons'])==item['triangles']
 parts[name]=dict(vertices=v,triangles=item['triangles'],slots=item['slots'])
write(E/'repair-cpu.json',dict(identityVerified=True,parts=parts,authorsChecksReused=23,authorChecksRerun=False,packageSha256sums=sha(P/'SHA256SUMS.txt')))
for filename in ('native_assets.py','import_assets.py','check_import.py'):
 s=(LAB/'Tools/Vessel454'/filename).read_text(encoding='utf-8-sig')
 s=s.replace('Vessel454','Vessel455').replace('WF454','WF455R').replace('Inspection454/C03P1','Inspection455/C03P1R1').replace("/candidate-p1-mechanisms'","/candidate-p1-mechanisms-r1'")
 s=s.replace('Vessel455/native','Vessel455/repair-native').replace("HERE/'native_assets.py'","HERE/'repair_native_assets.py'").replace("OUT.parent/'cpu.json'","OUT.parent/'repair-cpu.json'")
 s=s.replace('19 new inspection','3 repaired inspection')
 if filename=='check_import.py':s=s.replace("str(P/'source')","str(P.parent/'candidate-p1-mechanisms/source')")
 (HERE/('repair_'+filename)).write_text(s,encoding='utf8',newline='\n')
scene=read(LAB/'Automation/Evidence/Vessel454/scene.json');d=read(P/'data/m2.json');replaced=set(parts)
for row in scene['meshes']:
 if row['id'] in replaced:row['path']='/Game/Wayfarer/Inspection455/C03P1R1/'+row['id']
liner=next(x for x in d['interiorPieces'] if x['name']=='inner_liner');tri=[]
for f in liner['F']:
 for i in range(1,len(f)-1):tri.extend([f[0],f[i],f[i+1]])
scene['liner']=dict(vertices=liner['V'],triangles=tri)
for row in scene['convex']:
 if row['part'] in d['doorPieces']:
  row['vertices']=next(x['V'] for x in d['doorPieces'][row['part']] if x['name']==row['id'])
scene['sourceSha256sums']=sha(P/'SHA256SUMS.txt');write(E/'repair-scene.json',scene)
oracle=read(LAB/'Automation/Evidence/Vessel454/oracles.json')
for name,p in parts.items():
 if name!='SM_C03_Interior':oracle['vertices'][name]=p['vertices']
write(E/'repair-oracles.json',oracle)
s=(LAB/'Tools/Vessel454/harness.cpp').read_text(encoding='utf-8-sig').replace('MAIN454','MAIN455-repair').replace('WF454','WF455R')
# Existing local matrix and ramp tests are unchanged. Only the original failed gear
# sweep is rerun, now at the author's 0.0025 sample spacing to include narrow contacts.
a=s.index('    double MaxError=0;');b=s.index('    TArray<UPrimitiveComponent*> Bodies;',a);s=s[:a]+s[b:]
s=s.replace('I<=100','I<=400').replace('T=I/100.','T=I/400.')
a=s.index('    Scene.SetMechanism(TEXT("cargo_door_aft"),1);');s=s[:a]+'    Scene.Clear();Tick();return Finish();\n}\n'
(HERE/'repair-harness.cpp').write_text(s,encoding='utf8',newline='\n')
s=(HERE/'verify.py').read_text(encoding='utf8')
s=s.replace("rover=False","rover=False").replace("E/('rover' if rover else 'mechanisms')","E/'repair-sweep'").replace("HERE/('rover-harness.cpp' if rover else 'harness.cpp')","HERE/'repair-harness.cpp'")
s=s.replace("read(LAB/'Automation/Evidence/Vessel454/native/assets.json')['meshes']","read(LAB/'Automation/Evidence/Vessel454/native/assets.json')['meshes'] | read(E/'repair-native/assets.json')['meshes']")
s=s.replace("LAB/'Automation/Evidence/Vessel454/scene.json'","E/'repair-scene.json'").replace("LAB/'Automation/Evidence/Vessel454/oracles.json'","E/'repair-oracles.json'")
s=s.replace('WF455_','WF455R_').replace("E/('rover-current.json' if rover else 'native-current.json')","E/'repair-current.json'")
s=s.replace("routes=sha(E/'routes.json')","oracles=sha(E/'repair-oracles.json')")
s=s.replace('Actual C03 loaded cargo loop, ramps/lift interlocks and surface following. Existing 451 transaction and 453 walking evidence reused. No personal saves or GPU.','Only repaired lower lining and two nose doors: rerun original gear-contact failure at 401 positions. Reuse previous UV/walk/cargo checks outside changed scope.')
(HERE/'repair_verify.py').write_text(s,encoding='utf8',newline='\n')
print(dict(repairedParts=list(parts),linerTriangles=len(tri)//3,scope='Only E454-01/02'))
