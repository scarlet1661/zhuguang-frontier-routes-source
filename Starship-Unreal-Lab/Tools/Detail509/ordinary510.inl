// Normal title/ship entry; fixed before/after observers only, no transactions.
Map Detail510(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 struct FView{const TCHAR* Name;FVector Eye,Target;bool After;};
 const FView Views[]={
  {TEXT("aisle-before"),{70,200,140},{-400,290,45},false},
  {TEXT("aisle-after"),{70,200,140},{-400,290,45},true},
  {TEXT("service-before"),{-170,170,140},{-330,280,100},false},
  {TEXT("service-after"),{-170,170,140},{-330,280,100},true}};
 static int Step=0,Warm=0;static bool Pending=false,Started=false,External=false,Ticking=false,Control=false;
 static Map Loaded;static List Images;static FTransform Camera;static float Fov=76;
 static TArray<UStaticMeshComponent*> Parts;static TArray<UStaticMesh*> Current,Old;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto Restore=[&](){for(int I=0;I<Parts.Num();++I)Parts[I]->SetStaticMesh(Current[I]);if(Started){Pilot.SetExternal(External);G.SetPresentationView(External,Pilot.Seated);Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);Pilot.Camera->bUsePawnControlRotation=Control;}};
 auto Finish=[&](bool OK){Restore();return Make({{"passed",OK},{"normalEntry",Started},{"installedAssets",Parts.Num()==3},{"samples",Images},{"comparisonOnly",true},{"meshesRestored",true},{"personalSaveAccessed",false}});};
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 if(!ActionsDone){
  if(!Need(Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume")),TEXT("detail510 normal title continue")))return Finish(false);
  if(!Need(R.VesselPlayerRoot!=nullptr,TEXT("detail510 ship loaded")))return Finish(false);
  Loaded=Clone(G.Session.Data());Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;Started=true;
  R.Execute(TEXT("interact"));if(!Need(!Pilot.External,TEXT("detail510 enter interior")))return Finish(false);
  Pilot.SetActorTickEnabled(false);
  TArray<UStaticMeshComponent*> Cs;R.VesselPlayerRoot->GetOwner()->GetComponents(Cs);
  for(auto C:Cs){auto M=C->GetStaticMesh();if(!M)continue;const auto N=M->GetName();
   if(N!=TEXT("SM_C03_Interior")&&N!=TEXT("SM_C03_Cooling_A")&&N!=TEXT("SM_C03_Cooling_B"))continue;
   if(!Need(M->GetPathName()==TEXT("/Game/Wayfarer/Inspection509/C03ColdChain/Meshes/")+N+TEXT(".")+N&&C->OverrideMaterials.Num()==0&&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision,TEXT("detail510 exact private mesh and NoCollision")))return Finish(false);
   auto Before=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/Wayfarer/Inspection472/C03Interior/Meshes/")+N+TEXT(".")+N));
   if(!Need(Before!=nullptr,TEXT("detail510 baseline available")))return Finish(false);
   Parts.Add(C);Current.Add(M);Old.Add(Before);
  }
  if(!Need(Parts.Num()==3,TEXT("detail510 three changed meshes")))return Finish(false);
  ActionsDone=true;return {};
 }
 const auto& View=Views[Step];const auto Root=R.VesselPlayerRoot->GetComponentTransform();
 if(Warm==0)for(int I=0;I<Parts.Num();++I)Parts[I]->SetStaticMesh(View.After?Current[I]:Old[I]);
 const auto Eye=Root.TransformPosition(View.Eye),Target=Root.TransformPosition(View.Target);
 Pilot.SetExternal(false);G.SetPresentationView(false,false);Pilot.Camera->bUsePawnControlRotation=false;
 Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);PC->PlayerCameraManager->UpdateCamera(0);
 if(!Need(Equal(V(Loaded).Data,V(G.Session.Data()).Data),TEXT("detail510 synthetic save unchanged")))return Finish(false);
 if(++Warm<90)return {};
 if(!Pending){Images.Add(V(Make({{"file",FString(View.Name)+TEXT(".png")},{"camera",Eye.ToString()},{"rotation",(Target-Eye).Rotation().ToString()},{"after",View.After},{"state",Clone(G.Session.Data())}})).Data);
  ShotPath=Directory/(FString(View.Name)+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};}
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("detail510 screenshot timeout"));return Finish(false);}
 if(++Step==UE_ARRAY_COUNT(Views))return Finish(true);Warm=0;Pending=false;return {};
}
