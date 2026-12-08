// Ordinary title entry, independent synthetic save; one added visual component.
Map Closure519(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 struct FView{const TCHAR* Name;FVector Eye,Target;bool After;};
 const FView Views[]={
  {TEXT("approach-before"),{760,-110,262},{895,0,150},false},
  {TEXT("approach-after"),{760,-110,262},{895,0,150},true},
  {TEXT("seated-before"),{842,0,220},{1842,0,220},false},
  {TEXT("seated-after"),{842,0,220},{1842,0,220},true},
  {TEXT("left-after"),{842,0,220},{1708.0254,-500,220},true},
  {TEXT("right-after"),{842,0,220},{1708.0254,500,220},true}};
 static int Step=0,Warm=0;static bool Pending=false,Started=false,External=false,Ticking=false,Control=false,Visible=true;
 static Map Loaded;static List Images;static FTransform Camera;static float Fov=76;
 static UStaticMeshComponent* Closure=nullptr;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto Restore=[&](){if(Closure)Closure->SetVisibility(Visible);if(Started){Pilot.SetExternal(External);G.SetPresentationView(External,Pilot.Seated);Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);Pilot.Camera->bUsePawnControlRotation=Control;}};
 auto Finish=[&](bool OK){Restore();return Make({{"passed",OK},{"normalEntry",Started},{"installedAssets",Closure!=nullptr},{"samples",Images},{"comparisonOnly",true},{"visibilityRestored",true},{"personalSaveAccessed",false}});};
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 if(!ActionsDone){
  if(!Need(Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume")),TEXT("closure519 normal title continue")))return Finish(false);
  if(!Need(R.VesselPlayerRoot!=nullptr,TEXT("closure519 ship loaded")))return Finish(false);
  Loaded=Clone(G.Session.Data());Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;Started=true;
  R.Execute(TEXT("interact"));if(!Need(!Pilot.External,TEXT("closure519 enter interior")))return Finish(false);
  Pilot.SetActorTickEnabled(false);
  TArray<UStaticMeshComponent*> Cs;R.VesselPlayerRoot->GetOwner()->GetComponents(Cs);int Count=0;
  for(auto C:Cs){auto M=C->GetStaticMesh();if(!M||M->GetName()!=TEXT("SM_C03_CockpitClosure"))continue;
   if(!Need(M->GetPathName()==TEXT("/Game/Wayfarer/Inspection519/C03Closure/Meshes/SM_C03_CockpitClosure.SM_C03_CockpitClosure")&&C->OverrideMaterials.Num()==0&&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision,TEXT("closure519 exact asset and NoCollision")))return Finish(false);
   const auto Local=C->GetComponentTransform().GetRelativeTransform(R.VesselPlayerRoot->GetComponentTransform());
   if(!Need(Local.Equals(FTransform::Identity,.01f)&&C->GetMaterial(0)&&C->GetMaterial(0)->GetName()==TEXT("MI_C03_Cockpit517_mat_0028"),TEXT("closure519 identity root and existing material")))return Finish(false);
   Closure=C;Visible=C->IsVisible();++Count;
  }
  if(!Need(Count==1&&Visible,TEXT("closure519 exactly one visible closure")))return Finish(false);
  ActionsDone=true;return {};
 }
 const auto& View=Views[Step];const auto Root=R.VesselPlayerRoot->GetComponentTransform();
 if(Warm==0)Closure->SetVisibility(View.After);
 const auto Eye=Root.TransformPosition(View.Eye),Target=Root.TransformPosition(View.Target);
 Pilot.SetExternal(false);G.SetPresentationView(false,false);Pilot.Camera->bUsePawnControlRotation=false;
 Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);PC->PlayerCameraManager->UpdateCamera(0);
 if(!Need(Equal(V(Loaded).Data,V(G.Session.Data()).Data),TEXT("closure519 synthetic save unchanged")))return Finish(false);
 if(++Warm<90)return {};
 if(!Pending){Images.Add(V(Make({{"file",FString(View.Name)+TEXT(".png")},{"camera",Eye.ToString()},{"rotation",(Target-Eye).Rotation().ToString()},{"after",View.After},{"state",Clone(G.Session.Data())}})).Data);
  ShotPath=Directory/(FString(View.Name)+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};}
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("closure519 screenshot timeout"));return Finish(false);}
 if(++Step==UE_ARRAY_COUNT(Views))return Finish(true);Warm=0;Pending=false;return {};
}
