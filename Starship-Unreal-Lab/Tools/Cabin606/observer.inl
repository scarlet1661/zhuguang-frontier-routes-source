// Test-only source isolation; never publish the no-shadow variants.
Map Console603(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 const TCHAR* Names[]={TEXT("left-baseline"),TEXT("left-world-shadows-off"),TEXT("left-cabin-shadows-off")};
 static int Step=0,Warm=0;static bool Pending=false,Started=false,External=false,Ticking=false,Control=false;
 static Map Loaded;static List Images,LampRows;static FTransform Camera;static float Fov=76;
 static TArray<UPointLightComponent*> Lamps;static TArray<bool> PriorShadow,WorldLamp;
 static TMap<UStaticMeshComponent*,FString> Bindings;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto Binding=[](UStaticMeshComponent* C){FString S=C->GetStaticMesh()?C->GetStaticMesh()->GetPathName():TEXT("null");for(int I=0;I<C->GetNumMaterials();++I)S+=TEXT("|")+(C->GetMaterial(I)?C->GetMaterial(I)->GetPathName():TEXT("null"));return S+FString::FromInt(int(C->GetCollisionEnabled()));};
 auto Intact=[&](){for(auto& P:Bindings)if(!IsValid(P.Key)||Binding(P.Key)!=P.Value)return false;return true;};
 auto Restore=[&](){for(int I=0;I<Lamps.Num();++I)Lamps[I]->SetCastShadows(PriorShadow[I]);if(Started){Pilot.SetExternal(External);G.SetPresentationView(External,Pilot.Seated);Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);Pilot.Camera->bUsePawnControlRotation=Control;}};
 auto Finish=[&](bool OK){const bool Kept=Intact();Restore();bool Restored=true;for(int I=0;I<Lamps.Num();++I)Restored&=bool(Lamps[I]->CastShadows)==PriorShadow[I];return Make({{"passed",OK&&Kept&&Restored},{"cabin606",true},{"testOnly",true},{"normalEntry",Started},{"seated",Pilot.Seated},{"lamps",LampRows},{"assetsUnchanged",Kept},{"samples",Images},{"restored",Restored},{"personalSaveAccessed",false}});};
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 if(!ActionsDone){
  if(!Need(Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume")),TEXT("cabin606 current wall shadow isolation")))return Finish(false);
  G.ClosePanel();Pilot.SetExternal(false);
  Pilot.SetActorLocation(AWayfarerMechanisms::Unity(0,0,5.9)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
  Pilot.ToggleSeat();if(!Need(Pilot.Seated,TEXT("cabin606 actual seat")))return Finish(false);
  G.SetPresentationView(false,true);R.RefreshInput();R.Stations->UpdateFlightSpace(G);R.UpdateFlightVisuals(0);
  if(R.Cabin)R.Cabin->Apply(G,0,R.VesselBoardingExtension());
  Loaded=Clone(G.Session.Data());Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;Started=true;
  G.ClosePanel();Pilot.SetExternal(false);G.SetPresentationView(false,true);Pilot.SetActorTickEnabled(false);
  int WorldCount=0,CabinCount=0;
  for(TActorIterator<AActor> It(R.GetWorld());It;++It){
   TArray<UStaticMeshComponent*> Cs;It->GetComponents(Cs);for(auto C:Cs)Bindings.Add(C,Binding(C));
   if(!It->ActorHasTag(TEXT("light")))continue;
   const bool World=It->ActorHasTag(TEXT("WorldRuntime")),Cabin=It->ActorHasTag(TEXT("WayfarerLab"));
   auto* C=It->FindComponentByClass<UPointLightComponent>();if(!C||(!World&&!Cabin))continue;
   Lamps.Add(C);PriorShadow.Add(C->CastShadows);WorldLamp.Add(World);
   if(C->CastShadows){if(World)++WorldCount;else ++CabinCount;}
   FString Tags;for(auto Tag:It->Tags)Tags+=Tag.ToString()+TEXT("|");
   LampRows.Add(V(Make({{"actor",It->GetPathName()},{"tags",Tags},{"world",World},{"shadow",bool(C->CastShadows)},{"intensity",C->Intensity},{"radius",C->AttenuationRadius},{"sourceRadius",C->SourceRadius},{"location",C->GetComponentLocation().ToString()}})).Data);
  }
  if(!Need(WorldCount>0&&CabinCount>0,TEXT("cabin606 both real light groups present")))return Finish(false);
  ActionsDone=true;
 }
 int Disabled=0;for(int I=0;I<Lamps.Num();++I){const bool Off=(Step==1&&WorldLamp[I])||(Step==2&&!WorldLamp[I]);Lamps[I]->SetCastShadows(PriorShadow[I]&&!Off);if(Off&&PriorShadow[I])++Disabled;}
 UStaticMeshComponent* Anchor=nullptr;for(TActorIterator<AActor> It(R.GetWorld());It;++It)if(It->ActorHasTag(TEXT("part_01693")))Anchor=Cast<UStaticMeshComponent>(It->GetRootComponent());
 if(!Need(Anchor!=nullptr,TEXT("cabin606 stable ship anchor")))return Finish(false);
 const auto Root=Anchor->GetComponentTransform();const FVector Origin(-860.0000381469727,-185.0000023841858,107.00000524520874);
 const auto Eye=Root.TransformPosition(FVector(725,0,187)-Origin),Target=Root.TransformPosition(FVector(810,-128,112)-Origin);
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);PC->PlayerCameraManager->UpdateCamera(0);
 if(!Need(Equal(V(Loaded).Data,V(G.Session.Data()).Data)&&Intact(),TEXT("cabin606 state geometry materials collision unchanged")))return Finish(false);
 if(++Warm<120)return {};
 if(!Pending){
  auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;if(!VC||!VC->Viewport)return Finish(false);
  FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
  FVector ActualEye;FRotator ActualRot;auto* SV=LP->CalcSceneView(&Family,ActualEye,ActualRot,VC->Viewport);
  if(!Need(SV&&ActualEye.Equals(Eye,.01),TEXT("cabin606 actual rendered camera")))return Finish(false);
  const auto& PP=SV->FinalPostProcessSettings;
  Images.Add(V(Make({{"file",FString(Names[Step])+TEXT(".png")},{"camera",Eye.ToString()},{"rotation",ActualRot.ToString()},{"fov",76},{"disabledShadowLights",Disabled},{"exposure",Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias},{"shadowContrast",PP.LocalExposureShadowContrastScale},{"highlightContrast",PP.LocalExposureHighlightContrastScale},{"bloom",PP.BloomIntensity}})},{"state",Clone(G.Session.Data())}})).Data);
  ShotPath=Directory/(FString(Names[Step])+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<360)return {};Need(false,TEXT("cabin606 screenshot timeout"));return Finish(false);}
 if(++Step==UE_ARRAY_COUNT(Names))return Finish(true);Warm=0;Pending=false;return {};
}
