Map Console603(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot,bool = false)
{
 auto& G=*R.Game;
 auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
 if(!HUD)return {};
 static UStaticMeshComponent *Pad=nullptr,*Ramp=nullptr;
 static bool Started=false,Pending=false,External=false,Control=false,Ticking=false;
 static int Step=0,Warm=0;
 static float Fov=0;
 static FTransform Camera;
 static FWayfarerCargo InitialCargo;
 static Map State;
 static List Photos;
 auto End=[&](bool Ok){
  if(Started){
   R.Cargo->Model=InitialCargo;R.Cargo->Apply();
   Pilot.SetExternal(External);G.SetPresentationView(External,Pilot.Seated);
   Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);
   Pilot.Camera->bUsePawnControlRotation=Control;Pilot.SetActorTickEnabled(Ticking);
  }
  return Make({{"passed",Ok},{"restored",Started&&R.Cargo->RigError.IsEmpty()},{"samples",Photos},{"testOnly",true}});
 };
 if(!Started){
  if(!Check(TEXT("yard643 snowowl actual parked root"),Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume"))&&G.Session.Dock()==TEXT("mine_surface")&&R.VesselPlayerRoot.IsValid()&&R.Cargo))return End(false);
  for(TActorIterator<AWayfarerWorld> W(R.GetWorld());W;++W){
   TInlineComponentArray<UStaticMeshComponent*> Cs(*W);
   for(auto* C:Cs)if(C->GetFName()==FName(TEXT("mine_surface_art_PadMarkings")))Pad=C;
  }
  TInlineComponentArray<UStaticMeshComponent*> Cs(R.VesselPlayerRoot->GetOwner());
  for(auto* C:Cs)if(C->GetStaticMesh()&&C->GetStaticMesh()->GetName()==TEXT("SM_C03_CargoLift_RampGround"))Ramp=C;
  if(!Check(TEXT("visible mine pad and C03 ramp"),Pad&&Pad->IsVisible()&&Ramp&&Ramp->IsRegistered()))return End(false);
  State=Clone(G.Session.Data());InitialCargo=R.Cargo->Model;Camera=Pilot.Camera->GetComponentTransform();
  Fov=Pilot.Camera->FieldOfView;Control=Pilot.Camera->bUsePawnControlRotation;External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();
  Started=true;G.ClosePanel();Pilot.SetExternal(true);G.SetPresentationView(true,Pilot.Seated);Pilot.SetActorTickEnabled(false);
 }
 auto VecList=[](const FVector& V3){List Out;for(double N:{V3.X,V3.Y,V3.Z})Out.Add(V(N).Data);return Out;};
 const FTransform Site=Pad->GetAttachParent()->GetComponentTransform(),Ship=R.VesselPlayerRoot->GetOwner()->GetActorTransform().GetRelativeTransform(Site);
 if(Step){auto& C=R.Cargo->Model;C.EntryOpening=1;C.Platform=1;C.DeckFlaps=0;C.GroundFlap=1;R.Cargo->Apply();}
 const FVector Eye=Site.TransformPosition(Step?FVector(-1620,-2040,720):FVector(2256,-1824,1192));
 const FRotator Rot=Step?(Site.TransformPosition(FVector(-760,-720,-160))-Eye).Rotation():(Site.GetRotation()*FRotator(-20.684,141.105,-.157).Quaternion()).Rotator();
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,Rot);Pilot.Camera->SetFieldOfView(52);
 PC->PlayerCameraManager->UpdateCamera(0);
 if(!R.Cargo->RigError.IsEmpty()||!Equal(V(State).Data,V(G.Session.Data()).Data))return End(false);
 if(++Warm<100)return {};
 if(!Pending){
  if(!PC->PlayerCameraManager->GetCameraLocation().Equals(Eye,.04))return End(false);
  const auto Bounds=Ramp->GetStaticMesh()->GetBoundingBox().TransformBy(Ramp->GetComponentTransform().GetRelativeTransform(Site));
  const FString Name=Step?TEXT("c03-ground-lift.png"):TEXT("c03-parked.png");
  Photos.Add(V(Make({{"file",Name},{"shipSiteCm",VecList(Ship.GetLocation())},{"shipYaw",Ship.Rotator().Yaw},
   {"rampMinSiteCm",VecList(Bounds.Min)},{"rampMaxSiteCm",VecList(Bounds.Max)},{"groundFlap",R.Cargo->Model.GroundFlap},
   {"padSurfaceZCm",Pad->Bounds.Origin.Z-Site.GetLocation().Z},{"dock",G.Session.Dock()}})).Data);
  ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<360)return {};return End(false);}
 if(++Step==2)return End(true);
 Pending=false;Warm=0;return {};
}
