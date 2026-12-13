// K-01 pressure door and the inward face of the moving crossbar. Ship cm.
// There is no panel on either leaf. Profiles narrow at the enamel edges.
#include "ProceduralMeshComponent.h"
namespace K01WalkOff {
static void Plate(AActor& Owner,USceneComponent* Beam,UMaterialInterface* Enamel,
                  FVector Back,double Width,double Height,double Depth,int32 Index)
{
    const bool OnGate=Index==1;
    const FVector2D Stock(.602,.7),Blank(.72,.7);
    const auto UVAt=[&](FVector P){
        double A=.5-P.X/Width,B=.5-P.Z/Height;
        if(OnGate)return FVector2D(.004+A*.489,.519+B*.469);
        if(Index==0)return FVector2D(.006+A*.988,.008+B*.481);
        return Stock;
    };
    TArray<FVector> V,N;
    TArray<FVector2D> U;
    TArray<int32> F;
    TArray<FProcMeshTangent> T;
    const auto Triangle=[&](FVector A,FVector B,FVector C,FVector Out,int32 Side){
        FVector Face=((C-A)^(B-A)).GetSafeNormal();
        if((Face|Out)<0.){Swap(B,C);Face=-Face;}
        const FVector Stripe=FMath::Abs(Face.X)>.7?FVector(0,1,0):FVector(-1,0,0);
        const FVector X=(Stripe-Face*(Face|Stripe)).GetSafeNormal();
        for(const FVector& Pos:{A,B,C}){
            F.Add(V.Add(Pos));
            N.Add(Face);
            U.Add(Side==0 ? UVAt(Pos):(Side==1?Stock:Blank));
            T.Emplace(X,false);
        }
    };
    const double R=FMath::Min(1.82,.22*Width);
    const double Edge=FMath::Min(.245,.35*Depth);
    const int32 Steps=7,Count=4*(Steps+1);
    FVector P[4][Count];
    for(int32 K=0;K<Count;++K){
        const int32 Arc=K/(Steps+1);
        const double A=(Arc+(K%(Steps+1))/double(Steps))*(PI*.5);
        const double CX=(Arc==0||Arc==3?1.:-1.)*(Width*.5-R);
        const double CZ=(Arc<2?1.:-1.)*(Height*.5-R);
        for(int32 Band=0;Band<4;++Band){
            const double Radius=R-((Band==0||Band==3)?Edge:0.);
            const double Y=Band==0?-Depth:Band==1?Edge-Depth:Band==2?-Edge:0.;
            P[Band][K]={CX+Radius*FMath::Cos(A),Y,CZ+Radius*FMath::Sin(A)};
        }
    }
    for(int32 K=0;K<Count;++K){
        const int32 L=(K+1)%Count;
        Triangle({0,-Depth,0},P[0][K],P[0][L],{0,-1,0},0);
        Triangle({0,0,0},P[3][K],P[3][L],{0,1,0},2);
        for(int32 B=0;B<3;++B){
            auto A=P[B][K],D=P[B][L],C=P[B+1][L],E=P[B+1][K];
            const FVector Out((A.X+D.X)*.5,0,(A.Z+D.Z)*.5);
            Triangle(A,D,E,Out,1);Triangle(D,C,E,Out,1);
        }
    }
    auto* M=NewObject<UProceduralMeshComponent>(&Owner);
    Owner.AddInstanceComponent(M);
    M->SetMobility(EComponentMobility::Movable);
    M->SetupAttachment(Beam);
    M->SetRelativeLocation(Back);
    M->SetCanEverAffectNavigation(false);M->SetGenerateOverlapEvents(false);
    M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    M->SetCastShadow(true);M->SetMaterial(0,Enamel);
    M->CreateMeshSection(0,V,F,N,U,TArray<FColor>(),T,false);
    M->RegisterComponent();
}
static void Install(AActor& Owner,USceneComponent* Rack,const TMap<FString,AActor*>& Actors)
{
    auto* Bar=Actors.FindRef(TEXT("part_00550"));
    auto* Enamel=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulGate/M_GateEnamel.M_GateEnamel"));
    if(!Bar||!Bar->GetRootComponent()||!Enamel){
        UE_LOG(LogTemp,Error,TEXT("K01 missing transfer bar or sign enamel"));return;
    }
    // part_00914: inside face Y313.50, between the alcove end fixings at X +/-75.
    Plate(Owner,Rack,Enamel,{0,313.5,251.3},74.,18.5,1.06,0);
    // n00577: between the two original rungs and within the folding rail's
    // thickness. Two tabs meet its underside, no support down to the walking deck.
    auto* Upper=Bar->GetRootComponent();
    Plate(Owner,Upper,Enamel,{49.,.48,-13.45},35.,16.4,.96,1);
    for(int S:{-1,1})
        Plate(Owner,Upper,Enamel,{49.+S*11.,.38,-4.25},3.35,2.,.76,2);
}
}
