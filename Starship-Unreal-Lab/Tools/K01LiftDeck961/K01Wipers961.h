#pragma once

namespace FreightWipers
{
    constexpr const TCHAR* Top=TEXT("FreightUpperDustWiper"), *Bottom=TEXT("FreightLowerDustWiper");
    void Install(AWayfarerMechanisms* Ship,TMap<FString,USceneComponent*>& Nodes,UStaticMeshComponent* Deck)
    {
        auto* Rubber=UMaterialInstanceDynamic::Create(Deck->GetMaterial(1),Ship);
        Rubber->SetVectorParameterValue(TEXT("Tint"),FLinearColor(.045,.050,.048));
        Rubber->SetScalarParameterValue(TEXT("Metallic"),0.f);
        for(bool Upper:{false,true}){
            const TCHAR* Name=Upper?Top:Bottom;
            auto* M=NewObject<UProceduralMeshComponent>(Ship,FName(Name));
            Ship->AddInstanceComponent(M);M->SetMobility(EComponentMobility::Movable);M->SetupAttachment(Deck);
            M->SetRelativeLocation(FVector(0.,81.81,Upper?-1.31:-6.09));
            M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->SetCanEverAffectNavigation(false);
            M->RegisterComponent();Nodes.Add(Name,M);
            FreightBridge::Section Skin;
            const double S=Upper?-1.:1.,Length=Upper?2.21:2.16;
            // A thick clamped root tapers to a rounded wiping edge. The three inserts
            // end inboard of the two sliders, which retain their independent guide slots.
            TArray<FVector2D> Profile={{-.12,0.},{.09,0.},{.15,.46*S},{.235,Length*.70*S},
                {.230,(Length-.05)*S},{.196,Length*S},{.155,(Length-.03)*S},
                {.105,Length*.68*S},{-.07,.46*S}};
            for(const FVector2D Span:{FVector2D(-70.75,-24.13),FVector2D(-23.87,23.87),FVector2D(24.13,70.75)}){
                TArray<FVector> L,R;
                for(auto P:Profile){L.Add(FVector(Span.X,P.X,P.Y));R.Add(FVector(Span.Y,P.X,P.Y));}
                Skin.Face(L,-FVector::ForwardVector);Skin.Face(R,FVector::ForwardVector);
                for(int I=0;I<L.Num();++I){
                    int J=(I+1)%L.Num();FVector2D E=Profile[J]-Profile[I];
                    Skin.Face({L[I],R[I],R[J],L[J]},FVector(0.,S*E.Y,-S*E.X));
                }
            }
            Skin.Apply(M,0,false);M->SetMaterial(0,Rubber);
        }
    }
    void Pose(const TMap<FString,USceneComponent*>& Nodes,double Deployment,double HeelY)
    {
        // First the thin toe passes the upper lip, then the thicker heel deflects
        // the lower lip. At full extension both relax behind the heel.
        const double Clear=1.-K01LiftDeck::Phase(Deployment,.64,.79);
        const double TopStroke=K01LiftDeck::Phase(HeelY+56.,79.,79.65)*Clear;
        const double BottomStroke=K01LiftDeck::Phase(HeelY,55.,76.)*Clear;
        Nodes[Top]->SetRelativeRotation(FQuat(FVector::ForwardVector,FMath::DegreesToRadians(-79.*TopStroke)));
        Nodes[Bottom]->SetRelativeRotation(FQuat(FVector::ForwardVector,FMath::DegreesToRadians(73.*BottomStroke)));
    }
}

