// Read-only fixed observer: baseline and three candidate LODs, same light/camera.
Map Equipment504(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot){
 auto& G=*R.Game;auto PC=Cast<APlayerController>(Pilot.Controller);auto HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
 if(!HUD)return {};
 static int View=0,Warm=0;static bool Pending=false;static Map Before;static List Images;static FTransform Frame;
 static UStaticMeshComponent* Parts[2]={};static UStaticMesh* Current[2]={};static UStaticMesh* Previous[2]={};
 auto End=[&](bool OK){for(int i=0;i<2;++i)if(Parts[i]&&Current[i]){Parts[i]->SetStaticMesh(Current[i]);Parts[i]->SetForcedLodModel(0);}
  return Make({{"passed",OK},{"normalEntry",ActionsDone},{"samples",Images},{"fixedObservers",true},{"personalSaveAccessed",false},
   {"comparisonOnly",true},{"lodsRestored",true},{"noTransactions",Equal(V(Before).Data,V(G.Session.Data()).Data)}});};
 if(!ActionsDone){
  if(!Check(TEXT("equipment504 normal entry at industrial dock"),HUD->ClickAuditButton(TEXT("title:resume"))&&G.Session.Dock()==TEXT("industrial_exchange")))return End(false);
  auto Root=R.Stations->Resolve(TEXT("world/industrial_exchange"));const auto Inside=R.Stations->AuditStationInterior(TEXT("industrial_exchange"));
  if(!Check(TEXT("equipment504 industrial interior active"),Root&&I(Inside,"visible")==32))return End(false);
  Frame=Root->GetComponentTransform();Frame.AddToTranslation(Frame.TransformVector(FVector(0,0,N(Inside,"floorShiftCm"))));
  TArray<UStaticMeshComponent*> Components;R.Stations->GetComponents(Components);
  for(auto C:Components)for(int i=0;i<2;++i)if(C->ComponentTags.Contains(FName(i==0?TEXT("industrial_exchange/interior/p03"):TEXT("industrial_exchange/interior/p04"))))Parts[i]=C;
  for(int i=0;i<2;++i){
   if(!Check(TEXT("equipment504 installed private mesh"),Parts[i]&&Parts[i]->GetStaticMesh()&&Parts[i]->GetStaticMesh()->GetName()==(i==0?TEXT("SM_W06I_Prop_PartsRack"):TEXT("SM_W06I_Prop_PowerCabinet"))))return End(false);
   Current[i]=Parts[i]->GetStaticMesh();Previous[i]=LoadObject<UStaticMesh>(nullptr,i==0?TEXT("/Game/Industrial495/Props/SM_W06_Prop_PartsRack"):TEXT("/Game/Industrial495/Props/SM_W06_Prop_PowerCabinet"));
   if(!Check(TEXT("equipment504 rollback mesh available, collision disabled"),Previous[i]&&Parts[i]->GetCollisionEnabled()==ECollisionEnabled::NoCollision))return End(false);
  }
  Before=Clone(G.Session.Data());G.ClosePanel();Pilot.SetExternal(false);Pilot.SetActorTickEnabled(false);Pilot.Camera->bUsePawnControlRotation=false;R.RefreshInput();ActionsDone=true;
 }
 if(Warm==0)for(int i=0;i<2;++i){Parts[i]->SetStaticMesh(View==0?Previous[i]:Current[i]);Parts[i]->SetForcedLodModel(View==0?1:View);}
 const FVector Eye=Frame.TransformPosition(FVector(250,10650,5)),Target=Frame.TransformPosition(FVector(930,10650,-65));
 Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);PC->PlayerCameraManager->UpdateCamera(0);
 if(!Check(TEXT("equipment504 observer leaves campaign unchanged"),Equal(V(Before).Data,V(G.Session.Data()).Data)))return End(false);
 if(++Warm<90)return {};
 const FString Name=View==0?TEXT("equipment-before"):FString::Printf(TEXT("equipment-lod%d"),View-1);
 if(!Pending){ShotPath=Directory/(Name+TEXT(".png"));Images.Add(V(Make({{"file",Name+TEXT(".png")},{"eye",Eye.ToString()},{"target",Target.ToString()},
    {"forcedLOD",View==0?0:View-1},{"baseline",View==0},{"fixedObserver",true}})).Data);FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};}
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Check(TEXT("equipment504 screenshot completes"),false);return End(false);}
 if(++View==4)return End(true);Warm=0;Pending=false;return {};
}
