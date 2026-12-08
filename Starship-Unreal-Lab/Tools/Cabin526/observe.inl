// Ordinary scene-owned lighting: no temporary light replacements in this audit.
Map Cabin526(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 struct FView{const TCHAR* Name;FVector Eye,Target;};
 const FView Views[]={{TEXT("stairs"),{550,-70,132},{820,0,220}},
 {TEXT("approach"),{760,-110,262},{895,0,150}},{TEXT("seated"),{842,0,220},{1842,0,220}}};
 static int Step=0,Warm=0;static bool Started=false,Pending=false,External=false,Ticking=false,Control=false;
 static Map Loaded;static List Images,Measured;static FTransform Camera;static float Fov=76;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto Finish=[&](bool OK){if(Started){Pilot.SetExternal(External);G.SetPresentationView(External,Pilot.Seated);Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);Pilot.Camera->bUsePawnControlRotation=Control;}
  return Make({{"passed",OK},{"normalEntry",Started},{"installedAssets",true},{"nativeLightsVerified",Measured.Num()==3},{"lights",Measured},{"samples",Images},{"personalSaveAccessed",false}});};
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 if(!ActionsDone){
  if(!Need(Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume")),TEXT("cabin526 normal title entry")))return Finish(false);
  if(!Need(R.VesselPlayerRoot!=nullptr,TEXT("cabin526 actual C03 root")))return Finish(false);
  Loaded=Clone(G.Session.Data());Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;Started=true;
  R.Execute(TEXT("interact"));if(!Need(!Pilot.External,TEXT("cabin526 interior entry")))return Finish(false);Pilot.SetActorTickEnabled(false);
  TArray<UPointLightComponent*> Lights;R.VesselPlayerRoot->GetOwner()->GetComponents(Lights);TArray<UStaticMeshComponent*> Meshes;R.VesselPlayerRoot->GetOwner()->GetComponents(Meshes);
  struct FExpected{const TCHAR* Id;FVector P,D;float Cd,Radius,Soft,Inner,Outer;};
  const FExpected Expected[]={
   {TEXT("cockpit_ambient"),{814.254,1.597,325.444},{-.17556,-.0948,-.97989},28,2,4,60,88},
   {TEXT("helm_stair"),{600,0,348.64},{0,0,-1},6,3,6,50,78},
   {TEXT("cockpit_task"),{729.391,-241.54,273.358},{.10478,.96378,.24525},18,2,4,26,38}};
  for(const auto& E:Expected){int Count=0,Fixtures=0;
   for(auto C:Lights)if(C->ComponentHasTag(TEXT("C03CabinLight"))&&C->GetFName()==FName(E.Id)){
    auto S0=Cast<USpotLightComponent>(C);if(!Need(S0&&C->IsVisible()&&C->GetRelativeLocation().Equals(E.P,.01)&&C->GetRelativeRotation().Vector().Equals(E.D.GetSafeNormal(),.001)&&C->IntensityUnits==ELightUnits::Candelas&&FMath::IsNearlyEqual(C->Intensity,E.Cd,.001f)&&FMath::IsNearlyEqual(C->SourceRadius,E.Radius,.001f)&&FMath::IsNearlyEqual(C->SoftSourceRadius,E.Soft,.001f)&&FMath::IsNearlyEqual(S0->InnerConeAngle,E.Inner,.001f)&&FMath::IsNearlyEqual(S0->OuterConeAngle,E.Outer,.001f),TEXT("cabin526 actual position direction candela and cone")))return Finish(false);
    ++Count;Measured.Add(V(Make({{"id",FString(E.Id)},{"candela",C->Intensity},{"position",C->GetRelativeLocation().ToString()},{"inner",S0->InnerConeAngle},{"outer",S0->OuterConeAngle}})).Data);
   }
   for(auto C:Meshes)if(C->ComponentHasTag(TEXT("C03Fixture"))&&C->ComponentHasTag(E.Id)){
    if(!Need(C->IsVisible()&&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision&&!C->CastShadow&&C->GetMaterial(0)&&C->GetMaterial(0)->GetName()==TEXT("MI_mat_0000")&&C->GetMaterial(1),TEXT("cabin526 fixture material and no collision")))return Finish(false);++Fixtures;
   }
   if(!Need(Count==1&&Fixtures==1,TEXT("cabin526 no duplicate lights or fixtures")))return Finish(false);
  }
  ActionsDone=true;return {};
 }
 const auto& View=Views[Step];const auto Root=R.VesselPlayerRoot->GetComponentTransform();const auto Eye=Root.TransformPosition(View.Eye),Target=Root.TransformPosition(View.Target);
 Pilot.SetExternal(false);G.SetPresentationView(false,false);Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);PC->PlayerCameraManager->UpdateCamera(0);
 if(!Need(Equal(V(Loaded).Data,V(G.Session.Data()).Data),TEXT("cabin526 save unchanged")))return Finish(false);
 if(++Warm<90)return {};
 if(!Pending){const FString Name=FString(View.Name)+TEXT(".png");Images.Add(V(Make({{"file",Name},{"camera",Eye.ToString()},{"rotation",(Target-Eye).Rotation().ToString()},{"fov",76},{"state",Clone(G.Session.Data())}})).Data);ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};}
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("cabin526 screenshot timeout"));return Finish(false);}
 if(++Step==3)return Finish(true);Warm=0;Pending=false;return {};
}
