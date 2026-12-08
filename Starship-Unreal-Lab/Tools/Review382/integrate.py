"""Promote only the reviewed adapters; preserve original sources for rollback."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Review382';P=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2),'utf8')
pkg=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-OPT-02-model-detail-v1/candidate-p1'
sys.path.insert(0,str(pkg/'source'));import fbx_raw
a=fbx_raw.model_mesh(OUT/'native/native-roundtrip.fbx','batch_010_part_01838')
b=fbx_raw.model_mesh(LAB/'Automation/Evidence/Review381/native/native-roundtrip.fbx','batch_010_part_01838')
assert len(a['uvs'])==2
for key in ['vertices','polygons']:assert np.array_equal(a[key],b[key]),key
for key in ['uvs','normals']:
 assert a[key].keys()==b[key].keys()
 for k in a[key]:assert np.array_equal(a[key][k],b[key][k]),(key,k)
write(OUT/'native-roundtrip-review.json',dict(passed=True,identicalToAcceptedNativeExport=True,triangles=142,uvChannels=2))
backup=OUT/'source-before';backup.mkdir(exist_ok=True)
def edit(p,fn):
 dest=backup/p.name;assert not dest.exists();dest.write_bytes(p.read_bytes());old=p.read_text('utf-8-sig');new=fn(old);assert new!=old;p.write_text(new,'utf8')
code=(LAB/'Tools/Review380/labels.inl').read_text('utf8')
table=json.loads((LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-002-cargo-labels/staging/data/uv-table.json').read_bytes())['cells']
rows=['{TEXT("'+k+'"),'+','.join(format(float(v),'.10f')+'f' for v in r['uv'])+'}' for k,r in table.items()]
code=code.replace('/* GENERATED_UV_ROWS */',','.join(rows)).replace('WFLabels380','WFCargoLabelPresentation').replace('/Game/Cargo380/','/Game/Wayfarer/Runtime/CargoLabels/').replace('Cargo380Graphic','CargoLabelGraphic').replace('Cargo380Text','CargoLabelText')
code=code.replace('// MAIN380 test-only adapter, injected into the isolated CargoPresentation.cpp.','// GP002 reviewed physical labels. Runtime text is derived from each case; no saved fields.\n// Atlas/UV source: SourceData/CargoLabels163; MAIN382 production integration.')
(P/'WayfarerCargoLabelPresentation.inl').write_text(code,'utf8')
def cargo(s):
 s=s.replace('using namespace WFData;','#include "WayfarerCargoLabelPresentation.inl"\nusing namespace WFData;')
 assert s.count('High=FMath::Max(High,Case.Position.Y+Case.Size.Y);')==1
 s=s.replace('High=FMath::Max(High,Case.Position.Y+Case.Size.Y);','WFCargoLabelPresentation::Add(Case,Parent);High=FMath::Max(High,Case.Position.Y+Case.Size.Y);')
 return s.replace('C.Good+FString::FromInt(C.Units)','C.Good+TEXT(":")+C.ContentGood+TEXT(":")+C.ContentName+FString::FromInt(C.Units)')
edit(P/'WayfarerCargoPresentation.cpp',cargo)
# Fixed ordinary-client phase: same content and gameplay as desktop, independent fixture only.
audit=(LAB/'Tools/Review380/cargo.inl').read_text('utf8')
audit=audit.replace('Terminal372(', 'Assets382(').replace('Phase==108','Phase==110').replace('review380','review382').replace('checks380','checks382').replace('Cargo380Graphic','CargoLabelGraphic').replace('Cargo380Text','CargoLabelText').replace('/Game/Cargo380/','/Game/Wayfarer/Runtime/CargoLabels/').replace('{"testOnly",true}','{"testOnly",false}')
audit=audit.replace('// MAIN380 synthetic cargo in a real Shipping scene; no campaign mutation or installation.','// MAIN382 fixed acceptance of production assets; synthetic observer/cargo layout, no saved mutation.')
audit=audit.replace('static FString Name;','static FString Name;static UStaticMeshComponent* Strut=nullptr;')
needle='ActionsDone=true;return {};'
new='''for(TActorIterator<AActor> It(R.GetWorld());It;++It){TArray<UStaticMeshComponent*> Cs;It->GetComponents(Cs);for(auto* C:Cs)if(C->GetStaticMesh()&&C->GetStaticMesh()->GetPathName()==TEXT("/Game/Wayfarer/Meshes/batch_010_part_01838.batch_010_part_01838"))Strut=C;}
        if(!Need(Strut&&Strut->GetStaticMesh()->GetRenderData()&&Strut->GetStaticMesh()->GetRenderData()->LODResources[0].GetNumTriangles()==142&&Strut->GetStaticMesh()->GetRenderData()->LODResources[0].VertexBuffers.StaticMeshVertexBuffer.GetNumTexCoords()==2&&Strut->GetMaterial(0)->GetName()==TEXT("MI_mat_0202")&&Strut->GetCollisionEnabled()==ECollisionEnabled::NoCollision,TEXT("review382 permanent C-prime 142 triangles two UV original slot collision")))return Result(false);
        ActionsDone=true;return {};'''
assert audit.count(needle)==1;audit=audit.replace(needle,new)
audit=audit.replace('Name=Step==0?TEXT("ore-parts-F12"):Step==1?TEXT("water-food-F12"):TEXT("water-food-side-diagnostic");','const TCHAR* Names[]={TEXT("ore-parts-F12"),TEXT("water-food-F12"),TEXT("struts-seat"),TEXT("struts-left"),TEXT("struts-right"),TEXT("struts-upper")};Name=Names[Step];')
audit=audit.replace('const FVector Local=Step==2?FVector(-200,-30,166):FVector(-200,30,166);','const FVector Local=Step<2?FVector(-200,30,166):FVector(725,0,187);')
audit=audit.replace('FRotator(-2.7261769,-176.0995062,0).Quaternion()','(Step<2?FRotator(-2.7261769,-176.0995062,0):FRotator(Step==5?25:0,Step==3?-25:Step==4?25:0,0)).Quaternion()')
audit=audit.replace('if(Step==2){R.Cargo->Model.Finish(Loaded);','if(Step==5){R.Cargo->Model.Finish(Loaded);')
(P/'WayfarerAssets382Audit.inl').write_text(audit,'utf8')
def dispatch(s):
 s=s.replace('#include "Engine/Engine.h"','#include "Engine/Engine.h"\n#include "StaticMeshResources.h"')
 s=s.replace('#include "WayfarerTerminal372Audit.inl"','#include "WayfarerTerminal372Audit.inl"\n#include "WayfarerAssets382Audit.inl"')
 s=s.replace('(Phase<48||Phase>109)','(Phase<48||Phase>110)').replace('||Phase==104||Phase==108){','||Phase==104||Phase==108||Phase==110){').replace('if(Phase==104||Phase==108){FString Fixture;','if(Phase==104||Phase==108||Phase==110){FString Fixture;')
 s=s.replace('if(Phase==108||Phase==109){if(auto Result=Terminal372', 'if(Phase==110){if(auto Result=Assets382(R,*Person)){PresentationMetrics=Result;Check(TEXT("production cargo labels and C-prime"),B(Result,"passed"));Finish(R);}return;}\n    if(Phase==108||Phase==109){if(auto Result=Terminal372')
 return s
edit(P/'WayfarerPackageAudit.cpp',dispatch)
def release(s):
 needle='    originals={f:f.read_bytes() if f.exists() else None for f in changes}'
 assert s.count(needle)==1
 block='''    if version>=382:
        assets=read(E/'Review382/asset-install.json')
        assert assets['installed']
        changes[config]+=b'\\n[/Script/UnrealEd.ProjectPackagingSettings]\\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Runtime/CargoLabels")\\n'
        for name,digest in assets['files'].items():
            assert sha(LAB/name)==digest
            changes[HOST/name]=(LAB/name).read_bytes()
'''
 return s.replace(needle,block+needle)
edit(LAB/'Tools/UI298/release.py',release)
write(OUT/'source-integration.json',{'changed':{p.name:sha(P/p.name) if (P/p.name).exists() else sha(LAB/'Tools/UI298'/p.name) for p in backup.iterdir()},'originals':{p.name:sha(p) for p in backup.iterdir()},'new':['WayfarerCargoLabelPresentation.inl','WayfarerAssets382Audit.inl'],'personalSaveAccessed':False})
print('Accepted native export matches; runtime labels and fixed ordinary acceptance integrated')
