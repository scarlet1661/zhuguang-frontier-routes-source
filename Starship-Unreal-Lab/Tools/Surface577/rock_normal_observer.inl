// Isolated diagnostic over the immutable r1 cook: one texture input only.
Map Surface577Supports(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 static bool Launched=false,Pairing=false,Pending=false;static int Step=0,Warm=0;
 static double Total=0;static Map Held,Exposure;static List Images;
 static UStaticMeshComponent* Rock=nullptr;static TStrongObjectPtr<UMaterialInterface> Original;
 static TStrongObjectPtr<UMaterialInstanceDynamic> Dynamic;static TStrongObjectPtr<UTexture> Normal,Flat;
 auto Site=[&](){return R.Stations->Resolve(TEXT("world/belt_mine"));};
 auto Finish=[&](bool OK){
  if(Rock&&Original.IsValid()){Rock->EmptyOverrideMaterials();Rock->MarkRenderStateDirty();}
  const bool Restored=Rock&&Original.IsValid()&&Rock->GetMaterial(0)==Original.Get()&&Rock->OverrideMaterials.Num()==0;
  return Make({{"passed",OK&&Restored},{"testOnly",true},{"normalEntry",ActionsDone},{"rockNormalProbe",true},
   {"restored",Restored},{"samples",Images},{"simulationSeconds",Total},{"personalSaveAccessed",false},
   {"sessionHeldForPair",Held&&Equal(V(Held).Data,V(G.Session.Data()).Data)}});
 };
 auto Fail=[&](const TCHAR* Why){Check(Why,false);return Finish(false);};
 auto Sync=[&](){const auto Feet=Pilot.GetActorLocation()-FVector(0,0,92);G.Feet=FVector3f(Feet.Y,Feet.Z,Feet.X)*.01f;
  G.SetPresentationView(Pilot.External,Pilot.Seated);R.RefreshInput();};
 if(!ActionsDone){
  if(!HUD->ClickAuditButton(TEXT("title:resume"))||G.Session.Dock()!=TEXT("outer_hub"))return Fail(TEXT("normal577 independent hub seed"));
  G.ClosePanel();Pilot.SetExternal(false);
  Pilot.SetActorLocation(AWayfarerMechanisms::Unity(0,0,5.9)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
  Pilot.ToggleSeat();if(!Pilot.Seated)return Fail(TEXT("normal577 installed seat"));
  Pilot.SetActorTickEnabled(false);Sync();
  TArray<UStaticMeshComponent*> All;R.Stations->GetComponents(All);int Count=0;
  for(auto* C:All)if(C->ComponentTags.Contains(TEXT("belt_mine/foundation574/rock00"))){Rock=C;++Count;}
  if(Count!=1||!Rock->GetStaticMesh()||Rock->OverrideMaterials.Num()||
     Rock->GetStaticMesh()->GetPathName()!=TEXT("/Game/World428/Surface577R1/Meshes/SM_W14_MotherRock.SM_W14_MotherRock"))
   return Fail(TEXT("normal577 exact rejected p2 geometry"));
  Original.Reset(Rock->GetMaterial(0));UTexture* N=nullptr;
  if(!Original.IsValid()||Original->GetPathName()!=TEXT("/Game/World428/Surface577R1/MI_W14_RockFace.MI_W14_RockFace")||
     !Original->GetTextureParameterValue(FMaterialParameterInfo(TEXT("Normal")),N)||!N)
   return Fail(TEXT("normal577 exact p2 normal input"));
  Normal.Reset(N);Flat.Reset(LoadObject<UTexture>(nullptr,TEXT("/Engine/EngineMaterials/FlatNormal")));
  if(!Flat.IsValid()||Flat.Get()==Normal.Get())return Fail(TEXT("normal577 neutral normal available"));
  Dynamic.Reset(UMaterialInstanceDynamic::Create(Original.Get(),GetTransientPackage()));
  if(!Dynamic.IsValid())return Fail(TEXT("normal577 transient instance"));
  ActionsDone=true;return {};
 }
 const float Dt=FMath::Min(R.GetWorld()->GetDeltaSeconds(),.1f);Sync();
 if(!Pairing){Total+=Dt;R.Simulate(Dt);R.RefreshInput();if(Pilot.External)Pilot.UpdateOrbit(Dt);}
 if(R.Cabin)R.Cabin->Apply(G,Dt,R.VesselBoardingExtension());PC->PlayerCameraManager->UpdateCamera(0);
 if(G.Flight.SaveFailed||!G.Flight.StopReason.IsEmpty()||Total>150)return Fail(TEXT("normal577 approach"));
 if(!Launched){if(!G.ChooseDestination(TEXT("belt_mine"))||!G.Travel())return Fail(TEXT("normal577 departure"));Launched=true;return {};}
 if(!Pairing){
  const auto Snap=G.TransitPresentation();const double Range=Site()->GetComponentTransform().InverseTransformPosition(Pilot.Camera->GetComponentLocation()).Size();
  if(Snap.Phase!=TEXT("orbital_arrive")||Range>70000.)return {};
  Pilot.SetExternal(true);
  const FVector Target=Site()->GetComponentTransform().TransformPosition(FVector(0,10000,1000));
  FVector D=-Target.GetSafeNormal();D.Z=.16;D.Normalize();const auto Current=Pilot.OrbitState().Direction;
  const double Turn=FMath::FindDeltaAngleRadians(FMath::Atan2(Current.Y,Current.X),FMath::Atan2(D.Y,D.X));
  Pilot.ApplyLookDelta(-Turn/.025,(FMath::Asin(D.Z)-FMath::Asin(Current.Z))/.025,true);Pilot.UpdateOrbit(0,true);Sync();
  Held=Clone(G.Session.Data());Pairing=true;
 }
 if(!Equal(V(Held).Data,V(G.Session.Data()).Data))return Fail(TEXT("normal577 pair state unchanged"));
 if(Warm==0){Dynamic->SetTextureParameterValue(TEXT("Normal"),Step?Flat.Get():Normal.Get());Rock->SetMaterial(0,Dynamic.Get());}
 if(++Warm<120)return {};
 const FString Name=Step?TEXT("rock-flat-normal"):TEXT("rock-p2-normal");
 if(!Pending){
  auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;if(!VC||!VC->Viewport)return Fail(TEXT("normal577 viewport"));
  FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
  FVector Eye;FRotator Rot;auto* View=LP->CalcSceneView(&Family,Eye,Rot,VC->Viewport);if(!View)return Fail(TEXT("normal577 actual view"));
  const auto& PP=View->FinalPostProcessSettings;auto Now=Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}});
  if(!Step)Exposure=Now;else if(!Equal(V(Exposure).Data,V(Now).Data))return Fail(TEXT("normal577 exposure held"));
  UTexture* Actual=nullptr;UTexture* BC=nullptr;UTexture* ORM=nullptr;
  Dynamic->GetTextureParameterValue(FMaterialParameterInfo(TEXT("Normal")),Actual);
  Dynamic->GetTextureParameterValue(FMaterialParameterInfo(TEXT("BaseColor")),BC);
  Dynamic->GetTextureParameterValue(FMaterialParameterInfo(TEXT("ORM")),ORM);
  if(Actual!=(Step?Flat.Get():Normal.Get())||!BC||!ORM)return Fail(TEXT("normal577 single texture switch"));
  Images.Add(V(Make({{"file",Name+TEXT(".png")},{"flat",Step==1},{"normal",Actual->GetPathName()},
   {"baseColor",BC->GetPathName()},{"orm",ORM->GetPathName()},{"mesh",Rock->GetStaticMesh()->GetPathName()},
   {"transform",Rock->GetComponentTransform().ToString()},{"collision",int(Rock->GetCollisionEnabled())},
   {"camera",Eye.ToString()},{"rotation",Rot.ToString()},{"fov",Pilot.Camera->FieldOfView},{"exposure",Now},{"state",Clone(G.Session.Data())}})).Data);
  ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};return Fail(TEXT("normal577 screenshot"));}
 if(++Step==2)return Finish(true);Warm=0;Pending=false;return {};
}
