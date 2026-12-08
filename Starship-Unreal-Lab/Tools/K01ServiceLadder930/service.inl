#include "Components/BoxComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
// Port-side service installation for the K01, positions in hull-local centimetres.
namespace PortService {
const TCHAR* Prefix=TEXT("/Game/K01Service930/Meshes/SM_K01_Service");
FString Key(const TCHAR* Id){return FString(TEXT("PortService"))+Id;}
void Install(AWayfarerMechanisms* Ship,TMap<FString,USceneComponent*>& Nodes) {
    const TCHAR* Ids[]={TEXT("Bay"),TEXT("Lid"),TEXT("Platform"),TEXT("Flight0"),TEXT("Flight1"),TEXT("Flight2"),
        TEXT("Pump"),TEXT("Controller"),TEXT("Reserve"),TEXT("LidBarrelL"),TEXT("LidRodL"),TEXT("LidBarrelR"),TEXT("LidRodR"),
        TEXT("DeckBarrelL"),TEXT("DeckRodL"),TEXT("DeckBarrelR"),TEXT("DeckRodR"),TEXT("Shelf"),
        TEXT("ShelfHingeL"),TEXT("ShelfHingeR"),TEXT("ShelfSeatL"),TEXT("ShelfSeatR")};
    for(int I=0;I<UE_ARRAY_COUNT(Ids);++I) {
        const TCHAR* Mesh=I<8?Ids[I]:I==8?TEXT("Controller"):I==17?TEXT("Platform"):I>=18?TEXT("Barrel"):I%2?TEXT("Barrel"):TEXT("Rod");
        auto* Asset=LoadObject<UStaticMesh>(nullptr,*(FString(Prefix)+Mesh));
        if(!ensure(Asset))return;
        const FString Id=Key(Ids[I]);auto* C=NewObject<UStaticMeshComponent>(Ship,FName(*Id));
        Ship->AddInstanceComponent(C);C->SetupAttachment(Ship->GetRootComponent());
        C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(Asset);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        if(I==8) {
            int32 KeySlot=C->GetMaterialIndex(TEXT("Key")),BodySlot=C->GetMaterialIndex(TEXT("Sage"));
            if(KeySlot!=INDEX_NONE && BodySlot!=INDEX_NONE)C->SetMaterial(KeySlot,C->GetMaterial(BodySlot));
        }
        C->SetCanEverAffectNavigation(false);C->RegisterComponent();Nodes.Add(Id,C);
    }
    auto* Support=NewObject<UBoxComponent>(Ship,TEXT("PortServiceStandingSurface"));
    Ship->AddInstanceComponent(Support);Support->SetupAttachment(Nodes[Key(TEXT("Platform"))]);
    Support->SetBoxExtent(FVector(158.5,51.,2.5));Support->SetRelativeLocation(FVector(0.,-51.,-1.05));
    Support->SetCollisionObjectType(ECC_WorldDynamic);Support->SetCollisionResponseToAllChannels(ECR_Ignore);
    Support->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);Support->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
    Support->SetCollisionEnabled(ECollisionEnabled::NoCollision);Support->SetCanEverAffectNavigation(false);
    Support->RegisterComponent();Nodes.Add(Key(TEXT("Support")),Support);
}
double Ease(double Seconds,double A,double B){
    double U=FMath::Clamp((Seconds-A)/(B-A),0.,1.);return U*U*(3.-2.*U);
}
}
void AWayfarerMechanisms::InspectService(float Seconds){
    using namespace PortService;
    if(!Nodes.Contains(PortService::Key(TEXT("Support"))))return;
    auto Node=[&](const TCHAR* Name){return Nodes[PortService::Key(Name)];};
    auto Set=[&](const TCHAR* Id,FVector P,FQuat Q=FQuat::Identity){Node(Id)->SetRelativeLocationAndRotation(P,Q);};
    auto Rot=[](double Angle){return FQuat(FVector::ForwardVector,FMath::DegreesToRadians(Angle));};
    const double T=Seconds;
    // Deck unfolds first. Only then does the nested ladder swing past its outer edge.
    const FQuat Deck=Rot(-90.*(1.-Ease(T,0.,1.7)+Ease(T,16.3,18.)));
    const FVector D(250.,-388.,72.);
    Set(TEXT("Platform"),D,Deck);
    auto* Support=CastChecked<UBoxComponent>(Node(TEXT("Support")));
    Support->SetCollisionEnabled(T>=1.7 && T<=16.3?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);
    const double Spread=Ease(T,1.2,2.8)-Ease(T,15.2,16.7);
    const FQuat L=Deck*Rot(-110.*Spread);
    const FVector Root=D+Deck.RotateVector(FVector(123.,-97.,-12.));
    const double Slide=Ease(T,2.4,4.1)-Ease(T,13.9,15.6);
    const TCHAR* Flights[]={TEXT("Flight0"),TEXT("Flight1"),TEXT("Flight2")};
    for(int I=0;I<3;++I)Set(Flights[I],Root+L.RotateVector(FVector(0.,I*79.64*Slide,-I*6.9)),L);
    auto Prop=[&](const TCHAR* Barrel,const TCHAR* Rod,FVector From,FVector To){
        const FVector Dir=To-From;const double Len=Dir.Size();
        const FQuat Q=FQuat::FindBetweenNormals(FVector::ForwardVector,Dir/Len);
        const double Tube=FMath::Min(Len*.88,Barrel[0]=='L'?34.:57.);
        Set(Barrel,From,Q);Node(Barrel)->SetRelativeScale3D(FVector(Tube,1.,1.));
        Set(Rod,From+(Tube-1.)*Dir/Len,Q);Node(Rod)->SetRelativeScale3D(FVector(Len-Tube+1.,1.,1.));
    };
    const FVector H(209.,-365.,254.);
    const FQuat Lid=Rot(-110.*(Ease(T,4.1,5.8)-Ease(T,12.7,14.3)));
    Set(TEXT("Lid"),H,Lid);
    for(int I=0;I<2;++I) {
        const double X=I?318.:100.;
        Prop(I?TEXT("LidBarrelR"):TEXT("LidBarrelL"),I?TEXT("LidRodR"):TEXT("LidRodL"),FVector(X,-348.,200.),
             H+Lid.RotateVector(FVector(X-209.,2.,-43.)));
        const double DX=I?130.:-130.;
        Prop(I?TEXT("DeckBarrelR"):TEXT("DeckBarrelL"),I?TEXT("DeckRodR"):TEXT("DeckRodL"),D+FVector(DX,8.,-29.),
             D+Deck.RotateVector(FVector(DX,-80.,-6.)));
    }
    Set(TEXT("Bay"),FVector::ZeroVector);
    Set(TEXT("Shelf"),FVector(179.5,-365.,141.2),Rot(90.*(1.-Ease(T,4.4,5.75)+Ease(T,12.7,14.1))));
    Node(TEXT("Shelf"))->SetRelativeScale3D(FVector(.405,.34,.48));
    for(int Side:{-1,1}){
        const double X=179.5+Side*46.;
        const TCHAR* Pin=Side<0?TEXT("ShelfHingeL"):TEXT("ShelfHingeR");
        const TCHAR* Seat=Side<0?TEXT("ShelfSeatL"):TEXT("ShelfSeatR");
        Set(Pin,FVector(X-7.,-365.,141.2));Node(Pin)->SetRelativeScale3D(FVector(14.,1.,1.));
        Set(Seat,FVector(X,-365.,139.2),FRotator(0,90,0).Quaternion());Node(Seat)->SetRelativeScale3D(FVector(20.,1.2,1.));
    }
    // Two physical line-replaceable units. Old unit moves onto the lower return path;
    // spare crosses to the now-clear guides, then the removed unit docks in the spare socket.
    const double Out=Ease(T,6.8,7.9)-Ease(T,11.7,12.4);
    const double Down=Ease(T,7.9,8.5)-Ease(T,11.2,11.7);
    const double Cross=Ease(T,10.6,11.2);
    Set(TEXT("Controller"),FVector(144.+71.*Cross,-361.-32.*Out,209.-49.*Down));
    const double SpareOut=Ease(T,8.6,9.15)-Ease(T,9.9,10.55);
    Set(TEXT("Reserve"),FVector(215.-71.*Ease(T,9.2,9.8),-361.-32.*SpareOut,209.));
    Set(TEXT("Pump"),FVector(281.,-362.-19.*(Ease(T,5.8,6.16)-Ease(T,6.28,6.65)),211.));
}

