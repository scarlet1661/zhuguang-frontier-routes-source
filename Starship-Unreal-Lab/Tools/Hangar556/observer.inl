// Explicit ordinary-client observer. Six originals per resolution, no transactions.
Map Hangar558(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 struct FPart{TStrongObjectPtr<UStaticMeshComponent> Component;TStrongObjectPtr<UStaticMesh> Before,After;FTransform Pose;bool Shadow,Floor;};
 struct FView{const TCHAR* Name;FVector Eye,Target;bool After,Hangar,Ground;};
 const FView Views[]={
  {TEXT("whole-ship-wall-before"),{3200,-3400,1550},{-300,0,40},false,false,false},
  {TEXT("whole-ship-wall-after"),{3200,-3400,1550},{-300,0,40},true,false,false},
  {TEXT("warehouse-entry-before"),{800,1000,6.5},{0,2400,250},false,true,false},
  {TEXT("warehouse-entry-after"),{800,1000,6.5},{0,2400,250},true,true,false},
  {TEXT("ground-surface-before"),{-480,-1110,-100},{-770,-620,-140},false,false,true},
  {TEXT("ground-surface-after"),{-480,-1110,-100},{-770,-620,-140},true,false,true}};
 static TArray<FPart> Parts;static List Images,Bindings;static Map Loaded,Exposure;
 static bool Started=false,Pending=false,External=false,Ticking=false,StationTick=false,Control=false;
 static int Step=0,Warm=0;static FTransform Camera;static float Fov=76;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
 if(!HUD)return {};
 auto Restore=[&](){for(auto& P:Parts){P.Component->SetStaticMesh(P.After.Get());P.Component->EmptyOverrideMaterials();}
  if(Started){Pilot.SetExternal(External);G.SetPresentationView(External,Pilot.Seated);Pilot.SetActorTickEnabled(Ticking);R.Stations->SetActorTickEnabled(StationTick);Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);Pilot.Camera->bUsePawnControlRotation=Control;}};
 auto End=[&](bool OK){Restore();bool Restored=Parts.Num()==20;for(auto& P:Parts)Restored&=P.Component->GetStaticMesh()==P.After.Get();
  return Make({{"passed",OK&&Restored},{"normalEntry",Started},{"comparisonOnly",true},{"meshesRestored",Restored},{"samples",Images},{"parts",Bindings},{"personalSaveAccessed",false}});};
 auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
 if(!ActionsDone){
  if(Phase!=108||R.FixtureDirectory.IsEmpty()||!HUD->ClickAuditButton(TEXT("title:resume"))||!R.VesselPlayerRoot.IsValid()||!R.Stations||G.Session.Dock()!=TEXT("haven"))return Fail(TEXT("hangar558 ordinary synthetic haven entry"));
  Loaded=Clone(G.Session.Data());Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;StationTick=R.Stations->IsActorTickEnabled();Started=true;
  Pilot.SetExternal(true);Pilot.SetActorTickEnabled(false);R.Stations->SetActorTickEnabled(false);
  for(const TCHAR* Id:{TEXT("wpart_00349"),TEXT("wpart_00352"),TEXT("wpart_00355"),TEXT("wpart_00370"),TEXT("wpart_00376"),TEXT("wpart_00385"),TEXT("wpart_00391"),TEXT("wpart_00397"),TEXT("wpart_00403"),TEXT("wpart_00409"),TEXT("wpart_00415"),TEXT("wpart_00658"),TEXT("wpart_00664"),TEXT("wpart_00670"),TEXT("wpart_00673"),TEXT("wpart_00676"),TEXT("wpart_00679"),TEXT("wpart_00682"),TEXT("wpart_00426"),TEXT("wpart_00643")}){
   UStaticMeshComponent* C=nullptr;int Count=0;
   for(TActorIterator<AActor> It(R.GetWorld());It;++It)if(It->ActorHasTag(TEXT("WorldRuntime"))&&It->ActorHasTag(FName(Id))){C=Cast<UStaticMeshComponent>(It->GetRootComponent());++Count;}
   const FString New=FString(TEXT("/Game/Wayfarer/Hangar556/Meshes/SM_W08_"))+Id;const int Number=FCString::Atoi(Id+6);
   const FString Old=FString(TEXT("/Game/Wayfarer/Runtime/World/Meshes/"))+(Number<=370?TEXT("batch_002_"):Number<=673?TEXT("batch_003_"):TEXT("batch_004_"))+Id;
   auto* M=LoadObject<UStaticMesh>(nullptr,*Old);
   if(Count!=1||!C||!M||C->GetStaticMesh()->GetPathName()!=New+TEXT(".SM_W08_")+Id||C->GetCollisionEnabled()!=ECollisionEnabled::NoCollision||C->OverrideMaterials.Num()!=0)return Fail(TEXT("hangar558 exact private visual actors"));
   FPart P;P.Component.Reset(C);P.Before.Reset(M);P.After.Reset(C->GetStaticMesh());P.Pose=C->GetComponentTransform();P.Shadow=C->CastShadow;P.Floor=Number==426||Number==643;Parts.Add(MoveTemp(P));
   Bindings.Add(V(Make({{"id",FString(Id)},{"before",M->GetPathName()},{"after",C->GetStaticMesh()->GetPathName()},{"material",C->GetMaterial(0)->GetPathName()},{"noCollision",true},{"shadow",C->CastShadow}})).Data);
  }
  ActionsDone=true;return {};
 }
 const auto& Vw=Views[Step];auto* Hangar=R.Stations->Resolve(TEXT("world/haven/FreightHangar"));if(!Hangar)return Fail(TEXT("hangar558 actual hangar root"));
 const FTransform Root=Vw.Hangar?Hangar->GetComponentTransform():R.VesselPlayerRoot->GetComponentTransform();
 if(Warm==0)for(auto& P:Parts){const bool New=Vw.After||(Vw.Ground&&!P.Floor);P.Component->SetStaticMesh(New?P.After.Get():P.Before.Get());P.Component->EmptyOverrideMaterials();}
 FVector Eye=Root.TransformPosition(Vw.Eye);const FVector Target=Root.TransformPosition(Vw.Target);
 if(!Vw.Ground&&!Vw.Hangar){FHitResult Hit;FCollisionQueryParams Q(SCENE_QUERY_STAT(Hangar558Camera),false,&Pilot);Q.AddIgnoredActor(R.VesselPlayerRoot->GetOwner());
  if(R.GetWorld()->SweepSingleByChannel(Hit,Target,Eye,FQuat::Identity,ECC_Camera,FCollisionShape::MakeSphere(22),Q)){
   if(Hit.bStartPenetrating||Hit.Distance<=250)return Fail(TEXT("hangar558 camera collision"));Eye=Target+(Eye-Target).GetSafeNormal()*FMath::Max(0.,Hit.Distance-23.);
  }}
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);PC->PlayerCameraManager->UpdateCamera(0);
 G.SetPresentationView(true,false);
 if(!Equal(V(Loaded).Data,V(G.Session.Data()).Data))return Fail(TEXT("hangar558 synthetic state unchanged"));
 for(auto& P:Parts)if(!P.Component->GetComponentTransform().Equals(P.Pose,.00001)||P.Component->CastShadow!=P.Shadow||P.Component->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)return Fail(TEXT("hangar558 transform collision shadow unchanged"));
 if(++Warm<90)return {};
 if(!Pending){
  auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;if(!VC||!VC->Viewport)return Fail(TEXT("hangar558 viewport"));
  FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
  FVector Actual;FRotator Rot;auto* View=LP->CalcSceneView(&Family,Actual,Rot,VC->Viewport);if(!View||!Actual.Equals(Eye,.1))return Fail(TEXT("hangar558 rendered camera"));
  const auto& PP=View->FinalPostProcessSettings;auto Current=Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}});
  if(!Vw.After)Exposure=Current;else if(!Equal(V(Exposure).Data,V(Current).Data))return Fail(TEXT("hangar558 unchanged pair exposure"));
  Images.Add(V(Make({{"file",FString(Vw.Name)+TEXT(".png")},{"after",Vw.After},{"camera",Actual.ToString()},{"rotation",Rot.ToString()},{"fov",76},{"exposure",Current},{"state",Clone(G.Session.Data())}})).Data);
  ShotPath=Directory/(FString(Vw.Name)+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};return Fail(TEXT("hangar558 screenshot written"));}
 if(++Step==UE_ARRAY_COUNT(Views))return End(true);Warm=0;Pending=false;return {};
}
