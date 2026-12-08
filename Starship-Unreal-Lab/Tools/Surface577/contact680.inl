Map Console603(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot,bool=false)
{
 auto Fail=[](const TCHAR* Why){return Make({{"passed",false},{"reason",FString(Why)}});};
 auto* PC=Cast<APlayerController>(Pilot.Controller);auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
 if(!Check(TEXT("C00 cooked hull query 680"),HUD&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume"))))return Fail(TEXT("fixture"));
 auto* W=R.Stations.Get(); if(!W)return Fail(TEXT("world"));
 const auto Previous=R.Game->LocalSceneContext();const bool Enabled=!R.Game->Flight.State.SceneContext.IsEmpty();
 if(!W->SetStellarContext(TEXT("belt_mine"),true))return Fail(TEXT("context"));
 ON_SCOPE_EXIT{W->SetStellarContext(Previous,Enabled);};
 auto* Site=W->Resolve(TEXT("world/belt_mine"));USceneComponent* Frame=nullptr;
 UStaticMeshComponent *Query=nullptr,*Visual=nullptr;
 TInlineComponentArray<USceneComponent*> Components(W);
 for(auto* C:Components){
   if(C->GetFName()==TEXT("WorldFrame"))Frame=C;
   if(!C->ComponentHasTag(TEXT("belt_mine/environment/middle/C00")))continue;
   if(C->ComponentHasTag(TEXT("MineEnvironmentContact571")))Query=Cast<UStaticMeshComponent>(C);
   if(C->ComponentHasTag(TEXT("MineEnvironment571")))Visual=Cast<UStaticMeshComponent>(C);
 }
 if(!Frame||!Site||!Query||!Visual||Query->GetCollisionEnabled()!=ECollisionEnabled::QueryOnly||
    !Query->GetStaticMesh()||!Visual->GetStaticMesh()||!Visual->GetStaticMesh()->GetName().EndsWith(TEXT("C00Notch")))return Fail(TEXT("C00 pair"));
 const auto X=Site->GetComponentTransform(),F=Frame->GetComponentTransform();const FBox Hull=W->NavigationHull();
 List Cases;
 auto Run=[&](const TCHAR* Name,FVector A,FVector B){
   const FVector Start=X.TransformPosition(A),End=X.TransformPosition(B);const FQuat Local=(B-A).Rotation().Quaternion();
   const FQuat WorldRot=X.GetRotation()*Local,HullRot=F.GetRotation().Inverse()*WorldRot;
   auto State=[&](FVector Centre){
     const auto Pos=F.InverseTransformPosition(Centre-WorldRot.RotateVector(Hull.GetCenter()))/100.;
     FWayfarerFlightSnapshot S;S.SceneContext=TEXT("belt_mine");S.Position=FVector3f(Pos.Y,Pos.Z,-Pos.X);return S;
   };
   const auto From=State(Start),To=State(End);
   FHitResult Hit;FCollisionQueryParams Params(SCENE_QUERY_STAT(C00CookedHull),false);
   const bool Touched=R.GetWorld()->SweepSingleByObjectType(Hit,Start,End,WorldRot,FCollisionObjectQueryParams(ECC_WorldStatic),FCollisionShape::MakeBox(Hull.GetExtent()),Params);
   const bool Allowed=W->SurfaceClearance(From,To,&HullRot,&HullRot);
   Query->SetCollisionEnabled(ECollisionEnabled::NoCollision);
   const bool Without=W->SurfaceClearance(From,To,&HullRot,&HullRot);
   Query->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
   Cases.Add(V(Make({{"id",FString(Name)},{"clear",Allowed},{"clearWithoutC00",Without},{"hit",Touched},
      {"firstHitIsC00",Touched&&Hit.GetComponent()==Query},{"travelM",Touched?Hit.Distance/100.:-1.},
      {"siteHit",Touched?X.InverseTransformPosition(Hit.ImpactPoint).ToString():FString()}})).Data);
 };
 /* PATHS */
 return Make({{"passed",true},{"restored",Query->GetCollisionEnabled()==ECollisionEnabled::QueryOnly},
   {"cases",Cases},{"hullMin",Hull.Min.ToString()},{"hullMax",Hull.Max.ToString()},
   {"display",Visual->GetStaticMesh()->GetPathName()},{"query",Query->GetStaticMesh()->GetPathName()}});
}
