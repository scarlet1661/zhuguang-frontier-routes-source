// Diagnostic only: current light, same camera, intensity, exposure and assets.
Map Radius523(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 static int Step=0,Warm=0;static bool Started=false,Pending=false,External=false,Ticking=false,Control=false;
 static Map Loaded;static List Images;static FTransform Camera,LampTransform;static float Fov=76,Radius=0,Soft=0,Candela=0;
 static UPointLightComponent* Lamp=nullptr;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto Restore=[&](){if(Lamp){Lamp->SetSourceRadius(Radius);Lamp->SetSoftSourceRadius(Soft);}if(Started){Pilot.SetExternal(External);G.SetPresentationView(External,Pilot.Seated);Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);Pilot.Camera->bUsePawnControlRotation=Control;}};
 auto Finish=[&](bool OK){Restore();return Make({{"passed",OK},{"normalEntry",Started},{"installedAssets",Lamp!=nullptr},{"samples",Images},{"comparisonOnly",true},{"lightRestored",Lamp&&FMath::IsNearlyEqual(Lamp->SourceRadius,Radius,.001f)&&FMath::IsNearlyEqual(Lamp->SoftSourceRadius,Soft,.001f)},{"personalSaveAccessed",false}});};
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 if(!ActionsDone){
  if(!Need(Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume")),TEXT("radius523 normal title entry")))return Finish(false);
  if(!Need(R.VesselPlayerRoot!=nullptr,TEXT("radius523 current C03 root")))return Finish(false);
  Loaded=Clone(G.Session.Data());Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;Started=true;
  R.Execute(TEXT("interact"));if(!Need(!Pilot.External,TEXT("radius523 enter interior")))return Finish(false);Pilot.SetActorTickEnabled(false);
  TArray<UPointLightComponent*> Cs;R.VesselPlayerRoot->GetOwner()->GetComponents(Cs);int Count=0;
  for(auto C:Cs){if(!C->ComponentHasTag(TEXT("C03CabinLight"))||C->GetFName()!=FName(TEXT("cockpit_ambient")))continue;
   const auto Local=C->GetComponentTransform().GetRelativeTransform(R.VesselPlayerRoot->GetComponentTransform());
   if(!Need(!Cast<USpotLightComponent>(C)&&Local.GetLocation().Equals(FVector(770,0,330.98),.01)&&C->IntensityUnits==ELightUnits::Candelas&&FMath::IsNearlyEqual(C->Intensity,4.9f,.001f)&&FMath::IsNearlyEqual(C->SourceRadius,12.f,.001f)&&FMath::IsNearlyEqual(C->SoftSourceRadius,24.f,.001f),TEXT("radius523 installed point light identity")))return Finish(false);
   Lamp=C;Radius=C->SourceRadius;Soft=C->SoftSourceRadius;Candela=C->Intensity;LampTransform=C->GetComponentTransform();++Count;
  }
  if(!Need(Count==1,TEXT("radius523 one cockpit ambient light")))return Finish(false);ActionsDone=true;return {};
 }
 const auto Root=R.VesselPlayerRoot->GetComponentTransform();const auto Eye=Root.TransformPosition(FVector(550,-70,132)),Target=Root.TransformPosition(FVector(820,0,220));
 if(Warm==0){Lamp->SetSourceRadius(Step==0?Radius:2.f);Lamp->SetSoftSourceRadius(Step==0?Soft:0.f);}
 Pilot.SetExternal(false);G.SetPresentationView(false,false);Pilot.Camera->bUsePawnControlRotation=false;
 Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);PC->PlayerCameraManager->UpdateCamera(0);
 if(!Need(Equal(V(Loaded).Data,V(G.Session.Data()).Data)&&Lamp->GetComponentTransform().Equals(LampTransform,.0001f)&&Lamp->Intensity==Candela,TEXT("radius523 session transform and intensity unchanged")))return Finish(false);
 if(++Warm<90)return {};
 if(!Pending){const FString Name=Step==0?TEXT("stairs-radius12.png"):TEXT("stairs-radius2.png");Images.Add(V(Make({{"file",Name},{"camera",Eye.ToString()},{"rotation",(Target-Eye).Rotation().ToString()},{"fov",76},{"sourceRadiusCm",Lamp->SourceRadius},{"softSourceRadiusCm",Lamp->SoftSourceRadius},{"candela",Lamp->Intensity},{"state",Clone(G.Session.Data())}})).Data);
  ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};}
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("radius523 screenshot timeout"));return Finish(false);}
 if(++Step==2)return Finish(true);Warm=0;Pending=false;return {};
}
