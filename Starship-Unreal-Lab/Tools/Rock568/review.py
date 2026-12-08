"""Prepare native import only from SHA-checked MAIN568 UV-only candidates."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Rock568'
A=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1'
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
 cpu=read(E/'candidate-cpu.json');assert cpu['passed'];F='/Game/World428/Finish568'
 c=read(L/'Docs/ArtContracts/ART-WORLD-13-belt-mine-rocks-main568.json')
 rock=read(A/'candidate-rocks-p0/binding.json');deck=read(A/'candidate-decks-p0/binding.json')
 materials={};textures=[];deps=[];parts=[];expected={}
 for param,suffix in [('BaseColor','BC'),('Normal','N'),('ORM','ORM')]:
  p=A/f'candidate-rocks-p0/textures/T_W13_BeltRock_{suffix}.png'
  with Image.open(p) as im:
   assert im.size==(2048,2048) and im.mode in ('RGB','RGBA')
   if param=='ORM':assert np.asarray(im)[:,:,2].max()==0
  textures.append(dict(path=str(p),sha256=sha(p),name=p.stem,param=param))
 for name,item in rock['materialInstances'].items():
  materials[name]=dict(path=item['path'],parent=item['parent'],textures={k:F+'/Textures/'+Path(v).stem for k,v in item['textures'].items()},
   tint=item['tint'],scalars={k:v for k,v in item['scalars'].items() if k!='Tint (linear)'})
 item=deck['materialInstance'];tex={}
 for k,v in item['textures'].items():
  if isinstance(v,dict):
   src=L.parent/v['sourcePng']['path'];assert sha(src)==v['sourcePng']['sha256'];tex[k]=v['asset'];deps.append(v['asset'])
  else:tex[k]=v
 materials['MI_W13_MineDeck']=dict(path=item['path'],parent=item['parent'],textures=tex,tint=item['scalars']['Tint (linear)'],
  scalars={k:v for k,v in item['scalars'].items() if k!='Tint (linear)'})
 for p in cpu['packages']:
  assert sha(Path(p['package'])/'SHA256SUMS.txt')==p['SHA256SUMS']
  for row in p['meshes']:
   assert sha(Path(row['report']))==row['sha256'];r=read(Path(row['report']));name=row['mesh'];old=c['scope']['meshes'][name]
   assert sha(Path(r['candidate']))==r['candidateSHA256'] and sha(Path(old['installed']['path']))==old['installed']['sha256']
   ex=r['nativeExpected'];vs=np.asarray(ex['triangles']);expected[name]=ex
   mi='MI_W13_MineDeck' if 'Deck' in name else 'MI_W13_RockLoose' if 'Boulder' in name else 'MI_W13_RockMass'
   parts.append(dict(name=name,source=r['candidate'],sourceSHA=r['candidateSHA256'],candidate=F+'/Meshes/'+name,baseline=old['activeAsset'],
    slots=r['slots'],materials=[F+'/'+mi],triangles=r['triangles'],fullPrecisionUV=True,nativeMin=vs.reshape(-1,3).min(0).tolist(),nativeMax=vs.reshape(-1,3).max(0).tolist()))
 out=E/'main-review.json';assert not out.exists()
 write(out,dict(passed=True,packages=cpu['packages'],textures=textures,materialInstances=materials,sharedDependencies=deps,parts=parts,unrealVerified=False,gpuVerified=False,installed=False))
 write(E/'native-expected.json',expected)
 print('6 UV-only meshes; 3 new textures, 3 private materials; no shared mutation.')
if __name__=='__main__':main()
