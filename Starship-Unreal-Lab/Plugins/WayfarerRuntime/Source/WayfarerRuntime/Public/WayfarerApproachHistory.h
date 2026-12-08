#pragma once
#include "CoreMinimal.h"

// X is instrument speed, Y is geometric range to the berth. Keep the real
// simulation samples on either side of t-0.6, including peaks at control edges.
struct FWayfarerApproachHistory
{
    static constexpr double Window=.6;
    struct FReading {double Time;FVector2D Value;};
    TArray<FReading,TInlineAllocator<32>> Samples;
    FVector2D Change=FVector2D::ZeroVector;
    bool Valid=false;

    void Reset(){Samples.Reset();Valid=false;}
    bool Ready() const {return Valid;}
    void Advance(double Dt,const FVector2D& Before,const FVector2D& After)
    {
        if(Dt<=0.)return;
        if(Dt>.101||!FMath::IsFinite(Dt)||Before.ContainsNaN()||After.ContainsNaN()){Reset();return;}
        if(Samples.Num()&&!Before.Equals(Samples.Last().Value,.001))Reset();
        if(Samples.IsEmpty())Samples.Add({0.,Before});
        const double Now=Samples.Last().Time+Dt,Target=Now-Window;
        Samples.Add({Now,After});
        constexpr double Epsilon=1.e-6; // Fixed simulation steps arrive as floats.
        int32 Discard=0;
        while(Discard+2<Samples.Num()&&Samples[Discard+1].Time<=Target+Epsilon)++Discard;
        if(Discard)Samples.RemoveAt(0,Discard,EAllowShrinking::No);
        Valid=Target+Epsilon>=Samples[0].Time;
        if(Valid){
            const FReading& A=Samples[0];
            const FReading& B=Samples[1];
            const double Fraction=FMath::Clamp((Target-A.Time)/(B.Time-A.Time),0.,1.);
            Change=After-FMath::Lerp(A.Value,B.Value,Fraction);
        }
    }
};
