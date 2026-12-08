// Ordinary MAIN480 client. Load the installed assets normally; never swap meshes/materials.
Map Materials480(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 const TCHAR* Names[]={TEXT("SM_C03_Hull"),TEXT("SM_C03_CargoDoor_Fore"),TEXT("SM_C03_CargoDoor_Aft")};
 static int Step=0,Warm=0;static bool Pending=false,Started=false;
 static Map Loaded;static List Images,Bindings;static FTransform Camera;
 static float Fov=76;static bool External=false,Ticking=false,Control=false;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto Restore=[&](){if(Started){Pilot.SetExternal(External);Pilot.SetActorTickEnabled(Ticking);
  Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);Pilot.Camera->bUsePawnControlRotation=Control;}};
 auto Finish=[&](bool Good){Restore();return Make({{"passed",Good},{"normalEntry",Started},{"ordinaryBindings",Bindings},
  {"installedAssets",Bindings.Num()==3},{"samples",Images},{"personalSaveAccessed",false},{"meshSwaps",0}});};
 auto Need=[&](bool Good,const TCHAR* Why){return Check(Why,Good);};
 if(!ActionsDone){
  if(!Need(Phase==108&&!R.FixtureDirectory.IsEmpty()&&!G.Session.Dock().IsEmpty(),TEXT("materials480 isolated save with normal client")))return Finish(false);
  if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("materials480 normal title continue")))return Finish(false);
  Loaded=Clone(G.Session.Data());Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;
  External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;Started=true;
  Pilot.SetExternal(true);Pilot.SetActorTickEnabled(false);
  if(!Need(R.VesselPlayerRoot!=nullptr,TEXT("materials480 normal C03 binding")))return Finish(false);
  auto* Actor=R.VesselPlayerRoot->GetOwner();TArray<UStaticMeshComponent*> Cs;Actor->GetComponents(Cs);
  for(const auto Name:Names){int Count=0;for(auto* C:Cs)if(C->GetStaticMesh()&&C->GetStaticMesh()->GetName()==Name){
   ++Count;const UStaticMesh* M=C->GetStaticMesh();List Mats;
   if(!Need(M->GetPathName()==FString(TEXT("/Game/Wayfarer/Inspection471/C03Exterior/Meshes/"))+Name+TEXT(".")+Name,
     TEXT("materials480 ordinary load selects accepted P7")))return Finish(false);
   if(!Need(C->OverrideMaterials.Num()==0&&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision,
     TEXT("materials480 no override or mesh collision")))return Finish(false);
   for(int J=0;J<C->GetNumMaterials();++J){auto* Mat=C->GetMaterial(J);
    if(!Need(Mat&&Mat==M->GetMaterial(J)&&Mat->GetPathName().StartsWith(TEXT("/Game/Wayfarer/Inspection471/C03Exterior/Materials/")),
      TEXT("materials480 private material bindings survive packaging")))return Finish(false);
    Mats.Add(V(Mat->GetPathName()).Data);
   }
   Bindings.Add(V(Make({{"mesh",M->GetPathName()},{"materials",Mats}})).Data);
  }if(!Need(Count==1,TEXT("materials480 unique ordinary C03 part")))return Finish(false);}
  ActionsDone=true;return {};
 }
 const auto Root=R.VesselPlayerRoot->GetComponentTransform();
 FVector Eye=Root.TransformPosition(Step==0?FVector(3200,-3400,1550):FVector(-4400,-3400,1550));
 const FVector Target=Root.TransformPosition(Step==0?FVector(-300,0,40):FVector(-400,0,40));
 FHitResult Hit;FCollisionQueryParams Query(SCENE_QUERY_STAT(Materials480NormalCamera),false,&Pilot);
 Query.AddIgnoredActor(R.VesselPlayerRoot->GetOwner());
 if(R.GetWorld()->SweepSingleByChannel(Hit,Target,Eye,FQuat::Identity,ECC_Camera,FCollisionShape::MakeSphere(22),Query)){
  if(!Need(!Hit.bStartPenetrating&&Hit.Distance>250,TEXT("materials480 ordinary camera avoids berth")))return Finish(false);
  Eye=Target+(Eye-Target).GetSafeNormal()*FMath::Max(0.,Hit.Distance-23.);
 }
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());
 Pilot.Camera->SetFieldOfView(64);PC->PlayerCameraManager->UpdateCamera(0);
 if(!Need(Equal(V(Loaded).Data,V(G.Session.Data()).Data),TEXT("materials480 independent save unchanged")))return Finish(false);
 if(++Warm<90)return {};
 const FString Name=Step==0?TEXT("exterior-front"):TEXT("exterior-rear");
 if(!Pending){
  Images.Add(V(Make({{"file",Name+TEXT(".png")},{"camera",Eye.ToString()},{"rotation",(Target-Eye).Rotation().ToString()},
   {"fov",64},{"state",Clone(G.Session.Data())}})).Data);
  ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("materials480 screenshot timeout"));return Finish(false);}
 if(++Step==2)return Finish(true);Warm=0;Pending=false;return {};
}
