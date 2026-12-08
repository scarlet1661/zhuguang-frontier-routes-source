// Private Shipping observer. The existing pad supplies the mine's world-space frame.
Map Console603(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot,bool = false)
{
 auto& Game=*R.Game;
 auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
 if(!HUD)return {};
 static UStaticMeshComponent* Pad=nullptr;
 static UStaticMeshComponent* Paint=nullptr;
 static bool Started=false,Pending=false,External=false,Ticking=false,Control=false;
 static int Step=0,Warm=0;
 static FTransform PreviousCamera;
 static float PreviousFov=0;
 static Map Loaded;
 static List Photos;
 auto End=[&](bool Ok){
  if(Paint){Paint->DestroyComponent();Paint=nullptr;}
  if(Started){
   Pilot.SetExternal(External);Game.SetPresentationView(External,Pilot.Seated);
   Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->bUsePawnControlRotation=Control;
   Pilot.Camera->SetWorldTransform(PreviousCamera);Pilot.Camera->SetFieldOfView(PreviousFov);
  }
  return Make({{"passed",Ok},{"restored",Started&&!Paint},{"testOnly",true},{"samples",Photos}});
 };
 if(!Started){
  if(!Check(TEXT("yard643 landing view"),Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume"))&&Game.Session.Dock()==TEXT("mine_surface")))return End(false);
  for(TActorIterator<AWayfarerWorld> World(R.GetWorld());World;++World){
   TInlineComponentArray<UStaticMeshComponent*> Components(*World);
   for(auto* C:Components)if(C->GetFName()==FName(TEXT("mine_surface_art_PadMarkings")))Pad=C;
  }
  auto* Mesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Inspection643/SM_AGP005B_YardMarkings640.SM_AGP005B_YardMarkings640"));
  if(!Check(TEXT("pad and imported mesh"),Pad&&Pad->GetAttachParent()&&Pad->IsVisible()&&Mesh))return End(false);
  Paint=NewObject<UStaticMeshComponent>(Pad->GetOwner());Pad->GetOwner()->AddInstanceComponent(Paint);
  Paint->SetMobility(EComponentMobility::Movable);Paint->SetupAttachment(Pad->GetAttachParent());
  Paint->SetRelativeTransform(Pad->GetRelativeTransform());Paint->SetStaticMesh(Mesh);
  Paint->SetCollisionEnabled(ECollisionEnabled::NoCollision);Paint->SetGenerateOverlapEvents(false);
  Paint->SetCanEverAffectNavigation(false);Paint->SetCastShadow(false);Paint->SetVisibility(false);Paint->RegisterComponent();
  PreviousCamera=Pilot.Camera->GetComponentTransform();PreviousFov=Pilot.Camera->FieldOfView;
  External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;
  Game.ClosePanel();Pilot.SetExternal(true);Game.SetPresentationView(true,Pilot.Seated);Pilot.SetActorTickEnabled(false);
  Loaded=Clone(Game.Session.Data());Started=true;
 }
 const FTransform Root=Pad->GetAttachParent()->GetComponentTransform();
 const FVector Eye=Root.TransformPosition(FVector(2256,-1824,1192));
 const FRotator Rot=(Root.GetRotation()*FRotator(-20.684,141.105,-.157).Quaternion()).Rotator();
 if(!Warm)Paint->SetVisibility(Step==1);
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,Rot);Pilot.Camera->SetFieldOfView(52);
 if(R.Cabin)R.Cabin->Apply(Game,0,R.VesselBoardingExtension());
 PC->PlayerCameraManager->UpdateCamera(0);
 if(!Equal(V(Loaded).Data,V(Game.Session.Data()).Data)||Paint->IsVisible()!=(Step==1))return End(false);
 if(++Warm<120)return {};
 if(!Pending){
  auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;if(!VC||!VC->Viewport)return End(false);
  FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
  FVector ActualEye;FRotator ActualRot;auto* View=LP->CalcSceneView(&Family,ActualEye,ActualRot,VC->Viewport);
  if(!View||!ActualEye.Equals(Eye,.04)||!ActualRot.Equals(Rot,.01))return End(false);
  const auto& PP=View->FinalPostProcessSettings;
  FString Name=Step?TEXT("yard-after.png"):TEXT("yard-before.png");
  Photos.Add(V(Make({{"file",Name},{"eye",ActualEye.ToString()},{"rot",ActualRot.ToString()},{"fov",Pilot.Camera->FieldOfView},
   {"exposure",Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}})},
   {"visible",Paint->IsVisible()},{"port",Game.Session.Dock()},{"pad",Pad->GetName()}})).Data);
  ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<360)return {};return End(false);}
 if(++Step==2)return End(true);
 Pending=false;Warm=0;return {};
}
