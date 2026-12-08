// Staged only. Integrate after the frozen candidate has passed native import/reopen.
// Ordinary-client fixed-camera comparison; no gameplay transaction or OS input.
Map Outer564(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 struct FPart{TStrongObjectPtr<UStaticMeshComponent> C;TStrongObjectPtr<UStaticMesh> Before,After;FTransform Pose;bool Shadow;};
 struct FView{const TCHAR* Name;FVector Eye,Target;float Fov;};
 const FView Views[]={
  {TEXT("arrival"),{-26000,-2600,2400},{3000,5200,1700},62},
  {TEXT("berth"),{-3200,1800,450},{300,10600,1100},62},
  {TEXT("overview"),{-25000,-31000,21000},{800,7000,2600},50}};
 static TArray<FPart> Parts;static TStrongObjectPtr<USceneComponent> Root;
 static Map Loaded,StationBefore,OuterBefore,Exposure,LightingBefore;static List Images,Bindings;
 static bool Started=false,Pending=false,External=false,Ticking=false,StationTick=false,Control=false;
 static int Step=0,Warm=0,Changed=0;static FTransform Camera;static float Fov=76;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto Restore=[&](){for(auto& P:Parts){P.C->SetStaticMesh(P.After.Get());P.C->EmptyOverrideMaterials();}
  if(Started){Pilot.SetExternal(External);G.SetPresentationView(External,Pilot.Seated);Pilot.SetActorTickEnabled(Ticking);
   R.Stations->SetActorTickEnabled(StationTick);Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);Pilot.Camera->bUsePawnControlRotation=Control;}};
 auto End=[&](bool OK){Restore();bool Restored=Parts.Num()==10;for(auto& P:Parts)Restored&=P.C->GetStaticMesh()==P.After.Get();
  return Make({{"passed",OK&&Restored},{"normalEntry",Started},{"comparisonOnly",true},{"meshesRestored",Restored},
   {"changedParts",Changed},{"parts",Bindings},{"samples",Images},{"personalSaveAccessed",false}});};
 auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
 auto Lights=[&](){List Out;TArray<UPointLightComponent*> All;R.Stations->GetComponents(All);
  for(auto* C:All)if(C->GetAttachParent()==Root.Get())Out.Add(V(Make({{"at",C->GetComponentLocation().ToString()},
   {"intensity",C->Intensity},{"units",int(C->IntensityUnits)},{"color",C->GetLightColor().ToString()},
   {"radius",C->AttenuationRadius},{"sourceRadius",C->SourceRadius},{"shadow",bool(C->CastShadows)}})).Data);
  return Make({{"count",Out.Num()},{"lights",Out}});};
 if(!ActionsDone){
  if(Phase!=108||R.FixtureDirectory.IsEmpty()||!R.Stations||!HUD->ClickAuditButton(TEXT("title:resume"))||G.Session.Dock()!=TEXT("outer_hub"))
   return Fail(TEXT("outer564 ordinary synthetic north-hub entry"));
  StationBefore=R.Stations->AuditStationInterior();
  if(!B(StationBefore,"ready")||I(StationBefore,"contacts")!=34)return Fail(TEXT("outer564 original active contacts"));
  OuterBefore=R.Stations->AuditOuterArt();
  Loaded=Clone(G.Session.Data());Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;
  External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();StationTick=R.Stations->IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;Started=true;
  Pilot.SetExternal(true);Pilot.SetActorTickEnabled(false);R.Stations->SetActorTickEnabled(false);
  TArray<UStaticMeshComponent*> Components;R.Stations->GetComponents(Components);
  for(int Number:{2,3,4,5,6,7,8,9,10,11}){
   const FString Id=FString::Printf(TEXT("outer_hub/%03d"),Number);UStaticMeshComponent* C=nullptr;UStaticMeshComponent* Original=nullptr;
   for(auto* Item:Components){if(Item->ComponentTags.Contains(FName(*(Id+TEXT("/finish561")))))C=Item;
    if(Item->ComponentTags.Contains(TEXT("OuterArt428"))&&Item->ComponentTags.Contains(FName(*Id)))Original=Item;}
   if(!C||!Original||!Original->GetStaticMesh()||Original->GetCollisionEnabled()!=ECollisionEnabled::QueryOnly||Original->IsVisible()||!Original->bHiddenInGame)
    return Fail(TEXT("outer564 original query collider retained and hidden"));
   auto* Before=Original->GetStaticMesh().Get();auto* After=C->GetStaticMesh().Get();const bool ChangedAsset=Before!=After;
   if(!ChangedAsset||!After->GetPathName().StartsWith(TEXT("/Game/World428/Finish561/"))||C->OverrideMaterials.Num()!=0||C->GetCollisionEnabled()!=ECollisionEnabled::NoCollision||!C->IsVisible()||C->bHiddenInGame)
    return Fail(TEXT("outer564 private visible skin with no collision"));
   if(!Root.IsValid())Root.Reset(C->GetAttachParent());
   if(!Root.IsValid()||C->GetAttachParent()!=Root.Get())return Fail(TEXT("outer564 single actual station root"));
   FPart P;P.C.Reset(C);P.Before.Reset(Before);P.After.Reset(After);P.Pose=C->GetComponentTransform();P.Shadow=C->CastShadow;
   Parts.Add(MoveTemp(P));Changed+=ChangedAsset?1:0;
   Bindings.Add(V(Make({{"id",Id},{"before",Before->GetPathName()},{"after",After->GetPathName()},{"changed",ChangedAsset},{"noCollision",true}})).Data);
  }
  if(Changed==0)return Fail(TEXT("outer564 candidate actually installed in comparison client"));
  LightingBefore=Lights();
  ActionsDone=true;return {};
 }
 const auto& Vw=Views[Step/2];const bool After=Step%2!=0;
 if(Warm==0)for(auto& P:Parts){P.C->SetStaticMesh(After?P.After.Get():P.Before.Get());P.C->EmptyOverrideMaterials();}
 const FVector Eye=Root->GetComponentTransform().TransformPosition(Vw.Eye),Target=Root->GetComponentTransform().TransformPosition(Vw.Target);
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(Vw.Fov);
 PC->PlayerCameraManager->UpdateCamera(0);G.SetPresentationView(true,false);
 if(!Equal(V(Loaded).Data,V(G.Session.Data()).Data)||!Equal(V(StationBefore).Data,V(R.Stations->AuditStationInterior()).Data)||!Equal(V(LightingBefore).Data,V(Lights()).Data)||!Equal(V(OuterBefore).Data,V(R.Stations->AuditOuterArt()).Data))
  return Fail(TEXT("outer564 pair preserves data contacts and lighting"));
 for(const auto& P:Parts)if(!P.C->GetComponentTransform().Equals(P.Pose,.00001)||P.C->CastShadow!=P.Shadow||P.C->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)
  return Fail(TEXT("outer564 component pose collision shadow unchanged"));
 if(++Warm<90)return {};
 if(!Pending){
  auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;if(!VC||!VC->Viewport)return Fail(TEXT("outer564 ordinary viewport"));
  FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
  FVector Actual;FRotator Rotation;auto* View=LP->CalcSceneView(&Family,Actual,Rotation,VC->Viewport);
  if(!View||!Actual.Equals(Eye,.1))return Fail(TEXT("outer564 rendered camera matches root-space viewpoint"));
  const auto& PP=View->FinalPostProcessSettings;auto Current=Make({{"method",int(PP.AutoExposureMethod)},
   {"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}});
  if(!After)Exposure=Current;else if(!Equal(V(Exposure).Data,V(Current).Data))return Fail(TEXT("outer564 pair exposure settings unchanged"));
  const FString Name=FString(Vw.Name)+(After?TEXT("-after"):TEXT("-before"));
  Images.Add(V(Make({{"file",Name+TEXT(".png")},{"after",After},{"camera",Actual.ToString()},
   {"rotation",Rotation.ToString()},{"fov",Vw.Fov},{"exposure",Current},{"state",Clone(G.Session.Data())},
   {"station",StationBefore},{"outer",OuterBefore},{"lighting",LightingBefore}})).Data);
  ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};return Fail(TEXT("outer564 screenshot written"));}
 if(++Step==UE_ARRAY_COUNT(Views)*2)return End(true);Warm=0;Pending=false;return {};
}
