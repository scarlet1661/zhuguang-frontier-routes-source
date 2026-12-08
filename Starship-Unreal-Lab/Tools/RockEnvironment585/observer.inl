// One natural hub -> mine trip. Freeze simulation only for same-pose image pairs.
// No OS input; independent fixture. Swap old/new rock only while simulation is held.
// The trip runs on the candidate. Frozen mapping acceptance must precede staging/building.
// Existing two private meshes have already passed native import; no new assets here.
Map RockEnvironment585(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 static bool Launched=false,Pairing=false,Pending=false;static int Group=0,Variant=0,Warm=0;
 static double Total=0;static FString Name;static List Images,Times;
 static Map Pose,Exposure,EnvironmentChecks=Make({});static TArray<UStaticMeshComponent*> Visuals;
 static TMap<TWeakObjectPtr<UStaticMeshComponent>,FString> ProtectedAssets;
 auto AssetBinding=[](UStaticMeshComponent* C){FString S=C->GetStaticMesh()?C->GetStaticMesh()->GetPathName():TEXT("null");
  S+=TEXT("|")+C->GetRelativeTransform().ToString();for(int I=0;I<C->GetNumMaterials();++I)S+=TEXT("|")+(C->GetMaterial(I)?C->GetMaterial(I)->GetPathName():FString(TEXT("null")));return S;};
 auto ProtectedUnchanged=[&](){for(const auto& P:ProtectedAssets)if(!P.Key.IsValid()||AssetBinding(P.Key.Get())!=P.Value)return false;return true;};
 struct FVariant {TStrongObjectPtr<UStaticMesh> Before,After;TStrongObjectPtr<UMaterialInterface> Material;};
 static TArray<FVariant> Variants;static List Bindings;
 auto Show=[&](bool Candidate){for(int32 I=0;I<Variants.Num();++I){auto* C=Visuals[I];const auto& P=Variants[I];
  C->SetStaticMesh(Candidate?P.After.Get():P.Before.Get());C->EmptyOverrideMaterials();if(Candidate)C->SetMaterial(0,P.Material.Get());}};
 auto Site=[&](){return R.Stations->Resolve(TEXT("world/belt_mine"));};
 auto ViewSite=[&](){
  // Use the normal mouse-look path: a player can turn the external orbit toward
  // the north worksite. Do not teleport the camera or move the environment.
  const FVector Target=Site()->GetComponentTransform().TransformPosition(FVector(0,10000,1000));
  FVector D=-Target.GetSafeNormal();D.Z=.16;D.Normalize();const auto Current=Pilot.OrbitState().Direction;
  const double Turn=FMath::FindDeltaAngleRadians(FMath::Atan2(Current.Y,Current.X),FMath::Atan2(D.Y,D.X));
  Pilot.ApplyLookDelta(-Turn/.025,(FMath::Asin(D.Z)-FMath::Asin(Current.Z))/.025,true);Pilot.UpdateOrbit(0,true);
 };
 auto Record=[&](const char* Key,bool OK){Set(EnvironmentChecks,Key,OK);Check(UTF8_TO_TCHAR(Key),OK);return OK;};
 auto End=[&](bool OK){Show(true);return Make({{"passed",OK},{"rockEnvironment585",true},{"normalEntry",ActionsDone},{"arrived",G.Session.Dock()==TEXT("belt_mine")},
  {"checks",EnvironmentChecks},{"samples",Images},{"parts",Bindings},{"environment",R.Stations->AuditMineEnvironment571()},{"simulationSeconds",Total},
  {"personalSaveAccessed",false},{"simulationHeldOnlyForPairs",true}});};
 auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
 auto Sync=[&](){const auto Feet=Pilot.GetActorLocation()-FVector(0,0,92);G.Feet=FVector3f(Feet.Y,Feet.Z,Feet.X)*.01f;
  G.SetPresentationView(Pilot.External,Pilot.Seated);R.RefreshInput();};
 if(!ActionsDone){
  if(!HUD->ClickAuditButton(TEXT("title:resume"))||G.Session.Dock()!=TEXT("outer_hub")||Pilot.HasVesselSeat())return Fail(TEXT("environment585 synthetic K01 hub entry"));
  G.ClosePanel();Pilot.SetExternal(false);
  Pilot.SetActorLocation(AWayfarerMechanisms::Unity(0,0,5.9)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
  Pilot.ToggleSeat();if(!Pilot.Seated)return Fail(TEXT("environment585 installed seat eye"));
  Pilot.SetActorTickEnabled(false);Sync();
  TArray<UStaticMeshComponent*> All;R.Stations->GetComponents(All);
  struct FExpected {FString Kind,Mesh,Parent;double Scale,Detail,Second;};
  const TMap<FString,FExpected> Expected={
   {TEXT("belt_mine/environment/middle/A00"),{TEXT("RockMain"),TEXT("/Game/World428/RockMain583/Meshes/SM_W04_Mine_RockMain"),TEXT("/Game/World428/RockMain583/Materials/MI_W13_RockMain583_Photo"),1.1024000000,154.3360000000,61.7344000000}},
   {TEXT("belt_mine/environment/middle/A03"),{TEXT("RockC"),TEXT("/Game/World428/RockC579/Meshes/SM_W04_Mine_RockC"),TEXT("/Game/World428/RockC579/Materials/MI_W13_RockC579_Photo"),0.5028000000,48.6040000000,19.4416000000}},
   {TEXT("belt_mine/environment/middle/A04"),{TEXT("RockC"),TEXT("/Game/World428/RockC579/Meshes/SM_W04_Mine_RockC"),TEXT("/Game/World428/RockC579/Materials/MI_W13_RockC579_Photo"),0.7209000000,69.6870000000,27.8748000000}},
   {TEXT("belt_mine/environment/middle/B01"),{TEXT("RockC"),TEXT("/Game/World428/RockC579/Meshes/SM_W04_Mine_RockC"),TEXT("/Game/World428/RockC579/Materials/MI_W13_RockC579_Photo"),0.6390000000,61.7700000000,24.7080000000}},
   {TEXT("belt_mine/environment/middle/B02"),{TEXT("RockC"),TEXT("/Game/World428/RockC579/Meshes/SM_W04_Mine_RockC"),TEXT("/Game/World428/RockC579/Materials/MI_W13_RockC579_Photo"),0.6379000000,61.6636666667,24.6654666667}},
   {TEXT("belt_mine/environment/middle/C00"),{TEXT("RockMain"),TEXT("/Game/World428/RockMain583/Meshes/SM_W04_Mine_RockMain"),TEXT("/Game/World428/RockMain583/Materials/MI_W13_RockMain583_Photo"),1.6339000000,228.7460000000,91.4984000000}},
   {TEXT("belt_mine/environment/middle/C03"),{TEXT("RockC"),TEXT("/Game/World428/RockC579/Meshes/SM_W04_Mine_RockC"),TEXT("/Game/World428/RockC579/Materials/MI_W13_RockC579_Photo"),0.9335000000,90.2383333333,36.0953333333}},
   {TEXT("belt_mine/environment/middle/C04"),{TEXT("RockC"),TEXT("/Game/World428/RockC579/Meshes/SM_W04_Mine_RockC"),TEXT("/Game/World428/RockC579/Materials/MI_W13_RockC579_Photo"),0.8315000000,80.3783333333,32.1513333333}},
   {TEXT("belt_mine/environment/middle/E00"),{TEXT("RockC"),TEXT("/Game/World428/RockC579/Meshes/SM_W04_Mine_RockC"),TEXT("/Game/World428/RockC579/Materials/MI_W13_RockC579_Photo"),0.8584000000,82.9786666667,33.1914666667}},
   {TEXT("belt_mine/environment/middle/E01"),{TEXT("RockC"),TEXT("/Game/World428/RockC579/Meshes/SM_W04_Mine_RockC"),TEXT("/Game/World428/RockC579/Materials/MI_W13_RockC579_Photo"),1.0036000000,97.0146666667,38.8058666667}},
   {TEXT("belt_mine/environment/far/D00"),{TEXT("RockMain"),TEXT("/Game/World428/RockMain583/Meshes/SM_W04_Mine_RockMain"),TEXT("/Game/World428/RockMain583/Materials/MI_W13_RockMain583_Photo"),2.2563000000,315.8820000000,126.3528000000}},
   {TEXT("belt_mine/environment/far/D01"),{TEXT("RockMain"),TEXT("/Game/World428/RockMain583/Meshes/SM_W04_Mine_RockMain"),TEXT("/Game/World428/RockMain583/Materials/MI_W13_RockMain583_Photo"),2.2347000000,312.8580000000,125.1432000000}},
   {TEXT("belt_mine/environment/far/D02"),{TEXT("RockMain"),TEXT("/Game/World428/RockMain583/Meshes/SM_W04_Mine_RockMain"),TEXT("/Game/World428/RockMain583/Materials/MI_W13_RockMain583_Photo"),3.5799000000,501.1860000000,200.4744000000}},
   {TEXT("belt_mine/environment/far/D03"),{TEXT("RockMain"),TEXT("/Game/World428/RockMain583/Meshes/SM_W04_Mine_RockMain"),TEXT("/Game/World428/RockMain583/Materials/MI_W13_RockMain583_Photo"),2.5977000000,363.6780000000,145.4712000000}},
   {TEXT("belt_mine/environment/far/D04"),{TEXT("RockMain"),TEXT("/Game/World428/RockMain583/Meshes/SM_W04_Mine_RockMain"),TEXT("/Game/World428/RockMain583/Materials/MI_W13_RockMain583_Photo"),2.3171000000,324.3940000000,129.7576000000}},
   {TEXT("belt_mine/environment/far/D05"),{TEXT("RockMain"),TEXT("/Game/World428/RockMain583/Meshes/SM_W04_Mine_RockMain"),TEXT("/Game/World428/RockMain583/Materials/MI_W13_RockMain583_Photo"),3.9014000000,546.1960000000,218.4784000000}},
   {TEXT("belt_mine/environment/far/D12"),{TEXT("RockC"),TEXT("/Game/World428/RockC579/Meshes/SM_W04_Mine_RockC"),TEXT("/Game/World428/RockC579/Materials/MI_W13_RockC579_Photo"),2.5054000000,242.1886666667,96.8754666667}},
   {TEXT("belt_mine/environment/far/D13"),{TEXT("RockC"),TEXT("/Game/World428/RockC579/Meshes/SM_W04_Mine_RockC"),TEXT("/Game/World428/RockC579/Materials/MI_W13_RockC579_Photo"),2.5605000000,247.5150000000,99.0060000000}},
   {TEXT("belt_mine/environment/far/D14"),{TEXT("RockC"),TEXT("/Game/World428/RockC579/Meshes/SM_W04_Mine_RockC"),TEXT("/Game/World428/RockC579/Materials/MI_W13_RockC579_Photo"),3.4731000000,335.7330000000,134.2932000000}},
   {TEXT("belt_mine/environment/far/D15"),{TEXT("RockC"),TEXT("/Game/World428/RockC579/Meshes/SM_W04_Mine_RockC"),TEXT("/Game/World428/RockC579/Materials/MI_W13_RockC579_Photo"),3.0956000000,299.2413333333,119.6965333333}},
   {TEXT("belt_mine/environment/far/D16"),{TEXT("RockC"),TEXT("/Game/World428/RockC579/Meshes/SM_W04_Mine_RockC"),TEXT("/Game/World428/RockC579/Materials/MI_W13_RockC579_Photo"),3.0852000000,298.2360000000,119.2944000000}},
   {TEXT("belt_mine/environment/far/D17"),{TEXT("RockC"),TEXT("/Game/World428/RockC579/Meshes/SM_W04_Mine_RockC"),TEXT("/Game/World428/RockC579/Materials/MI_W13_RockC579_Photo"),3.6398000000,351.8473333333,140.7389333333}},
  };
  TSet<FString> Seen;bool Correct=true,Queries=true,Materials=true;int32 EnvironmentCount=0;
  for(auto* C:All){
   if(!C->ComponentTags.Contains(TEXT("MineEnvironment571")))continue;
   ++EnvironmentCount;
   const FString Tag=C->ComponentTags.Last().ToString();const auto* Want=Expected.Find(Tag);if(!Want)continue;
   if(Seen.Contains(Tag))return Fail(TEXT("environment585 duplicate environment ID"));Seen.Add(Tag);
   UStaticMesh* Mesh=C->GetStaticMesh();auto* MID=Cast<UMaterialInstanceDynamic>(C->GetMaterial(0));
   const FString ObjectPath=Want->Mesh+TEXT(".")+FPaths::GetBaseFilename(Want->Mesh);
   const FString ParentPath=Want->Parent+TEXT(".")+FPaths::GetBaseFilename(Want->Parent);
   if(!Mesh||!MID||!MID->Parent||Mesh->GetPathName()!=ObjectPath||MID->Parent->GetPathName()!=ParentPath)
    return Fail(TEXT("environment585 private reviewed visual and per-component material"));
   const FString OldPath=TEXT("/Game/World428/Finish568/Meshes/SM_W04_Mine_")+Want->Kind;
   auto* Old=LoadObject<UStaticMesh>(nullptr,*OldPath);if(!Old)return Fail(TEXT("environment585 baseline retained"));
   Correct &= Mesh!=Old&&Mesh->GetBoundingBox().Equals(Old->GetBoundingBox(),.03)&&
    Mesh->GetRenderData()->LODResources[0].GetNumTriangles()==Old->GetRenderData()->LODResources[0].GetNumTriangles()&&
    C->GetRelativeScale3D().Equals(FVector(Want->Scale),1e-6)&&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision;
   UStaticMeshComponent* Query=nullptr;for(auto* Q:All)if(Q->ComponentTags.Contains(TEXT("MineEnvironmentContact571"))&&Q->ComponentTags.Contains(FName(*Tag)))Query=Q;
   Queries &= Query&&Query->GetStaticMesh()&&Query->GetStaticMesh()->GetPathName()==
    TEXT("/Game/World428/Placed/SM_W04_Mine_")+Want->Kind+TEXT(".SM_W04_Mine_")+Want->Kind&&
    Query->GetRelativeTransform().Equals(C->GetRelativeTransform());
   float Detail=0,Second=0;Materials &= MID->GetScalarParameterValue(FMaterialParameterInfo(TEXT("DetailTiling")),Detail)&&
    MID->GetScalarParameterValue(FMaterialParameterInfo(TEXT("SecondTiling")),Second)&&
    FMath::IsNearlyEqual(double(Detail),Want->Detail,1e-4)&&FMath::IsNearlyEqual(double(Second),Want->Second,1e-4);
   for(auto Param:{TEXT("CrackDarken"),TEXT("CrackRough"),TEXT("DetailNormal"),TEXT("DetailNormalCrack"),TEXT("MacroNormal"),TEXT("SecondNormal"),TEXT("SecondWeight"),TEXT("ToneAmount")}){
    float A0=0,B0=0;Materials &= MID->GetScalarParameterValue(FMaterialParameterInfo(Param),A0)&&MID->Parent->GetScalarParameterValue(FMaterialParameterInfo(Param),B0)&&A0==B0;
   }
   Visuals.Add(C);auto& P=Variants.AddDefaulted_GetRef();P.Before.Reset(Old);P.After.Reset(Mesh);P.Material.Reset(MID);
   Bindings.Add(V(Make({{"id",Tag},{"before",Old->GetPathName()},{"after",Mesh->GetPathName()},
    {"parent",MID->Parent->GetPathName()},{"scale",Want->Scale},{"DetailTiling",double(Detail)},{"SecondTiling",double(Second)},
    {"query",Query&&Query->GetStaticMesh()?Query->GetStaticMesh()->GetPathName():FString()},
    {"component",C->GetPathName()},{"relativeTransform",C->GetRelativeTransform().ToString()}})).Data);
  }
  if(!Record("exact22EnvironmentalVisuals",Correct&&Seen.Num()==22&&EnvironmentCount==61&&Visuals.Num()==22)||
     !Record("privateVisualKeepsQuery",Queries&&B(R.Stations->AuditMineEnvironment571(),"passed"))||
     !Record("physicalScaleAndPrivateParameters",Materials))return End(false);
  // All 61 queries, the 39 other environment visuals and accepted site meshes are protected.
  for(auto* C:All)if(!Visuals.Contains(C))ProtectedAssets.Add(C,AssetBinding(C));
  ActionsDone=true;return {};
 }
 const float Dt=FMath::Min(R.GetWorld()->GetDeltaSeconds(),.1f);Sync();
 if(!Pairing){Total+=Dt;R.Simulate(Dt);R.RefreshInput();if(Pilot.External)Pilot.UpdateOrbit(Dt);}
 // The audit owns the normal tick, so it must also execute the production
 // cabin presentation update (otherwise the instrument keeps the title state).
 if(R.Cabin)R.Cabin->Apply(G,Dt,R.VesselBoardingExtension());
 PC->PlayerCameraManager->UpdateCamera(0);
 if(G.Flight.SaveFailed||!G.Flight.StopReason.IsEmpty()||Total>150)return Fail(TEXT("environment585 route and new native sweeps clear"));
 if(!Launched){if(!G.ChooseDestination(TEXT("belt_mine"))||!G.Travel())return Fail(TEXT("environment585 ordinary departure"));Launched=true;return {};}
 const auto Snap=G.TransitPresentation();
 if(Group==1){
  if(G.Session.Dock()!=TEXT("belt_mine"))return {};
  Record("sameRouteArrived",true);Record("otherAssetsUnchanged",ProtectedUnchanged());
  return End(B(EnvironmentChecks,"otherAssetsUnchanged"));
 }
 if(!Pairing){
  const double Range=Site()->GetComponentTransform().InverseTransformPosition(Pilot.Camera->GetComponentLocation()).Size();
  const bool Ready=Snap.Phase==TEXT("orbital_arrive")&&Range<=70000.;
  if(!Ready)return {};
  if(!B(R.Stations->AuditMineEnvironment571(),"passed"))return Fail(TEXT("environment585 destination context active"));
  Pilot.SetExternal(true);
  ViewSite();
  Sync();PC->PlayerCameraManager->UpdateCamera(0);
  if(!Record("otherAssetsUnchanged",ProtectedUnchanged()))return End(false);
  Pairing=true;Variant=0;Warm=0;Pose=Clone(G.Session.Data());Show(false);return {};
 }
 if(!Equal(V(Pose).Data,V(G.Session.Data()).Data))return Fail(TEXT("environment585 paired state unchanged"));
 if(!ProtectedUnchanged())return Fail(TEXT("environment585 other scene assets unchanged during pair"));
 ++Warm;if(Warm>=60&&Warm<90)Times.Add(WFData::V(double(R.GetWorld()->GetDeltaSeconds())*1000.).Data);
 if(Warm<90)return {};
 if(!Pending){
  auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;if(!VC||!VC->Viewport)return Fail(TEXT("environment585 ordinary viewport"));
  FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
  FVector Eye;FRotator Rot;auto* View=LP->CalcSceneView(&Family,Eye,Rot,VC->Viewport);if(!View)return Fail(TEXT("environment585 actual camera"));
  const auto& PP=View->FinalPostProcessSettings;auto Current=Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}});
  if(Variant==0)Exposure=Current;else if(!Equal(V(Exposure).Data,V(Current).Data))return Fail(TEXT("environment585 same exposure settings"));
  Name=FString(TEXT("near-exterior"))+(Variant?TEXT("-after"):TEXT("-before"));
  Images.Add(V(Make({{"file",Name+TEXT(".png")},{"after",Variant==1},{"camera",Eye.ToString()},{"rotation",Rot.ToString()},
   {"fov",Pilot.Camera->FieldOfView},{"exposure",Current},{"state",Pose},{"external",Pilot.External},{"seated",Pilot.Seated},
   {"rangeCm",Site()->GetComponentTransform().InverseTransformPosition(Eye).Size()},
   {"phase",Snap.Phase},{"phaseProgress",Snap.PhaseProgress},{"frameDeltasMs",Times},
   {"siteRoot",Site()->GetComponentTransform().ToString()},
   {"siteCameraCm",Site()->GetComponentTransform().InverseTransformPosition(Eye).ToString()},
   {"orbitManuallyTurned",Pilot.External&&Pilot.OrbitState().Manual}})).Data);
  ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};return Fail(TEXT("environment585 screenshot written"));}
 Pending=false;Warm=0;Times.Empty();
 if(!Variant){Variant=1;Show(true);return {};}
 ++Group;Variant=0;
 Pairing=false;return {};
}
