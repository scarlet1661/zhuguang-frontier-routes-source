// Rigid trunnions and coaxial sleeves, in ship-local centimetres.
void Pose(const TMap<FString,USceneComponent*>& Nodes,float Landing)
{
    if (!Nodes.Contains(Id(0))) return;
    const double Open=Phase(Landing,0.,.22), T=Phase(Landing,.22,1.);
    const FVector2D Rear(595.,-46.6), Delta(-112.,-105.4);
    const double Dist=Delta.Size();
    const auto U=Delta/Dist;
    const double H=(75.*75.-80.*80.+Dist*Dist)/(2.*Dist);
    const FVector2D K=Rear+U*H-FVector2D(-U.Y,U.X)*FMath::Sqrt(75.*75.-H*H);
    auto Angle=[](FVector2D V){return FMath::Atan2(V.Y,V.X);};
    auto Dir=[](double A){return FVector2D(FMath::Cos(A),FMath::Sin(A));};
    const double OldA=UE_DOUBLE_PI+(Angle(K-Rear)+UE_DOUBLE_PI)*T*T*T*T;
    const double OldB=Angle(Rear+Delta-K)*T;
    const FVector2D Foot=Rear+75.*Dir(OldA)+80.*Dir(OldB)-FVector2D(38.,0.);
    const FVector2D Ankle=Foot+FVector2D(-30.,0.), Heel=Foot+FVector2D(40.,0.);
    const FVector2D ForwardRoot(548.,-46.6), StayRoot(586.,-46.6);
    const double A=FMath::DegreesToRadians(-135.)*T, B=UE_DOUBLE_PI+FMath::DegreesToRadians(75.)*T*T;
    const FVector2D Main=ForwardRoot+55.*Dir(A), Stay=StayRoot+51.*Dir(B);
    auto Set=[&Nodes](int I,FVector2D P,double R){
        Nodes[Id(I)]->SetRelativeLocationAndRotation(FVector(P.X,0.,P.Y),FRotator(FMath::RadiansToDegrees(R),0.,0.));
    };
    Set(1,ForwardRoot,A);Set(2,Main,Angle(Ankle-Main));Set(3,Ankle,Angle(Ankle-Main));
    Set(4,StayRoot,B);Set(5,Stay,Angle(Heel-Stay));Set(6,Heel,Angle(Heel-Stay));Set(7,Foot,0.);
    const FVector2D Top=Ankle-32.*(Ankle-Main).GetSafeNormal();
    const double RailZ=Foot.Y-3.9;
    const FVector2D Block(Top.X+FMath::Sqrt(32.5*32.5-FMath::Square(Top.Y-RailZ)),RailZ);
    Set(8,Top,Angle(Block-Top));Set(9,Block,0.);
    for(int I=0;I<2;++I){
        const int Side=I==0?1:-1;
        Nodes[Id(10+I)]->SetRelativeLocationAndRotation(FVector(561.,180.-Side*40.1,-60.72),FRotator(0.,0.,Side*92.*Open));
    }
}

