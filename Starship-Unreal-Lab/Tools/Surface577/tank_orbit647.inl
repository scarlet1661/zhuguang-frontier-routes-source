// Use the same ordinary exterior drag and orbit distance available when docked.
Map Console603(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot,bool=false)
{
 auto& G=*R.Game;
 auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
 if(!HUD||!R.Stations)return {};
 static UStaticMeshComponent* Feet=nullptr;
 static List Samples;
 static int Frame=0,Step=0;
 static bool Pending=false;
 if(!Feet){
  if(!Check(TEXT("tank647 normal orbit"),Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume"))&&G.Session.Dock()==TEXT("outer_hub")))return Make({{"passed",false}});
  TArray<UStaticMeshComponent*> Meshes;R.Stations->GetComponents(Meshes);
  for(auto* M:Meshes)if(M->ComponentHasTag(FName(TEXT("outer_hub/tank647/feet"))))Feet=M;
  if(!Feet||!Feet->GetAttachParent())return Make({{"passed",false}});
  G.ClosePanel();Pilot.SetExternal(true);G.SetPresentationView(true,Pilot.Seated);Pilot.ResetOrbit();Pilot.UpdateOrbit(0,true);
  const FVector Wanted=Feet->GetAttachParent()->GetComponentTransform().TransformVectorNoScale(FVector(.56,-.82,.15)).GetSafeNormal();
  const FVector Current=Pilot.OrbitState().Direction;
  const double Delta=FMath::FindDeltaAngleRadians(FMath::Atan2(Current.Y,Current.X),FMath::Atan2(Wanted.Y,Wanted.X));
  Pilot.ApplyLookDelta(-Delta/.025,(FMath::Asin(Wanted.Z)-FMath::Asin(FMath::Clamp(Current.Z,-1.,1.)))/.025,true);
 }
 Pilot.UpdateOrbit(0,true);PC->PlayerCameraManager->UpdateCamera(0);
 Feet->SetVisibility(Step!=0);Feet->SetCastShadow(Step!=0);
 if(++Frame<100)return {};
 if(!Pending){
  APlayerCameraManager* Cam=PC->PlayerCameraManager.Get();
  const FString Name=Step?TEXT("orbit-feet.png"):TEXT("orbit-baseline.png");
  Samples.Add(V(Make({{"file",Name},{"eye",Cam->GetCameraLocation().ToString()},{"rot",Cam->GetCameraRotation().ToString()},
              {"fov",Cam->GetFOVAngle()},{"visible",Feet->IsVisible()},{"port",G.Session.Dock()}})).Data);
  ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024)return Frame<360?Map():Make({{"passed",false}});
 if(++Step==2)return Make({{"passed",true},{"samples",Samples}});
 Pending=false;Frame=0;return {};
}
