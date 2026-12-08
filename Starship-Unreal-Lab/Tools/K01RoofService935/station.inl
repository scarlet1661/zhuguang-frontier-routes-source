for(const TCHAR* Id:{TEXT("Station"),TEXT("Cover"),TEXT("Latch")}){
        const FString Name=FString(TEXT("SM_K01_Roof935"))+Id;
        auto* Mesh=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/K01Roof935/Meshes/")+Name+TEXT(".")+Name));
        if(!ensure(Mesh))return;
        const FString Tag=FString(TEXT("Vent935"))+Id;
        auto* M=NewObject<UStaticMeshComponent>(Ship,FName(*Tag));Ship->AddInstanceComponent(M);
        M->SetupAttachment(Ship->GetRootComponent());M->SetMobility(EComponentMobility::Movable);M->SetStaticMesh(Mesh);
        M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->SetCanEverAffectNavigation(false);
        if(Tag.EndsWith(TEXT("Cover")))M->SetRelativeLocation(@HINGE@);
        if(Tag.EndsWith(TEXT("Latch")))M->SetRelativeLocation(@LATCH@);
        M->RegisterComponent();N.Add(Tag,M);
    }
    auto Support=[&](FString Id,FVector P,FVector Ext,FQuat Rotation){
        auto* C=NewObject<UBoxComponent>(Ship,FName(*Id));Ship->AddInstanceComponent(C);C->SetupAttachment(Ship->GetRootComponent());
        C->SetBoxExtent(Ext);C->SetRelativeLocationAndRotation(P,Rotation);C->SetCollisionObjectType(ECC_WorldDynamic);
        C->SetCollisionResponseToAllChannels(ECR_Ignore);C->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
        C->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        C->SetCanEverAffectNavigation(false);C->RegisterComponent();N.Add(Id,C);
    };
    Support(Key(TEXT("Support")),FVector(259,-301,325.65),FVector(35,32,2),FQuat::Identity);
    Support(TEXT("Vent935Heel"),FVector(340,-341,309.45),FVector(14,11,2),FQuat::Identity);
    Support(TEXT("Vent935Step"),FVector(307,-332,317.55),FVector(17,14,2),FQuat::Identity);
    const FVector Walk[]={@WALK@};
    for(int i=1;i<UE_ARRAY_COUNT(Walk);++i){
        const FVector A=Walk[i-1],B=Walk[i];
        const double Pitch=FMath::Atan2(A.Z-B.Z,A.X-B.X);
        const double Roll=FMath::Atan(B.X>225?0.:B.X>=130?.15:.058);
        const FQuat Q=FQuat(FVector::RightVector,-Pitch)*FQuat(FVector::ForwardVector,Roll);
        const FVector Centre=(A+B)*.5-FVector(0,0,4.6);
        Support(FString::Printf(TEXT("Vent935Walk%02d"),i),Centre,FVector(FVector::Dist(A,B)*.5+.08,22.,2.),Q);
    }
}
const FVector NodesUp[]={@ASCENT@};
