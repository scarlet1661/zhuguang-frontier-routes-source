// MAIN407, isolated Shipping diagnostic only. No gameplay commands or persistent edits.
Map Terminal372(AWayfarerGameRuntime& R, AWayfarerCharacter& Pilot)
{
 static int Step=0,Warm=0;static bool Applied=false,Pending=false,Ready=false;
 static Map Loaded,InitialExposure,Inventory;static List Images;
 static FTransform CameraTransform;static FPostProcessSettings PostProcess;
 static float Fov=76,BlendWeight=0;static bool External=false,ActorTick=false,ControlRotation=false;
 struct FSky {TStrongObjectPtr<USkyLightComponent> C;float Intensity;};static TArray<FSky> Skies;
 static IConsoleVariable* Reflections=nullptr;static int OriginalReflections=1;
 const TCHAR* Names[]={TEXT("baseline"),TEXT("ambient-half"),TEXT("lumen-reflections-off")};
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 auto Finish=[&](bool Pass){bool Restored=Ready;
  if(Ready){for(auto& S:Skies){S.C->SetIntensity(S.Intensity);Restored&=FMath::IsNearlyEqual(S.C->Intensity,S.Intensity);}
   Reflections->Set(OriginalReflections,ECVF_SetByCode);Restored&=Reflections->GetInt()==OriginalReflections;
   Pilot.SetExternal(External);Pilot.SetActorTickEnabled(ActorTick);Pilot.Camera->SetWorldTransform(CameraTransform);
   Pilot.Camera->SetFieldOfView(Fov);Pilot.Camera->PostProcessSettings=PostProcess;
   Pilot.Camera->PostProcessBlendWeight=BlendWeight;Pilot.Camera->bUsePawnControlRotation=ControlRotation;
   Restored&=Equal(V(Loaded).Data,V(G.Session.Data()).Data);}
  Need(Restored,TEXT("lighting407 restored lights reflection setting camera and independent session"));
  return Make({{"passed",Pass&&Restored},{"restored",Restored},{"testOnly",true},{"productionInstalled",false},
   {"samples",Images},{"inventory",Inventory},{"phase",Phase}});
 };
 if(!ActionsDone){
  if(!Need(Phase==108&&!R.FixtureDirectory.IsEmpty()&&!G.Session.Dock().IsEmpty(),TEXT("lighting407 isolated docked test")))return Make({{"passed",false}});
  if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("lighting407 resume real packaged scene")))return Make({{"passed",false}});
  External=Pilot.External;ActorTick=Pilot.IsActorTickEnabled();CameraTransform=Pilot.Camera->GetComponentTransform();
  Fov=Pilot.Camera->FieldOfView;PostProcess=Pilot.Camera->PostProcessSettings;BlendWeight=Pilot.Camera->PostProcessBlendWeight;
  ControlRotation=Pilot.Camera->bUsePawnControlRotation;Loaded=Clone(G.Session.Data());
  Reflections=IConsoleManager::Get().FindConsoleVariable(TEXT("r.Lumen.Reflections.Allow"));
  if(!Need(Reflections!=nullptr,TEXT("lighting407 runtime reflection switch exists")))return Make({{"passed",false}});
  OriginalReflections=Reflections->GetInt();Ready=true;Pilot.SetExternal(true);Pilot.SetActorTickEnabled(false);
  List Lights,Captures,Materials,CVars;
  for(TActorIterator<AActor> It(R.GetWorld());It;++It){
   TInlineComponentArray<USkyLightComponent*> Sky(*It);for(auto* C:Sky){
    FSky S;S.C.Reset(C);S.Intensity=C->Intensity;Skies.Add(MoveTemp(S));
    Lights.Add(V(Make({{"type","SkyLight"},{"path",C->GetPathName()},{"visible",C->IsVisible()},
     {"actorHidden",It->IsHidden()},{"intensity",C->Intensity},{"sourceType",int(C->SourceType)},
     {"cubemap",C->Cubemap?C->Cubemap->GetPathName():FString()},{"realtime",C->bRealTimeCapture},
     {"color",C->LightColor.ToString()}})).Data);
   }
   TInlineComponentArray<ULightComponent*> Local(*It);for(auto* C:Local)Lights.Add(V(Make({
    {"type",C->GetClass()->GetName()},{"path",C->GetPathName()},{"visible",C->IsVisible()},
    {"actorHidden",It->IsHidden()},{"intensity",C->Intensity},{"color",C->LightColor.ToString()},
    {"specularScale",C->SpecularScale},{"indirectScale",C->IndirectLightingIntensity},
    {"position",C->GetComponentLocation().ToString()},{"rotation",C->GetComponentRotation().ToString()},
    {"shadow",bool(C->CastShadows)}})).Data);
   TInlineComponentArray<UReflectionCaptureComponent*> RC(*It);for(auto* C:RC)Captures.Add(V(C->GetPathName()).Data);
   TInlineComponentArray<UStaticMeshComponent*> Meshes(*It);for(auto* C:Meshes){UStaticMesh* M=C->GetStaticMesh();if(!M)continue;
    const FString N=M->GetName();if(N!=TEXT("batch_013_part_02484")&&N!=TEXT("batch_013_part_02487")&&N!=TEXT("batch_013_part_02478"))continue;
    for(int I=0;I<C->GetNumMaterials();++I){auto* Mat=C->GetMaterial(I);if(!Mat)continue;auto Row=Make({{"mesh",N},{"slot",I},{"material",Mat->GetPathName()}});
     for(const TCHAR* Key:{TEXT("Roughness"),TEXT("Metallic"),TEXT("Family"),TEXT("Broad"),TEXT("Variation")}){float Value;
      if(Mat->GetScalarParameterValue(FMaterialParameterInfo(Key),Value))Row->SetNumberField(Key,Value);}
     FLinearColor Tint;if(Mat->GetVectorParameterValue(FMaterialParameterInfo(TEXT("Tint")),Tint))Row->SetStringField(TEXT("tintLinear"),Tint.ToString());
     Materials.Add(V(Row).Data);
    }
   }
  }
  for(const TCHAR* Key:{TEXT("r.DynamicGlobalIlluminationMethod"),TEXT("r.ReflectionMethod"),TEXT("r.Lumen.Reflections.Allow"),
   TEXT("r.Lumen.DiffuseIndirect.Allow"),TEXT("sg.ReflectionQuality"),TEXT("sg.GlobalIlluminationQuality"),TEXT("r.DefaultFeature.AutoExposure"),
   TEXT("r.AntiAliasingMethod"),TEXT("r.SkyLightIntensityMultiplier")}){
   if(auto* C=IConsoleManager::Get().FindConsoleVariable(Key))CVars.Add(V(Make({{"name",FString(Key)},{"value",C->GetString()}})).Data);
  }
  Inventory=Make({{"lights",Lights},{"reflectionCaptures",Captures},{"materials",Materials},{"cvars",CVars}});
  if(!Need(Skies.Num()>0,TEXT("lighting407 actual scene skylight located")))return Finish(false);
  ActionsDone=true;return {};
 }
 if(!Applied){for(auto& S:Skies)S.C->SetIntensity(S.Intensity*(Step==1?.5f:1.f));
  Reflections->Set(Step==2?0:OriginalReflections,ECVF_SetByCode);Warm=0;Applied=true;}
 const FVector Eye(1100,-2200,850),Target(-87.6000028,42.0141635,123.393106);
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());
 Pilot.Camera->SetFieldOfView(76);PC->PlayerCameraManager->UpdateCamera(0);
 if(!Equal(V(Loaded).Data,V(G.Session.Data()).Data)){Need(false,TEXT("lighting407 independent session unchanged"));return Finish(false);}
 if(++Warm<120)return {};
 if(!Pending){auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;
  if(!Need(VC&&VC->Viewport,TEXT("lighting407 native view")))return Finish(false);
  FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
  FVector ActualEye;FRotator Rotation;auto* View=LP->CalcSceneView(&Family,ActualEye,Rotation,VC->Viewport);
  if(!Need(View&&ActualEye.Equals(Eye,.1)&&(Rotation-(Target-Eye).Rotation()).GetNormalized().IsNearlyZero(.01),TEXT("lighting407 native fixed camera")))return Finish(false);
  auto& P=View->FinalPostProcessSettings;
  auto Exposure=Make({{"method",int(P.AutoExposureMethod)},{"min",P.AutoExposureMinBrightness},{"max",P.AutoExposureMaxBrightness},{"bias",P.AutoExposureBias}});
  if(!InitialExposure)InitialExposure=Exposure;
  if(!Need(Equal(V(Exposure).Data,V(InitialExposure).Data)&&FMath::IsNearlyEqual(P.AutoExposureMinBrightness,P.AutoExposureMaxBrightness),TEXT("lighting407 unchanged fixed exposure")))return Finish(false);
  Images.Add(V(Make({{"file",FString(Names[Step])+TEXT(".png")},{"camera",ActualEye.ToString()},{"exposure",Exposure},
   {"skyScale",Step==1?.5:1.},{"lumenReflectionsAllow",Reflections->GetInt()},
   {"finalReflectionMethod",int(P.ReflectionMethod)},{"finalGIMethod",int(P.DynamicGlobalIlluminationMethod)},
   {"lumenReflectionQuality",P.LumenReflectionQuality}})).Data);
  ShotPath=Directory/(FString(Names[Step])+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(!IFileManager::Get().FileExists(*ShotPath))return {};
 Pending=false;Applied=false;++Step;if(Step>=3)return Finish(true);return {};
}
