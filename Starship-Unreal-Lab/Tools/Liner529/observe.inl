// Read-only observation of ordinary P26/P27 scene components; no mesh/light swaps.
Map Liner529(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 struct FView{const TCHAR* Name;FVector Eye,Target;};
 const FView Views[]={{TEXT("stairs"),{550,-70,132},{820,0,220}},
 {TEXT("approach"),{760,-110,262},{895,0,150}},{TEXT("seated"),{842,0,220},{1842,0,220}}};
 static int Step=0,Warm=0;static bool Started=false,Pending=false,External=false,Ticking=false,Control=false;
 static Map Loaded;static List Images,Measured;static FTransform Camera;static float Fov=76;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto Finish=[&](bool OK){if(Started){Pilot.SetExternal(External);G.SetPresentationView(External,Pilot.Seated);Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);Pilot.Camera->bUsePawnControlRotation=Control;}
  return Make({{"passed",OK},{"normalEntry",Started},{"installedAssets",Measured.Num()==2},{"meshes",Measured},{"samples",Images},{"personalSaveAccessed",false}});};
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 if(!ActionsDone){
  if(!Need(Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume")),TEXT("liner529 normal title entry")))return Finish(false);
  if(!Need(R.VesselPlayerRoot!=nullptr,TEXT("liner529 actual C03 root")))return Finish(false);
  Loaded=Clone(G.Session.Data());Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;Started=true;
  R.Execute(TEXT("interact"));if(!Need(!Pilot.External,TEXT("liner529 interior entry")))return Finish(false);Pilot.SetActorTickEnabled(false);
  TArray<UStaticMeshComponent*> Meshes;R.VesselPlayerRoot->GetOwner()->GetComponents(Meshes);
  struct FExpected{const TCHAR* Name;const TCHAR* Path;};
  const FExpected Expected[]={
   {TEXT("SM_C03_ForwardLiner"),TEXT("/Game/Wayfarer/Inspection527/C03ForwardLiner/Meshes/SM_C03_ForwardLiner.SM_C03_ForwardLiner")},
   {TEXT("SM_C03_StarboardLiner"),TEXT("/Game/Wayfarer/Inspection527/C03StarboardLiner/Meshes/SM_C03_StarboardLiner.SM_C03_StarboardLiner")}};
  for(const auto& E:Expected){int Count=0;
   for(auto C:Meshes){auto M=C->GetStaticMesh();if(!M||M->GetName()!=E.Name)continue;
    const auto Local=C->GetComponentTransform().GetRelativeTransform(R.VesselPlayerRoot->GetComponentTransform());
    if(!Need(M->GetPathName()==E.Path&&C->IsVisible()&&C->OverrideMaterials.Num()==0&&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision&&Local.Equals(FTransform::Identity,.01f)&&C->GetMaterial(0)&&C->GetMaterial(0)->GetName()==TEXT("MI_C03_Cockpit517_mat_0028"),TEXT("liner529 exact visible asset material identity and NoCollision")))return Finish(false);
    ++Count;Measured.Add(V(Make({{"id",FString(E.Name)},{"asset",M->GetPathName()},{"material",C->GetMaterial(0)->GetPathName()},{"relativeTransform",Local.ToHumanReadableString()},{"noCollision",true}})).Data);
   }
   if(!Need(Count==1,TEXT("liner529 exactly one component per new liner")))return Finish(false);
  }
  ActionsDone=true;return {};
 }
 const auto& View=Views[Step];const auto Root=R.VesselPlayerRoot->GetComponentTransform();const auto Eye=Root.TransformPosition(View.Eye),Target=Root.TransformPosition(View.Target);
 Pilot.SetExternal(false);G.SetPresentationView(false,false);Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);PC->PlayerCameraManager->UpdateCamera(0);
 if(!Need(Equal(V(Loaded).Data,V(G.Session.Data()).Data),TEXT("liner529 synthetic save unchanged")))return Finish(false);
 if(++Warm<90)return {};
 if(!Pending){const FString Name=FString(View.Name)+TEXT(".png");Images.Add(V(Make({{"file",Name},{"camera",Eye.ToString()},{"rotation",(Target-Eye).Rotation().ToString()},{"fov",76},{"state",Clone(G.Session.Data())}})).Data);ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};}
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("liner529 screenshot timeout"));return Finish(false);}
 if(++Step==3)return Finish(true);Warm=0;Pending=false;return {};
}
