    FVector Held=FVector::ZeroVector;
    double Blend=0., Cursor=-1.;
    void Clear(){Other.Clear();Reset();}
    void Reset(){Blend=0.;Cursor=-1.;Held=FVector::ZeroVector;}
    FVector View(const Track& Own,const FVector& Current,const FVector& Fallback,
                 double Now,double Dt){
        // A missed poll, especially at a view change, is not a new approach.
        // Both tracks must still describe the same two vessels in one zone.
        if(!Own.Count||!Other.Count||
           (Current-Own.Points[Own.Count-1].X).SizeSquared()>FMath::Square(155.)){
            Reset();return Fallback;
        }
        const double Latest=FMath::Min(Own.Points[Own.Count-1].T,Other.Points[Other.Count-1].T);
        double At=FMath::Min(Now-Delay,Latest);
        if(Cursor>=0.&&Now-Cursor<.72){
            // Coast only through already received positions. Never reverse or
            // advance past the slower ship's latest fix to make up missing time.
            At=FMath::Max(Cursor,FMath::Min(At,Cursor+1.32*FMath::Max(0.,Dt)));
        }
        FVector Here,There;
        if(At>=Now-.69&&Own.Sample(At,Here)&&Other.Sample(At,There)){
            const FVector Span=There-Here;
            if((Span-Fallback).SizeSquared()<=FMath::Square(165.)){
                Cursor=At;
                Held=Span;
                Blend=FMath::Min(1.,Blend+FMath::Clamp(Dt,0.,.1)*3.);
                return Fallback+(Held-Fallback)*Blend;
            }
            Reset();return Fallback;
        }
        if(Cursor<0.||(Held-Fallback).SizeSquared()>FMath::Square(165.)){
            Reset();return Fallback;
        }
        if(Now-Cursor>.69)Blend=FMath::Max(0.,Blend-FMath::Clamp(Dt,0.,.1)*5.);
        if(Blend<=0.)Reset();
        return Fallback+(Held-Fallback)*Blend;
    }
