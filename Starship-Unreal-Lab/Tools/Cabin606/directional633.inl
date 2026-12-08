// Isolated visual measurement at the normal north-hub cockpit seat.
Map Console603(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot,bool = false)
{
 const TCHAR* Names[]={TEXT("left-baseline"),TEXT("left-fill-off"),TEXT("left-star-off")};
 static int Step=0,Warm=0; static bool Pending=false;
 static UDirectionalLightComponent *Fill=nullptr,*Star=nullptr;
 static Map Loaded; static List Photos; static FTransform OldCamera;
 static float OldFov; static bool OldTick,OldControl;
 auto& Game=*R.Game;
 auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
 if(!HUD)return {};
 auto Finish=[&](bool OK){
  if(Fill)Fill->SetVisibility(true);
  if(Star)Star->SetVisibility(true);
  if(ActionsDone){Pilot.Camera->SetWorldTransform(OldCamera);Pilot.Camera->SetFieldOfView(OldFov);Pilot.Camera->bUsePawnControlRotation=OldControl;Pilot.SetActorTickEnabled(OldTick);}
  return Make({{"passed",OK},{"directional633",true},{"testOnly",true},{"normalEntry",ActionsDone},{"restored",Fill&&Star&&Fill->IsVisible()&&Star->IsVisible()},{"samples",Photos}});
 };
 if(!ActionsDone){
  if(!Check(TEXT("cabin633 isolated directional contribution"),Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume"))))return Finish(false);
  Game.ClosePanel();Pilot.SetExternal(false);Pilot.SetActorLocation(AWayfarerMechanisms::Unity(0,0,5.9)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
  Pilot.ToggleSeat(); if(!Check(TEXT("normal cockpit seat"),Pilot.Seated))return Finish(false);
  Game.SetPresentationView(false,true);R.RefreshInput();R.Stations->UpdateFlightSpace(Game);R.UpdateFlightVisuals(0);
  if(R.Cabin)R.Cabin->Apply(Game,0,R.VesselBoardingExtension());
  bool Liner=false;
  for(TActorIterator<AActor> It(R.GetWorld());It;++It){
   auto* D=It->FindComponentByClass<UDirectionalLightComponent>();
   if(D&&D->IsVisible()&&D->Intensity>0){
    if(It->GetFName()==TEXT("DirectionalLight_1"))Fill=D;
    if(It->GetFName()==TEXT("DirectionalLight_0"))Star=D;
   }
   if(It->ActorHasTag(TEXT("part_02243"))){
    auto* M=It->FindComponentByClass<UStaticMeshComponent>();
    Liner=M&&M->GetStaticMesh()&&M->GetStaticMesh()->GetPathName()==TEXT("/Game/Wayfarer/Inspection608/Liner/part_02243.part_02243");
   }
  }
  if(!Check(TEXT("published liner and both active sources"),Liner&&Fill&&Star&&Star->ForwardShadingPriority>Fill->ForwardShadingPriority))return Finish(false);
  Loaded=Clone(Game.Session.Data());OldCamera=Pilot.Camera->GetComponentTransform();OldFov=Pilot.Camera->FieldOfView;
  OldTick=Pilot.IsActorTickEnabled();OldControl=Pilot.Camera->bUsePawnControlRotation;
  Pilot.SetActorTickEnabled(false);Pilot.Camera->bUsePawnControlRotation=false;
  Pilot.Camera->SetWorldLocationAndRotation(FVector(725,0,187),FVector(85,-128,-75).Rotation());Pilot.Camera->SetFieldOfView(76);
  ActionsDone=true;
 }
 if(!Warm){Fill->SetVisibility(Step!=1);Star->SetVisibility(Step!=2);}
 if(!Check(TEXT("only selected source hidden, session stable"),Fill->IsVisible()==(Step!=1)&&Star->IsVisible()==(Step!=2)&&Equal(V(Loaded).Data,V(Game.Session.Data()).Data)))return Finish(false);
 if(++Warm<120)return {};
 if(!Pending){
  PC->PlayerCameraManager->UpdateCamera(0);auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;
  if(!VC||!VC->Viewport)return Finish(false);
  FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
  FVector Eye;FRotator Rot;auto* View=LP->CalcSceneView(&Family,Eye,Rot,VC->Viewport);
  if(!Check(TEXT("same north-hub rendered eye"),View&&Eye.Equals(FVector(725,0,187),.01)))return Finish(false);
  auto& PP=View->FinalPostProcessSettings;
  Photos.Add(V(Make({{"file",FString(Names[Step])+TEXT(".png")},{"camera",Eye.ToString()},{"rotation",Rot.ToString()},{"fov",Pilot.Camera->FieldOfView},
    {"fillVisible",Fill->IsVisible()},{"starVisible",Star->IsVisible()},{"fillForward",Fill->GetForwardVector().ToString()},{"starForward",Star->GetForwardVector().ToString()},
    {"exposure",Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}})},{"state",Clone(Game.Session.Data())}})).Data);
  ShotPath=Directory/(FString(Names[Step])+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<360)return {};return Finish(false);}
 if(++Step==UE_ARRAY_COUNT(Names))return Finish(true);
 Warm=0;Pending=false;return {};
}
