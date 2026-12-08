// Test-only observation of one hangar panel at the predicted windshield reflection angle.
Map Console603(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot,bool = false)
{
 auto& Game=*R.Game;
 auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
 if(!HUD)return {};
 static UStaticMeshComponent* Wall=nullptr;
 static bool Started=false,Pending=false,External=false,Ticking=false,Control=false;
 static int Step=0,Warm=0;
 static FTransform PreviousCamera;
 static float PreviousFov=76;
 static Map Loaded;
 static List Photos;
 auto End=[&](bool Ok){
  if(Started){
   Wall->SetVisibility(true);
   Pilot.SetExternal(External);Game.SetPresentationView(External,Pilot.Seated);
   Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->bUsePawnControlRotation=Control;
   Pilot.Camera->SetWorldTransform(PreviousCamera);Pilot.Camera->SetFieldOfView(PreviousFov);
  }
  return Make({{"passed",Ok},{"restored",Started&&Wall->IsVisible()},{"normalEntry",Started},{"testOnly",true},{"samples",Photos}});
 };
 if(!Started){
  if(!Check(TEXT("canopy642 reflected wall isolation"),Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume"))&&Game.Session.Dock()==TEXT("haven")))return End(false);
  for(TActorIterator<AActor> It(R.GetWorld());It;++It)
   if(It->ActorHasTag(TEXT("WorldRuntime"))&&It->ActorHasTag(TEXT("wpart_00329"))){
    if(Wall)return End(false);
    Wall=Cast<UStaticMeshComponent>(It->GetRootComponent());
   }
  if(!Wall||!Wall->IsVisible()||!Wall->GetStaticMesh())return End(false);
  Loaded=Clone(Game.Session.Data());PreviousCamera=Pilot.Camera->GetComponentTransform();
  PreviousFov=Pilot.Camera->FieldOfView;External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;
  Started=true;Game.ClosePanel();Pilot.SetExternal(true);Game.SetPresentationView(true,Pilot.Seated);Pilot.SetActorTickEnabled(false);
 }
 const FVector Eye(1338.408126,2170.132335,879.064);
 const FRotator Rot(-16.435337,-123.825222,0);
 if(!Warm)Wall->SetVisibility(Step!=1);
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,Rot);Pilot.Camera->SetFieldOfView(76);
 if(R.Cabin)R.Cabin->Apply(Game,0,R.VesselBoardingExtension());
 PC->PlayerCameraManager->UpdateCamera(0);
 if(Wall->IsVisible()!=(Step!=1)||!Equal(V(Loaded).Data,V(Game.Session.Data()).Data))return End(false);
 if(++Warm<120)return {};
 if(!Pending){
  auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;if(!VC||!VC->Viewport)return End(false);
  FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
  FVector ActualEye;FRotator ActualRot;auto* View=LP->CalcSceneView(&Family,ActualEye,ActualRot,VC->Viewport);
  if(!View||!ActualEye.Equals(Eye,.03)||!ActualRot.Equals(Rot,.01))return End(false);
  const auto& PP=View->FinalPostProcessSettings;
  const TCHAR* Names[]={TEXT("wall-present.png"),TEXT("wall-absent.png"),TEXT("wall-restored.png")};
  Photos.Add(V(Make({{"file",FString(Names[Step])},{"eye",ActualEye.ToString()},{"rotation",ActualRot.ToString()},{"fov",Pilot.Camera->FieldOfView},
   {"exposure",Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}})},
   {"visible",Wall->IsVisible()},{"wall",Wall->GetStaticMesh()->GetPathName()},{"wallLocation",Wall->GetComponentLocation().ToString()}})).Data);
  ShotPath=Directory/Names[Step];FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<360)return {};return End(false);}
 if(++Step==3)return End(true);
 Warm=0;Pending=false;return {};
}
