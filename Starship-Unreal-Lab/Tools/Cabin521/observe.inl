// Candidate downward fixture; reuse MAIN520's original point-light baseline.
Map Cabin521(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 struct FView{const TCHAR* Name;FVector Eye,Target;bool After;};
 const FView Views[]={
   {TEXT("approach"),{760,-110,262},{895,0,150},true},
   {TEXT("seated"),{842,0,220},{1842,0,220},true},
   {TEXT("stairs"),{550,-70,132},{820,0,220},true}};
 static int Step=0,Warm=0;static bool Pending=false,Started=false,External=false,Ticking=false,Control=false;
 static Map Loaded;static List Images;static FTransform Camera;static float Fov=76,SavedIntensity=0;
 static UPointLightComponent* Lamp=nullptr;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto Restore=[&](){if(Lamp)Lamp->SetIntensity(SavedIntensity);if(Started){Pilot.SetExternal(External);G.SetPresentationView(External,Pilot.Seated);Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);Pilot.Camera->bUsePawnControlRotation=Control;}};
 auto Finish=[&](bool OK){Restore();return Make({{"passed",OK},{"normalEntry",Started},{"installedAssets",Lamp!=nullptr},{"samples",Images},{"comparisonOnly",true},{"lightRestored",Lamp&&FMath::IsNearlyEqual(Lamp->Intensity,SavedIntensity,.001f)},{"personalSaveAccessed",false}});};
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 if(!ActionsDone){
  if(!Need(Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume")),TEXT("cabin521 normal title continue")))return Finish(false);
  if(!Need(R.VesselPlayerRoot!=nullptr,TEXT("cabin521 ship loaded")))return Finish(false);
  Loaded=Clone(G.Session.Data());Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;Started=true;
  R.Execute(TEXT("interact"));if(!Need(!Pilot.External,TEXT("cabin521 enter interior")))return Finish(false);
  Pilot.SetActorTickEnabled(false);
  TArray<UPointLightComponent*> Lights;R.VesselPlayerRoot->GetOwner()->GetComponents(Lights);int Count=0;
  for(auto C:Lights){if(!C->ComponentHasTag(TEXT("C03CabinLight"))||C->GetFName()!=FName(TEXT("cockpit_ambient")))continue;
   if(!Need(Cast<USpotLightComponent>(C)&&FMath::IsNearlyEqual(Cast<USpotLightComponent>(C)->InnerConeAngle,50.f,.001f)&&FMath::IsNearlyEqual(Cast<USpotLightComponent>(C)->OuterConeAngle,78.f,.001f),TEXT("cabin521 native 50/78 degree cone")))return Finish(false);
   const auto Local=C->GetComponentTransform().GetRelativeTransform(R.VesselPlayerRoot->GetComponentTransform());
   if(!Need(Local.GetLocation().Equals(FVector(770,0,330.98),.01)&&Local.GetUnitAxis(EAxis::X).Equals(FVector(0,0,-1),.001)&&C->IsA<USpotLightComponent>()&&C->IntensityUnits==ELightUnits::Candelas&&FMath::IsNearlyEqual(C->Intensity,9.8f,.001f),TEXT("cabin521 exact native downward light at candidate intensity")))return Finish(false);
   Lamp=C;SavedIntensity=C->Intensity;++Count;
  }
  if(!Need(Count==1,TEXT("cabin521 one downward cockpit spotlight")))return Finish(false);
  ActionsDone=true;return {};
 }
 const auto& View=Views[Step];const auto Root=R.VesselPlayerRoot->GetComponentTransform();
 if(Warm==0)Lamp->SetIntensity(View.After?SavedIntensity:4.9f);
 const auto Eye=Root.TransformPosition(View.Eye),Target=Root.TransformPosition(View.Target);
 Pilot.SetExternal(false);G.SetPresentationView(false,false);Pilot.Camera->bUsePawnControlRotation=false;
 Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);PC->PlayerCameraManager->UpdateCamera(0);
 if(!Need(Equal(V(Loaded).Data,V(G.Session.Data()).Data),TEXT("cabin521 synthetic save unchanged")))return Finish(false);
 if(++Warm<90)return {};
 if(!Pending){Images.Add(V(Make({{"file",FString(View.Name)+TEXT(".png")},{"camera",Eye.ToString()},{"rotation",(Target-Eye).Rotation().ToString()},{"after",View.After},{"candela",Lamp->Intensity},{"state",Clone(G.Session.Data())}})).Data);
  ShotPath=Directory/(FString(View.Name)+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};}
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("cabin521 screenshot timeout"));return Finish(false);}
 if(++Step==UE_ARRAY_COUNT(Views))return Finish(true);Warm=0;Pending=false;return {};
}
