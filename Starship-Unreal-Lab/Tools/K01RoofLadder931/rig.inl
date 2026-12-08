#include "WayfarerCharacter.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Components/CapsuleComponent.h"
namespace RoofAccess {
FString Key(const TCHAR* Id){return FString(TEXT("Roof931"))+Id;}
FQuat Rot(double D){return FQuat(FVector::ForwardVector,FMath::DegreesToRadians(D));}
double Ease(double T,double A,double B){double u=FMath::Clamp((T-A)/(B-A),0.,1.);return u*u*(3.-2.*u);}
const FVector Foot(365,-474,-161.5),Top(365,-251,328.);
void Install(AWayfarerMechanisms* Ship,TMap<FString,USceneComponent*>& N){
    const TCHAR* Ids[]={TEXT("Pocket"),TEXT("Lid"),TEXT("LidBack"),TEXT("Mounts"),TEXT("Flight0"),TEXT("Flight1"),TEXT("Flight2"),TEXT("Flight3"),
        TEXT("Step0"),TEXT("Step1"),TEXT("Step2"),TEXT("Step3"),TEXT("HandL"),TEXT("HandR"),TEXT("Controller"),TEXT("Spare"),TEXT("Pump")};
    for(int i=0;i<UE_ARRAY_COUNT(Ids);++i){
        const TCHAR* Suffix=i<8?Ids[i]:i<12?TEXT("Step"):i<14?TEXT("Handrail"):i<16?TEXT("Controller"):TEXT("Pump");
        const FString Asset=FString(i<14?TEXT("/Game/K01Roof931/Meshes/SM_K01_Roof"):TEXT("/Game/K01Service930/Meshes/SM_K01_Service"))+Suffix;
        auto* M=LoadObject<UStaticMesh>(nullptr,*Asset);if(!ensure(M))return;
        const FString Id=Key(Ids[i]);auto* C=NewObject<UStaticMeshComponent>(Ship,FName(*Id));
        Ship->AddInstanceComponent(C);C->SetupAttachment(Ship->GetRootComponent());C->SetMobility(EComponentMobility::Movable);
        C->SetStaticMesh(M);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetCanEverAffectNavigation(false);
        if(i>=14){C->SetRelativeScale3D(i==16?FVector(.65):FVector(.72,.8,.77));}
        C->RegisterComponent();N.Add(Id,C);
    }
    for(int i=0;i<4;++i){
        const FString Id=Key(*FString::Printf(TEXT("Standoff%d"),i));
        auto* RailMount=NewObject<UStaticMeshComponent>(Ship,FName(*Id));Ship->AddInstanceComponent(RailMount);
        RailMount->SetupAttachment(Ship->GetRootComponent());RailMount->SetMobility(EComponentMobility::Movable);
        RailMount->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/K01Service930/Meshes/SM_K01_ServiceBarrel.SM_K01_ServiceBarrel")));
        RailMount->SetCollisionEnabled(ECollisionEnabled::NoCollision);RailMount->SetCanEverAffectNavigation(false);
        RailMount->RegisterComponent();N.Add(Id,RailMount);
    }
    auto* C=NewObject<UBoxComponent>(Ship,TEXT("Roof931LandingSurface"));
    Ship->AddInstanceComponent(C);C->SetupAttachment(Ship->GetRootComponent());C->SetBoxExtent(FVector(73,70,2));
    C->SetRelativeLocationAndRotation(FVector(365,-250,323.4),Rot(9.25));
    C->SetCollisionObjectType(ECC_WorldDynamic);C->SetCollisionResponseToAllChannels(ECR_Ignore);C->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
    C->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);C->SetCanEverAffectNavigation(false);
    C->RegisterComponent();N.Add(Key(TEXT("Support")),C);
}
const FVector NodesUp[]={Foot,FVector(365,-461,6),FVector(365,-428,192),FVector(365,-411,270),
                          FVector(365,-395,304),FVector(365,-376,326),FVector(365,-345,330),FVector(365,-307,330),Top};
