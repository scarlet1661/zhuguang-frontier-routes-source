"""Run the split drum in the ordinary travel scene of an isolated Shipping build."""
import subprocess
import sys
from pathlib import Path

if __name__ == '__main__' and sys.argv[1:] == ['build']:
    # Capture and build load different legacy modules named shipping.
    from beacon_distance671 import build, lab
    sys.path.insert(0, str(lab/'Tools'))
    from Build516 import benchmark
    from Workflow.resource_budget import reserve
    dest = lab/'Automation/Evidence/Feeder711/uv/split/client-r2'
    inputs = {f'WayfarerRuntime/{p.relative_to(dest/"sources").as_posix()}': p
              for p in (dest/'sources').rglob('*') if p.is_file()}
    assert len(inputs) == 5
    benchmark.g.guard.require_no_authorization(benchmark.g.guard.processes(),dest/'authorization.json',0)
    with reserve('build'):
        build(dest,701,isolated_sources=inputs)
    raise SystemExit

from candidate_review import game,observe_stop_request
from feeder711_rotor import root

out=root/'client-r2'
content=root/'client'
evidence=game.lab/'Automation/Evidence'
pytools=game.lab/'Tools'
source=game.lab/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'


def cook():
    stock=game.read(evidence/'YardBoom701/normal-r2/packaged-world/review.json')['actual']
    assert game.digest(Path(stock['path']))==stock['sha256']
    table=game.read(Path(stock['path']))
    meshes=[]
    for part in ('fixed-fit','drum'):
        spec=game.read(root/part/'input.json'); actual=game.read(root/part/'reopen.json')
        path=spec['asset']
        assert actual==game.read(root/part/'create.json') and spec['counts']==actual['counts']
        assert game.digest(Path(spec['obj']['path']))==actual['objSHA'] and not actual['collisionTriangles']
        meshes.append(path)
        origin=spec['placementCm']
        bounds=[[a+b for a,b in zip(v,origin)] for v in actual['boundsCm']]
        table['pieces'].append(dict(id='belt_mine/feeder711/'+part,asset=path,site='belt_mine',scale=1,
            forcedLod=1,xAxisUe=[0,-1,0],yAxisUe=[1,0,0],zAxisUe=[0,0,1],boundsUeCm=bounds,locationUeCm=origin))
        table['instances']+=1
    game.write(content/'asset.json',dict(asset=meshes[0]))
    game.bundle(content,Path(meshes[0][6:]),'Feeder711RotorCook',assembly=table,extra_assets=meshes[1:])


