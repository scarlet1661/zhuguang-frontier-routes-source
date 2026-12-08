// Body-local coordinates in centimetres. Sliding stages remain coaxial while
// the two rigid drag links determine the ankle position for both directions.
void Pose(const TMap<FString,USceneComponent*>& Nodes,float Landing)
{
    if (!Nodes.Contains(Id(0))) return;
    const double Open=Phase(Landing,0.,.22);
    const double T=Phase(Landing,.22,1.);
    const FVector2D Rear(595.,-46.6), Main(534.,-46.6), Delta(-112.,-105.4);
    const double Dist=Delta.Size();
    const auto Unit=Delta/Dist;
    const double H=(75.*75.-80.*80.+Dist*Dist)/(2.*Dist);
    const FVector2D KneeDown=Rear+Unit*H-FVector2D(-Unit.Y,Unit.X)*FMath::Sqrt(75.*75.-H*H);
    const FVector2D HeelDown=Rear+Delta;
    const double DownA=FMath::Atan2(KneeDown.Y-Rear.Y,KneeDown.X-Rear.X)+2.*UE_DOUBLE_PI;
    const double DownB=FMath::Atan2(HeelDown.Y-KneeDown.Y,HeelDown.X-KneeDown.X);
    const double A=UE_DOUBLE_PI+(DownA-UE_DOUBLE_PI)*T*T*T*T, B=DownB*T;
    const FVector2D Knee=Rear+75.*FVector2D(FMath::Cos(A),FMath::Sin(A));
    const FVector2D Heel=Knee+80.*FVector2D(FMath::Cos(B),FMath::Sin(B));
    const FVector2D Foot=Heel-FVector2D(38.,0.), Ankle=Foot+FVector2D(28.,0.);
    const FVector2D Axis=Ankle-Main;
    const double Length=Axis.Size(), Pitch=FMath::Atan2(Axis.Y,Axis.X);
    auto Set=[&Nodes](int I,const FVector2D& P,double Angle){
        Nodes[Id(I)]->SetRelativeLocationAndRotation(FVector(P.X,0.,P.Y),FRotator(FMath::RadiansToDegrees(Angle),0.,0.));
    };
    Set(1,Main,Pitch);
    Set(2,Main+(Axis/Length)*(2.+(Length-56.)*.66),Pitch);
    Set(3,Ankle,Pitch);
    Set(4,Rear,A);Set(5,Knee,B);Set(6,Foot,0.);
    for(int I=0;I<2;++I){
        const int Side=I==0?1:-1;
        Nodes[Id(7+I)]->SetRelativeLocationAndRotation(FVector(561.,180.-Side*40.1,-60.72),FRotator(0.,0.,Side*84.*Open));
    }
}
