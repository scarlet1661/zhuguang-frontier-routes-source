// One natural hub -> mine trip. Freeze simulation only for same-pose image pairs.
// No OS input; independent fixture. Swap old/new rock only while simulation is held.
// Isolated diagnosis: keep installed assets, vary only the fixed secondary light; never publish this binary.
Map Surface577Supports(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 static bool Launched=false,Pairing=false,Pending=false;static int Group=0,Variant=0,Warm=0;
 static double Total=0;static FString Name;static List Images,Times;
 static Map Pose,Exposure,EnvironmentChecks=Make({});static TArray<UStaticMeshComponent*> Visuals;
 static TStrongObjectPtr<UStaticMesh> Before,After;static List Bindings,DeviceBindings;
 static TArray<UStaticMeshComponent*> Devices,Queries;static TArray<TStrongObjectPtr<UStaticMesh>> OldDevices,NewDevices;
 static UStaticMeshComponent* PadVisual=nullptr;static UBoxComponent* PadQuery=nullptr;
 static FVector PadCenter;static FTransform PadInitialTransform;static double HullMinZ=0;
 static TArray<UStaticMeshComponent*> Supports;
 static UDirectionalLightComponent* Fill=nullptr;static UDirectionalLightComponent* SunLight=nullptr;static float FillInitial=0;
 auto Show=[&](bool Candidate){for(auto* C:Supports){C->SetVisibility(true);C->SetHiddenInGame(false);}};
 auto Site=[&](){return R.Stations->Resolve(TEXT("world/belt_mine"));};
 auto ViewSite=[&](){
  // Use the normal mouse-look path: a player can turn the external orbit toward
  // the north worksite. Do not teleport the camera or move the environment.
  const FVector Target=Site()->GetComponentTransform().TransformPosition(FVector(0,10000,1000));
  FVector D=-Target.GetSafeNormal();D.Z=.16;D.Normalize();const auto Current=Pilot.OrbitState().Direction;
  const double Turn=FMath::FindDeltaAngleRadians(FMath::Atan2(Current.Y,Current.X),FMath::Atan2(D.Y,D.X));
  Pilot.ApplyLookDelta(-Turn/.025,(FMath::Asin(D.Z)-FMath::Asin(Current.Z))/.025,true);Pilot.UpdateOrbit(0,true);
 };
 auto Record=[&](const char* Key,bool OK){Set(EnvironmentChecks,Key,OK);Check(UTF8_TO_TCHAR(Key),OK);return OK;};
 auto End=[&](bool OK){Show(true);if(Fill)Fill->SetIntensity(FillInitial);return Make({{"passed",OK},{"normalEntry",ActionsDone},{"arrived",G.Session.Dock()==TEXT("belt_mine")},
  {"checks",EnvironmentChecks},{"samples",Images},{"parts",Bindings},{"equipment",DeviceBindings},{"lightingProbe",true},{"testOnly",true},{"restored",Fill&&FMath::IsNearlyEqual(Fill->Intensity,FillInitial)},{"environment",R.Stations->AuditMineEnvironment571()},{"simulationSeconds",Total},
  {"padHullMinZ",HullMinZ},{"padTopCm",PadCenter.Z+25},{"padBottomCm",PadCenter.Z-25},
  {"personalSaveAccessed",false},{"simulationHeldOnlyForPairs",true}});};
 auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
 auto Sync=[&](){const auto Feet=Pilot.GetActorLocation()-FVector(0,0,92);G.Feet=FVector3f(Feet.Y,Feet.Z,Feet.X)*.01f;
  G.SetPresentationView(Pilot.External,Pilot.Seated);R.RefreshInput();};
 if(!ActionsDone){
  if(!HUD->ClickAuditButton(TEXT("title:resume"))||G.Session.Dock()!=TEXT("outer_hub")||Pilot.HasVesselSeat())return Fail(TEXT("surface577 synthetic K01 hub entry"));
  G.ClosePanel();Pilot.SetExternal(false);
  Pilot.SetActorLocation(AWayfarerMechanisms::Unity(0,0,5.9)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
  Pilot.ToggleSeat();if(!Pilot.Seated)return Fail(TEXT("surface577 installed seat eye"));
  Pilot.SetActorTickEnabled(false);Sync();
  TArray<UStaticMeshComponent*> All;R.Stations->GetComponents(All);
  for(auto* C:All)if(C->ComponentTags.Contains(TEXT("belt_mine/foundation574/rock00")))Visuals.Add(C);
  if(!Record("oneNativeSurface",Visuals.Num()==1&&B(R.Stations->AuditMineEnvironment571(),"passed")))return End(false);
  Before.Reset(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/World428/Foundation574/Meshes/SM_W14_MotherRock")));
  After.Reset(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/World428/Foundation574/Meshes/SM_W14_MotherRock")));
  if(!Before.IsValid()||!After.IsValid()||Before.Get()!=After.Get()||Visuals[0]->GetStaticMesh()!=After.Get()||Visuals[0]->OverrideMaterials.Num())
   return Fail(TEXT("surface577 reviewed candidate really staged; baseline retained"));
  Bindings.Add(V(Make({{"before",Before->GetPathName()},{"after",After->GetPathName()},
   {"component",Visuals[0]->GetPathName()},{"relativeTransform",Visuals[0]->GetRelativeTransform().ToString()}})).Data);
  for(int Number:{1,2}){
   const FString Id=FString::Printf(TEXT("belt_mine/%03d"),Number);
   UStaticMeshComponent* Device=nullptr;UStaticMeshComponent* Query=nullptr;
   for(auto* C:All){if(C->ComponentTags.Contains(FName(*(Id+TEXT("/finish563")))))Device=C;
    if(C->ComponentTags.Contains(FName(*Id)))Query=C;}
   if(!Device||!Query||Device->GetCollisionEnabled()!=ECollisionEnabled::NoCollision||Device->OverrideMaterials.Num())return Fail(TEXT("surface577 equipment pair"));
   const FString MeshName=Device->GetStaticMesh()->GetName();
   auto* Old=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/World428/Finish563/Meshes/")+MeshName));
   auto* New=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/World428/Connections577/Meshes/")+MeshName));
   if(!Old||!New||Device->GetStaticMesh()!=New||Query->GetStaticMesh()->GetName()!=MeshName||Query->GetStaticMesh()==New)return Fail(TEXT("surface577 native equipment staged with old query"));
   Devices.Add(Device);Queries.Add(Query);OldDevices.Emplace(Old);NewDevices.Emplace(New);
   DeviceBindings.Add(V(Make({{"id",Id},{"before",Old->GetPathName()},{"after",New->GetPathName()},
    {"query",Query->GetStaticMesh()->GetPathName()},{"noVisualCollision",true}})).Data);
  }
  for(auto* C:All)if(C->ComponentTags.Contains(TEXT("belt_mine/pad577/surface")))PadVisual=C;
  if(!PadVisual)return Fail(TEXT("surface577 tagged berth visual"));
  PadQuery=Cast<UBoxComponent>(PadVisual->GetAttachParent());
  // ConfigureSurfaceHull adjusts the pad after InitializeOuterPorts. Verify
  // its authoritative hull clearance rule, not the constructor's -190 datum.
  HullMinZ=R.Stations->NavigationHull().Min.Z;
  const double Floor=FMath::Min(-165.,HullMinZ-2.);
  PadCenter=FVector(0,0,Floor-25);
  if(!PadQuery||!PadQuery->GetUnscaledBoxExtent().Equals(FVector(7000,6000,25))||
    Floor< -185||!PadQuery->GetRelativeLocation().Equals(PadCenter)||PadVisual->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)
   return Fail(TEXT("surface577 original pad contact geometry"));
  PadInitialTransform=PadQuery->GetRelativeTransform();
  if(PadVisual->GetMaterial(0)->GetPathName()!=TEXT("/Game/World428/PadSurface577/MI_W14_Berth.MI_W14_Berth"))
   return Fail(TEXT("surface577 accepted pad material retained"));
  for(const TCHAR* Suffix:{TEXT("N"),TEXT("S")}){
   const FString Id=FString(TEXT("belt_mine/pad577/base"))+Suffix;UStaticMeshComponent* Found=nullptr;
   for(auto* C:All)if(C->ComponentTags.Contains(FName(*Id)))Found=C;
   const FString Asset=FString(TEXT("/Game/World428/Pad577/Meshes/SM_W14_PadBase"))+Suffix;
   if(!Found||Found->GetStaticMesh()->GetPathName()!=Asset+TEXT(".")+FPaths::GetBaseFilename(Asset)||
      Found->GetCollisionEnabled()!=ECollisionEnabled::NoCollision||Found->OverrideMaterials.Num())
    return Fail(TEXT("surface577 native visual-only support"));
   Supports.Add(Found);
  }
  int DirectionalCount=0;
  for(TActorIterator<AActor> It(R.GetWorld());It;++It){
   TInlineComponentArray<UDirectionalLightComponent*> LS(*It);for(auto* C:LS)if(C->IsVisible()&&C->Intensity>0){
    ++DirectionalCount;
    if(It->GetName()==TEXT("DirectionalLight_1"))Fill=C;
    if(It->GetName()==TEXT("DirectionalLight_0"))SunLight=C;
   }
  }
  if(!Fill||!SunLight||DirectionalCount!=2||!FMath::IsNearlyEqual(Fill->Intensity,1.2f,.001f)||
    !FMath::IsNearlyEqual(SunLight->Intensity,1.1f,.001f)||Fill->ForwardShadingPriority!=0||SunLight->ForwardShadingPriority!=1)
   return Fail(TEXT("lighting577 fixed secondary"));
  FillInitial=Fill->Intensity;
  Record("supportNoCollisionAtEntry",Supports.Num()==2);
  Record("originalPadContact",true);ActionsDone=true;return {};
 }
 const float Dt=FMath::Min(R.GetWorld()->GetDeltaSeconds(),.1f);Sync();
 if(!Pairing){Total+=Dt;R.Simulate(Dt);R.RefreshInput();if(Pilot.External)Pilot.UpdateOrbit(Dt);}
 // The audit owns the normal tick, so it must also execute the production
 // cabin presentation update (otherwise the instrument keeps the title state).
 if(R.Cabin)R.Cabin->Apply(G,Dt,R.VesselBoardingExtension());
 PC->PlayerCameraManager->UpdateCamera(0);
 if(G.Flight.SaveFailed||!G.Flight.StopReason.IsEmpty()||Total>150)return Fail(TEXT("surface577 route and new native sweeps clear"));
 if(!Launched){if(!G.ChooseDestination(TEXT("belt_mine"))||!G.Travel())return Fail(TEXT("surface577 ordinary departure"));Launched=true;return {};}
 const auto Snap=G.TransitPresentation();
 if(Group==1&&G.Session.Dock()==TEXT("belt_mine")){
  bool SameQueries=true;for(int i=0;i<Queries.Num();++i)SameQueries&=Queries[i]->GetStaticMesh()->GetPathName()==S(DeviceBindings[i]->AsObject(),"query")&&
   Devices[i]->GetCollisionEnabled()==ECollisionEnabled::NoCollision;
  const bool PadSame=PadQuery&&PadQuery->GetUnscaledBoxExtent().Equals(FVector(7000,6000,25))&&
   PadQuery->GetRelativeTransform().Equals(PadInitialTransform)&&PadQuery->GetCollisionResponseToChannel(ECC_Pawn)==ECR_Block&&
   PadVisual->GetCollisionEnabled()==ECollisionEnabled::NoCollision;
  if(!Record("padCollisionUnchanged",PadSame))return End(false);
  bool SupportClear=Supports.Num()==2;for(auto* C:Supports)SupportClear&=C->GetCollisionEnabled()==ECollisionEnabled::NoCollision&&C->IsVisible()&&!C->bHiddenInGame;
  if(!Record("supportNoCollisionAtArrival",SupportClear))return End(false);
  Record("originalEquipmentQueries",SameQueries);Record("sameRouteArrived",G.Session.Dock()==TEXT("belt_mine"));
  return End(SameQueries&&B(EnvironmentChecks,"sameRouteArrived"));}
 if(Group==1)return {};
 if(!Pairing){
  const double Range=Site()->GetComponentTransform().InverseTransformPosition(Pilot.Camera->GetComponentLocation()).Size();
  const bool Ready=Group==0?(Snap.Phase==TEXT("orbital_arrive")&&Range<=70000.):G.Session.Dock()==TEXT("belt_mine");
  if(!Ready)return {};
  if(!B(R.Stations->AuditMineEnvironment571(),"passed"))return Fail(TEXT("surface577 destination context active"));
  Pilot.SetExternal(true);
  if(Group==0)ViewSite();else{
   FVector D=Site()->GetComponentTransform().TransformVectorNoScale(FVector(1,-1,.35).GetSafeNormal());
   const auto Current=Pilot.OrbitState().Direction;
   const double Turn=FMath::FindDeltaAngleRadians(FMath::Atan2(Current.Y,Current.X),FMath::Atan2(D.Y,D.X));
   Pilot.ApplyLookDelta(-Turn/.025,(FMath::Asin(D.Z)-FMath::Asin(Current.Z))/.025,true);
   bool Zoomed=false;
   if(Pilot.InputComponent)for(auto& Binding:Pilot.InputComponent->AxisKeyBindings)
    if(Binding.AxisKey==EKeys::MouseWheelAxis){Binding.AxisDelegate.Execute(-100.f);Zoomed=true;break;}
   if(!Zoomed||!FMath::IsNearlyEqual(Pilot.OrbitDistance(),16000.f,.1f))return Fail(TEXT("surface577 ordinary wheel binding"));
   Pilot.UpdateOrbit(0,true);
  }
  Sync();PC->PlayerCameraManager->UpdateCamera(0);
  FHitResult Hit;FCollisionQueryParams Q(SCENE_QUERY_STAT(Surface577),true);
  const auto ST=Site()->GetComponentTransform();
  const bool HitRock=Visuals[0]->LineTraceComponent(Hit,ST.TransformPosition(FVector(0,0,2000)),ST.TransformPosition(FVector(0,0,-25000)),Q);
  if(!Record("foundationQueryHit",HitRock&&FMath::Abs(ST.InverseTransformPosition(Hit.ImpactPoint).Z+600.)<1.))return End(false);
  Pairing=true;Variant=0;Warm=0;Pose=Clone(G.Session.Data());Show(false);return {};
 }
 if(!Equal(V(Pose).Data,V(G.Session.Data()).Data))return Fail(TEXT("surface577 paired state unchanged"));
 ++Warm;if(Warm>=60&&Warm<90)Times.Add(WFData::V(double(R.GetWorld()->GetDeltaSeconds())*1000.).Data);
 if(Warm<90)return {};
 if(!Pending){
  auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;if(!VC||!VC->Viewport)return Fail(TEXT("surface577 ordinary viewport"));
  FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
  FVector Eye;FRotator Rot;auto* View=LP->CalcSceneView(&Family,Eye,Rot,VC->Viewport);if(!View)return Fail(TEXT("surface577 actual camera"));
  const auto& PP=View->FinalPostProcessSettings;auto Current=Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}});
  if(Variant==0)Exposure=Current;else if(!Equal(V(Exposure).Data,V(Current).Data))return Fail(TEXT("surface577 same exposure settings"));
  const TCHAR* Names[]={TEXT("light-baseline"),TEXT("light-fill-quarter"),TEXT("light-fill-off")};Name=Names[Variant];
  List QueryStates;for(auto* Q:Queries)QueryStates.Add(V(Make({{"asset",Q->GetStaticMesh()->GetPathName()},
   {"transform",Q->GetComponentTransform().ToString()},{"collision",int(Q->GetCollisionEnabled())}})).Data);
  List SupportStates;for(auto* C:Supports)SupportStates.Add(V(Make({{"asset",C->GetStaticMesh()->GetPathName()},
   {"transform",C->GetRelativeTransform().ToString()},{"collision",int(C->GetCollisionEnabled())},{"visible",C->IsVisible()&&!C->bHiddenInGame}})).Data);
  Images.Add(V(Make({{"file",Name+TEXT(".png")},{"variant",Variant},{"fillIntensity",Fill->Intensity},{"fillRotation",Fill->GetComponentRotation().ToString()},{"sunIntensity",SunLight->Intensity},{"sunRotation",SunLight->GetComponentRotation().ToString()},{"camera",Eye.ToString()},{"rotation",Rot.ToString()},
   {"fov",Pilot.Camera->FieldOfView},{"exposure",Current},{"state",Pose},{"external",Pilot.External},{"seated",Pilot.Seated},
   {"rangeCm",Site()->GetComponentTransform().InverseTransformPosition(Eye).Size()},
   {"phase",Snap.Phase},{"phaseProgress",Snap.PhaseProgress},{"frameDeltasMs",Times},
   {"supports",SupportStates},{"padMaterial",PadVisual->GetMaterial(0)->GetPathName()},{"padMesh",PadVisual->GetStaticMesh()->GetPathName()},
   {"padTransform",PadVisual->GetRelativeTransform().ToString()},{"padCollision",int(PadVisual->GetCollisionEnabled())},
   {"padQueryTransform",PadQuery->GetRelativeTransform().ToString()},{"padQueryExtent",PadQuery->GetUnscaledBoxExtent().ToString()},
   {"siteRoot",Site()->GetComponentTransform().ToString()},{"queries",QueryStates},
   {"siteCameraCm",Site()->GetComponentTransform().InverseTransformPosition(Eye).ToString()},
   {"orbitManuallyTurned",Pilot.External&&Pilot.OrbitState().Manual}})).Data);
  ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};return Fail(TEXT("surface577 screenshot written"));}
 Pending=false;Warm=0;Times.Empty();
 if(Variant<2){++Variant;Fill->SetIntensity(FillInitial*(Variant==1?.25f:0.f));return {};}
 Fill->SetIntensity(FillInitial);++Group;Variant=0;
 Pairing=false;return {};
}
