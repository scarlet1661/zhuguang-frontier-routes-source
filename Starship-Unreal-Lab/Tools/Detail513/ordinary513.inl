// Ordinary title entry, three contract views; temporary mesh/pose comparisons only.
Map Detail513(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 struct FView{const TCHAR* Name;FVector Eye,Target;bool After,Deck,External;};
 const FView Views[]={
  {TEXT("boarding-before"),{160,1440,-90},{160,540,15},false,false,true},
  {TEXT("boarding-after"),{160,1440,-90},{160,540,15},true,false,true},
  {TEXT("lift-ground-before"),{-480,-1110,-100},{-770,-620,-140},false,false,true},
  {TEXT("lift-ground-after"),{-480,-1110,-100},{-770,-620,-140},true,false,true},
  {TEXT("lift-deck-before"),{-530,-220,228.5},{-764.94,-332.56,79.73},false,true,false},
  {TEXT("lift-deck-after"),{-530,-220,228.5},{-764.94,-332.56,79.73},true,true,false}};
 static int Step=0,Warm=0;static bool Pending=false,Started=false,External=false,Ticking=false,Control=false;
 static Map Loaded;static List Images;static FTransform Camera;static float Fov=76;static FWayfarerCargo Cargo;
 static TArray<UStaticMeshComponent*> Parts;static TArray<UStaticMesh*> Current,Old;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto Restore=[&](){for(int I=0;I<Parts.Num();++I)Parts[I]->SetStaticMesh(Current[I]);if(Started){R.Cargo->Model=Cargo;R.Cargo->Apply();Pilot.SetExternal(External);G.SetPresentationView(External,Pilot.Seated);Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);Pilot.Camera->bUsePawnControlRotation=Control;}};
 auto Finish=[&](bool OK){Restore();return Make({{"passed",OK},{"normalEntry",Started},{"installedAssets",Parts.Num()==4},{"samples",Images},{"comparisonOnly",true},{"meshesRestored",true},{"cargoRestored",true},{"personalSaveAccessed",false}});};
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 if(!ActionsDone){
  if(!Need(Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume")),TEXT("detail513 normal title continue")))return Finish(false);
  if(!Need(R.VesselPlayerRoot!=nullptr&&R.Cargo,TEXT("detail513 real C03 rig")))return Finish(false);
  Loaded=Clone(G.Session.Data());Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;Cargo=R.Cargo->Model;Started=true;
  R.Execute(TEXT("interact"));if(!Need(!Pilot.External,TEXT("detail513 normal enter cabin")))return Finish(false);Pilot.SetActorTickEnabled(false);
  TArray<UStaticMeshComponent*> Cs;R.VesselPlayerRoot->GetOwner()->GetComponents(Cs);
  for(auto C:Cs){auto M=C->GetStaticMesh();if(!M)continue;const auto N=M->GetName();
   if(N!=TEXT("SM_C03_CargoLift_Platform")&&!N.StartsWith(TEXT("SM_C03_CargoLift_Ramp")))continue;
   if(!Need(M->GetPathName()==TEXT("/Game/Wayfarer/Inspection513/C03Boarding/Meshes/")+N+TEXT(".")+N&&C->OverrideMaterials.Num()==0&&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision,TEXT("detail513 private four meshes and NoCollision")))return Finish(false);
   auto Before=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/Wayfarer/Inspection484/")+N+TEXT(".")+N));
   if(!Need(Before&&Before->GetMaterial(0)==M->GetMaterial(0),TEXT("detail513 baseline and exact material reuse")))return Finish(false);
   Parts.Add(C);Current.Add(M);Old.Add(Before);
  }
  if(!Need(Parts.Num()==4,TEXT("detail513 four changed parts")))return Finish(false);
  ActionsDone=true;return {};
 }
 const auto& View=Views[Step];const auto Root=R.VesselPlayerRoot->GetComponentTransform();
 if(Warm==0)for(int I=0;I<Parts.Num();++I)Parts[I]->SetStaticMesh(View.After?Current[I]:Old[I]);
 auto& C=R.Cargo->Model;C.EntryOpening=1;C.Platform=View.Deck?0:1;C.DeckFlaps=View.Deck?1:0;C.GroundFlap=View.Deck?0:1;R.Cargo->Apply();
 if(!Need(R.Cargo->RigError.IsEmpty(),TEXT("detail513 ground/deck mechanism interlocks")))return Finish(false);
 const FVector Eye=Root.TransformPosition(View.Eye),Target=Root.TransformPosition(View.Target);
 Pilot.SetExternal(View.External);G.SetPresentationView(View.External,false);Pilot.Camera->bUsePawnControlRotation=false;
 Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);PC->PlayerCameraManager->UpdateCamera(0);
 if(!Need(Equal(V(Loaded).Data,V(G.Session.Data()).Data),TEXT("detail513 synthetic save unchanged")))return Finish(false);
 if(++Warm<90)return {};
 if(!Pending){Images.Add(V(Make({{"file",FString(View.Name)+TEXT(".png")},{"camera",Eye.ToString()},{"rotation",(Target-Eye).Rotation().ToString()},{"after",View.After},{"deck",View.Deck},{"platform",C.Platform},{"deckFlaps",C.DeckFlaps},{"groundFlap",C.GroundFlap},{"state",Clone(G.Session.Data())}})).Data);
  ShotPath=Directory/(FString(View.Name)+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};}
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("detail513 screenshot timeout"));return Finish(false);}
 if(++Step==UE_ARRAY_COUNT(Views))return Finish(true);Warm=0;Pending=false;return {};
}
