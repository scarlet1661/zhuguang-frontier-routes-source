// Diagnostic only: two unchanged walking cameras, four existing task lamps.
Map Workbay594(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 struct FView{const TCHAR* Name;FVector Eye,Target;bool FullSpecular;};
 const FView Views[]={
  {TEXT("service-baseline"),{-760,0,168},{-865,-204,120},false},
  {TEXT("service-full-specular"),{-760,0,168},{-865,-204,120},true},
  {TEXT("rear-baseline"),{-780,0,168},{-952,0,140},false},
  {TEXT("rear-full-specular"),{-780,0,168},{-952,0,140},true}};
 static int Step=0,Warm=0;static bool Pending=false,Started=false,External=false,Ticking=false,Control=false;
 static Map Loaded;static List Images,LampRows;static FTransform Camera;static float Fov=76;
 static TArray<UPointLightComponent*> Lamps;static TArray<float> PriorSpecular;
 static TMap<UStaticMeshComponent*,FString> Meshes;static Map Difference;
 static TMap<ULightComponent*,FString> LightStates;static TMap<ULightComponent*,float> OtherSpecular;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto Binding=[](UStaticMeshComponent* C){FString S=C->GetStaticMesh()?C->GetStaticMesh()->GetPathName():TEXT("null");for(int I=0;I<C->GetNumMaterials();++I)S+=TEXT("|")+(C->GetMaterial(I)?C->GetMaterial(I)->GetPathName():TEXT("null"));const FString A=C->GetStaticMesh()?C->GetStaticMesh()->GetPathName():TEXT("");const bool FixedEquipment=A.Contains(TEXT("/Inspection589/"))||A.Contains(TEXT("/Inspection591/"))||A.Contains(TEXT("/Inspection592/"))||A.Contains(TEXT("/Inspection594/"));return S+TEXT("|")+(FixedEquipment?C->GetComponentTransform().ToHumanReadableString():TEXT("view-dependent transforms outside equipment scope"))+FString::FromInt(int(C->GetCollisionEnabled()));};
 auto LampState=[&](ULightComponent* C){const bool Handheld=C->GetOwner()==&Pilot&&C->GetFName()==FName(TEXT("HandheldLight"))&&C->GetAttachParent()==Pilot.Camera;FString S=(Handheld?C->GetRelativeTransform():C->GetComponentTransform()).ToHumanReadableString()+FString::Printf(TEXT("|visible=%d|cameraRelative=%d|"),int(C->IsVisible()),int(Handheld))+C->GetLightColor().ToString()+FString::Printf(TEXT("|%.8f|%.8f|%d"),C->Intensity,C->IndirectLightingIntensity,int(C->CastShadows));if(auto P=Cast<UPointLightComponent>(C))S+=FString::Printf(TEXT("|%.8f|%.8f|%.8f|%.8f|%d|%d"),P->AttenuationRadius,P->SourceRadius,P->SoftSourceRadius,P->SourceLength,int(P->IntensityUnits),int(P->bUseInverseSquaredFalloff));if(auto P=Cast<USpotLightComponent>(C))S+=FString::Printf(TEXT("|%.8f|%.8f"),P->InnerConeAngle,P->OuterConeAngle);return S;};
 auto Intact=[&](){for(auto& Q:Meshes)if(!IsValid(Q.Key)||Binding(Q.Key)!=Q.Value){Difference=Make({{"kind","mesh-binding-transform"},{"component",IsValid(Q.Key)?Q.Key->GetPathName():TEXT("invalid")},{"before",Q.Value},{"after",IsValid(Q.Key)?Binding(Q.Key):TEXT("invalid")}});return false;}for(auto& Q:LightStates)if(!IsValid(Q.Key)||LampState(Q.Key)!=Q.Value){Difference=Make({{"kind","light-properties"},{"component",IsValid(Q.Key)?Q.Key->GetPathName():TEXT("invalid")},{"before",Q.Value},{"after",IsValid(Q.Key)?LampState(Q.Key):TEXT("invalid")}});return false;}for(auto& Q:OtherSpecular)if(Q.Key->SpecularScale!=Q.Value){Difference=Make({{"kind","other-light-specular"},{"component",Q.Key->GetPathName()},{"before",Q.Value},{"after",Q.Key->SpecularScale}});return false;}return true;};
 auto Restore=[&](){for(int I=0;I<Lamps.Num();++I)Lamps[I]->SetSpecularScale(PriorSpecular[I]);if(Started){Pilot.SetExternal(External);G.SetPresentationView(External,Pilot.Seated);Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);Pilot.Camera->bUsePawnControlRotation=Control;}};
 auto Finish=[&](bool OK){const bool Kept=Intact();Restore();bool Restored=true;for(int I=0;I<Lamps.Num();++I)Restored&=Lamps[I]->SpecularScale==PriorSpecular[I];return Make({{"passed",OK&&Kept&&Restored},{"testOnly",true},{"lighting597",true},{"normalEntry",Started},{"lamps",LampRows},{"assetsAndOtherLightsUnchanged",Kept},{"firstDifference",Difference},{"transformProtectionScope","installed Inspection589/591/592/594 fixed equipment; all scene mesh/material/collision bindings retained"},{"samples",Images},{"restored",Restored},{"personalSaveAccessed",false}});};
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 if(!ActionsDone){
  if(!Need(Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume")),TEXT("lighting597 fixed task specular")))return Finish(false);
  R.Stations->UpdateFlightSpace(G);R.UpdateFlightVisuals(0);
  Loaded=Clone(G.Session.Data());Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;Started=true;
  G.ClosePanel();Pilot.SetExternal(false);G.SetPresentationView(false,false);Pilot.SetActorTickEnabled(false);
  auto* Torch=Pilot.FindComponentByClass<USpotLightComponent>();
  if(!Need(Torch&&Torch->GetFName()==FName(TEXT("HandheldLight"))&&Torch->GetAttachParent()==Pilot.Camera&&!Torch->IsVisible(),TEXT("lighting597 disabled torch follows camera only")))return Finish(false);
  const TCHAR* Ids[]={TEXT("light_part_01384"),TEXT("light_part_01558"),TEXT("light_part_01602"),TEXT("light_part_01646")};
  for(const auto Id:Ids){UPointLightComponent* Found=nullptr;int Count=0;for(TActorIterator<AActor> It(R.GetWorld());It;++It)if(It->ActorHasTag(FName(Id))){Found=It->FindComponentByClass<UPointLightComponent>();++Count;}
   if(!Need(Count==1&&Found&&FMath::IsNearlyEqual(Found->SpecularScale,.5f),TEXT("lighting597 exact four baseline lamps")))return Finish(false);
   Lamps.Add(Found);PriorSpecular.Add(Found->SpecularScale);LampRows.Add(V(Make({{"id",FString(Id)},{"baselineSpecular",Found->SpecularScale},{"fixedProperties",LampState(Found)}})).Data);
  }
  for(TActorIterator<AActor> It(R.GetWorld());It;++It){TArray<UStaticMeshComponent*> Cs;It->GetComponents(Cs);for(auto C:Cs)Meshes.Add(C,Binding(C));TArray<ULightComponent*> Ls;It->GetComponents(Ls);for(auto C:Ls){LightStates.Add(C,LampState(C));if(!Lamps.Contains(Cast<UPointLightComponent>(C)))OtherSpecular.Add(C,C->SpecularScale);}}
  ActionsDone=true;
 }
 const auto& View=Views[Step];for(int I=0;I<Lamps.Num();++I)Lamps[I]->SetSpecularScale(View.FullSpecular?1.f:PriorSpecular[I]);
 UStaticMeshComponent* Anchor=nullptr;for(TActorIterator<AActor> It(R.GetWorld());It;++It)if(It->ActorHasTag(TEXT("part_01693")))Anchor=Cast<UStaticMeshComponent>(It->GetRootComponent());
 if(!Need(Anchor!=nullptr,TEXT("lighting597 stable ship anchor")))return Finish(false);
 const auto Root=Anchor->GetComponentTransform();const FVector Origin(-860.0000381469727,-185.0000023841858,107.00000524520874);
 const auto Eye=Root.TransformPosition(View.Eye-Origin),Target=Root.TransformPosition(View.Target-Origin);
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);PC->PlayerCameraManager->UpdateCamera(0);
 if(!Need(Equal(V(Loaded).Data,V(G.Session.Data()).Data)&&Intact(),TEXT("lighting597 only four specular weights changed")))return Finish(false);
 if(++Warm<(Step==0?180:90))return {};
 if(!Pending){
  auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;if(!VC||!VC->Viewport)return Finish(false);
  FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
  FVector ActualEye;FRotator ActualRot;auto* SV=LP->CalcSceneView(&Family,ActualEye,ActualRot,VC->Viewport);
  if(!Need(SV&&ActualEye.Equals(Eye,.01),TEXT("lighting597 actual rendered camera")))return Finish(false);
  const auto& PP=SV->FinalPostProcessSettings;List Specular;for(auto C:Lamps)Specular.Add(V(C->SpecularScale).Data);
  Images.Add(V(Make({{"file",FString(View.Name)+TEXT(".png")},{"camera",Eye.ToString()},{"rotation",ActualRot.ToString()},{"fov",76},{"specular",Specular},{"exposure",Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias},{"shadowContrast",PP.LocalExposureShadowContrastScale},{"highlightContrast",PP.LocalExposureHighlightContrastScale},{"bloom",PP.BloomIntensity}})},{"state",Clone(G.Session.Data())}})).Data);
  ShotPath=Directory/(FString(View.Name)+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<360)return {};Need(false,TEXT("lighting597 screenshot timeout"));return Finish(false);}
 if(++Step==UE_ARRAY_COUNT(Views))return Finish(true);Warm=0;Pending=false;return {};
}
