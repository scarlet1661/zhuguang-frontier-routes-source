// Interval SAT for a translating box. The caller already includes the
// angular sweep in Half, with precisely the same bound as native contacts.
// Transform a triangle once to the instantaneous ship axes. There must be a
// common time of overlap across all thirteen axes, not thirteen separate hits.
static bool crossesPanel(const FVector A,const FVector B,const FVector C,const FVector Half,const FVector Delta){
    double first=0.,last=1.;
    auto Keep=[&](const FVector Axis){
        const double travel=Delta|Axis;
        const double size=Half.X*FMath::Abs(Axis.X)+Half.Y*FMath::Abs(Axis.Y)+Half.Z*FMath::Abs(Axis.Z);
        const double x=A|Axis,y=B|Axis,z=C|Axis;
        const double lo=FMath::Min(x,FMath::Min(y,z))-size,hi=FMath::Max(x,FMath::Max(y,z))+size;
        if(FMath::Abs(travel)<1.e-9)return lo<=0.&&hi>=0.;
        const double t0=lo/travel,t1=hi/travel;
        first=FMath::Max(first,FMath::Min(t0,t1));last=FMath::Min(last,FMath::Max(t0,t1));
        return first<=last;
    };
    const FVector Ax(1.,0.,0.),Ay(0.,1.,0.),Az(0.,0.,1.);
    if(!Keep(Ax)||!Keep(Ay)||!Keep(Az))return false;
    if(!Keep((B-A)^(C-A)))return false;
    for(const FVector S:{B-A,C-B,A-C})
        if(!Keep(S^Ax)||!Keep(S^Ay)||!Keep(S^Az))return false;
    return true;
}
