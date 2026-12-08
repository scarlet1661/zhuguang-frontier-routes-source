namespace BayGear
{
constexpr const TCHAR* Names[]={TEXT("Mount"),TEXT("Carrier"),TEXT("Box"),TEXT("Fork"),TEXT("RearCarrier"),TEXT("Brace"),TEXT("BraceSlide"),TEXT("Shoe"),TEXT("DoorIn"),TEXT("DoorOut")};
struct FBay {const TCHAR* Prefix; int Side; bool Rear;};
constexpr FBay Bays[]={{TEXT("BayGear"),1,false},{TEXT("BayGearPF"),-1,false},{TEXT("BayGearSA"),1,true},{TEXT("BayGearPA"),-1,true}};
constexpr double RearDrop=57.;
FString Key(const FBay& Bay,const TCHAR* Part){return FString(Bay.Prefix)+Part;}
FVector Place(const FBay& Bay,double X,double Y,double Z){
    return FVector(X-(Bay.Rear?1363.:0.),Bay.Side*(Y+(Bay.Rear?160.:0.)),Z-(Bay.Rear?RearDrop:0.));
}
void Install(AWayfarerMechanisms* Ship,TMap<FString,USceneComponent*>& Nodes,const TMap<FString,AActor*>& Actors)
{
    const TCHAR* Cassette=TEXT("/Game/K01FourGear918/Meshes/SM_K01_AftBayCassette");
    if(!FPackageName::DoesPackageExist(Cassette)) return;
    UStaticMesh* Well=LoadObject<UStaticMesh>(nullptr,Cassette);
    if(!ensure(Well))return;
    UStaticMesh* Mesh[UE_ARRAY_COUNT(Names)]{};
    for(int I=0;I<UE_ARRAY_COUNT(Names);++I){
        const TCHAR* Base=I<8?TEXT("/Game/K01ForeGear915/Meshes/SM_K01_Box_"):TEXT("/Game/K01ForeFoot908/Meshes/SM_K01_Box_");
        Mesh[I]=LoadObject<UStaticMesh>(nullptr,*(FString(Base)+Names[I]));
        if(!ensure(Mesh[I]))return;
    }
    const int Replaced[]={2177,2183,2184,2186,2187,2188,2189,2190,2191,2194,2195,2197,2198,2199,2200,2201,2202,
        2205,2206,2212,2214,2215,2216,2217,2218,2219,2222,2223,2225,2226,2227,2228,2229,2230,2444,2445,2446,2447};
    for(int N:Replaced){
        const auto* A=Actors.Find(FString::Printf(TEXT("part_%05d"),N));
        if(!ensure(A&&*A&&(*A)->GetRootComponent()))return;
    }
    for(const auto& Bay:Bays){
        auto Add=[&](const TCHAR* Name,UStaticMesh* Asset){
            const auto Id=Key(Bay,Name);
            auto* C=NewObject<UStaticMeshComponent>(Ship,FName(*Id));
            Ship->AddInstanceComponent(C);C->SetMobility(EComponentMobility::Movable);
            C->SetupAttachment(Ship->GetRootComponent());C->SetStaticMesh(Asset);
            C->SetRelativeLocation(Place(Bay,0.,0.,0.));
            C->SetRelativeScale3D(FVector(1.,Bay.Side,1.));
            C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->RegisterComponent();
            Nodes.Add(Id,C);
        };
        for(int I=0;I<UE_ARRAY_COUNT(Names);++I)Add(Names[I],Mesh[I]);
        if(Bay.Rear)Add(TEXT("Well"),Well);
    }
    for(int N:Replaced)Actors[FString::Printf(TEXT("part_%05d"),N)]->GetRootComponent()->SetVisibility(false);
}
double Phase(double Landing,double Begin,double End){
    const double T=FMath::Clamp((Landing-Begin)/(End-Begin),0.,1.);
    return T*T*(3.-2.*T);
}
void Pose(const TMap<FString,USceneComponent*>& Nodes,float Landing){
    if(!Nodes.Contains(Key(Bays[0],Names[0])))return;
    auto Angle=[](FVector2D V){return FMath::Atan2(V.Y,V.X);};
    auto Dir=[](double R){return FVector2D(FMath::Cos(R),FMath::Sin(R));};
    for(const auto& Bay:Bays){
        const double T=Phase(Landing,.38,1.)*(Bay.Rear?(103.9-RearDrop)/103.9:1.);
        const FVector2D Foot(562.+17.*Phase(T,.56,1.),-46.6-103.9*T);
        const FVector2D Ankle=Foot+FVector2D(-30.,0.),Heel=Foot+FVector2D(38.,0.);
        const FVector2D Root(548.,-46.6),StayRoot(586.,-46.6);
        const double A=FMath::DegreesToRadians(-68.)*T;
        const double B=UE_DOUBLE_PI+FMath::DegreesToRadians(65.)*T+FMath::DegreesToRadians(35.)*Phase(T,.72,1.);
        const FVector2D Main=Root+55.*Dir(A),Stay=StayRoot+51.*Dir(B);
        auto Set=[&](int I,FVector2D P,double R){
            Nodes[Key(Bay,Names[I])]->SetRelativeLocationAndRotation(Place(Bay,P.X,0.,P.Y),FRotator(FMath::RadiansToDegrees(R),0.,0.));
        };
        Set(1,Root,A);Set(2,Main,Angle(Ankle-Main));Set(3,Ankle,Angle(Ankle-Main));
        Set(4,StayRoot,B);Set(5,Stay,Angle(Heel-Stay));Set(6,Heel,Angle(Heel-Stay));Set(7,Foot,0.);
        for(int I=0;I<2;++I){
            const int Side=I==0?1:-1;
            const double Begin=I==0?0.:.032,End=I==0?.335:.365;
            const double Stroke=FMath::Clamp((double(Landing)-Begin)/(End-Begin),0.,1.);
            const double E=Stroke-.38*Stroke*(1.-Stroke);
            const double Open=E*E*E*(10.+E*(-15.+6.*E));
            Nodes[Key(Bay,Names[8+I])]->SetRelativeLocationAndRotation(Place(Bay,561.,180.-Side*40.1,-60.72),FRotator(0.,0.,Bay.Side*Side*92.*Open));
        }
    }
}
}
