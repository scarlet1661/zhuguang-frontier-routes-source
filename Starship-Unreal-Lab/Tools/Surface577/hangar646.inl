// Isolated, non-operational W04 bay, using the installed station frame and W04 import axes.
Map Console603(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot,bool = false)
{
 auto& Game=*R.Game;
 auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
 if(!HUD)return {};
 static UStaticMeshComponent* Terminal=nullptr;
 static UStaticMeshComponent* Hangar=nullptr;
 static bool Started=false,Pending=false,External=false,Ticking=false,Control=false;
 static int Step=0,Warm=0;
 static FTransform PreviousCamera;
 static float PreviousFov=0;
 static Map Loaded;
 static List Photos;
 auto End=[&](bool Ok){
  if(Hangar){Hangar->DestroyComponent();Hangar=nullptr;}
  if(Started){
   Pilot.SetExternal(External);Game.SetPresentationView(External,Pilot.Seated);
   Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->bUsePawnControlRotation=Control;
   Pilot.Camera->SetWorldTransform(PreviousCamera);Pilot.Camera->SetFieldOfView(PreviousFov);
  }
  return Make({{"passed",Ok},{"restored",Started&&!Hangar},{"testOnly",true},{"samples",Photos}});
 };
 if(!Started){
  if(!Check(TEXT("hangar646 fixed hub views"),Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume"))&&Game.Session.Dock()==TEXT("outer_hub")))return End(false);
  for(TActorIterator<AWayfarerWorld> World(R.GetWorld());World;++World){
   TInlineComponentArray<UStaticMeshComponent*> Components(*World);
   for(auto* C:Components)if(C->ComponentHasTag(FName(TEXT("outer_hub/006"))))Terminal=C;
  }
  auto* Mesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Inspection646/SM_W10_NeighbourHangar_Grey.SM_W10_NeighbourHangar_Grey"));
  if(!Check(TEXT("pad and imported mesh"),Terminal&&Terminal->GetAttachParent()&&Mesh))return End(false);
  Hangar=NewObject<UStaticMeshComponent>(Terminal->GetOwner());Terminal->GetOwner()->AddInstanceComponent(Hangar);
  Hangar->SetMobility(EComponentMobility::Movable);Hangar->SetupAttachment(Terminal->GetAttachParent());
  Hangar->SetRelativeTransform(FTransform(FRotator(0,90,0),FVector(-14900,6000,-205)));Hangar->SetStaticMesh(Mesh);
  Hangar->SetCollisionEnabled(ECollisionEnabled::NoCollision);Hangar->SetGenerateOverlapEvents(false);
  Hangar->SetCanEverAffectNavigation(false);Hangar->SetCastShadow(true);Hangar->SetVisibility(false);Hangar->RegisterComponent();
  PreviousCamera=Pilot.Camera->GetComponentTransform();PreviousFov=Pilot.Camera->FieldOfView;
  External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;
  Game.ClosePanel();Pilot.SetExternal(true);Game.SetPresentationView(true,Pilot.Seated);Pilot.SetActorTickEnabled(false);
  Loaded=Clone(Game.Session.Data());Started=true;
 }
 const FTransform Root=Terminal->GetAttachParent()->GetComponentTransform();
 const bool Arrival=Step<2;
 const FVector LocalEye=Arrival?FVector(-26000,-2600,2400):FVector(-3200,1800,450);
 const FVector Eye=Root.TransformPosition(LocalEye);
 const FRotator Rot=(Root.GetRotation()*((Arrival?FVector(3000,5200,1700):FVector(-12500,6200,400))-LocalEye).Rotation().Quaternion()).Rotator();
 if(!Warm){Hangar->SetVisibility(Step%2==1);Hangar->SetCastShadow(Step%2==1);}
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,Rot);Pilot.Camera->SetFieldOfView(62);
 if(R.Cabin)R.Cabin->Apply(Game,0,R.VesselBoardingExtension());
 PC->PlayerCameraManager->UpdateCamera(0);
 if(!Equal(V(Loaded).Data,V(Game.Session.Data()).Data)||Hangar->IsVisible()!=(Step%2==1))return End(false);
 if(++Warm<120)return {};
 if(!Pending){
  auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;if(!VC||!VC->Viewport)return End(false);
  FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
  FVector ActualEye;FRotator ActualRot;auto* View=LP->CalcSceneView(&Family,ActualEye,ActualRot,VC->Viewport);
  if(!View||!ActualEye.Equals(Eye,.04)||!ActualRot.Equals(Rot,.01))return End(false);
  const auto& PP=View->FinalPostProcessSettings;
  const TCHAR* Names[]={TEXT("arrival-before.png"),TEXT("arrival-after.png"),TEXT("berth-before.png"),TEXT("berth-after.png")};
  FString Name=Names[Step];
  Photos.Add(V(Make({{"file",Name},{"eye",ActualEye.ToString()},{"rot",ActualRot.ToString()},{"fov",Pilot.Camera->FieldOfView},
   {"exposure",Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}})},
   {"visible",Hangar->IsVisible()},{"port",Game.Session.Dock()},{"pad",Terminal->GetName()}})).Data);
  ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<360)return {};return End(false);}
 if(++Step==4)return End(true);
 Pending=false;Warm=0;return {};
}
