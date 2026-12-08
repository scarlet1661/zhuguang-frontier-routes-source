// Explicit ordinary-client comparison, one synthetic haven -> meadow voyage.
Map Meadow544(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 struct FPart {TStrongObjectPtr<UStaticMeshComponent> Component;TStrongObjectPtr<UStaticMesh> Before,After;FTransform Pose;bool Shadow;};
 static TArray<FPart> Parts;static List Images,Bindings;static Map PairState,Exposure;
 static bool Launched=false,Frozen=false,Compared=false,Applied=false,Pending=false,StationTick=true;
 static int Step=0,Warm=0;static double Total=0,Distance=0;static FTransform Eye;static float Fov=52;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
 if(!HUD)return {};
 auto Restore=[&](){for(auto& P:Parts){P.Component->SetStaticMesh(P.After.Get());P.Component->EmptyOverrideMaterials();}
  if(Frozen){Pilot.SetActorTickEnabled(true);R.Stations->SetActorTickEnabled(StationTick);Frozen=false;}};
 auto End=[&](bool OK){Restore();bool Restored=Parts.Num()==5;for(auto& P:Parts)Restored&=P.Component->GetStaticMesh()==P.After.Get();
  return Make({{"passed",OK&&Restored},{"normalEntry",ActionsDone},{"comparisonOnly",true},{"meshesRestored",Restored},
   {"samples",Images},{"parts",Bindings},{"arrived",G.Session.Dock()==TEXT("meadow")},{"naturalNavigationUntilHold",true},
   {"observerCamera","actual C03 default exterior at first local approach <=95m"},{"elapsedSimulationSeconds",Total},
   {"personalSaveAccessed",false},{"manualHelmTest",false}});};
 auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
 auto Sync=[&](){const auto Feet=Pilot.GetActorLocation()-FVector(0,0,92);G.Feet=FVector3f(Feet.Y,Feet.Z,Feet.X)*.01f;G.SetPresentationView(Pilot.External,Pilot.Seated);R.RefreshInput();};
 if(!ActionsDone){
  if(!HUD->ClickAuditButton(TEXT("title:resume"))||!R.Stations||!R.VesselPlayerRoot.IsValid()||!R.VesselBinding||!R.VesselBinding->IsC03()||G.Session.Dock()!=TEXT("haven"))return Fail(TEXT("meadow544 normal synthetic entry"));
  G.ClosePanel();Pilot.SetExternal(false);Pilot.SetActorTickEnabled(true);
  Pilot.SetActorLocation(R.VesselPlayerRoot->GetComponentTransform().TransformPosition(FVector(830,-72,100))+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
  const auto Rot=(Pilot.VesselSeatAim()-Pilot.Camera->GetComponentLocation()).Rotation();PC->SetControlRotation(Rot);Pilot.Camera->SetWorldRotation(Rot);Sync();
  if(R.InteractionTarget()!=TEXT("seat"))return Fail(TEXT("meadow544 real seat reachable"));R.Interact();
  if(!Pilot.Seated)return Fail(TEXT("meadow544 actual seated state"));Pilot.SetExternal(true);Pilot.ResetOrbit();Sync();
  for(const TCHAR* Id:{TEXT("wpart_01464"),TEXT("wpart_01475"),TEXT("wpart_01480"),TEXT("wpart_01481"),TEXT("wpart_01483")}){
   UStaticMeshComponent* C=nullptr;int Count=0;
   for(TActorIterator<AActor> It(R.GetWorld());It;++It)if(It->ActorHasTag(TEXT("WorldRuntime"))&&It->ActorHasTag(FName(Id))){C=Cast<UStaticMeshComponent>(It->GetRootComponent());++Count;}
   const FString New=FString(TEXT("/Game/Wayfarer/Meadow540/Meshes/SM_W07_"))+Id;
   if(Count!=1||!C||C->GetStaticMesh()->GetPathName()!=New+TEXT(".")+FString(TEXT("SM_W07_"))+Id||C->GetCollisionEnabled()!=ECollisionEnabled::NoCollision||C->OverrideMaterials.Num()!=0)return Fail(TEXT("meadow544 five installed private visual actors"));
   const FString Old=FString(TEXT("/Game/Wayfarer/Runtime/World/Meshes/"))+(FString(Id)==TEXT("wpart_01483")?TEXT("batch_009_"):TEXT("batch_008_"))+Id;
   auto* M=LoadObject<UStaticMesh>(nullptr,*Old);if(!M||!C->GetStaticMesh()->GetRenderData()||!M->GetRenderData())return Fail(TEXT("meadow544 comparison assets cooked"));
   FPart P;P.Component.Reset(C);P.Before.Reset(M);P.After.Reset(C->GetStaticMesh());P.Shadow=C->CastShadow;Parts.Add(MoveTemp(P));
   Bindings.Add(V(Make({{"id",FString(Id)},{"baseline",M->GetPathName()},{"candidate",C->GetStaticMesh()->GetPathName()},
    {"material",C->GetMaterial(0)->GetPathName()},{"noCollision",true},{"slot",C->GetStaticMesh()->GetStaticMaterials()[0].MaterialSlotName.ToString()}})).Data);
  }
  ActionsDone=true;return {};
 }
 if(!Frozen){
  const float Dt=FMath::Min(R.GetWorld()->GetDeltaSeconds(),.1f);Total+=Dt;Sync();R.Simulate(Dt);if(R.Cabin)R.Cabin->Apply(G,Dt,R.VesselBoardingExtension());R.RefreshInput();
  if(G.Flight.SaveFailed||!G.Flight.StopReason.IsEmpty()||Total>280)return Fail(TEXT("meadow544 natural navigation remains bounded"));
  if(!Launched){if(Total<2)return {};if(!G.ChooseDestination(TEXT("meadow"))||!G.Travel())return Fail(TEXT("meadow544 destination and travel"));Launched=true;return {};}
  if(Compared){if(G.Session.Dock()==TEXT("meadow"))return End(true);return {};}
  if(G.Session.Dock()==TEXT("meadow"))return Fail(TEXT("meadow544 approach view not skipped"));
  if(G.Flight.State.StellarTransfer||G.Flight.State.SceneContext!=TEXT("meadow")||G.Flight.Distance()>95)return {};
  Distance=G.Flight.Distance();if(Distance<80)return Fail(TEXT("meadow544 first normal 95m sample"));
  Eye=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;PairState=Clone(G.Session.Data());
  for(auto& P:Parts)P.Pose=P.Component->GetComponentTransform();
  StationTick=R.Stations->IsActorTickEnabled();R.Stations->SetActorTickEnabled(false);Pilot.SetActorTickEnabled(false);Frozen=true;
 }
 const bool Candidate=Step==1;
 if(!Applied){for(auto& P:Parts){P.Component->SetStaticMesh(Candidate?P.After.Get():P.Before.Get());P.Component->EmptyOverrideMaterials();}Applied=true;Warm=0;}
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldTransform(Eye);Pilot.Camera->SetFieldOfView(Fov);PC->PlayerCameraManager->UpdateCamera(0);
 R.UpdateFlightVisuals(0);
 if(!Equal(V(PairState).Data,V(G.Session.Data()).Data))return Fail(TEXT("meadow544 fixed comparison session"));
 for(auto& P:Parts){auto* C=P.Component.Get();if(!C->GetComponentTransform().Equals(P.Pose,.00001)||C->GetCollisionEnabled()!=ECollisionEnabled::NoCollision||C->CastShadow!=P.Shadow||C->OverrideMaterials.Num()!=0||C->GetStaticMesh()!=(Candidate?P.After.Get():P.Before.Get()))return Fail(TEXT("meadow544 only UV and material binding differ"));}
 if(++Warm<60)return {};
 if(!Pending){
  auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;if(!VC||!VC->Viewport)return Fail(TEXT("meadow544 local viewport"));
  FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
  FVector ActualEye;FRotator Rotation;auto* View=LP->CalcSceneView(&Family,ActualEye,Rotation,VC->Viewport);
  if(!View||!ActualEye.Equals(Eye.GetLocation(),.1))return Fail(TEXT("meadow544 native rendered eye"));
  const auto& PP=View->FinalPostProcessSettings;auto Current=Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}});
  if(!Exposure)Exposure=Current;
  if(!Equal(V(Exposure).Data,V(Current).Data))return Fail(TEXT("meadow544 exposure unchanged"));
  FString Name=Candidate?TEXT("meadow-after"):TEXT("meadow-before");
  Images.Add(V(Make({{"file",Name+TEXT(".png")},{"candidate",Candidate},{"camera",ActualEye.ToString()},{"rotation",Rotation.ToString()},
   {"fov",Fov},{"state",Clone(G.Session.Data())},{"exposure",Current},{"distanceMetres",Distance}})).Data);
  ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<180)return {};return Fail(TEXT("meadow544 original image written"));}
 if(Step++==0){Applied=Pending=false;return {};}
 Restore();Compared=true;return {};
}
