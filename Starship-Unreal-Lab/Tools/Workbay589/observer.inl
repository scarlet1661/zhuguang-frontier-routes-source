// Ordinary title entry, two fixed normal walking views. No economic or repair command.
Map Workbay589(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 struct FView{const TCHAR* Name;FVector Eye,Target;bool After;};
 const FView Views[]={
  {TEXT("service-before"),{-760,0,168},{-865,-204,120},false},
  {TEXT("service-after"),{-760,0,168},{-865,-204,120},true},
  {TEXT("walk-before"),{-560,0,168},{-865,-204,120},false},
  {TEXT("walk-after"),{-560,0,168},{-865,-204,120},true}};
 static int Step=0,Warm=0;static bool Pending=false,Started=false,External=false,Ticking=false,Control=false;
 static Map Loaded;static List Images,Bindings;static FTransform Camera;static float Fov=76;
 static TArray<UStaticMeshComponent*> Parts;static TArray<UStaticMesh*> Current,Old;
 static TMap<UStaticMeshComponent*,FString> Protected;static TArray<FTransform> Transforms;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto Binding=[](UStaticMeshComponent* C){FString S=C->GetStaticMesh()?C->GetStaticMesh()->GetPathName():TEXT("null");for(int I=0;I<C->GetNumMaterials();++I)S+=TEXT("|")+(C->GetMaterial(I)?C->GetMaterial(I)->GetPathName():TEXT("null"));return S;};
 auto Intact=[&](){for(auto& P:Protected)if(!IsValid(P.Key)||Binding(P.Key)!=P.Value)return false;for(int I=0;I<Parts.Num();++I)if(!Parts[I]->GetComponentTransform().Equals(Transforms[I],.0001)||Parts[I]->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)return false;return true;};
 auto Restore=[&](){for(int I=0;I<Parts.Num();++I)Parts[I]->SetStaticMesh(Current[I]);if(Started){Pilot.SetExternal(External);G.SetPresentationView(External,Pilot.Seated);Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);Pilot.Camera->bUsePawnControlRotation=Control;}};
 auto Finish=[&](bool OK){const bool Unchanged=Intact();Restore();return Make({{"passed",OK&&Unchanged},{"workbay589",true},{"normalEntry",Started},{"parts",Bindings},{"otherAssetsUnchanged",Unchanged},{"samples",Images},{"comparisonOnly",true},{"meshesRestored",true},{"personalSaveAccessed",false}});};
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 if(!ActionsDone){
  if(!Need(Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume")),TEXT("workbay589 ordinary title continue")))return Finish(false);
  R.Stations->UpdateFlightSpace(G);R.UpdateFlightVisuals(0);
  Loaded=Clone(G.Session.Data());Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;Started=true;
  G.ClosePanel();Pilot.SetExternal(false);G.SetPresentationView(false,false);Pilot.SetActorTickEnabled(false);
  for(const auto& Row:WFWorkbay589::Parts()){
   UStaticMeshComponent* Found=nullptr;int Count=0;
   for(TActorIterator<AActor> It(R.GetWorld());It;++It)if(It->ActorHasTag(FName(Row.Id))){Found=Cast<UStaticMeshComponent>(It->GetRootComponent());++Count;}
   auto* Before=LoadObject<UStaticMesh>(nullptr,*FString(Row.Original));
   if(!Need(Count==1&&Found&&Before&&Found->GetStaticMesh()&&Found->GetStaticMesh()->GetPathName()==WFWorkbay589::Asset(Row)&&Found->OverrideMaterials.Num()==0&&Found->GetCollisionEnabled()==ECollisionEnabled::NoCollision,TEXT("workbay589 exact 21 visual replacements")))return Finish(false);
   Parts.Add(Found);Current.Add(Found->GetStaticMesh());Old.Add(Before);Transforms.Add(Found->GetComponentTransform());
   Bindings.Add(V(Make({{"id",FString(Row.Id)},{"before",Before->GetPathName()},{"after",Found->GetStaticMesh()->GetPathName()},{"collision",int(Found->GetCollisionEnabled())},{"transform",Found->GetComponentTransform().ToHumanReadableString()}})).Data);
  }
  for(TActorIterator<AActor> It(R.GetWorld());It;++It){TArray<UStaticMeshComponent*> Cs;It->GetComponents(Cs);for(auto C:Cs)if(!Parts.Contains(C))Protected.Add(C,Binding(C));}
  if(!Need(Parts.Num()==21,TEXT("workbay589 complete sample")))return Finish(false);
  ActionsDone=true;
 }
 const auto& View=Views[Step];
 for(int I=0;I<Parts.Num();++I)Parts[I]->SetStaticMesh(View.After?Current[I]:Old[I]);
 const auto Root=Parts[0]->GetComponentTransform();const FVector Origin(-864.9999618530273,-259.99999046325684,0);
 const auto Eye=Root.TransformPosition(View.Eye-Origin),Target=Root.TransformPosition(View.Target-Origin);
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);PC->PlayerCameraManager->UpdateCamera(0);
 if(!Need(Equal(V(Loaded).Data,V(G.Session.Data()).Data)&&Intact(),TEXT("workbay589 state transforms other visuals unchanged")))return Finish(false);
 if(++Warm<90)return {};
 if(!Pending){
  auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;if(!VC||!VC->Viewport)return Finish(false);
  FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
  FVector ActualEye;FRotator ActualRot;auto* SceneView=LP->CalcSceneView(&Family,ActualEye,ActualRot,VC->Viewport);
  if(!Need(SceneView&&ActualEye.Equals(Eye,.01),TEXT("workbay589 actual rendered camera")))return Finish(false);
  List Lods;for(auto C:Parts){if(!C->GetSceneProxy())return Finish(false);Lods.Add(V(C->GetSceneProxy()->GetLOD(SceneView)).Data);}
  const auto& PP=SceneView->FinalPostProcessSettings;
  Images.Add(V(Make({{"file",FString(View.Name)+TEXT(".png")},{"camera",Eye.ToString()},{"rotation",(Target-Eye).Rotation().ToString()},{"fov",76},{"after",View.After},{"lods",Lods},{"exposure",Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}})},{"state",Clone(G.Session.Data())}})).Data);
  ShotPath=Directory/(FString(View.Name)+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("workbay589 screenshot timeout"));return Finish(false);}
 if(++Step==UE_ARRAY_COUNT(Views))return Finish(true);Warm=0;Pending=false;return {};
}
