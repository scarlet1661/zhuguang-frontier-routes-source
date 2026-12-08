// Independent test profile only. Keep the orbit and both irradiances fixed.
Map Console603(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot,bool=false)
{
 auto& G=*R.Game;
 auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
 if(!HUD||!R.Stations)return {};
 static UDirectionalLightComponent* Fill=nullptr;
 static UDirectionalLightComponent* Sun=nullptr;
 static FQuat Fixed;
 static int Frame=0,Step=0;
 static bool Pending=false;
 static List Samples;
 auto End=[&](bool ok){
   if(Fill){Fill->SetCastShadows(true);Fill->SetWorldRotation(Fixed);}
   return Make({{"passed",ok},{"samples",Samples},{"restored",Fill&&Fill->CastShadows&&Fill->GetComponentQuat().Equals(Fixed,.0001)}});
 };
 if(!Fill){
   if(!Check(TEXT("north berth secondary shadow"),Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume"))&&G.Session.Dock()==TEXT("outer_hub")))return End(false);
   UStaticMeshComponent* Anchor=nullptr;
   TArray<UStaticMeshComponent*> Meshes;R.Stations->GetComponents(Meshes);
   for(auto* M:Meshes)if(M->ComponentHasTag(FName(TEXT("outer_hub/006"))))Anchor=M;
   for(TActorIterator<AActor> It(R.GetWorld());It;++It){
     auto* Light=It->FindComponentByClass<UDirectionalLightComponent>();
     if(Light&&Light->IsVisible()){
       if(It->GetFName()==TEXT("DirectionalLight_0"))Sun=Light;
       if(It->GetFName()==TEXT("DirectionalLight_1"))Fill=Light;
     }
   }
   if(!Anchor||!Anchor->GetAttachParent()||!Fill||!Sun||!Fill->CastShadows||!Sun->CastShadows||Fill->Mobility!=EComponentMobility::Movable)return Make({{"passed",false}});
   Fixed=Fill->GetComponentQuat();
   G.ClosePanel();Pilot.SetExternal(true);G.SetPresentationView(true,Pilot.Seated);Pilot.ResetOrbit();Pilot.UpdateOrbit(0,true);
   const FVector Wanted=Anchor->GetAttachParent()->GetComponentTransform().TransformVectorNoScale(FVector(.56,-.82,.15)).GetSafeNormal();
   const FVector Current=Pilot.OrbitState().Direction;
   const double Delta=FMath::FindDeltaAngleRadians(FMath::Atan2(Current.Y,Current.X),FMath::Atan2(Wanted.Y,Wanted.X));
   Pilot.ApplyLookDelta(-Delta/.025,(FMath::Asin(Wanted.Z)-FMath::Asin(FMath::Clamp(Current.Z,-1.,1.)))/.025,true);
 }
 Pilot.UpdateOrbit(0,true);PC->PlayerCameraManager->UpdateCamera(0);
 if(Frame==0){
   Fill->SetCastShadows(Step!=1);
   Fill->SetWorldRotation(Step==2?Sun->GetComponentQuat():Fixed);
 }
 if(++Frame<90)return {};
 if(!Pending){
   APlayerCameraManager* Cam=PC->PlayerCameraManager.Get();
   const TCHAR* Files[]={TEXT("installed.png"),TEXT("shadowless.png"),TEXT("aligned.png"),TEXT("restored.png")};
   const FString Name=Files[Step];
   auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;
   if(!VC||!VC->Viewport)return End(false);
   FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
   FVector Eye; FRotator Rot;auto* View=LP->CalcSceneView(&Family,Eye,Rot,VC->Viewport);
   if(!View)return End(false);
   const auto& PP=View->FinalPostProcessSettings;
   Samples.Add(V(Make({{"file",Name},{"eye",Eye.ToString()},{"rot",Rot.ToString()},{"fov",Cam->GetFOVAngle()},
       {"exposure",Make({{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}})},
       {"fillShadows",bool(Fill->CastShadows)},{"fill",Fill->Intensity},{"sun",Sun->Intensity},
       {"fillDirection",Fill->GetForwardVector().ToString()},{"sunDirection",Sun->GetForwardVector().ToString()},
       {"angleDeg",FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(Fill->GetForwardVector(),Sun->GetForwardVector()),-1.,1.)))}})).Data);
   ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024)return Frame<360?Map():End(false);
 if(++Step==4)return End(true);
 Pending=false;Frame=0;return {};
}
