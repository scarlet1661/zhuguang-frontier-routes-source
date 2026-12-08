// Only included in the restored NullRHI audit host, never in the product module.
auto Camera385=[&]()->Map {
    auto* PC=Cast<APlayerController>(R.Player->GetController());
    if(!PC||R.PursuitPractice.IsSet())return Make({{"passed",false}});
    const auto Campaign=Json(R.Game->Session.Data());
    const bool WasStarted=R.Game->Started;
    const auto PriorView=PC->GetViewTarget();
    // This reused pre-MAIN333 map lacks the shelf. Exercise the production
    // locker code with its installed anchor and mesh; Shipping tests the map.
    AActor* Bay=R.GetWorld()->SpawnActor<AActor>();
    auto* BayRoot=NewObject<USceneComponent>(Bay);
    Bay->SetRootComponent(BayRoot);Bay->AddInstanceComponent(BayRoot);BayRoot->RegisterComponent();
    Bay->Tags.Add(TEXT("WayfarerKitBay"));
    Bay->SetActorLocationAndRotation(FVector(-929.5,229,13),FRotator(0,-90,0));
    R.Game->Started=false;
    ON_SCOPE_EXIT {R.EndPursuitPractice();Bay->Destroy();R.Game->Started=WasStarted;};
    R.StartPursuitPractice(TEXT("patch"));
    auto* Camera=Cast<ACameraActor>(PC->GetViewTarget());
    if(!Camera||!R.PursuitPractice.IsSet())return Make({{"passed",false}});
    auto& P=R.PursuitPractice.GetValue();
    bool Ok=true;int Cases=0;
    for(double Yaw:{-170.,-45.,0.,45.,170.}){
        P.Heading=FRotator(12,Yaw,0);const auto Position=P.Run.Hauler.Position;
        R.UpdatePursuitPractice(0,FVector3f::ZeroVector,0);
        Ok &= Camera->GetActorLocation().Equals(FVector(-4000,0,1100),.01)&&
            Camera->GetActorRotation().Equals(FRotator(-9,0,0),.001)&&
            FMath::IsNearlyEqual(Camera->GetCameraComponent()->FieldOfView,64.f)&&
            P.Run.Hauler.Position==Position;++Cases;
    }
    const auto Pose=Camera->GetActorTransform();const double Clock=P.Elapsed;
    P.Paused=true;R.UpdatePursuitPractice(.1f,FVector3f(1,0,0),1);
    const bool Frozen=Camera->GetActorTransform().Equals(Pose,.001)&&P.Elapsed==Clock;
    P.Patch->ConsoleView=true;R.UpdatePursuitPractice(0,FVector3f::ZeroVector,0);
    const bool Console=!Camera->GetActorLocation().Equals(Pose.GetLocation(),1);
    P.Patch->ConsoleView=false;P.Patch->LockerView=true;R.UpdatePursuitPractice(0,FVector3f::ZeroVector,0);
    const bool Locker=!Camera->GetActorLocation().Equals(Pose.GetLocation(),1);
    P.Patch->LockerView=false;R.UpdatePursuitPractice(0,FVector3f::ZeroVector,0);
    const bool Returned=Camera->GetActorTransform().Equals(Pose,.001);
    R.StartPursuitPractice(TEXT("limp"));
    const FVector OldEye(-3500,-3200,1550);
    const bool Other=Camera->GetActorLocation().Equals(OldEye,.01)&&
        Camera->GetActorRotation().Equals((FVector(180,0,120)-OldEye).Rotation(),.001);
    R.EndPursuitPractice();
    const bool Restored=!R.PursuitPractice.IsSet()&&PC->GetViewTarget()==PriorView&&Campaign==Json(R.Game->Session.Data());
    return Make({{"passed",Ok&&Frozen&&Console&&Locker&&Returned&&Other&&Restored},
        {"headings",Cases},{"pauseFrozen",Frozen},{"consolePriority",Console},{"lockerPriority",Locker},
        {"returnSamePose",Returned},{"otherPracticeUnchanged",Other},{"campaignRestored",Restored},{"syntheticShelfAnchor",true}});
};
Set(Measurements,"camera385",Camera385());
