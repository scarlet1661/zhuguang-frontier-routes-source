// Sample real Shipping component transforms. Keep only neighbours of the reshaped
// inner half of each saddle. The outboard cheek, pin and ram are the existing parts.
if (RequestedFrame==TEXT("load-rise.png")) {
    UStaticMeshComponent* Platform=nullptr;
    TArray<UPrimitiveComponent*> Neighbours;
    for(TActorIterator<AActor> It(R.GetWorld());It;++It){
        TInlineComponentArray<UPrimitiveComponent*> Items(*It);
        for(auto* C:Items){
            if(!C->IsAttachedTo(R.Ship->GetRootComponent()))continue;
            if(It->ActorHasTag(TEXT("part_00494"))){Platform=Cast<UStaticMeshComponent>(C);continue;}
            if(It->ActorHasTag(TEXT("contact_0063")) || It->ActorHasTag(TEXT("part_00534")) ||
                It->ActorHasTag(TEXT("part_00540")) || It->ActorHasTag(TEXT("contact_0075")) ||
                It->ActorHasTag(TEXT("contact_0077")))continue;
            if(C->IsA<UStaticMeshComponent>() || C->IsA<UProceduralMeshComponent>())Neighbours.Add(C);
        }
    }
    if(!Need(Platform && Neighbours.Num()>200,TEXT("deck and vessel neighbours registered")))return Result(false);
    const FBox Region[]={
        FBox(FVector(94.73,1.35,-7.73),FVector(115.21,20.65,11.42)).ExpandBy(3.),
        FBox(FVector(-115.21,1.35,-7.73),FVector(-94.73,20.65,11.42)).ExpandBy(3.)};
    TMap<UPrimitiveComponent*,FTransform> Previous;
    TMap<UPrimitiveComponent*,FBox> LocalBounds;
    for(auto* C:Neighbours)LocalBounds.Add(C,C->CalcBounds(FTransform::Identity).GetBox());
    List Nearby;
    int32 SaddlePoseCount=0;
    auto Sample=[&](double Pose){
        ++SaddlePoseCount;
        const auto Deck=Platform->GetComponentTransform();
        for(auto* C:Neighbours){
            if(!C->IsVisible() && C->GetCollisionEnabled()==ECollisionEnabled::NoCollision)continue;
            const auto Xf=C->GetComponentTransform().GetRelativeTransform(Deck);
            const auto Box=LocalBounds[C].TransformBy(Xf);
            if(!Region[0].Intersect(Box) && !Region[1].Intersect(Box))continue;
            if(auto* Last=Previous.Find(C);Last && Xf.Equals(*Last,1.e-5))continue;
            Previous.Add(C,Xf);
            auto* SM=Cast<UStaticMeshComponent>(C);
            FString Asset=SM&&SM->GetStaticMesh()?SM->GetStaticMesh()->GetName():C->GetName();
            List Matrix;
            for(FVector Pt : {FVector::ZeroVector,FVector::ForwardVector,FVector::RightVector,FVector::UpVector}){
                const auto Vtx=Pt.IsNearlyZero()?Xf.GetTranslation():Xf.TransformVector(Pt);
                Matrix.Add(V(Vtx.X).Data);Matrix.Add(V(Vtx.Y).Data);Matrix.Add(V(Vtx.Z).Data);
            }
            Nearby.Add(V(Make({{"asset",Asset},{"pose",Pose},{"matrix",Matrix}})).Data);
        }
    };
    // At full extension test the complete vertical travel. Then retract the lift and
    // redeploy using the regular tick and the normal empty return height.
    R.Ship->SetDocked(true,true);
    for(int J=0;J<=164;++J){R.Ship->SetLift(FMath::Lerp(-1.635f,.01f,J/164.f),0.f);Sample(2.+J/164.);}
    R.Ship->SetLift(-1.635f,0.f);
    R.Ship->SetDocked(false);
    for(int J=0;J<1242;++J){R.Ship->Advance(.0025f);Sample(-R.Ship->GetExtension());}
    R.Ship->SetDocked(true);
    for(int J=0;J<1242;++J){R.Ship->Advance(.0025f);Sample(R.Ship->GetExtension());}
    Metrics.Add(V(Make({{"saddleSweepSamples",SaddlePoseCount},{"nearby",Nearby}})).Data);
}
