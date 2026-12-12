// Final straight-in capture only. On the last ten metres a cubic stop takes
// the thrust out of the contact. Start from the current pose on a resume.
// Use the speed envelope in distance coordinates, not the accumulated clock.
float FreightTravel(float Distance,float Delta,float Limit,float& Speed)
{
    constexpr double A=5.75, B=4.25, Tail=10., Enter=5.;
    const double Cap=FMath::Clamp(double(Limit),0.,17.5);
    if(Cap<=0.){Speed=0;return 0;}
    double D=Distance,V=FMath::Clamp(double(Speed),0.,Cap);
    double Left=Delta;
    // Integrate the same length on both sides of the transition even on
    // slow frames. The short substeps only choose velocity; the ordinary
    // local and whole-hull sweeps still validate the final pose.
    while(Left>1.e-8 && D>.002){
        const double Dt=FMath::Min(Left,1./120.);
        const auto Envelope=[&](double R){
            return R>Tail?FMath::Sqrt(Enter*Enter + 2.*B*(R-Tail))
                         :Enter*FMath::Pow(FMath::Max(R,0.)/Tail,2./3.);
        };
        const double Target=FMath::Min(Cap,Envelope(D));
        // Below 6 cm/s an individual movement can be smaller than the
        // representable spacing in a legacy FVector3f port position.
        const double Floor=FMath::Min(Cap,.075);
        const double V1=FMath::Min(V+A*Dt,FMath::Max(Floor,Target));
        const double V2=FMath::Max(Floor,Envelope(D-.5*(V+V1)*Dt));
        const double Next=FMath::Min(V1,V2);
        D=FMath::Max(0.,D-.5*(V+Next)*Dt);
        V=Next;
        Left-=Dt;
    }
    if(D<=.002){Speed=0;return Distance;}
    Speed=float(V);
    return float(Distance-D);
}