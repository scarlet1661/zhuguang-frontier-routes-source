"""Ship-local seating over the accepted C03 composition; frozen inputs stay read-only."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Vessel461'
SRC=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p5-window-liner'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow.plan import create
from Workflow.shared_markdown import insert_before

def build():
    data={p.relative_to(L/'Tools/Vessel460/candidate').as_posix():p.read_text('utf8') for p in (L/'Tools/Vessel460/candidate').rglob('*') if p.is_file()}
    def edit(n,a,b):
        if n not in data:data[n]=(SRC/n).read_text('utf-8-sig')
        assert data[n].count(a)==1,(n,a)
        data[n]=data[n].replace(a,b,1)
    h='Public/WayfarerCharacter.h';c='Private/WayfarerCharacter.cpp'
    edit(h,'    void ResetOrbit();','''    void ResetOrbit();
    // Physical ship frame; no save fields and no changes to K01 defaults.
    void ConfigureVesselSeat(USceneComponent* Root);
    bool HasVesselSeat() const {return VesselSeatRoot.IsValid();}
    FVector VesselSeatAim() const;
    bool InVesselSeatRange() const;''')
    edit(h,'    FVector ReturnPosition;','''    TWeakObjectPtr<USceneComponent> VesselSeatRoot;
    FVector ReturnPosition;''')
    edit(c,'#include "InputCoreTypes.h"','#include "InputCoreTypes.h"\n#include "Components/SceneComponent.h"')
    edit(c,'    if(Seated){SetActorLocation(ReturnPosition,', '''    if(Seated&&HasVesselSeat()){
        const auto Frame=VesselSeatRoot->GetComponentTransform();
        const FVector Target=Frame.TransformPosition(ReturnPosition);
        FCollisionQueryParams Q(SCENE_QUERY_STAT(VesselSeatExit),false,this);
        const auto Shape=FCollisionShape::MakeCapsule(GetCapsuleComponent()->GetScaledCapsuleRadius(),GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
        if(GetWorld()->OverlapBlockingTestByChannel(Target,FQuat::Identity,ECC_Pawn,Shape,Q)){
            if(Runtime&&Runtime->Game)Runtime->Game->Message=TEXT("座椅旁的通道被挡住了。");
            return;
        }
        DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
        SetActorLocation(Target,false,nullptr,ETeleportType::TeleportPhysics);
        GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        GetCharacterMovement()->SetMovementMode(MOVE_Walking);
        if(Controller)Controller->SetControlRotation((Frame.GetRotation()*ReturnRotation.Quaternion()).Rotator());
        Seated=false;ApplyCursor();return;
    }
    if(!Seated&&HasVesselSeat()){
        if(!InVesselSeatRange())return;
        const auto Frame=VesselSeatRoot->GetComponentTransform();
        ReturnPosition=Frame.InverseTransformPosition(GetActorLocation());
        ReturnRotation=(Frame.GetRotation().Inverse()*GetControlRotation().Quaternion()).Rotator();
        Seated=true;GetCharacterMovement()->StopMovementImmediately();GetCharacterMovement()->DisableMovement();
        GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        // Preserve the authored eye, independently of the seat-pan height.
        SetActorRotation(Frame.GetRotation());
        SetActorLocation(Frame.TransformPosition(FVector(842,0,220))-Frame.TransformVectorNoScale(FVector(0,0,76)),false,nullptr,ETeleportType::TeleportPhysics);
        AttachToComponent(VesselSeatRoot.Get(),FAttachmentTransformRules::KeepWorldTransform);
        if(Controller)Controller->SetControlRotation(Frame.GetRotation().Rotator());
        ApplyCursor();return;
    }
    if(Seated){SetActorLocation(ReturnPosition,''')
    data[c]+='''
void AWayfarerCharacter::ConfigureVesselSeat(USceneComponent* Root){VesselSeatRoot=Root;}
FVector AWayfarerCharacter::VesselSeatAim() const
{
    return VesselSeatRoot.IsValid()?VesselSeatRoot->GetComponentTransform().TransformPosition(FVector(830,-30,145)):FVector::ZeroVector;
}
bool AWayfarerCharacter::InVesselSeatRange() const
{
    if(!VesselSeatRoot.IsValid())return false;
    const FVector Feet=VesselSeatRoot->GetComponentTransform().InverseTransformPosition(GetActorLocation()-FVector(0,0,92));
    return FVector::Dist2D(Feet,FVector(830,-72,100))<125&&FMath::Abs(Feet.Z-100)<70;
}
'''
    edit(c,'    FVector Wanted=Center+Direction*Distance;','    if(HasVesselSeat())Center=VesselSeatRoot->GetComponentTransform().TransformPosition(Center);\n    FVector Wanted=Center+Direction*Distance;')
    edit(c,'    const bool Blocked=GetWorld()&&GetWorld()->SweepSingleByChannel(Hit,Center,Wanted,',
         '    if(HasVesselSeat())Query.AddIgnoredActor(VesselSeatRoot->GetOwner());\n    const bool Blocked=GetWorld()&&GetWorld()->SweepSingleByChannel(Hit,Center,Wanted,')
    h='Public/WayfarerGameRuntime.h';c='Private/WayfarerGameRuntime.cpp'
    edit(h,'    void AttachPlayer(AWayfarerCharacter* Character);','''    void AttachPlayer(AWayfarerCharacter* Character);
    void BindVesselPlayerRoot(USceneComponent* Root);
    TWeakObjectPtr<USceneComponent> VesselPlayerRoot;''')
    edit(c,'    Player=Character;Player->Runtime=this;','    Player=Character;Player->Runtime=this;Player->ConfigureVesselSeat(VesselPlayerRoot.Get());')
    data[c]+='''
void AWayfarerGameRuntime::BindVesselPlayerRoot(USceneComponent* Root)
{
    VesselPlayerRoot=Root;
    if(Player)Player->ConfigureVesselSeat(Root);
}
'''
    c='Private/WayfarerInteraction.cpp'
    edit(c,'    if(Cabin&&Cabin->ScreenSurface(Id,Point,Normal))return true;','''    if(Player&&Player->HasVesselSeat()){
        if(Id==TEXT("seat")){Point=Player->VesselSeatAim();return true;}
        // C03 has no bound wall terminals yet. Never expose ghost K01 stations.
        return false;
    }
    if(Cabin&&Cabin->ScreenSurface(Id,Point,Normal))return true;''')
    edit(c,'    for(const auto& Station:FWayfarerGameplay::Stations())','''    if(Player->HasVesselSeat()){
        if(Player->InVesselSeatRange())Consider(TEXT("seat"));
        if(WFCatalog::IsSurface(Game->Flight.State.Dock))Consider(TEXT("surface_service"));
        if(Game->Flight.State.Dock==TEXT("outer_hub")){Consider(TEXT("station_trade"));Consider(TEXT("station_supply"));}
        return Selected;
    }
    for(const auto& Station:FWayfarerGameplay::Stations())''')
    rows=[]
    for n,s in data.items():
        p=T/'candidate'/n;p.parent.mkdir(parents=True,exist_ok=True);b=s.encode()
        if not p.exists() or p.read_bytes()!=b:p.write_bytes(b)
        rows.append(dict(path=n,sha256=sha(p)))
    scene=read(L/'Automation/Evidence/Vessel460/scene.json')
    for r in scene['meshes']:
        if r['id']=='SM_C03_Interior':r['path']='/Game/Wayfarer/Inspection461/C03Liner/SM_C03_Interior'
    write(E/'scene.json',scene)
    write(E/'candidate.json',dict(task='MAIN461',changes=rows,installed=False,scope='Actual player and runtime E interaction in the assembled native cabin. Does not yet select/build the full C03 client actor at startup.'))
    write(E/'test-plan.json',create([p.relative_to(L).as_posix() for p in T.rglob('*') if p.is_file()],task='MAIN461',test_only=True,scope_review='One changed liner import. Existing actual AWayfarerCharacter boarding, reach/aim, seat, blocked exit, return/view, pause. Reuse old routes/assets/transaction tests; no full core, GPU or personal save access.'))

if __name__=='__main__':build()
