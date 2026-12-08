// Isolated Shipping fixture: attaches a predicted sky sample to each actual
// viewport capture. It does not move the observer, hide geometry or edit state.
Map ObserveWorld278(AWayfarerGameRuntime& R,APlayerController& PC)
{
    FVector Eye; FRotator Rotation; PC.GetPlayerViewPoint(Eye,Rotation);
    int W=0,H=0; PC.GetViewportSize(W,H);
    const double Fov=PC.PlayerCameraManager->GetFOVAngle();
    const auto Plan=WFWorldReference::Read(*R.Game,Eye);
    int Count=0;Map Actor;
    for(TActorIterator<AWayfarerWorldReference> It(R.GetWorld());It;++It){++Count;Actor=It->Inspect();}
    Check(TEXT("one initialized non-physical sky in Shipping"),Count==1&&B(Actor,"ready")&&B(Actor,"noCollision")&&B(Actor,"noShadow")&&B(Actor,"noNavigation"));
    List Disks;
    const auto View=Rotation.Quaternion();
    for(int I=0;Plan.Valid&&I<=Plan.Bodies.Num();++I){
        const bool Star=I==Plan.Bodies.Num();
        const auto& D=Star?Plan.Star:Plan.Bodies[I];
        const auto Local=View.UnrotateVector(D.Direction);
        Disks.Add(V(Make({{"id",Star?FString(TEXT("primary_star")):WFWorldReference::Definitions()[I].Id},
            {"cameraRay",Array({Local.X,Local.Y,Local.Z})},{"angularRadiusRad",D.AngularRadius},
            {"distanceM",D.DistanceMetres}})).Data);
    }
    return Make({{"actor",Actor?Actor:Make()},{"valid",Plan.Valid},{"reason",Plan.Reason},{"disks",Disks},{"width",W},{"height",H},{"horizontalFovDeg",Fov}});
}