def staged_sources():
    spec=game.read(root/'tooth-clearance.json')
    axis=', '.join(str(x) for x in spec['axis'])
    assert spec['angularSpeed']==180
    changes={}
    def edit(file,old,new):
        content=changes.get(file) or (source/file).read_text('utf8')
        assert content.count(old)==1,(file,old)
        changes[file]=content.replace(old,new)
    world='Private/WayfarerOuterArt.cpp'
    edit(world,'P.VisualOnly=PadSupport||','''const bool FeederPart=P.Site==TEXT("belt_mine") && P.Lod==1 &&
            ((P.Id==TEXT("belt_mine/feeder711/drum") && Path==TEXT("/Game/World428/Feeder711/Split/SM_Feeder_drum")) ||
             (P.Id==TEXT("belt_mine/feeder711/fixed-fit") && Path==TEXT("/Game/World428/Feeder711/Split/SM_Feeder_fixed_fit")));
        P.VisualOnly=FeederPart||PadSupport||''')
    edit(world,'auto Near=NearBeacons.FindRef(P.Id);','if(P.Id==TEXT("belt_mine/feeder711/drum"))MineFeederDrum=C;\n        auto Near=NearBeacons.FindRef(P.Id);')
    header='Public/WayfarerWorld.h'
    edit(header,'bool OuterArtFromRelease=false;','TWeakObjectPtr<UStaticMeshComponent> MineFeederDrum;\n    bool OuterArtFromRelease=false;')
    edit(header,'    void Advance(float Delta','    void AdvanceMineFeeder(float Delta);\n    void Advance(float Delta')
    anchor='void AWayfarerWorld::Advance(float Delta'
    edit('Private/WayfarerWorld.cpp',anchor,f'''void AWayfarerWorld::AdvanceMineFeeder(float Delta)
{{
    if(auto* Drum=MineFeederDrum.Get(); Drum && Drum->IsVisible() && !Drum->bHiddenInGame && Delta>0)
        Drum->AddLocalRotation(FQuat(FVector({axis}),UE_DOUBLE_PI*Delta));
}}
{anchor}''')
    anchor='Stations->Advance(Delta,Game->Flight.State.Dock,&Feet,Cargo->Model.Busy());'
    edit('Private/WayfarerGameRuntime.cpp',anchor,anchor+'Stations->AdvanceMineFeeder(Delta);')
    audit='Private/WayfarerCavern613Audit.inl'
    edit(audit,'if(Settle==0){\n        R.Simulate','''static double RotorSeconds=0;
    // Uniform simulation-time sampling while the synchronous GPU readback runs.
    if(Frame==3 && Settle>0){constexpr float Step=1.f/30.f;R.Simulate(Step);RotorSeconds+=Step;}
    if(Settle==0){
        R.Simulate''')
    edit(audit,'if(!WaitingImage){\n        const TCHAR* Names','''static int RotorSample=0;
    if(Frame==3 && WaitingImage && IFileManager::Get().FileSize(*ShotPath)>1024){
        if(++RotorSample>=32)return End(true,TEXT("berth rotor recorded"));
        WaitingImage=false;
    }
    if(!WaitingImage){
        const TCHAR* Names''')
    edit(audit,'List LampDistances;', '''if(Frame==3)File=FString::Printf(TEXT("rotor-%03d.png"),RotorSample);
        List LampDistances;''')
    edit(audit,'ShotPath=Directory/File;FScreenshotRequest', '''if(Frame==3){
            TArray<UStaticMeshComponent*> Meshes;R.Stations->GetComponents(Meshes);
            auto FindPart=[&](FName Tag)->UStaticMeshComponent*{
                for(auto* C:Meshes)if(C->ComponentHasTag(Tag))return C;
                return nullptr;
            };
            auto* D=FindPart(TEXT("belt_mine/feeder711/drum"));
            auto* F=FindPart(TEXT("belt_mine/feeder711/fixed-fit"));
            if(!D || !F || D->GetAttachParent()!=Site || F->GetAttachParent()!=Site ||
               !D->IsVisible() || D->bHiddenInGame || !F->IsVisible() || F->bHiddenInGame ||
               D->GetCollisionEnabled()!=ECollisionEnabled::NoCollision || F->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)
                return End(false,TEXT("feeder display inactive or wrongly parented"));
            auto Obj=Images.Last()->AsObject();
            Obj->SetStringField(TEXT("drumPivot"),D->GetRelativeLocation().ToString());
            Obj->SetStringField(TEXT("drumTip"),D->GetRelativeTransform().TransformPosition(FVector(0,0,250)).ToString());
            Obj->SetStringField(TEXT("fixed"),F->GetRelativeTransform().ToString());
            Obj->SetNumberField(TEXT("rotorSeconds"),RotorSeconds);
            Obj->SetNumberField(TEXT("dt"),Dt);Obj->SetNumberField(TEXT("tick"),double(GFrameCounter));
        }
        ShotPath=Directory/File;FScreenshotRequest''')
    destinations={}
    for rel,content in changes.items():
        dest=out/'sources'/rel;dest.parent.mkdir(exist_ok=True,parents=True)
        dest.write_bytes(content.encode('utf8'))
        destinations['WayfarerRuntime/'+rel]=dest
    return destinations


def run():
    observe_stop_request();out.mkdir(parents=True,exist_ok=True)
    if not (content/'bundle/files.json').exists():cook()
    if not (out/'build.json').exists():
        staged=staged_sources()
        subprocess.run([sys.executable,__file__,'build'],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
        info=game.read(out/'build.json')
        assert all(info['sourceHashes'][name]==game.digest(p) for name,p in staged.items())
        info.update(testOnly=True,ordinarySources=False,desktopEligible=False)
        game.write(out/'build.json',info)
    info=game.read(out/'build.json');exe=out/info['binary']
    assert info['hostRestored'] and info['testOnly'] and game.digest(exe)==info['sha256']
    for h in (720,1080):
        dest=out/str(h)
        if not (dest/'captures.json').exists():
            game.capture('Cavern615',binary=exe,folder=dest,bundle_dir=content/'bundle',height=h,base_version=701)

if __name__=='__main__':run()
