namespace BayGear
{
constexpr const TCHAR* Names[]={TEXT("Mount"),TEXT("Stage0"),TEXT("Stage1"),TEXT("Stage2"),
    TEXT("Stage3"),TEXT("Stage4"),TEXT("Stage5"),TEXT("Shoe"),TEXT("DoorIn"),TEXT("DoorOut")};
constexpr int Count=UE_ARRAY_COUNT(Names);
const FVector Trunnion(596.,180.,-45.6);
FString Id(int Index){return FString(TEXT("BayGear"))+Names[Index];}

void Install(AWayfarerMechanisms* Ship,TMap<FString,USceneComponent*>& Nodes,const TMap<FString,AActor*>& Actors)
{
    const FString Prefix=TEXT("/Game/K01ForeFoot900/Meshes/SM_K01_Bay_");
    if (!FPackageName::DoesPackageExist(Prefix+Names[0])) return;
    UStaticMesh* Mesh[Count]{};
    for(int I=0;I<Count;++I){
        Mesh[I]=LoadObject<UStaticMesh>(nullptr,*(Prefix+Names[I]));
        if (!ensure(Mesh[I])) return;
    }
    const int Replaced[]={2205,2206,2212,2214,2215,2216,2217,2218,2219};
    for(int N:Replaced){
        auto* const* A=Actors.Find(FString::Printf(TEXT("part_%05d"),N));
        if(!ensure(A&&*A&&(*A)->GetRootComponent())) return;
    }
    for(int I=0;I<Count;++I){
        const FString Key=Id(I);
        auto* C=NewObject<UStaticMeshComponent>(Ship,FName(*Key));
        Ship->AddInstanceComponent(C);
        C->SetMobility(EComponentMobility::Movable);
        C->SetupAttachment(Ship->GetRootComponent());
        C->SetStaticMesh(Mesh[I]);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->RegisterComponent();
        Nodes.Add(Key,C);
    }
    for(int N:Replaced) Actors[FString::Printf(TEXT("part_%05d"),N)]->GetRootComponent()->SetVisibility(false);
    Nodes[Id(0)]->SetRelativeLocation(Trunnion);
}
double Phase(double Landing,double Begin,double End){
    const double T=FMath::Clamp((Landing-Begin)/(End-Begin),0.,1.);
    return T*T*(3.-2.*T);
}
void Pose(const TMap<FString,USceneComponent*>& Nodes,float Landing){
    if(!Nodes.Contains(TEXT("BayGearMount"))) return;
    // Landing is reversible. The interlock is geometric at each position,
    // including a request to reverse while a door or a strut is moving.
    const double Open=Phase(Landing,0.,.22);
    const double DeployedAngle=FMath::Atan2(106.4,151.);
    const double A=FMath::Lerp(FMath::DegreesToRadians(2.2),DeployedAngle,Phase(Landing,.22,.43));
    const double Length=FMath::Lerp(41.8,FMath::Sqrt(151.*151.+106.4*106.4),Phase(Landing,.43,1.));
    const FVector Direction(-FMath::Cos(A),0.,-FMath::Sin(A));
    const FRotator Pitch(FMath::RadiansToDegrees(A),0,0);
    for(int I=0;I<6;++I) Nodes[Id(1+I)]->SetRelativeLocationAndRotation(
        Trunnion+Direction*((Length-38.5)*I/5.),Pitch);
    Nodes[Id(7)]->SetRelativeLocation(Trunnion+Direction*Length);
    for(int I=0;I<2;++I){
        const int Side=I==0?1:-1;
        Nodes[Id(8+I)]->SetRelativeLocationAndRotation(FVector(561.,180.-Side*40.1,-60.72),
            FRotator(0.,0.,Side*84.*Open));
    }
}
}

