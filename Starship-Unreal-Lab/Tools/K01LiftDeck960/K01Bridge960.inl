#include "ProceduralMeshComponent.h"

namespace FreightBridge
{
    constexpr const TCHAR* BridgeId=TEXT("K01DockBridge");
    constexpr const TCHAR* SledId=TEXT("K01DockBridgeSled");
    constexpr const TCHAR* ForkId=TEXT("K01DockBridgePins");
    constexpr const TCHAR* SlideId=TEXT("K01DockBridgeSlides");
    const FVector Pin(0.,K01LiftDeck::PinY,K01LiftDeck::PinZ);
    struct Section
    {
        TArray<FVector> Points,Normals;
        TArray<int32> Indices;
        TArray<FVector2D> UV;
        void Face(const TArray<FVector>& Vertices,const FVector& Out)
        {
            const int32 Start=Points.Num();
            const bool Reverse=FVector::DotProduct(FVector::CrossProduct(Vertices[1]-Vertices[0],Vertices[2]-Vertices[0]),Out)>0.;
            for(auto V:Vertices){
                Points.Add(V); Normals.Add(Out.GetSafeNormal());
                UV.Add(FVector2D(V.X+.3*V.Z,V.Y+.4*V.Z)/60.);
            }
            for(int32 I=1;I+1<Vertices.Num();++I){
                Indices.Append({Start,Start+(Reverse?I+1:I),Start+(Reverse?I:I+1)});
            }
        }
        void Apply(UProceduralMeshComponent* M,int Index,bool Solid){
            M->CreateMeshSection(Index,Points,Indices,Normals,UV,TArray<FColor>(),TArray<FProcMeshTangent>(),Solid);
        }
    };
    // Two side profiles define a tapered plate with an eased, narrower dock toe.
    void Install(AWayfarerMechanisms* Ship,TMap<FString,USceneComponent*>& Nodes,UStaticMeshComponent* Deck)
    {
        auto Add=[&](const TCHAR* Id){
            auto* M=NewObject<UProceduralMeshComponent>(Ship,FName(Id));
            Ship->AddInstanceComponent(M);M->SetMobility(EComponentMobility::Movable);
            M->SetupAttachment(Deck);M->SetCanEverAffectNavigation(false);
            M->SetCollisionProfileName(TEXT("BlockAllDynamic"));M->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);
            M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->RegisterComponent();Nodes.Add(Id,M);return M;
        };
        auto* Leaf=Add(BridgeId);
        auto* Sled=Add(SledId);
        auto* Fork=Add(ForkId);
        auto* Slide=Add(SlideId);
        Section Skin;
        auto Span=[&](Section& S,double X0,double X1,double Y0,double Y1,double D0,double D1,double Z,double W0,double W1){
            const FVector P[8]={{X0+W0,Y0,Z},{X1-W0,Y0,Z},{X1-W1,Y1,Z},{X0+W1,Y1,Z},
                {X0+W0,Y0,Z-D0},{X1-W0,Y0,Z-D0},{X1-W1,Y1,Z-D1},{X0+W1,Y1,Z-D1}};
            S.Face({P[0],P[1],P[2],P[3]},FVector::UpVector);
            S.Face({P[4],P[5],P[6],P[7]},FVector(0.,(D0-D1)/(Y1-Y0),-1.));
            S.Face({P[0],P[3],P[7],P[4]},FVector(-1.,(W1-W0)/(Y1-Y0),0.));
            S.Face({P[1],P[2],P[6],P[5]},FVector(1.,(W1-W0)/(Y1-Y0),0.));
            S.Face({P[0],P[1],P[5],P[4]},-FVector::RightVector);
            S.Face({P[3],P[2],P[6],P[7]},FVector::RightVector);
        };
        Span(Skin,-71.,71.,0.,56.,2.25,.21,0.,0.,2.2);
        Skin.Apply(Leaf,0,true);Leaf->SetMaterial(0,Deck->GetMaterial(0));
        Section Grip;
        for(int X:{-45,45})for(int Y=5;Y<53;Y+=6){
            // Flush anti-slip inlays. They travel with the leaf inside the recessed mouth.
            Grip.Face({FVector(X-13,Y+.55,.026),FVector(X+13,Y-.55,.026),
                       FVector(X+13,Y+.35,.026),FVector(X-13,Y+1.45,.026)},FVector::UpVector);
        }
        Grip.Apply(Leaf,1,false);Leaf->SetMaterial(1,Deck->GetMaterial(1));
        Section Runners,Sliders,Bearings;
        for(int Sign:{-1,1}){
            const double X=Sign*71.85;
            Span(Runners,X-.82,X+.82,-15.,2.15,2.18,2.18,-1.32,0.,0.);
            Span(Sliders,X-.56,X+.56,.75,1.85,2.97,2.97,-.78,0.,0.);
            Span(Bearings,X-.43,X+.43,.88,1.72,2.30,2.30,-.83,0.,0.);
            const double Inner=Sign*70.25,Outer=Sign*72.36;
            TArray<FVector> End;
            for(int I=0;I<16;++I){
                const double A=2.*UE_DOUBLE_PI*I/16.,B=2.*UE_DOUBLE_PI*(I+1)/16.;
                const FVector P(0.,Pin.Y+.48*FMath::Cos(A),Pin.Z+.48*FMath::Sin(A));
                const FVector Q(0.,Pin.Y+.48*FMath::Cos(B),Pin.Z+.48*FMath::Sin(B));
                Bearings.Face({P+FVector(Inner,0,0),Q+FVector(Inner,0,0),Q+FVector(Outer,0,0),P+FVector(Outer,0,0)},(P+Q)*.5-Pin);
                End.Add(P+FVector(Outer,0,0));
            }
            Bearings.Face(End,FVector(Sign,0.,0.));
        }
        Runners.Apply(Sled,0,false);Sled->SetMaterial(0,Deck->GetMaterial(2));
        Sliders.Apply(Slide,0,false);Slide->SetMaterial(0,Deck->GetMaterial(0));
        Bearings.Apply(Fork,0,false);Fork->SetMaterial(0,Deck->GetMaterial(2));
    }
    void Pose(const TMap<FString,USceneComponent*>& Nodes,double Demand)
    {
        using namespace K01LiftDeck;
        auto* Leaf=Cast<UPrimitiveComponent>(Nodes.FindRef(BridgeId));
        auto* Sled=Nodes.FindRef(SledId);
        if(!Leaf || !Sled)return;
        const double D=Deployment(Demand);
        const double Y=FMath::Lerp(23.,ExtendedPivotY,Phase(D,0.,.64));
        const double Z=FMath::Lerp(StowedTop,HeelTop,Phase(D,.64,.78));
        const FQuat Rotation(FVector::ForwardVector,-OpenAngle()*Phase(D,.78,1.));
        Leaf->SetRelativeLocationAndRotation(FVector(0,Y,Z)+Pin-Rotation.RotateVector(Pin),Rotation);
        Sled->SetRelativeLocation(FVector(0.,Y,StowedTop));
        Nodes[SlideId]->SetRelativeLocation(FVector(0.,Y,(StowedTop+Z)*.5));
        Nodes[ForkId]->SetRelativeLocation(FVector(0.,Y,Z));
        Leaf->SetCollisionEnabled(D>.999 ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
    }
}

