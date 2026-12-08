// Opt-in photometric calibration: authored mount geometry, no campaign changes.
Map Cabin525(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 struct FView{const TCHAR* Name;FVector Eye,Target;};
 const FView Views[]={{TEXT("stairs"),{550,-70,132},{820,0,220}},
  {TEXT("approach"),{760,-110,262},{895,0,150}}, {TEXT("seated"),{842,0,220},{1842,0,220}}};
 static int Step=0,Warm=0;static bool Started=false,Pending=false,External=false,Ticking=false,Control=false;
 static Map Loaded;static List Images;static FTransform Camera;static float Fov=76;
 static TArray<UPointLightComponent*> OldLights,NewLights;
 static TArray<UStaticMeshComponent*> OldFixtures,NewFixtures;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto Restore=[&](){for(auto C:OldLights)C->SetVisibility(true);for(auto C:OldFixtures)C->SetVisibility(true);
  for(auto C:NewFixtures)C->DestroyComponent();NewFixtures.Empty();for(auto C:NewLights)C->DestroyComponent();NewLights.Empty();
  if(Started){Pilot.SetExternal(External);G.SetPresentationView(External,Pilot.Seated);Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);Pilot.Camera->bUsePawnControlRotation=Control;}};
 auto Finish=[&](bool OK){Restore();bool Restored=true;for(auto C:OldLights)Restored&=C->IsVisible();for(auto C:OldFixtures)Restored&=C->IsVisible();
  return Make({{"passed",OK},{"normalEntry",Started},{"installedAssets",true},{"samples",Images},{"comparisonOnly",true},{"lightingRestored",Restored},{"personalSaveAccessed",false}});};
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 if(!ActionsDone){
  if(!Need(Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume")),TEXT("cabin525 normal entry")))return Finish(false);
  if(!Need(R.VesselPlayerRoot!=nullptr,TEXT("cabin525 C03 scene loaded")))return Finish(false);
  Loaded=Clone(G.Session.Data());Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;Started=true;
  R.Execute(TEXT("interact"));if(!Need(!Pilot.External,TEXT("cabin525 interior")))return Finish(false);Pilot.SetActorTickEnabled(false);
  auto* Owner=R.VesselPlayerRoot->GetOwner();TArray<UPointLightComponent*> Lights;Owner->GetComponents(Lights);
  for(auto C:Lights)if(C->ComponentHasTag(TEXT("C03CabinLight"))&&(C->GetFName()==FName(TEXT("cockpit_ambient"))||C->GetFName()==FName(TEXT("helm_stair"))))OldLights.Add(C);
  TArray<UStaticMeshComponent*> Meshes;Owner->GetComponents(Meshes);
  for(auto C:Meshes)if(C->ComponentHasTag(TEXT("C03Fixture"))&&(C->ComponentHasTag(TEXT("cockpit_ambient"))||C->ComponentHasTag(TEXT("helm_stair"))))OldFixtures.Add(C);
  if(!Need(OldLights.Num()==2&&OldFixtures.Num()==2,TEXT("cabin525 two existing fixture lights")))return Finish(false);
  for(auto C:OldLights)if(!Need(C->IsVisible()&&C->IntensityUnits==ELightUnits::Candelas,TEXT("cabin525 original visible physical lamps")))return Finish(false);
  // Generated constants preserve P25 geometry. Only engineering candela differs.
  #include "WayfarerCabin525LayoutAudit.inl"
  ActionsDone=true;return {};
 }
 const bool Candidate=Step>=3;const auto& View=Views[Step%3];
 if(Warm==0){for(auto C:OldLights)C->SetVisibility(!Candidate);for(auto C:OldFixtures)C->SetVisibility(!Candidate);for(auto C:NewLights)C->SetVisibility(Candidate);for(auto C:NewFixtures)C->SetVisibility(Candidate);}
 const auto Root=R.VesselPlayerRoot->GetComponentTransform();const auto Eye=Root.TransformPosition(View.Eye),Target=Root.TransformPosition(View.Target);
 Pilot.SetExternal(false);G.SetPresentationView(false,false);Pilot.Camera->bUsePawnControlRotation=false;
 Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);PC->PlayerCameraManager->UpdateCamera(0);
 if(!Need(Equal(V(Loaded).Data,V(G.Session.Data()).Data),TEXT("cabin525 synthetic session unchanged")))return Finish(false);
 if(++Warm<90)return {};
 if(!Pending){List Lamps;for(auto C:(Candidate?NewLights:OldLights))Lamps.Add(V(Make({{"id",C->GetName()},{"candela",C->Intensity},{"visible",C->IsVisible()},{"position",C->GetRelativeLocation().ToString()}})).Data);
  Map CV=Make({});for(const TCHAR* Name:{TEXT("r.DynamicGlobalIlluminationMethod"),TEXT("r.Lumen.DiffuseIndirect.Allow"),TEXT("sg.GlobalIlluminationQuality"),TEXT("r.Lumen.ScreenProbeGather"),TEXT("r.ReflectionMethod")}){auto C=IConsoleManager::Get().FindConsoleVariable(Name);if(C)CV->SetStringField(Name,C->GetString());}
  const auto Name=FString(View.Name)+(Candidate?TEXT("-calibrated.png"):TEXT("-baseline.png"));
  Images.Add(V(Make({{"file",Name},{"candidate",Candidate},{"camera",Eye.ToString()},{"rotation",(Target-Eye).Rotation().ToString()},{"fov",76},{"lights",Lamps},{"cvars",CV},{"state",Clone(G.Session.Data())}})).Data);
  ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};}
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("cabin525 screenshot timeout"));return Finish(false);}
 if(++Step==6)return Finish(true);Warm=0;Pending=false;return {};
}
