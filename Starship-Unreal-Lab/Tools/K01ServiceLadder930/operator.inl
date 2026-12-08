bool AWayfarerMechanisms::InspectServiceStand(double Radius,double HalfHeight) const {
    const auto* P=Nodes.Find(PortService::Key(TEXT("Support")));
    auto* Box=P?Cast<UBoxComponent>(*P):nullptr;
    if(!Box || !Box->IsQueryCollisionEnabled())return false;
    const FTransform Hull=GetActorTransform();
    auto At=[&](double X,double Y,double Z){return Hull.TransformPosition(FVector(X,Y,Z));};
    FHitResult Hit;
    if(!Box->SweepComponent(Hit,At(144,-437,73.45+HalfHeight+2),At(144,-437,73.45+HalfHeight-2),
        Hull.GetRotation(),FCollisionShape::MakeCapsule(Radius,HalfHeight),false))return false;
    for(double X:{132.,156.}) if(!Box->LineTraceComponent(Hit,At(X,-437,76),At(X,-437,71),FCollisionQueryParams()))return false;
    return true;
}
double AWayfarerMechanisms::InspectServiceOperator(bool Show) {
    const FTransform Stance(FRotator(0,90,0),FVector(144,-437,73.45));
    auto* Cached=Nodes.Find(TEXT("Inspection930Operator"));
    auto* Worker=Cached?Cast<UPoseableMeshComponent>(*Cached):nullptr;
    if(!Show){if(Worker)Worker->SetVisibility(false);return -1.;}
    if(!Worker){
        auto* Skin=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Engineer216/Meshes/SK_Engineer_LOD0.SK_Engineer_LOD0"));
        if(!Skin)return -1.;
        Worker=NewObject<UPoseableMeshComponent>(this,TEXT("Inspection930Operator"));
        AddInstanceComponent(Worker);Worker->SetupAttachment(GetRootComponent());Worker->SetRelativeTransform(Stance);
        Worker->SetSkeletalMesh(Skin);Worker->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Worker->RegisterComponent();Nodes.Add(TEXT("Inspection930Operator"),Worker);
    }
    Worker->SetVisibility(true);
    auto* Mesh=CastChecked<USkeletalMesh>(Worker->GetSkinnedAsset());
    const auto& R=Mesh->GetRefSkeleton();TArray<FTransform> Ref;
    for(int I=0;I<R.GetNum();++I){int Parent=R.GetParentIndex(I);
        Ref.Add(Parent<0?R.GetRefBonePose()[I]:R.GetRefBonePose()[I]*Ref[Parent]);}
    double Error=0;
    const FVector Drawer=Nodes[PortService::Key(TEXT("Controller"))]->GetRelativeLocation();
    for(int Side:{-1,1}){
        const FName Upper=Side<0?TEXT("upperarm_l"):TEXT("upperarm_r");
        const FName Lower=Side<0?TEXT("lowerarm_l"):TEXT("lowerarm_r");
        const FName Hand=Side<0?TEXT("hand_l"):TEXT("hand_r");
        const int U=R.FindBoneIndex(Upper),L=R.FindBoneIndex(Lower),H=R.FindBoneIndex(Hand);
        if(U<0||L<0||H<0)return -2.;
        const FVector S=Ref[U].GetLocation(),E0=Ref[L].GetLocation(),W0=Ref[H].GetLocation();
        const FVector Palm=Stance.InverseTransformPosition(Drawer+FVector(-Side*15.,-8.,0.));
        const FVector W=Palm-FVector(16,0,0),SW=W-S,N=SW.GetSafeNormal();
        const double A=(E0-S).Size(),B=(W0-E0).Size(),D=SW.Size();
        if(D>A+B+.02 || D<FMath::Abs(A-B)-.02)return -3.;
        const double Along=(A*A-B*B+D*D)/(2*D);
        FVector Pole(0,Side*.65,-1);Pole=(Pole-N*FVector::DotProduct(Pole,N)).GetSafeNormal();
        const FVector E=S+Along*N+FMath::Sqrt(FMath::Max(0.,A*A-Along*Along))*Pole;
        auto Pose=[&](FName Bone,int I,FVector P,FVector OldDir,FVector Dir){
            FTransform X=Ref[I];X.SetLocation(P);
            X.SetRotation((FQuat::FindBetweenNormals(OldDir.GetSafeNormal(),Dir.GetSafeNormal())*X.GetRotation()).GetNormalized());
            Worker->SetBoneTransformByName(Bone,X,EBoneSpaces::ComponentSpace);
        };
        Pose(Upper,U,S,E0-S,E-S);Pose(Lower,L,E,W0-E0,W-E);
        const FVector PalmAxis=(W0-E0).GetSafeNormal();
        Pose(Hand,H,W,PalmAxis,FVector::ForwardVector);
        const FTransform Actual=Worker->GetBoneTransformByName(Hand,EBoneSpaces::ComponentSpace);
        Error=FMath::Max(Error,FVector::Distance(Actual.TransformPosition(Ref[H].InverseTransformPosition(W0+16.*PalmAxis)),Palm));
    }
    Worker->UpdateLODStatus();Worker->RefreshBoneTransforms();return Error;
}

