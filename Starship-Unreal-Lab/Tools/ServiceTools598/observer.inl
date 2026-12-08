// Read the actual stored basis: the Python procedural-mesh adapter loses Y sign.
Map ServiceToolsBasis598(UStaticMesh* Mesh)
{
 List Rows;bool OK=true;auto* Data=Mesh->GetRenderData();if(!Data||Data->LODResources.Num()!=3)return Make({{"passed",false}});
 for(int L=0;L<Data->LODResources.Num();++L){
  const auto& D=Data->LODResources[L];const auto& VB=D.VertexBuffers.StaticMeshVertexBuffer;
  const auto IX=D.IndexBuffer.GetArrayView();int Count=0,Collapsed=0;double MinU=1,MinV=1;
  for(int T=0;T<IX.Num();T+=3){
   const FVector A(D.VertexBuffers.PositionVertexBuffer.VertexPosition(IX[T]));
   const FVector B(D.VertexBuffers.PositionVertexBuffer.VertexPosition(IX[T+1]));
   const FVector C(D.VertexBuffers.PositionVertexBuffer.VertexPosition(IX[T+2]));
   const auto U=VB.GetVertexUV(IX[T+1],0)-VB.GetVertexUV(IX[T],0);
   const auto V=VB.GetVertexUV(IX[T+2],0)-VB.GetVertexUV(IX[T],0);
   const double Det=double(U.X)*V.Y-double(U.Y)*V.X;if(FMath::Abs(Det)<1e-12){++Collapsed;continue;}
   const auto DU=(((B-A)*V.Y-(C-A)*U.Y)/Det).GetSafeNormal();
   const auto DV=(((C-A)*U.X-(B-A)*V.X)/Det).GetSafeNormal();
   for(int K=0;K<3;++K){
    const auto X=VB.VertexTangentX(IX[T+K]);const auto Y=VB.VertexTangentY(IX[T+K]);
    const double DotU=FVector::DotProduct(FVector(X).GetSafeNormal(),DU);
    // Offline UE Mikk reference confirms stored Y follows +dP/dV; normalize after division.
    const double DotV=FVector::DotProduct(FVector(Y).GetSafeNormal(),DV);
    OK&=FMath::IsFinite(DotU)&&FMath::IsFinite(DotV)&&DotU>0&&DotV>0;
    MinU=FMath::Min(MinU,DotU);MinV=FMath::Min(MinV,DotV);
   }++Count;
  }Rows.Add(V(Make({{"lod",L},{"mappedTriangles",Count},{"collapsedColorPatches",Collapsed},{"minU",MinU},{"minV",MinV}})).Data);
 }return Make({{"passed",OK},{"lods",Rows}});
}
// Ordinary title entry, two fixed normal walking views. No economic or repair command.
Map ServiceTools598(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 struct FView{const TCHAR* Name;FVector Eye,Target;bool After;};
 const FView Views[]={
  {TEXT("rear-before"),{-780,0,168},{-952,0,140},false},
  {TEXT("rear-after"),{-780,0,168},{-952,0,140},true},
  {TEXT("board-before"),{-760,0,168},{-865,-204,120},false},
  {TEXT("board-after"),{-760,0,168},{-865,-204,120},true}};
 static int Step=0,Warm=0;static bool Pending=false,Started=false,External=false,Ticking=false,Control=false;
 static Map Loaded;static List Images,Bindings;static FTransform Camera;static float Fov=76;
 static TArray<UStaticMeshComponent*> Parts;static TArray<UStaticMesh*> Current,Old;
 static TMap<UStaticMeshComponent*,FString> Protected;static TArray<FTransform> Transforms;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto Binding=[](UStaticMeshComponent* C){FString S=C->GetStaticMesh()?C->GetStaticMesh()->GetPathName():TEXT("null");for(int I=0;I<C->GetNumMaterials();++I)S+=TEXT("|")+(C->GetMaterial(I)?C->GetMaterial(I)->GetPathName():TEXT("null"));return S;};
 auto Intact=[&](){for(auto& P:Protected)if(!IsValid(P.Key)||Binding(P.Key)!=P.Value)return false;for(int I=0;I<Parts.Num();++I)if(!Parts[I]->GetComponentTransform().Equals(Transforms[I],.0001)||Parts[I]->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)return false;return true;};
 auto Restore=[&](){for(int I=0;I<Parts.Num();++I)Parts[I]->SetStaticMesh(Current[I]);if(Started){Pilot.SetExternal(External);G.SetPresentationView(External,Pilot.Seated);Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);Pilot.Camera->bUsePawnControlRotation=Control;}};
 auto Finish=[&](bool OK){const bool Unchanged=Intact();Restore();return Make({{"passed",OK&&Unchanged},{"serviceTools598",true},{"integrationDiagnostic",WFServiceTools598::LastFailure()},{"normalEntry",Started},{"parts",Bindings},{"otherAssetsUnchanged",Unchanged},{"samples",Images},{"comparisonOnly",true},{"meshesRestored",true},{"personalSaveAccessed",false}});};
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 if(!ActionsDone){
  if(!Need(Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume")),TEXT("serviceTools598 ordinary title continue")))return Finish(false);
  R.Stations->UpdateFlightSpace(G);R.UpdateFlightVisuals(0);
  Loaded=Clone(G.Session.Data());Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;Started=true;
  G.ClosePanel();Pilot.SetExternal(false);G.SetPresentationView(false,false);Pilot.SetActorTickEnabled(false);
  for(const auto& Row:WFServiceTools598::Parts()){
   UStaticMeshComponent* Found=nullptr;int Count=0;
   for(TActorIterator<AActor> It(R.GetWorld());It;++It)if(It->ActorHasTag(FName(Row.Id))){Found=Cast<UStaticMeshComponent>(It->GetRootComponent());++Count;}
   auto* Before=LoadObject<UStaticMesh>(nullptr,*FString(Row.Original));
   if(!Need(Count==1&&Found&&Before&&Found->GetStaticMesh()&&Found->GetStaticMesh()->GetPathName()==WFServiceTools598::Asset(Row)&&Found->OverrideMaterials.Num()==0&&Found->GetCollisionEnabled()==ECollisionEnabled::NoCollision,TEXT("serviceTools598 exact 12 visual replacements")))return Finish(false);
   Parts.Add(Found);Current.Add(Found->GetStaticMesh());Old.Add(Before);Transforms.Add(Found->GetComponentTransform());
   const auto Basis=ServiceToolsBasis598(Found->GetStaticMesh());
   Bindings.Add(V(Make({{"id",FString(Row.Id)},{"before",Before->GetPathName()},{"after",Found->GetStaticMesh()->GetPathName()},{"collision",int(Found->GetCollisionEnabled())},{"transform",Found->GetComponentTransform().ToHumanReadableString()},{"basis",Basis}})).Data);
   if(!Need(B(Basis,"passed"),TEXT("serviceTools598 native UV tangent handedness")))return Finish(false);
  }
  for(TActorIterator<AActor> It(R.GetWorld());It;++It){TArray<UStaticMeshComponent*> Cs;It->GetComponents(Cs);for(auto C:Cs)if(!Parts.Contains(C))Protected.Add(C,Binding(C));}
  if(!Need(Parts.Num()==12,TEXT("serviceTools598 complete sample")))return Finish(false);
  ActionsDone=true;
 }
 const auto& View=Views[Step];
 for(int I=0;I<Parts.Num();++I)Parts[I]->SetStaticMesh(View.After?Current[I]:Old[I]);
 UStaticMeshComponent* Anchor=nullptr;for(TActorIterator<AActor> It(R.GetWorld());It;++It)if(It->ActorHasTag(TEXT("part_01693")))Anchor=Cast<UStaticMeshComponent>(It->GetRootComponent());
 if(!Need(Anchor!=nullptr,TEXT("serviceTools598 unchanged ship-space anchor")))return Finish(false);
 const auto Root=Anchor->GetComponentTransform();const FVector Origin(-860.0000381469727,-185.0000023841858,107.00000524520874);
 const auto Eye=Root.TransformPosition(View.Eye-Origin),Target=Root.TransformPosition(View.Target-Origin);
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);PC->PlayerCameraManager->UpdateCamera(0);
 if(!Need(Equal(V(Loaded).Data,V(G.Session.Data()).Data)&&Intact(),TEXT("serviceTools598 state transforms other visuals unchanged")))return Finish(false);
 if(++Warm<90)return {};
 if(!Pending){
  auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;if(!VC||!VC->Viewport)return Finish(false);
  FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
  FVector ActualEye;FRotator ActualRot;auto* SceneView=LP->CalcSceneView(&Family,ActualEye,ActualRot,VC->Viewport);
  if(!Need(SceneView&&ActualEye.Equals(Eye,.01),TEXT("serviceTools598 actual rendered camera")))return Finish(false);
  List Lods;for(auto C:Parts){if(!C->GetSceneProxy())return Finish(false);Lods.Add(V(C->GetSceneProxy()->GetLOD(SceneView)).Data);}
  const auto& PP=SceneView->FinalPostProcessSettings;
  Images.Add(V(Make({{"file",FString(View.Name)+TEXT(".png")},{"camera",Eye.ToString()},{"rotation",(Target-Eye).Rotation().ToString()},{"fov",76},{"after",View.After},{"lods",Lods},{"exposure",Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}})},{"state",Clone(G.Session.Data())}})).Data);
  ShotPath=Directory/(FString(View.Name)+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("serviceTools598 screenshot timeout"));return Finish(false);}
 if(++Step==UE_ARRAY_COUNT(Views))return Finish(true);Warm=0;Pending=false;return {};
}
