"""Fixed MAIN-152 additive staging of the 17 independently accepted gameplay icons."""
from pathlib import Path
import hashlib,json,shutil
LAB=Path(__file__).resolve().parents[1]
ROOT=LAB.parent
E=LAB/'Automation/Evidence'
READ=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
SHA=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
review=READ(E/'GameplayArtRecheck-20261025/review.json')
assert review['verdict']=='resource-repair-accepted-not-installed'
for receipt in ['GameplayArtReview-20261025/technical-review.json','GameplayArtRecheck-20261025/technical-review.json']:
    item=READ(E/receipt)
    for name,h in item.get('sourceHashes',item.get('sourceFileHashes')).items():assert SHA(ROOT/name)==h,name
mapping=READ(E/'GameplayArtRecheck-20261025/effective-mapping.json')['entries']
assert len(mapping)==17 and len({e['key'] for e in mapping})==17
srcroot=ROOT/'Starship-Interior/artifacts/gameplay-art-b0/staging'
dest=LAB/'SourceData/GameplayIcons152'
assert not dest.exists(),'Never overwrite a prior staging installation'
plan=[]
for e in mapping:
    source=(srcroot/e['files']['64']).resolve()
    assert source.is_relative_to(srcroot.resolve()) and SHA(source)==e['sha256']['64']
    name=e['key'].replace('.','_');assert name.isidentifier()
    plan.append(dict(key=e['key'],name=name,source=str(source),sha256=SHA(source),tint=e['tint'],fallback=e['textFallback']))
dest.mkdir()
for e in plan:shutil.copy2(e['source'],dest/(e['name']+'.png'))
manifest={'task':'MAIN-152','reviewManifest':review['manifestSha256'],'logicalSize':24,'sourcePixels':64,'icons':plan,'artModified':False}
(dest/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
header=['// MAIN-152: frozen reviewed semantics, no save or economy identity changes.','#pragma once','struct FWayfarerGameplayIconSpec { const TCHAR* Key; const TCHAR* Name; const TCHAR* Tint; };','inline const TArray<FWayfarerGameplayIconSpec>& WayfarerGameplayIconSpecs(){',' static const TArray<FWayfarerGameplayIconSpec> Specs={']
for e in plan:header.append('  {TEXT("%s"),TEXT("%s"),TEXT("%s")},'%(e['key'],e['name'],e['tint']['normal']))
header+=[' };return Specs;','}']
p=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerGameplayIconSpecs.h'
assert not p.exists();p.write_text('\n'.join(header)+'\n',encoding='utf-8')
print(json.dumps({'staged':len(plan),'manifestSha256':SHA(dest/'manifest.json')}))
