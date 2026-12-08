// Isolated fixed cameras; no OS input and no transaction. P8 already accepted.
Map Terminal372(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 struct FView{const TCHAR* Name;FVector Eye,Target;float Fov;};
 const FView Views[]={
  {TEXT("fixtures-aisle"),FVector(70,200,140),FVector(-440,200,290),76},
  {TEXT("fixtures-helm"),FVector(842,0,220),FVector(600,0,345),76},
  {TEXT("doors-before"),FVector(-530,-1700,150),FVector(-390,-520,65),64},
  {TEXT("doors-after"),FVector(-530,-1700,150),FVector(-390,-520,65),64}};
 struct FMaterial{TStrongObjectPtr<UStaticMeshComponent> Part;TArray<TObjectPtr<UMaterialInterface>> Original;TArray<TStrongObjectPtr<UMaterialInterface>> Keep,After;};
 static TArray<FMaterial> Wear;static TArray<TPair<TWeakObjectPtr<AActor>,bool>> Ticks;
 static List Images,FixtureRows,Lamps;static Map Loaded,Exposure;
 static int Step=0,Warm=0;static bool Pending=false,Started=false,External=false,Ticking=false,Control=false;
 static FTransform Camera;static float Fov=76;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto Restore=[&](){for(auto& P:Wear){P.Part->OverrideMaterials=P.Original;P.Part->MarkRenderStateDirty();}
  for(auto P:Ticks)if(P.Key.IsValid())P.Key->SetActorTickEnabled(P.Value);
  if(Started){Pilot.SetExternal(External);Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);Pilot.Camera->bUsePawnControlRotation=Control;}};
 auto Finish=[&](bool OK){Restore();bool Restored=true;for(auto& P:Wear)Restored&=P.Part->OverrideMaterials==P.Original;
  return Make({{"passed",OK&&Restored},{"testOnly",true},{"engineComparison",true},{"restored",Restored},{"productionInstalled",false},
   {"samples",Images},{"fixtures",FixtureRows},{"lights",Lamps},{"wearMeshCount",Wear.Num()},{"meshSwaps",0}});};
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 if(!ActionsDone){
  if(!Need(Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume")),TEXT("fixtures482 isolated normal title entry")))return Finish(false);
  if(!Need(R.VesselPlayerRoot!=nullptr,TEXT("fixtures482 vessel exists")))return Finish(false);
  Loaded=Clone(G.Session.Data());Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;
  External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;Started=true;
  Pilot.SetExternal(false);Pilot.SetActorTickEnabled(false);
  for(TActorIterator<AActor> It(R.GetWorld());It;++It)if(It->IsA<AWayfarerMechanisms>()||It->IsA<AWayfarerWorld>()){
   Ticks.Add({*It,It->IsActorTickEnabled()});It->SetActorTickEnabled(false);}
  TArray<UStaticMeshComponent*> Cs;R.VesselPlayerRoot->GetOwner()->GetComponents(Cs);
  for(auto C:Cs){auto M=C->GetStaticMesh();if(!M)continue;
   if(C->ComponentHasTag(TEXT("C03Fixture"))){
    if(!Need(M->GetPathName().StartsWith(TEXT("/Game/Wayfarer/Inspection482/Fixtures/"))&&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision&&!C->CastShadow,TEXT("fixtures482 private meshes no shadow collision")))return Finish(false);
    FixtureRows.Add(V(Make({{"id",C->GetName()},{"mesh",M->GetPathName()},{"transform",C->GetRelativeTransform().ToString()},
      {"housing",C->GetMaterial(0)->GetPathName()},{"lens",C->GetMaterial(1)->GetPathName()}})).Data);
   }
   if(M->GetName()==TEXT("SM_C03_Hull")||M->GetName().StartsWith(TEXT("SM_C03_CargoDoor_"))){
    FMaterial P;P.Part.Reset(C);P.Original=C->OverrideMaterials;
    for(int J=0;J<C->GetNumMaterials();++J){P.Keep.Emplace(C->GetMaterial(J));
     const auto Slot=M->GetStaticMaterials()[J].MaterialSlotName.ToString();const auto Name=FString(TEXT("/Game/Wayfarer/Inspection482/Wear/MI_C03_Exterior_"))+Slot;
     P.After.Emplace(LoadObject<UMaterialInterface>(nullptr,*Name));if(!Need(P.After.Last().IsValid(),TEXT("fixtures482 new chip material present")))return Finish(false);
    }Wear.Add(MoveTemp(P));
   }
  }
  TArray<UPointLightComponent*> Lights;R.VesselPlayerRoot->GetOwner()->GetComponents(Lights);
  for(auto C:Lights)if(C->ComponentHasTag(TEXT("C03CabinLight")))Lamps.Add(V(Make({{"id",C->GetName()},{"cd",C->Intensity},{"position",C->GetRelativeLocation().ToString()}})).Data);
  if(!Need(FixtureRows.Num()==9&&Lamps.Num()==10&&Wear.Num()==3,TEXT("fixtures482 nine fixtures ten lights three exterior parts")))return Finish(false);
  ActionsDone=true;return {};
 }
 const auto& View=Views[Step];const auto Root=R.VesselPlayerRoot->GetComponentTransform();
 const FVector Eye=Root.TransformPosition(View.Eye),Target=Root.TransformPosition(View.Target);
 if(Warm==0){for(auto& P:Wear){P.Part->OverrideMaterials=P.Original;if(Step==3)for(int J=0;J<P.After.Num();++J)P.Part->SetMaterial(J,P.After[J].Get());P.Part->MarkRenderStateDirty();}}
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(View.Fov);PC->PlayerCameraManager->UpdateCamera(0);
 if(!Need(Equal(V(Loaded).Data,V(G.Session.Data()).Data),TEXT("fixtures482 save state unchanged")))return Finish(false);
 if(++Warm<90)return {};
 if(!Pending){
  auto LP=PC->GetLocalPlayer();auto VC=LP?LP->ViewportClient.Get():nullptr;if(!Need(VC&&VC->Viewport,TEXT("fixtures482 native viewport")))return Finish(false);
  FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));FVector Actual;FRotator Rot;
  auto Scene=LP->CalcSceneView(&Family,Actual,Rot,VC->Viewport);if(!Need(Scene&&Actual.Equals(Eye,.1),TEXT("fixtures482 actual camera")))return Finish(false);
  const auto& PP=Scene->FinalPostProcessSettings;auto Ex=Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}});
  if(!Exposure)Exposure=Ex;if(!Need(Equal(V(Exposure).Data,V(Ex).Data),TEXT("fixtures482 fixed exposure")))return Finish(false);
  Images.Add(V(Make({{"file",FString(View.Name)+TEXT(".png")},{"camera",Actual.ToString()},{"rotation",Rot.ToString()},{"fov",View.Fov},{"exposure",Ex},{"state",Clone(G.Session.Data())},{"wearCandidate",Step==3}})).Data);
  ShotPath=Directory/(FString(View.Name)+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("fixtures482 screenshot timeout"));return Finish(false);}
 if(++Step==4)return Finish(true);Warm=0;Pending=false;return {};
}