double RouteLength(){double L=0;for(int i=1;i<UE_ARRAY_COUNT(NodesUp);++i)L+=FVector::Dist(NodesUp[i-1],NodesUp[i]);return L;}
FVector Point(double S){for(int i=1;i<UE_ARRAY_COUNT(NodesUp);++i){double L=FVector::Dist(NodesUp[i-1],NodesUp[i]);if(S<=L)return FMath::Lerp(NodesUp[i-1],NodesUp[i],S/L);S-=L;}return Top;}
}
void AWayfarerMechanisms::RoofPose(double Ladder,double Hatch,double T){
    using namespace RoofAccess;
    if(!Nodes.Contains(RoofAccess::Key(TEXT("Support"))))return;
    auto Put=[&](const TCHAR* Id,FVector P,FQuat Q=FQuat::Identity){Nodes[RoofAccess::Key(Id)]->SetRelativeLocationAndRotation(P,Q);};
    const double U=Ease(Ladder,0,1),Tilt=9.*Ease(Ladder,0,.38);const FQuat L=Rot(-Tilt);
    const double Stride=Ease(Ladder,.2,1)*89.446;
    for(int i=0;i<4;++i){
        const FString Id=FString::Printf(TEXT("Flight%d"),i);
        Put(*Id,FVector(365,-362-14*U,200)+L.RotateVector(FVector(0,-i*3.9,-i*Stride)),L);
    }
    for(int i=0;i<4;++i){
        const double XMount=i%2?394.:336.,ZMount=i<2?196.:107.;
        const FVector Seat(XMount,-355.5,ZMount),Rail=FVector(365,-362-14*U,200)+L.RotateVector(FVector(XMount-365,0,ZMount-200));
        const FVector Gap=Rail-Seat;const FString Id=FString::Printf(TEXT("Standoff%d"),i);
        Put(*Id,Seat,FQuat::FindBetweenNormals(FVector::ForwardVector,Gap.GetSafeNormal()));
        Nodes[RoofAccess::Key(*Id)]->SetRelativeScale3D(FVector(Gap.Size(),.82,.82));
    }
    const FVector P[]={FVector(365,-358.588,220),FVector(365,-358.392,247),FVector(365,-358.195,274),FVector(365,-341.829,300)};
    for(int i=0;i<4;++i)Put(*FString::Printf(TEXT("Step%d"),i),P[i],Rot(-91.*Ease(Ladder,.12,.73)));
    Put(TEXT("HandL"),FVector(329,-309,316.60+63*U));Put(TEXT("HandR"),FVector(401,-309,315.37+63*U));
    const FVector H(236,-322.7815,-57);const FQuat Lid=Rot(60.*Hatch);
    Put(TEXT("Lid"),H,Lid);Put(TEXT("LidBack"),H,Lid);
    const double OldOut=Ease(T,0,1.2)-Ease(T,6.4,7.45);
    const double LiftFraction=Ease(T,1.2,1.55)-Ease(T,5.8,6.3);
    const double X1=78*Ease(T,1.55,2.6)-39*Ease(T,5.1,5.8);
    const double NewOut=Ease(T,2.8,3.5)-Ease(T,4.25,5.);
    const FQuat TiltCase=Rot(30.);
    Put(TEXT("Controller"),FVector(197+X1,-323.3222-38.5*OldOut,-33.0635-4.2*LiftFraction),TiltCase);
    Put(TEXT("Spare"),FVector(236-39*Ease(T,3.5,4.25),-323.3222-38.5*NewOut,-33.0635),TiltCase);
    Put(TEXT("Pump"),FVector(275,-322.0232,-32.3135),TiltCase);
}
void AWayfarerMechanisms::UpdateRoofControls(float Dt){
    if(!Nodes.Contains(RoofAccess::Key(TEXT("Support"))))return;
    auto* PC=GetWorld()->GetFirstPlayerController();
    if(!Docked||!Landed){RoofExtended=false;RoofServiceClock=-1; if(RoofClimber.IsValid()){RoofClimber->GetCharacterMovement()->SetMovementMode(MOVE_Falling);RoofClimber.Reset();}}
    else if(PC){
        auto* User=Cast<AWayfarerCharacter>(PC->GetPawn());
        if(User && !User->HasVesselSeat()){
            if(PC->WasInputKeyJustPressed(EKeys::F9)&&!RoofClimber.IsValid())RoofExtended=!RoofExtended;
            if(PC->WasInputKeyJustPressed(EKeys::F8)&&RoofServiceClock<0)RoofServiceClock=0;
            if(PC->WasInputKeyJustPressed(EKeys::F10)&&!User->External&&!User->Seated)BeginRoofClimb(User);
        }
    }
    const float Old=RoofBlend;RoofBlend=FMath::FInterpConstantTo(RoofBlend,RoofExtended?1.f:0.f,Dt,.55f);
    if(Old!=RoofBlend||RoofServiceClock>=0){
        const double T=RoofServiceClock<0?0:RoofServiceClock;
        RoofPose(RoofBlend,RoofAccess::Ease(T,0,1.2)-RoofAccess::Ease(T,9.0,10.2),FMath::Max(0.,T-1.4));
        if(RoofServiceClock>=0){if(RoofServiceClock>=10.2)RoofServiceClock=-1;else RoofServiceClock+=Dt;}
    }
    MoveRoofClimber(Dt);
}
bool AWayfarerMechanisms::BeginRoofClimb(ACharacter* Person){
    if(!Person||RoofBlend<.999f||RoofClimber.IsValid())return false;
    const double HH=Person->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
    const FVector Feet=GetActorTransform().InverseTransformPosition(Person->GetActorLocation())-FVector(0,0,HH);
    RoofDescending=FVector::Dist(Feet,RoofAccess::Top)<65.;
    const FVector End=RoofDescending?RoofAccess::Top:RoofAccess::Foot;
    if(FVector::Dist2D(End,Feet)>56.||FMath::Abs(End.Z-Feet.Z)>26.)return false;
    RoofClimber=Person;RoofTravel=0;MountFeet=Feet;
    Person->GetCharacterMovement()->StopMovementImmediately();Person->GetCharacterMovement()->DisableMovement();
    return true;
}
void AWayfarerMechanisms::MoveRoofClimber(double Dt){
    auto* C=RoofClimber.Get();if(!C)return;
    const FVector End=RoofDescending?RoofAccess::Top:RoofAccess::Foot;
    const double EntryLength=FVector::Dist(MountFeet,End),Len=RoofAccess::RouteLength();
    RoofTravel=FMath::Min(EntryLength+Len,RoofTravel+Dt*108.);
    const FVector Local=RoofTravel<EntryLength?FMath::Lerp(MountFeet,End,RoofTravel/EntryLength):
        RoofAccess::Point(RoofDescending?Len-(RoofTravel-EntryLength):RoofTravel-EntryLength);
    FHitResult Hit;C->SetActorLocation(GetActorTransform().TransformPosition(Local+FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight())),true,&Hit);
    if(Hit.bBlockingHit||RoofTravel>=EntryLength+Len-1.e-4){
        if(Hit.bBlockingHit)RoofObstruction=GetNameSafe(Hit.GetActor())+TEXT("/")+GetNameSafe(Hit.GetComponent());
        C->GetCharacterMovement()->SetMovementMode(MOVE_Walking);RoofClimber.Reset();
    }
}
bool AWayfarerMechanisms::RoofSupports(ACharacter* C)const{
    auto* P=Nodes.Find(RoofAccess::Key(TEXT("Support")));auto* B=P?Cast<UBoxComponent>(*P):nullptr;
    if(!C||!B)return false;
    float R,HH;C->GetSimpleCollisionCylinder(R,HH);FHitResult Hit;
    const FVector At=C->GetActorLocation();
    return B->SweepComponent(Hit,At+FVector(0,0,6),At-FVector(0,0,8),FQuat::Identity,FCollisionShape::MakeCapsule(R,HH),false);
}

