// Ordinary client: normal title continue and entry, read-only installed-asset views.
Map Cabin483(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 struct FView{const TCHAR* Name;FVector Eye,Target;float Fov;bool External;};
 const FView Views[]={
  {TEXT("cabin-aisle"),FVector(70,200,140),FVector(-400,290,45),76,false},
  {TEXT("cabin-helm"),FVector(842,0,220),FVector(1842,0,220),76,false},
  {TEXT("boarding"),FVector(160,1440,-90),FVector(160,540,15),76,true}};
 static int Step=0,Warm=0;static bool Pending=false,Started=false,External=false,Ticking=false,Control=false;
 static Map Loaded;static List Images,Bindings,Lights;static FTransform Camera;static float Fov=76;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto Restore=[&](){if(Started){Pilot.SetExternal(External);G.SetPresentationView(External,Pilot.Seated);Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);Pilot.Camera->bUsePawnControlRotation=Control;}};
 auto Finish=[&](bool OK){Restore();return Make({{"passed",OK},{"normalEntry",Started},{"installedAssets",Bindings.Num()==9&&Lights.Num()==10},{"ordinaryBindings",Bindings},{"lights",Lights},{"samples",Images},{"meshSwaps",0},{"personalSaveAccessed",false}});};
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 if(!ActionsDone){
  if(!Need(Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume")),TEXT("cabin483 normal title continue")))return Finish(false);
  if(!Need(R.VesselPlayerRoot!=nullptr,TEXT("cabin483 normal ship scene")))return Finish(false);
  Loaded=Clone(G.Session.Data());Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;Started=true;
  R.Execute(TEXT("interact"));if(!Need(!Pilot.External,TEXT("cabin483 normal enter interior command")))return Finish(false);
  Pilot.SetActorTickEnabled(false);
  TArray<UStaticMeshComponent*> Cs;R.VesselPlayerRoot->GetOwner()->GetComponents(Cs);int Fixtures=0;
  for(auto C:Cs){auto M=C->GetStaticMesh();if(!M)continue;const auto Name=M->GetName();FString Expected;
   if(Name==TEXT("SM_C03_Hull")||Name.StartsWith(TEXT("SM_C03_CargoDoor_")))Expected=TEXT("/Game/Wayfarer/Inspection482/Wear/Meshes/");
   else if(Name==TEXT("SM_C03_Deck")||Name==TEXT("SM_C03_Interior")||Name.StartsWith(TEXT("SM_C03_Cooling_")))Expected=TEXT("/Game/Wayfarer/Inspection472/C03Interior/Meshes/");
   else if(Name.StartsWith(TEXT("SM_C03_AirlockStair")))Expected=TEXT("/Game/Wayfarer/Inspection483/");
   if(!Expected.IsEmpty()){
    if(!Need(M->GetPathName()==Expected+Name+TEXT(".")+Name&&C->OverrideMaterials.Num()==0&&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision,TEXT("cabin483 installed material meshes no overrides")))return Finish(false);
    List Mats;for(int J=0;J<C->GetNumMaterials();++J){auto Mat=C->GetMaterial(J);if(!Need(Mat&&Mat==M->GetMaterial(J),TEXT("cabin483 installed slot bindings")))return Finish(false);Mats.Add(V(Mat->GetPathName()).Data);}
    Bindings.Add(V(Make({{"mesh",M->GetPathName()},{"materials",Mats}})).Data);
   }
   if(C->ComponentHasTag(TEXT("C03Fixture"))){++Fixtures;if(!Need(!C->CastShadow&&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision,TEXT("cabin483 fixture render flags")))return Finish(false);}
  }
  TArray<UPointLightComponent*> CsLights;R.VesselPlayerRoot->GetOwner()->GetComponents(CsLights);
  for(auto C:CsLights)if(C->ComponentHasTag(TEXT("C03CabinLight")))Lights.Add(V(Make({{"id",C->GetName()},{"position",C->GetRelativeLocation().ToString()},{"candela",C->Intensity}})).Data);
  if(!Need(Bindings.Num()==9&&Fixtures==10&&Lights.Num()==10,TEXT("cabin483 nine material parts ten lights ten fixtures")))return Finish(false);
  ActionsDone=true;return {};
 }
 const auto& View=Views[Step];const auto Root=R.VesselPlayerRoot->GetComponentTransform();
 const auto Eye=Root.TransformPosition(View.Eye),Target=Root.TransformPosition(View.Target);
 Pilot.SetExternal(View.External);G.SetPresentationView(View.External,false);Pilot.Camera->bUsePawnControlRotation=false;
 Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(View.Fov);PC->PlayerCameraManager->UpdateCamera(0);
 if(!Need(Equal(V(Loaded).Data,V(G.Session.Data()).Data),TEXT("cabin483 independent save unchanged")))return Finish(false);
 if(++Warm<90)return {};
 if(!Pending){Images.Add(V(Make({{"file",FString(View.Name)+TEXT(".png")},{"camera",Eye.ToString()},{"rotation",(Target-Eye).Rotation().ToString()},{"fov",View.Fov},{"state",Clone(G.Session.Data())}})).Data);
  ShotPath=Directory/(FString(View.Name)+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};}
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("cabin483 screenshot timeout"));return Finish(false);}
 if(++Step==UE_ARRAY_COUNT(Views))return Finish(true);Warm=0;Pending=false;return {};
}
