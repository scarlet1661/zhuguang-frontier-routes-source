"""Fixed MAIN271, reuse accepted two-station assets in the existing CPU host."""
from pathlib import Path
import json, hashlib, shutil
LAB=Path(__file__).resolve().parents[1]
E=LAB/'Automation/Evidence/World269-20261031'
KIT=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-02-near-stations-v1/staging-p1'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def guard():assert {p.relative_to(KIT).as_posix():sha(p) for p in KIT.rglob('*') if p.is_file()}==read(E/'package-before.json')
def once(t,a,b):
    assert t.count(a)==1,a
    return t.replace(a,b)
def setup(host,ev):
    guard();review=read(E/'review.json');assert review['nativeImportedAndVerified']
    native=Path(review['native']['readyAssetHost'])
    copied={}
    for rel,h in read(E/'ready-assets.json').items():
        rel=rel.replace('\\','/')
        if not rel.startswith('Content/World269Ready/') or not rel.endswith('.uasset'):continue
        assert sha(native/rel)==h
        dst=host/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(native/rel,dst)
        assert sha(dst)==h;copied[rel]=h
    assert sum(p.startswith('Content/World269Ready/Meshes/') for p in copied)==38,'Missing accepted station meshes'
    (ev/'copied-ready-assets.json').write_text(json.dumps(copied,indent=2),'utf-8')
    plan=read(KIT/'data/assembly.json');plan['collisions']={s:read(KIT/f'data/collision_{s}.json')['proposals'] for s in ('meadow','relay')}
    (host/'SourceData/world271-plan.json').write_text(json.dumps(plan,ensure_ascii=False),'utf-8')
    for name in ('cargo-unity-oracle.json','runtime-cargo-bindings.json'):shutil.copy2(LAB/'SourceData'/name,host/'SourceData'/name)
    src=host/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
    base=LAB/'Tools/World269/WayfarerWorld269AuditCommandlet.cpp'
    t=base.read_text('utf-8-sig').replace('269','271')
    t=once(t,'#include "WayfarerWorld.h"','#include "WayfarerWorld.h"\n#include "WayfarerNearStations.h"\n#include "UObject/SavePackage.h"\n#include "Misc/PackageName.h"\n#include "Native271.inc"')
    t=once(t,'    TGuardValue<bool> StandaloneClient', '    if(FParse::Param(FCommandLine::Get(),TEXT("Prepare271")))return Prepare271(Plan);\n    TGuardValue<bool> StandaloneClient')
    start=t.index('    // Independent contact actors')
    end=t.index('    auto NewOverlap=',start)
    inject=(LAB/'Tools/World271/Lifecycle271.inc').read_text('utf-8-sig')
    t=t[:start]+inject+'\n'+t[end:]
    t=once(t,'#include "WayfarerNearStations.h"','#include "WayfarerNearStations.h"\n#include "WayfarerGameRuntime.h"\n#include "WayfarerPackageAudit.h"')
    t=once(t,'    auto R=Make({{"task","MAIN271"}',(LAB/'Tools/World271/Runtime271.inc').read_text('utf-8-sig')+'\n    auto R=Make({{"task","MAIN271"}')
    for name,content in [('WayfarerWorld271AuditCommandlet.cpp',t),('WayfarerWorld271AuditCommandlet.h',(base.with_suffix('.h')).read_text('utf-8-sig').replace('269','271'))]:
        if (src/name).exists():shutil.copy2(src/name,ev/('previous-'+name))
        (src/name).write_text(content,'utf-8')
    shutil.copy2(LAB/'Tools/World271/Native271.inc',src/'Native271.inc')
    cs=src.parent/'WayfarerRuntime.Build.cs';old='if (Target.bBuildEditor) PrivateDependencyModuleNames.Add("UnrealEd");'
    cs.write_text(once(cs.read_text('utf-8-sig'),old,'if (Target.bBuildEditor) PrivateDependencyModuleNames.AddRange(new[]{"UnrealEd","AssetTools","TargetPlatform"});'),'utf-8')
    (host/'world271-marker.json').write_text(json.dumps(dict(task='MAIN271',manifest=sha(KIT/'SHA256SUMS.txt'))),'utf-8')
