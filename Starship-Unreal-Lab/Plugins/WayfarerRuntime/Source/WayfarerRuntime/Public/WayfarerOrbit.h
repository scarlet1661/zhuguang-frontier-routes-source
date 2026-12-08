#pragma once
#include "CoreMinimal.h"
class FWayfarerGameplay;

// Transient presentation state. Never writes navigation, input or save data.
namespace WFOrbit
{
struct FSample
{
    bool Valid=false,Frozen=true,Docked=true;
    FString Space;
    FVector Position=FVector::ZeroVector; // double precision metres, stable space
    FVector Forward=FVector::ForwardVector,Right=FVector::RightVector,Up=FVector::UpVector;
    FVector ToSpace(FVector V)const{return Forward*V.X+Right*V.Y+Up*V.Z;}
    FVector ToShip(FVector V)const{return FVector(V.Dot(Forward),V.Dot(Right),V.Dot(Up));}
};
WAYFARERRUNTIME_API FSample Read(const FWayfarerGameplay& Game);
struct WAYFARERRUNTIME_API FCamera
{
    bool Manual=false,Initialized=false;
    FVector Direction=FVector::ForwardVector; // ship-relative camera offset
    void Reset(FVector Initial);
    void Drag(FVector LocalDirection);
    void Rebase(){HadPosition=false;}
    void Advance(const FSample& Sample,double Delta,bool Hidden=false);
    bool CanReveal(const FSample& S) const
    {
        return !Manual&&HadPosition&&!Travel.IsNearlyZero()&&S.Valid&&!S.Frozen&&!S.Docked&&Space==S.Space;
    }
private:
    FString Space;
    bool HadPosition=false;
    FVector Position=FVector::ZeroVector,SpaceDirection=FVector::ForwardVector,Travel=FVector::ZeroVector;
};
}
