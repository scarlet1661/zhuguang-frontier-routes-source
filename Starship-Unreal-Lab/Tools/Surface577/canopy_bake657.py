"""Bake only the station, including its installed signs. Read six linear HDR faces once."""
import sys
from pathlib import Path
import canopy_local657 as trial
from canopy_local657 import L, normal, read, ref, write, probe, seed, flight_audit

out=trial.out/'station'
hdr=out/'hdr'


def identity():
    return dict(basis=trial.identity(),stationDriver=ref(Path(__file__)),materials=ref(trial.out/'bundle/files.json'))


def edit(name, raw):
    code=trial.edit(name,raw)
    if name=='WayfarerPackageAudit.cpp':
        return code
    code=code.decode()
    start=code.index('    for(TActorIterator<AActor>',code.index('UpdateResourceImmediate(true);'))
    end=code.index('    const FVector Origin',start)
    code=code[:start]+'''    Probe->PrimitiveRenderMode=ESceneCapturePrimitiveRenderMode::PRM_UseShowOnlyList;
    int StaticParts=0,HavenSigns=0;
    for(TActorIterator<AActor> It(R.GetWorld());It;++It){
       if(It->ActorHasTag(TEXT("WorldRuntime"))){
          auto* SM=Cast<UStaticMeshComponent>(It->GetRootComponent());
          if(SM&&SM->IsVisible()&&SM->GetStaticMesh()){Probe->ShowOnlyComponent(SM);++StaticParts;}
       }
       if(It->IsA<AWayfarerWorld>()){
          TArray<UPrimitiveComponent*> StationParts;It->GetComponents(StationParts);
          for(auto* Part:StationParts)for(const FName& Tag:Part->ComponentTags){
             if(Tag==FName(TEXT("text_wpart_00567"))||Tag==FName(TEXT("text_wpart_00622"))||
                Tag==FName(TEXT("text_wpart_00624"))||Tag==FName(TEXT("text_wpart_00699"))){
                Probe->ShowOnlyComponent(Part);++HavenSigns;break;
             }
          }
       }
    }
    if(!StaticParts||HavenSigns!=4)return Finish(false,TEXT("station component selection"));
'''+code[end:]
    anchor='       TArray<FColor> Pixels;'
    dump='''       for(int Face=0;Face<6;++Face){
          FReadSurfaceDataFlags LinearFlags(RCM_MinMax,static_cast<ECubeFace>(Face));LinearFlags.SetLinearToGamma(false);
          TArray<FFloat16Color> HDRPixels;
          if(!Resource->ReadFloat16Pixels(HDRPixels,LinearFlags)||HDRPixels.Num()!=512*512)return Finish(false,TEXT("HDR read"));
          const FString File=FPaths::Combine(TEXT("HDR_OUTPUT"),FString::Printf(TEXT("face-%d.rgba16f"),Face));
          if(IFileManager::Get().FileExists(*File)||!FFileHelper::SaveArrayToFile(
                TArrayView64<const uint8>(reinterpret_cast<const uint8*>(HDRPixels.GetData()),int64(HDRPixels.Num())*sizeof(FFloat16Color)),*File))return Finish(false,TEXT("HDR write"));
       }
'''
    assert code.count(anchor)==1
    return code.replace(anchor,dump.replace('HDR_OUTPUT',hdr.resolve().as_posix())+anchor).encode()


if __name__=='__main__':
    trial.observe_stop_request()
    cmd=sys.argv[1]
    if cmd=='build':
        hdr.mkdir(parents=True,exist_ok=True)
        write(out/'inputs.json',identity())
        flight_audit.OUT=out/'build'
        flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerConsole603Audit.inl','WayfarerPackageAudit.cpp'},edit_source=edit,marker=trial.marker)
    elif cmd=='capture':
        trial.check_cook()
        assert not list(hdr.glob('face-*'))
        probe.capture(out,normal,identity,trial.validate,'MAIN657 station bake',bundle=trial.out/'bundle',seed=seed,height=1080)
        assert all((hdr/f'face-{i}.rgba16f').stat().st_size==512*512*8 for i in range(6))
    else:
        raise ValueError(cmd)
