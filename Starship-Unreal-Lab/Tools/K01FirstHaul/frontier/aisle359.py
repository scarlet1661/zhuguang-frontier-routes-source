"""Use actual clearance along the glide path on both sides of a service cabinet."""
def install(change,read,unit):
    change('EngineerPawn.cpp',
        ("""    if(Needs358){
        Blocked=true;WorkClock=0;""","""    if(Needs358){
        Blocked=true;WorkClock=0;
        // A diagonal exit may start marginally closer yet leave a clear aisle.
        // Never reduce an existing close separation. Physical player and fixture
        // sweeps still apply independently, both here and on each wheel step.
        const auto ClearPilot359=[&](const FVector& Offset359){
            const double Den359=Offset359.SizeSquared2D();
            if(Den359<=.0001)return false;
            const double Dot359=Offset359.X*Delta.X+Offset359.Y*Delta.Y;
            const double U359=FMath::Clamp(-Dot359/Den359,0.,1.);
            return (Delta+Offset359*U359).SizeSquared2D()>=FMath::Min(Delta.SizeSquared2D(),76.*76.);
        };"""),
        ('if(Step358.X*Delta.X+Step358.Y*Delta.Y<-.01||','if(!ClearPilot359(Step358)||'),
        ('if(D358.X*Delta.X+D358.Y*Delta.Y<0.||','if(!ClearPilot359(D358)||'),
        ('for(double Dx358:{84.,76.,96.,64.,48.,32.})','for(double Dx358:{96.,90.,84.,78.,73.,66.,48.,32.})'),
        ('for(double Dy358:{0.,8.,18.,27.})','for(double Dy358:{0.,8.,18.,27.,38.,48.,-6.})'))
