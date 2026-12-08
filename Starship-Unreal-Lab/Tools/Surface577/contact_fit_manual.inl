Map Console603(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot,bool=false)
{
    auto Fail=[](const TCHAR* Reason){return Make({{"passed",false},{"reason",FString(Reason)}});};
    auto PC=Cast<APlayerController>(Pilot.Controller);
    auto HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
    if(R.FixtureDirectory.IsEmpty()||!HUD||!HUD->ClickAuditButton(TEXT("title:resume")))return Fail(TEXT("isolated fixture"));
    auto W=R.Stations.Get();
    if(!W||!W->SetStellarContext(TEXT("belt_mine"),true))return Fail(TEXT("mine context"));
    auto Site=W->Resolve(TEXT("world/belt_mine"));
    USceneComponent* Frame=nullptr;
    UStaticMeshComponent *Query=nullptr,*Visual=nullptr;
    TInlineComponentArray<USceneComponent*> Components(W);
    for(auto C:Components){
        if(C->GetFName()==TEXT("WorldFrame"))Frame=C;
        if(!C->ComponentHasTag(TEXT("belt_mine/environment/middle/C00")))continue;
        if(C->ComponentHasTag(TEXT("MineEnvironmentContact571")))Query=Cast<UStaticMeshComponent>(C);
        if(C->ComponentHasTag(TEXT("MineEnvironment571")))Visual=Cast<UStaticMeshComponent>(C);
    }
    if(!Site||!Frame||!Query||!Visual||!Query->GetStaticMesh()||!Visual->GetStaticMesh()||
       Query->GetStaticMesh()->GetName()!=TEXT("SM_C00Notch_Query")||
       Visual->GetStaticMesh()->GetName()!=TEXT("SM_W04_Mine_RockMain_C00Notch")||
       Query->IsVisible()||Query->GetCollisionEnabled()!=ECollisionEnabled::QueryOnly||
       Visual->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)return Fail(TEXT("private runtime pair"));
    const auto X=Site->GetComponentTransform(),F=Frame->GetComponentTransform();
    const auto Hull=W->NavigationHull();
    List Results;
    bool Ok=true;
    auto Fly=[&](const TCHAR* Name,FVector A,FVector B,double Expected){
        const FVector Start=X.TransformPosition(A),End=X.TransformPosition(B),Dir=(End-Start).GetSafeNormal();
        const auto LocalDirection=F.InverseTransformVectorNoScale(Dir);
        // Use the exact upright yaw/pitch model flown by the manual controller.
        const FRotator Attitude=LocalDirection.Rotation();
        FWayfarerFlight Flight=R.Game->Flight;
        Flight.State=FWayfarerFlightSnapshot{};
        Flight.State.Dock.Empty();Flight.State.SceneContext=TEXT("belt_mine");
        Flight.State.Yaw=-FMath::DegreesToRadians(Attitude.Yaw);Flight.State.Pitch=FMath::DegreesToRadians(Attitude.Pitch);
        const FQuat Q=Flight.PresentationRotation(), WorldQ=F.GetRotation()*Q;
        const FVector P=(F.InverseTransformPosition(Start)-Q.RotateVector(Hull.GetCenter()))/100.;
        Flight.State.Position=FVector3f(P.Y,P.Z,-P.X);
        Flight.OriginPort=TEXT("belt_mine");Flight.Destination=TEXT("relay");Flight.Cruise=Flight.Docking=false;
        Flight.Speed=0;Flight.Persist=[](const FWayfarerFlightSnapshot&,bool){return true;};Flight.AdvanceVoyage=nullptr;
        Flight.PropulsionLimit=30;
        FHitResult Hit;
        const bool Touched=R.GetWorld()->SweepSingleByObjectType(Hit,Start,End,WorldQ,FCollisionObjectQueryParams(ECC_WorldStatic),
            FCollisionShape::MakeBox(Hull.GetExtent()),FCollisionQueryParams(SCENE_QUERY_STAT(NotchContactFit),false));
        FVector3f Initial=Flight.State.Position;
        double Distance=0;int32 Steps=0;
        for(;Steps<2400&&Distance<1000&&Flight.StopReason.IsEmpty();++Steps){
            Flight.Tick(1.f/30.f,true,FVector3f(0,0,1),true);
            Distance=(Flight.State.Position-Initial).Size();
        }
        const bool Stopped=Flight.StopReason==TEXT("collision_local")&&Flight.Speed==0;
        const bool Pass=Expected<0?(!Touched&&!Stopped&&Distance>=1000):
            (Touched&&Hit.GetComponent()==Query&&Stopped&&FMath::Abs(Hit.Distance/100.-Expected)<.25&&
             Distance<=Expected+.25&&Distance>=Expected-1.25);
        Ok&=Pass;
        Results.Add(V(Make({{"case",FString(Name)},{"passed",Pass},{"predictedContactM",Expected},
            {"hitC00",Touched&&Hit.GetComponent()==Query},{"worldSweepM",Touched?Hit.Distance/100.:-1.},
            {"manualTravelM",Distance},{"ticks",Steps},{"stopReason",Flight.StopReason},{"finalSpeed",Flight.Speed}})).Data);
    };
    /* CASES */
    return Make({{"passed",Ok},{"normalEntry",true},{"test",FString(TEXT("C00-private-manual"))},
        {"cases",Results},{"query",Query->GetStaticMesh()->GetPathName()},{"display",Visual->GetStaticMesh()->GetPathName()}});
}
