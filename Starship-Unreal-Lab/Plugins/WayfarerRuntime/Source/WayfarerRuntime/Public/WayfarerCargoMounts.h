#pragma once
#include "WayfarerCargo.h"

// Revision 1. Centimetres in the ORIGINAL case-parent frame, not the pallet,
// imported mesh pivot or Unity metres. Pure derived data, never serialized.
struct FWayfarerCargoLabelMount
{
    FString Face, Layout;
    FVector Center=FVector::ZeroVector;
    double Yaw=0;
    FVector2D Size=FVector2D::ZeroVector;
    FVector2D TextMin=FVector2D::ZeroVector,TextMax=FVector2D::ZeroVector;
    FVector Normal() const {return FRotator(0,Yaw,0).RotateVector(FVector::ForwardVector);}
    FVector Right() const {return FRotator(0,Yaw,0).RotateVector(-FVector::RightVector);}
    FVector Point(double U,double V,bool Text=false) const
    {return Center+Right()*U+FVector::UpVector*V+(Text?Normal()*.1:FVector::ZeroVector);}
    FTransform GraphicTransform() const {return FTransform(FRotator(0,Yaw,0),Center);}
};

namespace WFCargoMounts
{
// Unknown shapes/sizes fail closed. Mounts alone do not create renderers,
// collisions or labels; art acceptance remains a separate installation step.
WAYFARERRUNTIME_API TArray<FWayfarerCargoLabelMount> ForCase(const FWayfarerCase& Case);
}
