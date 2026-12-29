#include "WayfarerWorld.h"
namespace WFBacking401 {
static Gauge Read(UWorld* World,const FString& PortId){
    if(!World || !(PortId==TEXT("haven") || PortId==TEXT("meadow") || PortId==TEXT("relay")))return {};
    for(TActorIterator<AWayfarerWorld> It(World);It;++It){
        const auto* Room=It->Resolve(TEXT("world/")+PortId+TEXT("/FreightHangar"));
        if(!IsValid(Room)||!Room->IsRegistered())continue;
        const FTransform& T=Room->GetComponentTransform();
        if(!T.IsValid() || !T.GetScale3D().Equals(FVector::OneVector,.0001))return {};
        auto TipOf=[](FVector V){return Tip{V.X,V.Y,V.Z};};
        return Solve({TipOf(T.InverseTransformPosition(FVector::ZeroVector)*.01),
            TipOf(T.InverseTransformVectorNoScale(FVector::ForwardVector)),
            TipOf(T.InverseTransformVectorNoScale(FVector::RightVector)),
            TipOf(T.InverseTransformVectorNoScale(FVector::UpVector)),It->FrontGate(PortId)});
    }
    return {};
}
}
