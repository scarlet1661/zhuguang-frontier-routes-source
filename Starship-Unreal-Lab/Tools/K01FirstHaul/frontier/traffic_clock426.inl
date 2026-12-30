// A space coordinate is meaningful only together with its sample time.
// Seven recent samples are enough for the 120 ms uplink. Never extrapolate,
// never feed this back to a pilot, a reservation, the save, or the server.
namespace Passage426 {
constexpr double Delay=.28;
struct Track {
    struct Fix { double T=0.; FVector X=FVector::ZeroVector; };
    Fix Points[7];
    int32 Count=0;
    void Clear(){Count=0;}
    void Push(double T,const FVector& X){
        if(Count){
            const auto& Last=Points[Count-1];
            const double Span=T-Last.T;
            if(Span<.025)return; // the same ship report returned on two polls
            if(Span>.48||(X-Last.X).SizeSquared()>FMath::Square(280.*Span+6.))Clear();
        }
        if(Count==7){
            for(int32 J=1;J<7;++J)Points[J-1]=Points[J];
            --Count;
        }
        Points[Count++]={T,X};
    }
    bool Sample(double At,FVector& X) const {
        for(int32 J=Count-1;J>0;--J){
            const auto& A=Points[J-1];const auto& B=Points[J];
            if(At>=A.T&&At<=B.T){
                X=A.X+(B.X-A.X)*((At-A.T)/(B.T-A.T));
                return true;
            }
        }
        return false;
    }
};
struct Contact {
    Track Other;
    FVector Correction=FVector::ZeroVector;
    double Blend=0.;
    void Clear(){Other.Clear();Blend=0.;Correction=FVector::ZeroVector;}
    FVector View(const Track& Own,const FVector& Current,const FVector& Fallback,
                 double Now,double Dt){
        FVector Here,There;
        const double At=Now-Delay;
        if(Own.Sample(At,Here)&&Other.Sample(At,There)){
            // Absolute system positions are doubles. Subtract before reducing precision.
            const FVector Next=(There-Here)-Fallback;
            if(Next.SizeSquared()<=FMath::Square(165.)){
                Correction=Next;
                Blend=FMath::Min(1.,Blend+FMath::Clamp(Dt,0.,.1)*3.);
                return Fallback+Correction*Blend;
            }
        }
        // No speculative fix after a gap. Fade the last correction on a short
        // stall, drop it completely on any discontinuity, frame or ship change.
        if(!Own.Count||!Other.Count||(Current-Own.Points[Own.Count-1].X).SizeSquared()>FMath::Square(155.))
            Blend=0.;
        else Blend=FMath::Max(0.,Blend-FMath::Clamp(Dt,0.,.1)*4.);
        return Fallback+Correction*Blend;
    }
};
}
