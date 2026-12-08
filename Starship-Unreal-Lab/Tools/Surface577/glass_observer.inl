// Isolated r6-assets diagnostic: glass front-layer reflection only, no material edits.
Map Surface577Supports(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 static bool Started=false,Pending=false,External=false,Ticking=false,Control=false;
 static int Step=0,Warm=0,InitialEnable=0;static float Fov=76;
 static IConsoleVariable* Enable=nullptr;static IConsoleVariable* Allow=nullptr;
 static FTransform Camera;static Map Loaded,Exposure;static List Images,Bindings;
 auto Finish=[&](bool OK){
  if(Enable)Enable->Set(InitialEnable,ECVF_SetByCode);
  if(Started){Pilot.SetExternal(External);G.SetPresentationView(External,Pilot.Seated);Pilot.SetActorTickEnabled(Ticking);
   Pilot.Camera->bUsePawnControlRotation=Control;Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);}
  const bool Same=Loaded&&Equal(V(Loaded).Data,V(G.Session.Data()).Data);
  return Make({{"passed",OK&&Same},{"normalEntry",Started},{"testOnly",true},{"glassProbe",true},
   {"restored",Enable&&Enable->GetInt()==InitialEnable},{"sessionUnchanged",Same},{"samples",Images},
   {"glassBindings",Bindings},{"personalSaveAccessed",false},{"fixedCameraDiagnostic",true}});
 };
 auto Fail=[&](const TCHAR* Why){Check(Why,false);return Finish(false);};
 if(!Started){
  if(!HUD->ClickAuditButton(TEXT("title:resume")))return Fail(TEXT("glass577 normal synthetic title entry"));
  Enable=IConsoleManager::Get().FindConsoleVariable(TEXT("r.Lumen.TranslucencyReflections.FrontLayer.Enable"));
  Allow=IConsoleManager::Get().FindConsoleVariable(TEXT("r.Lumen.TranslucencyReflections.FrontLayer.Allow"));
  if(!Enable||!Allow)return Fail(TEXT("glass577 supported reflection switches"));
  InitialEnable=Enable->GetInt();
  if(InitialEnable!=0||Allow->GetInt()!=1)return Fail(TEXT("glass577 baseline is coarse reflection"));
  for(TActorIterator<AActor> It(R.GetWorld());It;++It){
   auto* C=Cast<UStaticMeshComponent>(It->GetRootComponent());if(!C||!C->GetStaticMesh())continue;
   const FString Name=C->GetStaticMesh()->GetName();
   if(Name!=TEXT("batch_010_part_01821")&&Name!=TEXT("batch_010_part_01822")&&Name!=TEXT("batch_010_part_01823"))continue;
   const FString Expected=Name==TEXT("batch_010_part_01822")?TEXT("MI_mat_0193"):TEXT("MI_mat_0192");
   if(C->GetNumMaterials()!=1||!C->GetMaterial(0)||C->GetMaterial(0)->GetName()!=Expected)
    return Fail(TEXT("glass577 installed canopy binding unchanged"));
   Bindings.Add(V(Make({{"mesh",C->GetStaticMesh()->GetPathName()},{"material",C->GetMaterial(0)->GetPathName()},
    {"transform",C->GetComponentTransform().ToString()},{"overrides",C->OverrideMaterials.Num()}})).Data);
  }
  if(Bindings.Num()!=3)return Fail(TEXT("glass577 three original canopy panes"));
  Loaded=Clone(G.Session.Data());External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();
  Control=Pilot.Camera->bUsePawnControlRotation;Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;
  Started=true;G.ClosePanel();Pilot.SetExternal(true);G.SetPresentationView(true,Pilot.Seated);Pilot.SetActorTickEnabled(false);
 }
 const int View=Step/2;const bool After=(Step%2)==1;
 if(Warm==0){
  Enable->Set(After?1:InitialEnable,ECVF_SetByCode);
  if(Step==2){
   Pilot.SetExternal(false);Pilot.SetActorLocation(FVector(590,0,92),false,nullptr,ETeleportType::TeleportPhysics);
   if(!Pilot.Seated)Pilot.ToggleSeat();
   if(!Pilot.Seated||Pilot.External)return Fail(TEXT("glass577 actual seated state"));
   G.SetPresentationView(false,true);
  }
 }
 const FVector Target(-87.6000028336739,42.01416347560257,123.39310599491);
 const FVector Eye=View?FVector(725,0,187):FVector(1147.504000113347,2286.319433460976,879.0642757602036);
 const FRotator Rot=View?FRotator::ZeroRotator:(Target-Eye).Rotation();
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,Rot);Pilot.Camera->SetFieldOfView(76);
 if(R.Cabin)R.Cabin->Apply(G,0,R.VesselBoardingExtension());PC->PlayerCameraManager->UpdateCamera(0);
 if(!Equal(V(Loaded).Data,V(G.Session.Data()).Data))return Fail(TEXT("glass577 independent session unchanged"));
 if(++Warm<120)return {};
 const TCHAR* Names[]={TEXT("glass-oblique-before"),TEXT("glass-oblique-after"),TEXT("glass-seat-before"),TEXT("glass-seat-after")};
 if(!Pending){
  auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;if(!VC||!VC->Viewport)return Fail(TEXT("glass577 viewport"));
  FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
  FVector ActualEye;FRotator ActualRot;auto* SV=LP->CalcSceneView(&Family,ActualEye,ActualRot,VC->Viewport);if(!SV)return Fail(TEXT("glass577 actual view"));
  const auto& PP=SV->FinalPostProcessSettings;
  auto Current=Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}});
  if(!After)Exposure=Current;else if(!Equal(V(Exposure).Data,V(Current).Data))return Fail(TEXT("glass577 exposure held"));
  Images.Add(V(Make({{"file",FString(Names[Step])+TEXT(".png")},{"candidate",After},{"camera",ActualEye.ToString()},{"rotation",ActualRot.ToString()},
   {"fov",Pilot.Camera->FieldOfView},{"external",Pilot.External},{"seated",Pilot.Seated},{"exposure",Current},
   {"frontLayerEnable",Enable->GetInt()},{"frontLayerAllow",Allow->GetInt()},
   {"postProcessFrontLayer",bool(PP.LumenFrontLayerTranslucencyReflections)},{"state",Clone(G.Session.Data())}})).Data);
  ShotPath=Directory/(FString(Names[Step])+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};return Fail(TEXT("glass577 screenshot written"));}
 if(++Step==4)return Finish(true);Warm=0;Pending=false;return {};
}
