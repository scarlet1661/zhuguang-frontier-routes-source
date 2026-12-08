// Normal title/ship entry; fixed before/after observers only, no transactions.
Map Surface514(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 struct FView{const TCHAR* Name;FVector Eye,Target;bool After;};
 const FView Views[]={
  {TEXT("front-before"),{3200,-3400,1550},{-300,0,40},false},
  {TEXT("front-after"),{3200,-3400,1550},{-300,0,40},true},
  {TEXT("rear-before"),{-4400,-3400,1550},{-400,0,40},false},
  {TEXT("rear-after"),{-4400,-3400,1550},{-400,0,40},true}};
 static int Step=0,Warm=0;static bool Pending=false,Started=false,External=false,Ticking=false,Control=false;
 static Map Loaded;static List Images;static FTransform Camera;static float Fov=76;
 static TArray<UStaticMeshComponent*> Parts;static TArray<UStaticMesh*> Current,Old;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto Restore=[&](){for(int I=0;I<Parts.Num();++I)Parts[I]->SetStaticMesh(Current[I]);if(Started){Pilot.SetExternal(External);G.SetPresentationView(External,Pilot.Seated);Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);Pilot.Camera->bUsePawnControlRotation=Control;}};
 auto Finish=[&](bool OK){Restore();return Make({{"passed",OK},{"normalEntry",Started},{"installedAssets",Parts.Num()==3},{"samples",Images},{"comparisonOnly",true},{"meshesRestored",true},{"personalSaveAccessed",false}});};
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 if(!ActionsDone){
  if(!Need(Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume")),TEXT("surface514 normal title continue")))return Finish(false);
  if(!Need(R.VesselPlayerRoot!=nullptr,TEXT("surface514 ship loaded")))return Finish(false);
  Loaded=Clone(G.Session.Data());Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;Started=true;
  Pilot.SetExternal(true);
  Pilot.SetActorTickEnabled(false);
  TArray<UStaticMeshComponent*> Cs;R.VesselPlayerRoot->GetOwner()->GetComponents(Cs);
  for(auto C:Cs){auto M=C->GetStaticMesh();if(!M)continue;const auto N=M->GetName();
   if(N!=TEXT("SM_C03_Hull")&&N!=TEXT("SM_C03_CargoDoor_Fore")&&N!=TEXT("SM_C03_CargoDoor_Aft"))continue;
   if(!Need(M->GetPathName()==TEXT("/Game/Wayfarer/Inspection514/Exterior/Meshes/")+N+TEXT(".")+N&&C->OverrideMaterials.Num()==0&&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision,TEXT("surface514 exact private mesh and NoCollision")))return Finish(false);
   const FString BeforeFolder=N==TEXT("SM_C03_Hull")?TEXT("/Game/Wayfarer/Inspection512/C03Hull/Meshes/"):TEXT("/Game/Wayfarer/Inspection482/Wear/Meshes/");
   auto Before=LoadObject<UStaticMesh>(nullptr,*(BeforeFolder+N+TEXT(".")+N));
   if(!Need(Before!=nullptr,TEXT("surface514 baseline available")))return Finish(false);
   Parts.Add(C);Current.Add(M);Old.Add(Before);
  }
  if(!Need(Parts.Num()==3,TEXT("surface514 three material-only copies")))return Finish(false);
  ActionsDone=true;return {};
 }
 const auto& View=Views[Step];const auto Root=R.VesselPlayerRoot->GetComponentTransform();
 if(Warm==0)for(int I=0;I<Parts.Num();++I)Parts[I]->SetStaticMesh(View.After?Current[I]:Old[I]);
 FVector Eye=Root.TransformPosition(View.Eye);const FVector Target=Root.TransformPosition(View.Target);
 FHitResult Hit;FCollisionQueryParams Query(SCENE_QUERY_STAT(Surface514Camera),false,&Pilot);Query.AddIgnoredActor(R.VesselPlayerRoot->GetOwner());
 if(R.GetWorld()->SweepSingleByChannel(Hit,Target,Eye,FQuat::Identity,ECC_Camera,FCollisionShape::MakeSphere(22),Query)){
  if(!Need(!Hit.bStartPenetrating&&Hit.Distance>250,TEXT("surface514 camera avoids berth")))return Finish(false);
  Eye=Target+(Eye-Target).GetSafeNormal()*FMath::Max(0.,Hit.Distance-23.);
 }
 Pilot.SetExternal(true);G.SetPresentationView(true,false);Pilot.Camera->bUsePawnControlRotation=false;
 Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(64);PC->PlayerCameraManager->UpdateCamera(0);
 if(!Need(Equal(V(Loaded).Data,V(G.Session.Data()).Data),TEXT("surface514 synthetic save unchanged")))return Finish(false);
 if(++Warm<90)return {};
 if(!Pending){Images.Add(V(Make({{"file",FString(View.Name)+TEXT(".png")},{"camera",Eye.ToString()},{"rotation",(Target-Eye).Rotation().ToString()},{"after",View.After},{"state",Clone(G.Session.Data())}})).Data);
  ShotPath=Directory/(FString(View.Name)+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};}
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("surface514 screenshot timeout"));return Finish(false);}
 if(++Step==UE_ARRAY_COUNT(Views))return Finish(true);Warm=0;Pending=false;return {};
}
