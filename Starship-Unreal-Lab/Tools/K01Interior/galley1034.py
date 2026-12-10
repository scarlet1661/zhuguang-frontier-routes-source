"""Private kitchen rebuild. Preserve the unmodified R34 and H07 input sets."""
from pathlib import Path
import hashlib,json

def stage(here,source,extra,key):
    lab=here.parents[1]
    def patch(p,*pairs):
        s=p.read_text(encoding='utf8')
        for k,v in pairs:
            assert s.count(k)==1,k
            s=s.replace(k,v)
        p.write_text(s,encoding='utf8')
    cfg=json.loads((lab/'Automation/Evidence/IntegratedDeparture/production-r9/effective-host-inputs.json').read_bytes())
    def derived(name):
        k="WayfarerRuntime/Private/"+name+".cpp"
        data=(lab/cfg['sourcePaths'][k]).read_bytes()
        assert hashlib.sha256(data).hexdigest()==cfg['sourceHashes'][k]
        p=source/(name+'.cpp')
        p.write_bytes(data)
        extra[k]=p
        return p
    patch(source/'WayfarerCabinPresentation.h',
        ('FGalleyDoor GalleyDoors[3];','FGalleyDoor GalleyDoors[6];'),
        ('    void ToggleGalleyDoor',"""    bool InspectGalley(int32 Index,float Fraction);
    float InspectAngle(int J)const{return GalleyDoors[J].Angle;}
    bool GalleyHold=false;
    int32 TurnGalleyDial(const FVector& Eye,const FVector& Direction,int32 Step);
    TWeakObjectPtr<UStaticMeshComponent> GalleyDials[2];
    int32 GalleyPosition[2]={0,0};
    void ToggleGalleyDoor"""))
    b=derived('WayfarerBunkPresentation')
    patch(b,('FVector::ZeroVector}\n};\nint GalleyIndex',"""FVector::ZeroVector},
    {TEXT("galley_sink"),TEXT("part_00169"),{-66.3,-196.95,21},-FVector::UpVector,88.f,
     {-29.3,-198.45,54.5},{36.95,1.27,33.49},{3.3,-195.55,63},{1.28,2.25,10.1}},
    {TEXT("galley_upper_left"),TEXT("part_00176"),{-139.65,-211.65,164.8},-FVector::UpVector,86.f,
     {-102.65,-213.22,186.55},{36.97,1.3,21.55},{-72.5,-210.5,183},{1.2,1.7,7.3}},
    {TEXT("galley_upper_right"),TEXT("part_00174"),{9.65,-211.65,164.8},FVector::UpVector,86.f,
     {-27.35,-213.22,186.55},{36.97,1.3,21.55},{-57.5,-210.5,183},{1.2,1.7,7.3}}
};
int GalleyIndex"""),
        ('        auto& D=GalleyDoors[I];\n        const auto& S=GalleySpec[I];\n        if(I==2',"""        if(I>=3)continue; // Only mount new interactive boxes after a valid module set.
        auto& D=GalleyDoors[I];
        const auto& S=GalleySpec[I];
        if(I==2"""),
        ('    MountWarmer();','    MountWarmer();'))
    # Run the original box constructor again only for the three new leaves, after the asset checks.
    s=b.read_text(encoding='utf8')
    code=s[s.index('        auto* H=NewObject<USceneComponent>',s.index('void AWayfarerCabinPresentation::MountGalleyDoors')):s.index('    // Recessed at the clear front edge')]
    code=code.replace('        Meshes[I]->SetMobility(EComponentMobility::Movable);','').replace('        Meshes[I]->AttachToComponent(H,FAttachmentTransformRules::KeepWorldTransform);','')
    s+="""
void AWayfarerCabinPresentation::MountNewCupboards(){
    for(int I=3;I<6;++I){
        const auto& S=GalleySpec[I];
        auto& D=GalleyDoors[I];
        if(D.Hinge.IsValid())continue;
"""+code+"}\n"+(here/'galley_controls.inl').read_text(encoding='utf8')
    b.write_text(s,encoding='utf8')
    patch(source/'WayfarerCabinPresentation.h',('    void MountGalleyDoors();','    void MountGalleyDoors();\n    void MountNewCupboards();'))
    patch(derived('WayfarerGameRuntime'),('Id==TEXT("galley_cabinet")','Id==TEXT("galley_cabinet")||Id==TEXT("galley_sink")||Id==TEXT("galley_upper_left")||Id==TEXT("galley_upper_right")'))
    patch(derived('WayfarerClientHUD'),('Id==TEXT("galley_cabinet") && Runtime->Cabin','(Id==TEXT("galley_cabinet")||Id==TEXT("galley_sink")||Id==TEXT("galley_upper_left")||Id==TEXT("galley_upper_right")) && Runtime->Cabin'))
    patch(extra[key],('    AdvanceGalleyDoors(Game.Paused ? 0.f : Delta);','    if(!GalleyHold)AdvanceGalleyDoors(Game.Paused ? 0.f : Delta);'),
         ('                AdjustMessWheel(Xf.InverseTransformPosition(Eye),Xf.InverseTransformVectorNoScale(Aim.Vector()),Step);',"""                const FVector P=Xf.InverseTransformPosition(Eye),GalleyRay=Xf.InverseTransformVectorNoScale(Aim.Vector());
                if(TurnGalleyDial(P,GalleyRay,Step)<0)AdjustMessWheel(P,GalleyRay,Step);"""))
    patch(source/'WayfarerKestrelHelm.cpp',
      ('        auto* Rack=NewObject<USceneComponent>(this,FName(*(TEXT("KestrelInterior_")',"""        if(Status.Id.StartsWith(TEXT("H08")))MountNewCupboards();
        auto* Rack=NewObject<USceneComponent>(this,FName(*(TEXT("KestrelInterior_")"""),
      ('                if(S(D,"name")==TEXT("WheelPage"))',"""                const FString PartName=S(D,"name");
                if(PartName==TEXT("Mode dial"))GalleyDials[0]=C;
                if(PartName==TEXT("Heat dial"))GalleyDials[1]=C;
                const int32 LeafIndex=IFromGalleyModule(PartName);
                if(LeafIndex>=0){
                    auto* ParentPivot=GalleyDoors[LeafIndex].Hinge.Get();
                    if(!ParentPivot || !C->AttachToComponent(ParentPivot,FAttachmentTransformRules::KeepWorldTransform))return;
                }
                if(S(D,"name")==TEXT("WheelPage"))"""),
      ('struct FAirlockLeafBinding {',"""int32 IFromGalleyModule(const FString& Key){
    if(Key==TEXT("Oven leaf"))return 1;
    if(Key==TEXT("Cold leaf"))return 0;
    if(Key==TEXT("Locker leaf"))return 3;
    if(Key==TEXT("High left"))return 4;
    if(Key==TEXT("High right"))return 5;
    return -1;
}
struct FAirlockLeafBinding {"""))
    patch(source/'HelmInstallAudit.inl',
        ('    if(WarmFrames==0 && !R.FixtureDirectory.IsEmpty() && D->HasField(TEXT("wheelStep"))){',"""    if(WarmFrames==0 && !R.FixtureDirectory.IsEmpty() && D->HasField(TEXT("kitchen"))){
        const auto Poses=A(D,"kitchen");
        if(Poses.Num()!=6)return Finish(false);
        for(int j=0;j<6;++j)
            if(!Check(TEXT("kitchen leaf pose"),R.Cabin->InspectGalley(j,Poses[j]->AsNumber())))return Finish(false);
        if(D->HasField(TEXT("knobStep")) && !Check(TEXT("kitchen dial"),R.Cabin->TurnGalleyDial(E,(T-E).GetSafeNormal(),I(D,"knobStep"))==I(D,"knobResult")))return Finish(false);
    }
    if(WarmFrames==0 && !R.FixtureDirectory.IsEmpty() && D->HasField(TEXT("wheelStep"))){"""),
        ('auto SampleObj=Make({{"cargoVisibleGroups"', 'auto SampleObj=Make({{"ovenDeg",R.Cabin->InspectAngle(1)},{"coldDeg",R.Cabin->InspectAngle(0)},{"sinkDeg",R.Cabin->InspectAngle(3)},{"upperLDeg",R.Cabin->InspectAngle(4)},{"upperRDeg",R.Cabin->InspectAngle(5)},{"modeIndex",R.Cabin->GalleyPosition[0]},{"heatIndex",R.Cabin->GalleyPosition[1]},{"cargoVisibleGroups"'))
