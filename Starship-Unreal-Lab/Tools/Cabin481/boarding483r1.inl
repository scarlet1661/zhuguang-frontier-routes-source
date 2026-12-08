// MAIN406 test-host override only. Not production source. No OS input or save writes.
// Requires UObject/StrongObjectPtr.h, HAL/IConsoleManager.h, Camera/PlayerCameraManager.h.
Map Terminal372(AWayfarerGameRuntime& R, AWayfarerCharacter& Pilot)
{
 struct FPair {const TCHAR* Original;const TCHAR* Candidate;};
 const FPair Pairs[]={{TEXT("/Game/Wayfarer/Inspection452/C03P0/SM_C03_AirlockStair.SM_C03_AirlockStair"),TEXT("/Game/Wayfarer/Inspection483/SM_C03_AirlockStair.SM_C03_AirlockStair")},{TEXT("/Game/Wayfarer/Inspection452/C03P0/SM_C03_AirlockStair_Lower.SM_C03_AirlockStair_Lower"),TEXT("/Game/Wayfarer/Inspection483/SM_C03_AirlockStair_Lower.SM_C03_AirlockStair_Lower")}};
 struct FView {const TCHAR* Name;FVector Eye,Target;float Fov;bool Candidate;};
 const FView Views[]={
 {TEXT("boarding-before"),FVector(160,1440,-90),FVector(160,540,15),76.f,false},
 {TEXT("boarding-after"),FVector(160,1440,-90),FVector(160,540,15),76.f,true},
 {TEXT("stowed-before"),FVector(160,1300,110),FVector(160,480,100),76.f,false},
 {TEXT("stowed-after"),FVector(160,1300,110),FVector(160,480,100),76.f,true},
 {TEXT("airlock-thin"),FVector(160,310,145),FVector(160,353,279),76.f,true}};
 struct FPart {
  TStrongObjectPtr<UStaticMeshComponent> Component;
  TStrongObjectPtr<UStaticMesh> Before,After;
  TArray<TObjectPtr<UMaterialInterface>> Overrides;
  TArray<TStrongObjectPtr<UMaterialInterface>> KeepMaterials;
  FTransform Transform;ECollisionEnabled::Type Collision;bool Shadow,Visible;
 };
 static TArray<FPart> Parts;static TArray<TPair<TWeakObjectPtr<USceneComponent>,FTransform>> Pivots;
 static TArray<TPair<TWeakObjectPtr<AActor>,bool>> Ticks;static List FrozenActors;
 static int Step=0,Warm=0;static bool Applied=false,Pending=false;
 static List ProtectionDifferences;static Map Loaded,Exposure,MeasuredExposure=Make({});static List Images;static FTransform CameraTransform;
 static FPostProcessSettings PostProcess;static float Fov=76,BlendWeight=0;
 static bool ControlRotation=false,ActorTick=false,External=false,Initialized=false;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto Restore=[&](){for(auto& P:Pivots)if(P.Key.IsValid())P.Key->SetRelativeTransform(P.Value);for(auto& P:Parts)if(P.After.IsValid())P.Transform=P.Component->GetComponentTransform();for(auto& Pair:Ticks)if(Pair.Key.IsValid())Pair.Key->SetActorTickEnabled(Pair.Value);for(auto& P:Parts){if(!P.Component.IsValid())continue;
   P.Component->SetStaticMesh(P.Before.Get());
   P.Component->OverrideMaterials=P.Overrides;P.Component->MarkRenderStateDirty();
  }
  if(Initialized){Pilot.SetExternal(External);Pilot.SetActorTickEnabled(ActorTick);
   Pilot.Camera->SetWorldTransform(CameraTransform);Pilot.Camera->SetFieldOfView(Fov);
   Pilot.Camera->PostProcessSettings=PostProcess;Pilot.Camera->PostProcessBlendWeight=BlendWeight;
   Pilot.Camera->bUsePawnControlRotation=ControlRotation;}
 };
 auto SameSession=[&](){return Equal(V(Loaded).Data,V(G.Session.Data()).Data);};
 auto Protected=[&](bool Candidate){for(auto& P:Parts){auto* C=P.Component.Get();if(!C)return false;
   auto FailProperty=[&](const TCHAR* Why){ProtectionDifferences.Add(V(Make({{"mesh",C->GetStaticMesh()?C->GetStaticMesh()->GetPathName():FString()},{"component",C->GetPathName()},{"property",FString(Why)},
    {"beforeTransform",P.Transform.ToString()},{"currentTransform",C->GetComponentTransform().ToString()},
    {"beforeCollision",int(P.Collision)},{"currentCollision",int(C->GetCollisionEnabled())},
    {"beforeVisible",P.Visible},{"currentVisible",C->IsVisible()},
    {"beforeShadow",P.Shadow},{"currentShadow",bool(C->CastShadow)},
    {"beforeOverrides",P.Overrides.Num()},{"currentOverrides",C->OverrideMaterials.Num()}})).Data);return false;};
   if(!C->GetComponentTransform().Equals(P.Transform,.00001))return FailProperty(TEXT("transform"));
   if(C->GetCollisionEnabled()!=P.Collision||C->CastShadow!=P.Shadow||C->IsVisible()!=P.Visible)return FailProperty(TEXT("visibility collision shadow"));
   const bool Change=Candidate&&P.After.IsValid();auto* M=Change?P.After.Get():P.Before.Get();
   if(C->GetStaticMesh()!=M)return FailProperty(TEXT("mesh"));
   if(Change){if(C->OverrideMaterials.Num()!=0)return FailProperty(TEXT("private override"));
    for(int J=0;J<C->GetNumMaterials();++J)if(C->GetMaterial(J)!=M->GetMaterial(J))return FailProperty(TEXT("private material"));
   }else if(C->OverrideMaterials!=P.Overrides)return FailProperty(TEXT("baseline override"));
  }if(!SameSession()){ProtectionDifferences.Add(V(Make({{"property","session"},{"before",Loaded},{"after",G.Session.Data()}})).Data);return false;}return true;};
 auto Finish=[&](bool Pass){Restore();
  const bool Restored=Initialized&&Protected(false);
  Check(TEXT("exterior406 restore all components and isolated session"),Restored);
  Parts.Empty();return Make({{"passed",Pass&&Restored},{"samples",Images},{"phase",Phase},
   {"frozenActors",FrozenActors},{"protectionDifferences",ProtectionDifferences},{"testOnly",true},{"productionInstalled",false},{"engineComparison",true},{"restored",Restored},{"measuredExposure",MeasuredExposure}});
 };
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 if(!ActionsDone){
  if(!Need(Phase==108&&!R.FixtureDirectory.IsEmpty()&&!G.Session.Dock().IsEmpty(),TEXT("exterior406 isolated docked fixture only")))return Make({{"passed",false}});
  auto* AutoExposure=IConsoleManager::Get().FindConsoleVariable(TEXT("r.DefaultFeature.AutoExposure"));
  if(!Need(AutoExposure&&AutoExposure->GetInt()==0,TEXT("exterior406 existing fixed exposure configuration")))return Make({{"passed",false}});
  if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("exterior406 actual client resume")))return Make({{"passed",false}});
  External=Pilot.External;ActorTick=Pilot.IsActorTickEnabled();CameraTransform=Pilot.Camera->GetComponentTransform();
  Fov=Pilot.Camera->FieldOfView;PostProcess=Pilot.Camera->PostProcessSettings;
  BlendWeight=Pilot.Camera->PostProcessBlendWeight;ControlRotation=Pilot.Camera->bUsePawnControlRotation;
  Initialized=true;Loaded=Clone(G.Session.Data());Pilot.SetExternal(false);Pilot.SetActorTickEnabled(false);
  // A static before/after comparison owns time; freeze every independent legacy
  // mechanism/world driver, then restore its original tick state on all exits.
  for(TActorIterator<AActor> It(R.GetWorld());It;++It)if(It->IsA<AWayfarerMechanisms>()||It->IsA<AWayfarerWorld>()){
   Ticks.Add({*It,It->IsActorTickEnabled()});FrozenActors.Add(V(Make({{"actor",It->GetPathName()},{"wasTicking",It->IsActorTickEnabled()}})).Data);It->SetActorTickEnabled(false);
  }
  int Found=0;
  for(TActorIterator<AActor> It(R.GetWorld());It;++It){TArray<UStaticMeshComponent*> Cs;It->GetComponents(Cs);
   for(auto* C:Cs){UStaticMesh* M=C->GetStaticMesh();if(!M)continue;
    FPart P;P.Component.Reset(C);P.Before.Reset(M);P.Overrides=C->OverrideMaterials;
    for(auto Mat:P.Overrides)if(Mat)P.KeepMaterials.Emplace(Mat.Get());
    P.Transform=C->GetComponentTransform();P.Collision=C->GetCollisionEnabled();P.Shadow=C->CastShadow;P.Visible=C->IsVisible();
    for(const auto& Pair:Pairs)if(M->GetPathName()==Pair.Original){
     P.After.Reset(LoadObject<UStaticMesh>(nullptr,Pair.Candidate));++Found;
     if(!Need(P.After.IsValid()&&P.After->GetRenderData(),TEXT("exterior406 candidate native asset present")))return Finish(false);
     const auto& A=M->GetStaticMaterials();const auto& B=P.After->GetStaticMaterials();
     if(!Need(B.Num()==A.Num(),TEXT("P13 unchanged material slot count")))return Finish(false);
     for(int J=0;J<A.Num();++J){
      const bool Screen=M->GetName()==TEXT("SM_C03_Interior")&&A[J].MaterialSlotName==FName(TEXT("mat_0003"));
      const bool Bound=B[J].MaterialInterface&&(Screen
       ?B[J].MaterialInterface==A[J].MaterialInterface
       :B[J].MaterialInterface->GetPathName().StartsWith(TEXT("/Game/Wayfarer/Inspection483/")));
      if(!Need(B[J].MaterialSlotName==A[J].MaterialSlotName&&Bound,TEXT("P13 private surfaces and unchanged shared screen slot")))return Finish(false);
     }

    }Parts.Add(MoveTemp(P));
   }
  }
  for(const auto& Pair:Pairs){int Count=0;for(const auto& P:Parts)Count+=P.Before->GetPathName()==Pair.Original;
   if(!Need(Count==1,TEXT("exterior406 unique target component")))return Finish(false);}
  if(!Need(Found==UE_ARRAY_COUNT(Pairs),TEXT("exterior406 all selected parts located")))return Finish(false);
  TArray<UStaticMeshComponent*> Fixtures;R.VesselPlayerRoot->GetOwner()->GetComponents(Fixtures);int Thin=0;
  for(auto C:Fixtures)if(C->ComponentHasTag(TEXT("C03Fixture"))&&C->ComponentHasTag(TEXT("airlock_wash"))){++Thin;
   if(!Need(C->GetRelativeLocation().Equals(FVector(160.21,353.182,279.607),.002)&&C->GetRelativeRotation().Quaternion().Equals(FQuat(.815588,-.047535,-.067697,.57269),.00001)&&!C->CastShadow&&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision,TEXT("thin483 actual transform and rendering flags")))return Finish(false);
  }if(!Need(Thin==1,TEXT("thin483 unique fixture")))return Finish(false);
  for(auto& P:Parts)if(P.After.IsValid())Pivots.Add({P.Component->GetAttachParent(),P.Component->GetAttachParent()->GetRelativeTransform()});
  int Width483=0,Height483=0;PC->GetViewportSize(Width483,Height483);if(Height483==720)Step=4;
  ActionsDone=true;return {};
 }
 auto View=Views[Step];
 if(!Need(R.VesselPlayerRoot!=nullptr,TEXT("C03 real vessel root")))return Finish(false);
 const auto Root=R.VesselPlayerRoot->GetComponentTransform();View.Eye=Root.TransformPosition(View.Eye);View.Target=Root.TransformPosition(View.Target);
 // Fixed cabin eyes are the authored standing/seated locations; no external orbit sweep.
 if(!Applied){for(auto& P:Pivots)P.Key->SetRelativeTransform((Step==2||Step==3)?FTransform::Identity:P.Value);
  for(auto& P:Parts)if(P.After.IsValid())P.Transform=P.Component->GetComponentTransform();
  for(auto& P:Parts)if(P.After.IsValid()){
   P.Component->SetStaticMesh(View.Candidate?P.After.Get():P.Before.Get());
   // Old component overrides would hide the new PBR. Restore the exact array later.
   if(View.Candidate)P.Component->OverrideMaterials.Empty();else P.Component->OverrideMaterials=P.Overrides;
   P.Component->MarkRenderStateDirty();
  }Applied=true;Warm=0;
 }
 Pilot.Camera->bUsePawnControlRotation=false;
 Pilot.Camera->SetWorldLocationAndRotation(View.Eye,(View.Target-View.Eye).Rotation());
 Pilot.Camera->SetFieldOfView(View.Fov);
 PC->PlayerCameraManager->UpdateCamera(0);
 // Audit owns time: no Simulate call. Existing lights/exposure/AA stay unchanged.
 if(!Protected(View.Candidate)){Need(false,TEXT("exterior406 only approved mesh and material bindings differ"));return Finish(false);}
 if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerMaterialPreflight")))return Finish(true);
 if(++Warm<90)return {};
 if(!Pending){Need(true,TEXT("exterior406 only approved mesh and material bindings differ"));
   List Bindings;for(const auto& P:Parts)if(P.After.IsValid()){
    List Mats,Defaults;for(int J=0;J<P.Component->GetNumMaterials();++J){Mats.Add(V(P.Component->GetMaterial(J)->GetPathName()).Data);Defaults.Add(V(P.Component->GetStaticMesh()->GetMaterial(J)->GetPathName()).Data);}
    Bindings.Add(V(Make({{"original",P.Before->GetPathName()},{"active",P.Component->GetStaticMesh()->GetPathName()},
     {"materials",Mats},{"assetMaterials",Defaults},{"overrideCount",P.Component->OverrideMaterials.Num()}})).Data);
   }
   // CameraCacheView contains unblended camera defaults, not renderer exposure.
   // Use the same LocalPlayer scene-view construction as GameViewportClient.
   auto* LP=PC->GetLocalPlayer();UGameViewportClient* VC=LP?LP->ViewportClient.Get():nullptr;
   if(!Need(VC&&VC->Viewport,TEXT("exterior406 native local viewport available")))return Finish(false);
   FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
   FVector Eye;FRotator Rotation;
   auto* NativeView=LP->CalcSceneView(&Family,Eye,Rotation,VC->Viewport);
   if(!Need(NativeView!=nullptr,TEXT("exterior406 native scene view available")))return Finish(false);
   if(!Need(Eye.Equals(View.Eye,.1)&&(Rotation-(View.Target-View.Eye).Rotation()).GetNormalized().IsNearlyZero(.01f),TEXT("exterior406 rendered camera matches requested fixed view")))return Finish(false);
   const auto& PP=NativeView->FinalPostProcessSettings;
   const auto CurrentExposure=Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},
    {"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias},{"physical",bool(PP.AutoExposureApplyPhysicalCameraExposure)},
    {"source","LocalPlayer::CalcSceneView.FinalPostProcessSettings"}});
   MeasuredExposure=CurrentExposure;
   if(!Need(PP.AutoExposureMethod==AEM_Manual||FMath::IsNearlyEqual(PP.AutoExposureMinBrightness,PP.AutoExposureMaxBrightness),TEXT("exterior406 final native exposure is fixed")))return Finish(false);
   if(!Exposure)Exposure=CurrentExposure;
   if(!Need(Equal(V(Exposure).Data,V(CurrentExposure).Data),TEXT("exterior406 native exposure identical before and after")))return Finish(false);
   List Lamps;TArray<UPointLightComponent*> Lights;R.VesselPlayerRoot->GetOwner()->GetComponents(Lights);
   for(auto C:Lights)if(C->ComponentHasTag(TEXT("C03CabinLight")))Lamps.Add(V(Make({{"id",C->GetName()},{"position",C->GetRelativeLocation().ToString()},
    {"direction",C->GetRelativeRotation().Vector().ToString()},{"candela",C->Intensity},{"rangeCm",C->AttenuationRadius},{"shadow",bool(C->CastShadows)}})).Data);
   if(!Need(Lamps.Num()==10,TEXT("P11 ten real scene lights in rendered comparison")))return Finish(false);
   Images.Add(V(Make({{"file",FString(View.Name)+TEXT(".png")},{"candidate",View.Candidate},
    {"camera",Eye.ToString()},{"rotation",Rotation.ToString()},
    {"cameraSource","LocalPlayer::CalcSceneView"},
    {"fov",View.Fov},{"exposure",CurrentExposure},{"bindings",Bindings},{"lights",Lamps},{"state",Clone(G.Session.Data())}})).Data);
   ShotPath=Directory/(FString(View.Name)+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("exterior406 capture timeout"));return Finish(false);}
 if(++Step==UE_ARRAY_COUNT(Views))return Finish(true);
 Applied=Pending=false;return {};
}
