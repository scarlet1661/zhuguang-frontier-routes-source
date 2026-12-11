"""Stage the dining chair exclusively on the private interior host."""
import json,hashlib

def stage(here,source,extra,apply):
    lab=here.parents[1]
    cfg=json.loads((lab/'Automation/Evidence/IntegratedDeparture/production-r9/effective-host-inputs.json').read_bytes())
    def edit(file,*edits):
        s=file.read_text(encoding='utf8')
        for old,new in edits:
            assert s.count(old)==1,(old,s.count(old))
            s=s.replace(old,new)
        file.write_text(s,encoding='utf8')
    def get(file):
        key='WayfarerRuntime/Private/'+file+'.cpp'
        if key in extra:return extra[key]
        s=(lab/cfg['sourcePaths'][key]).read_bytes()
        assert hashlib.sha256(s).hexdigest()==cfg['sourceHashes'][key]
        path=source/(file+'.cpp')
        path.write_bytes(s)
        extra[key]=path
        return path
    h=source/'WayfarerCabinPresentation.h'
    mark='    TWeakObjectPtr<UMaterialInstanceDynamic> BerthFabric;'
    edit(h,('#include "WayfarerCabinPresentation.generated.h"','#include "ProceduralMeshComponent.h"\n#include "WayfarerCabinPresentation.generated.h"\nclass AWayfarerCharacter;'),
         (mark,'''    struct FMessCushionVertex { FVector Rest,Offset,Normal,LoadNormal,Tangent,LoadTangent; bool bFlip; };
    TArray<FMessCushionVertex> MessCover;
    TArray<FVector> MessPositions,MessNormals;
    TArray<FProcMeshTangent> MessTangents;
    TWeakObjectPtr<UProceduralMeshComponent> MessDeform;
    TWeakObjectPtr<UStaticMeshComponent> MessRest;
    TWeakObjectPtr<AWayfarerCharacter> MessGuest;
    FVector MessStart=FVector::ZeroVector,MessEye=FVector::ZeroVector;
    FRotator MessFacing=FRotator::ZeroRotator,MessLeaveFacing=FRotator::ZeroRotator;
    float MessLeaveFrom=0.f;
    double MessMaxStep=0.;
    bool MessLeaving=false,MessFixture=false;
    int32 MessAuditFrame=0;
    float MessTravel=0,MessWeight=0,MessLast=0;
    bool BindMessSeat(UStaticMeshComponent*,const FString&);
    bool MessSeatAt(const FVector&,const FVector&,const AActor*) const;
    void ToggleMessSeat(AWayfarerCharacter*);
    void AdvanceMessSeat(float Dt);
'''+mark))
    k=source/'WayfarerKestrelHelm.cpp'
    mark='                const FString PartName=S(D,"name");'
    edit(k,(mark,mark+'''
                if(OriginalSlot==3 && Plan->HasField(TEXT("chairMotion")) && !BindMessSeat(C,S(Plan,"chairMotion"))){
                    Status.MissingAssets.Add(TEXT("chair-motion"));
                    return;
                }'''))
    with k.open('a',encoding='utf8') as f:f.write('\n'+(here/'chair1051.inl').read_text(encoding='utf8')+'\n')
    mark='    if(!FabricFixture && !Game.Paused)'
    edit(apply,(mark,'    if(!MessFixture && !Game.Paused)AdvanceMessSeat(Delta);\n'+mark))
    mark='        if(Cabin->WarmerAt'
    edit(get('WayfarerInteraction'),(mark,'''        if(Cabin->MessGuest.IsValid())return TEXT("mess_rise");
        if(Cabin->MessSeatAt(Eye,Forward,Player))return TEXT("mess_sit");
'''+mark))
    mark='if(Id==TEXT("interior"))Player->SetExternal(false);'
    edit(source/'WayfarerGameRuntime.cpp',(mark,'''if(Cabin&&(Id==TEXT("mess_sit")||Id==TEXT("mess_rise")))Cabin->ToggleMessSeat(Player);else '''+mark),
         ('    if(Command==TEXT("practice:start"))','''    if(Cabin&&Cabin->MessGuest.IsValid()&&(Command==TEXT("external")||Command==TEXT("travel")||Command==TEXT("practice:start")))return;
    if(Command==TEXT("practice:start"))'''))
    mark='        if(Id==TEXT("mess_warmer"))return FString();'
    edit(source/'WayfarerClientHUD.cpp',(mark,'''        if(Id==TEXT("mess_sit"))return TEXT("E 坐到餐桌旁");
        if(Id==TEXT("mess_rise"))return TEXT("E 起身");
'''+mark))
    mark='    if(External||Seated){UpdateOrbit(Dt);return;}'
    edit(get('WayfarerCharacter'),('#include "WayfarerCharacter.h"','#include "WayfarerCharacter.h"\n#include "WayfarerCabinPresentation.h"'),
        (mark,mark+'\n    if(Runtime&&Runtime->Cabin&&Runtime->Cabin->MessGuest.IsValid())return;'),
        ('if(!Menu&&!External&&!Seated)Jump();','if(!Menu&&!External&&!Seated&&!(Runtime&&Runtime->Cabin&&Runtime->Cabin->MessGuest.IsValid()))Jump();'),
        ('bool AWayfarerCharacter::RouteWorkbenchKey(FKey Key)\n{','bool AWayfarerCharacter::RouteWorkbenchKey(FKey Key)\n{\n    if(Runtime&&Runtime->Cabin&&Runtime->Cabin->MessGuest.IsValid())return true;'))
    mark='    const FVector E=Vec(Eye),T=Vec(Target);'
    leaf='        Samples.Add(V(SampleObj).Data);'
    edit(source/'HelmInstallAudit.inl',(mark,mark.replace('const ','')+'\n'+(here/'chair_audit1051.inl').read_text(encoding='utf8')),
         (leaf,'''        if(R.Cabin->MessFixture){
            SampleObj->SetNumberField(TEXT("chairTick"),R.Cabin->MessAuditFrame);
            SampleObj->SetNumberField(TEXT("maxStepDeg"),R.Cabin->MessMaxStep);
            SampleObj->SetNumberField(TEXT("weight"),R.Cabin->MessWeight);
            SampleObj->SetNumberField(TEXT("travel"),R.Cabin->MessTravel);
            SampleObj->SetBoolField(TEXT("guest"),R.Cabin->MessGuest.IsValid());
            SampleObj->SetStringField(TEXT("guestEye"),R.Cabin->MessEye.ToString());
            SampleObj->SetBoolField(TEXT("dynamicVisible"),R.Cabin->MessDeform->IsVisible());
            SampleObj->SetBoolField(TEXT("staticVisible"),R.Cabin->MessRest->IsVisible());
            float Depth=0.f;
            if(R.Cabin->MessDeform->IsVisible()){
                const auto* Proc=R.Cabin->MessDeform->GetProcMeshSection(0);
                if(!Proc||Proc->ProcVertexBuffer.Num()!=9127)return Finish(false);
                for(int32 J=0;J<9127;++J)Depth=FMath::Max(Depth,float(R.Cabin->MessCover[J].Rest.Z-Proc->ProcVertexBuffer[J].Position.Z));
            }
            SampleObj->SetNumberField(TEXT("cushionCm"),Depth);
        }
'''+leaf),
        ('        const bool Stood=!Pilot.Seated;','''        if(R.Cabin->MessFixture)Pilot.SetActorLocation(FVector(590,0,92),false,nullptr,ETeleportType::TeleportPhysics);
        const bool Stood=!Pilot.Seated;'''))
