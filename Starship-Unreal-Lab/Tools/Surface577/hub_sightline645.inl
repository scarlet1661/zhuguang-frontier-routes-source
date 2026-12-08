// Isolated observation of the real relay-to-hub arrival; never moves the station or the ship.
Map Console603(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot,bool = false)
{
 auto& G=*R.Game;
 auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
 if(!HUD||!R.Stations)return {};
 static USceneComponent* Site=nullptr;
 static int Next=0;
 static bool Pending=false,Turned=false;
 static double Seconds=0,Wait=0;
 static List Samples;
 auto Finish=[&](bool Ok){
  return Make({{"passed",Ok},{"testOnly",true},{"samples",Samples},{"arrived",G.Session.Dock()==TEXT("outer_hub")}});
 };
 if(!Site){
  if(!Check(TEXT("hub645 actual seated arrival"),Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume"))&&G.Session.Dock()==TEXT("silent_relay")))return Finish(false);
  TArray<UStaticMeshComponent*> Meshes;R.Stations->GetComponents(Meshes);
  for(auto* M:Meshes)if(M->ComponentHasTag(FName(TEXT("outer_hub/006"))))Site=M->GetAttachParent();
  if(!Site)return Finish(false);
  G.ClosePanel();Pilot.SetExternal(false);
  if(!Pilot.Seated){
   Pilot.SetActorLocation(FVector(590,0,92),false,nullptr,ETeleportType::TeleportPhysics);
   Pilot.ToggleSeat();
  }
  if(!Pilot.Seated||Pilot.External)return Finish(false);
  Pilot.SetActorTickEnabled(false);G.SetPresentationView(false,true);
  G.Feet=FVector3f(0,.12,7.25f);R.RefreshInput();
  if(!G.ChooseDestination(TEXT("outer_hub"))||!G.Travel())return Finish(false);
 }
 const double Dt=FMath::Min(.1f,R.GetWorld()->GetDeltaSeconds());
 Seconds+=Dt;G.SetPresentationView(Pilot.External,Pilot.Seated);R.Simulate(Dt);R.RefreshInput();
 if(G.Flight.SaveFailed||!G.Flight.StopReason.IsEmpty()||Seconds>95)return Finish(false);
 if(Pilot.External)Pilot.UpdateOrbit(Dt);
 PC->PlayerCameraManager->UpdateCamera(0);
 if(Pending){
  Wait+=Dt;
  if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Wait<5)return {};return Finish(false);}
  Pending=false;Wait=0;++Next;
 }
 const FTransform Frame=Site->GetComponentTransform();
 const FVector Eye=PC->PlayerCameraManager->GetCameraLocation();
 const FRotator Rot=PC->PlayerCameraManager->GetCameraRotation();
 const FVector LocalEye=Frame.InverseTransformPosition(Eye);
 const double Range=LocalEye.Size()*.01;
 const bool Docked=G.Session.Dock()==TEXT("outer_hub");
 const auto Snap=G.TransitPresentation();
 const double Threshold[]={800,300,95};
 if(Next<3){
  if(!Docked&&(Snap.Phase!=TEXT("orbital_arrive")||Range>Threshold[Next]))return {};
  if(Docked)Next=3;
 }
 if(Next==3&&!Docked)return {};
 if(Next==4){
  if(!Turned){
   Pilot.SetExternal(true);Pilot.ResetOrbit();Pilot.UpdateOrbit(0,true);
   // The player can reach this orbit by dragging. Station +Y lies behind the ship in this view.
   const FVector Wanted=Frame.TransformVectorNoScale(FVector(-.28,-.94,.20)).GetSafeNormal();
   const FVector Current=Pilot.OrbitState().Direction;
   const double YawDelta=FMath::FindDeltaAngleRadians(FMath::Atan2(Current.Y,Current.X),FMath::Atan2(Wanted.Y,Wanted.X));
   Pilot.ApplyLookDelta(-YawDelta/.025,(FMath::Asin(Wanted.Z)-FMath::Asin(FMath::Clamp(Current.Z,-1.,1.)))/.025,true);
   Turned=true;return {};
  }
  Wait+=Dt;if(Wait<1.2)return {};
 }
 if(Next>=5)return Finish(true);
 const TCHAR* Names[]={TEXT("seat-800"),TEXT("seat-300"),TEXT("seat-95"),TEXT("berth-seat"),TEXT("berth-orbit-toward-hall")};
 auto Vec=[](FVector Vect){List A;for(double N:{Vect.X,Vect.Y,Vect.Z})A.Add(V(N).Data);return A;};
 auto LocalDirection=[&](FVector Vect){return Vec(Frame.InverseTransformVectorNoScale(Vect));};
 Samples.Add(V(Make({{"file",FString(Names[Next])+TEXT(".png")},{"phase",Snap.Phase},{"dock",G.Session.Dock()},
  {"rangeM",Range},{"time",Seconds},{"eyeInSiteCm",Vec(LocalEye)},{"frontInSite",LocalDirection(Rot.Vector())},
  {"rightInSite",LocalDirection(FRotationMatrix(Rot).GetUnitAxis(EAxis::Y))},{"upInSite",LocalDirection(FRotationMatrix(Rot).GetUnitAxis(EAxis::Z))},
  {"external",Pilot.External},{"seated",Pilot.Seated},{"fov",PC->PlayerCameraManager->GetFOVAngle()}})).Data);
 ShotPath=Directory/(FString(Names[Next])+TEXT(".png"));
 FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;Wait=0;return {};
}
