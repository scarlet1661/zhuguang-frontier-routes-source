// One natural hub -> mine trip. Freeze simulation only for same-pose image pairs.
// No OS input; independent fixture. Baseline hides only the 61 new visual meshes.
Map Environment571(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 static bool Launched=false,Pairing=false,Pending=false;static int Group=0,Variant=0,Warm=0,Handoff=0;
 static double Total=0,HandoffAt=0;static FString Name;static List Images,Times;
 static Map Pose,Exposure,EnvironmentChecks=Make({});static TArray<UStaticMeshComponent*> Visuals;
 auto Show=[&](bool On){for(auto* C:Visuals)C->SetVisibility(On);};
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
 auto End=[&](bool OK){Show(true);return Make({{"passed",OK},{"normalEntry",ActionsDone},{"arrived",G.Session.Dock()==TEXT("belt_mine")},
  {"checks",EnvironmentChecks},{"samples",Images},{"environment",R.Stations->AuditMineEnvironment571()},{"simulationSeconds",Total},
  {"personalSaveAccessed",false},{"simulationHeldOnlyForPairs",true}});};
 auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
 auto Sync=[&](){const auto Feet=Pilot.GetActorLocation()-FVector(0,0,92);G.Feet=FVector3f(Feet.Y,Feet.Z,Feet.X)*.01f;
  G.SetPresentationView(Pilot.External,Pilot.Seated);R.RefreshInput();};
 if(!ActionsDone){
  if(!HUD->ClickAuditButton(TEXT("title:resume"))||G.Session.Dock()!=TEXT("outer_hub")||Pilot.HasVesselSeat())return Fail(TEXT("environment571 synthetic K01 hub entry"));
  G.ClosePanel();Pilot.SetExternal(false);
  Pilot.SetActorLocation(AWayfarerMechanisms::Unity(0,0,5.9)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
  Pilot.ToggleSeat();if(!Pilot.Seated)return Fail(TEXT("environment571 installed seat eye"));
  Pilot.SetActorTickEnabled(false);Sync();
  TArray<UStaticMeshComponent*> All;R.Stations->GetComponents(All);
  for(auto* C:All)if(C->ComponentTags.Contains(TEXT("MineEnvironment571")))Visuals.Add(C);
  if(!Record("native61Instances",Visuals.Num()==61&&B(R.Stations->AuditMineEnvironment571(),"passed")))return End(false);
  ActionsDone=true;return {};
 }
 const float Dt=FMath::Min(R.GetWorld()->GetDeltaSeconds(),.1f);Sync();
 if(!Pairing){Total+=Dt;R.Simulate(Dt);R.RefreshInput();if(Pilot.External)Pilot.UpdateOrbit(Dt);}
 // The audit owns the normal tick, so it must also execute the production
 // cabin presentation update (otherwise the instrument keeps the title state).
 if(R.Cabin)R.Cabin->Apply(G,Dt,R.VesselBoardingExtension());
 PC->PlayerCameraManager->UpdateCamera(0);
 if(G.Flight.SaveFailed||!G.Flight.StopReason.IsEmpty()||Total>150)return Fail(TEXT("environment571 route and new native sweeps clear"));
 if(!Launched){if(!G.ChooseDestination(TEXT("belt_mine"))||!G.Travel())return Fail(TEXT("environment571 ordinary departure"));Launched=true;return {};}
 const auto Snap=G.TransitPresentation();
 if(Handoff==0&&Snap.Phase==TEXT("cruise")){
  if(!Record("quantumContextValid",B(R.Stations->AuditMineEnvironment571(),"passed")))return End(false);
  R.Execute(TEXT("stop"));if(!Record("xReleasesNavigation",!G.Flight.Cruise))return End(false);Handoff=1;HandoffAt=Total;return {};
 }
 if(Handoff==1&&Total-HandoffAt>.5){R.Execute(TEXT("travel"));if(!Record("cResumesDestination",G.Flight.Cruise&&G.Flight.Destination==TEXT("belt_mine")))return End(false);Handoff=2;return {};}
 if(Group==3){Record("sameRouteArrived",G.Session.Dock()==TEXT("belt_mine")&&Handoff==2);return End(B(EnvironmentChecks,"sameRouteArrived"));}
 if(!Pairing){
  const double Range=Site()->GetComponentTransform().InverseTransformPosition(Pilot.Camera->GetComponentLocation()).Size();
  const bool Ready=Group==0?(Snap.Phase==TEXT("orbital_arrive")&&Range<=200000.):G.Session.Dock()==TEXT("belt_mine");
  if(!Ready)return {};
  if(!B(R.Stations->AuditMineEnvironment571(),"passed"))return Fail(TEXT("environment571 destination context active"));
  if(Group==2)ViewSite();
  Pairing=true;Variant=0;Warm=0;Pose=Clone(G.Session.Data());Show(false);return {};
 }
 if(!Equal(V(Pose).Data,V(G.Session.Data()).Data))return Fail(TEXT("environment571 paired state unchanged"));
 ++Warm;if(Warm>=60&&Warm<90)Times.Add(WFData::V(double(R.GetWorld()->GetDeltaSeconds())*1000.).Data);
 if(Warm<90)return {};
 if(!Pending){
  auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;if(!VC||!VC->Viewport)return Fail(TEXT("environment571 ordinary viewport"));
  FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
  FVector Eye;FRotator Rot;auto* View=LP->CalcSceneView(&Family,Eye,Rot,VC->Viewport);if(!View)return Fail(TEXT("environment571 actual camera"));
  const auto& PP=View->FinalPostProcessSettings;auto Current=Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}});
  if(Variant==0)Exposure=Current;else if(!Equal(V(Exposure).Data,V(Current).Data))return Fail(TEXT("environment571 same exposure settings"));
  const TCHAR* Names[]={TEXT("approach-cockpit"),TEXT("approach-exterior"),TEXT("berth-exterior")};Name=FString(Names[Group])+(Variant?TEXT("-after"):TEXT("-before"));
  Images.Add(V(Make({{"file",Name+TEXT(".png")},{"after",Variant==1},{"camera",Eye.ToString()},{"rotation",Rot.ToString()},
   {"fov",Pilot.Camera->FieldOfView},{"exposure",Current},{"state",Pose},{"external",Pilot.External},{"seated",Pilot.Seated},
   {"phase",Snap.Phase},{"phaseProgress",Snap.PhaseProgress},{"frameDeltasMs",Times},
   {"siteRoot",Site()->GetComponentTransform().ToString()},
   {"siteCameraCm",Site()->GetComponentTransform().InverseTransformPosition(Eye).ToString()},
   {"orbitManuallyTurned",Pilot.External&&Pilot.OrbitState().Manual}})).Data);
  ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};return Fail(TEXT("environment571 screenshot written"));}
 Pending=false;Warm=0;Times.Empty();
 if(!Variant){Variant=1;Show(true);return {};}
 ++Group;Variant=0;
 if(Group==1){Pilot.SetExternal(true);ViewSite();Sync();Show(false);return {};}
 Pairing=false;return {};
}
