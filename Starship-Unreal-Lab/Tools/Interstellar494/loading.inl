// Normal installed bindings, one accepted deck pose, no asset substitution.
Map Loading494(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot){
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 static bool Started=false,Pending=false,External=false,Ticking=false,Control=false;
 static int Warm=0;static Map Loaded;static List Bindings,Lights,Images;static FTransform Camera;static float Fov=76;static FWayfarerCargo Cargo;
 auto Finish=[&](bool OK){if(Started){R.Cargo->Model=Cargo;R.Cargo->Apply();Pilot.SetExternal(External);Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);Pilot.Camera->bUsePawnControlRotation=Control;}
  return Make({{"passed",OK},{"normalEntry",Started},{"installedAssets",Bindings.Num()==5&&Lights.Num()==12},{"ordinaryBindings",Bindings},{"lights",Lights},{"samples",Images},{"meshSwaps",0},{"personalSaveAccessed",false}});};
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 if(!ActionsDone){
  if(!Need(Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume")),TEXT("loading494 normal title continue")))return Finish(false);
  if(!Need(R.VesselPlayerRoot.IsValid()&&R.Cargo,TEXT("loading494 real C03 rig")))return Finish(false);
  Loaded=Clone(G.Session.Data());Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;Cargo=R.Cargo->Model;Started=true;
  R.Execute(TEXT("interact"));if(!Need(!Pilot.External,TEXT("loading494 normal enter cabin")))return Finish(false);Pilot.SetActorTickEnabled(false);
  TArray<UStaticMeshComponent*> Meshes;R.VesselPlayerRoot->GetOwner()->GetComponents(Meshes);int Fixtures=0;
  for(auto C:Meshes){auto M=C->GetStaticMesh();if(!M)continue;
   if(M->GetPathName().StartsWith(TEXT("/Game/Wayfarer/Inspection484/"))){
    if(!Need(C->OverrideMaterials.Num()==0&&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision,TEXT("loading494 ordinary private bindings no overrides or contacts")))return Finish(false);
    List Mats;for(int J=0;J<C->GetNumMaterials();++J){if(!Need(C->GetMaterial(J)==M->GetMaterial(J),TEXT("loading494 asset slot used unchanged")))return Finish(false);Mats.Add(V(C->GetMaterial(J)->GetPathName()).Data);}
    Bindings.Add(V(Make({{"mesh",M->GetPathName()},{"materials",Mats}})).Data);
   }
   if(C->ComponentHasTag(TEXT("C03Fixture"))){++Fixtures;if(!Need(!C->CastShadow&&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision,TEXT("loading494 fixtures do not add shadow or collision")))return Finish(false);}
  }
  TArray<UPointLightComponent*> Lamps;R.VesselPlayerRoot->GetOwner()->GetComponents(Lamps);
  for(auto C:Lamps)if(C->ComponentHasTag(TEXT("C03CabinLight")))Lights.Add(V(Make({{"id",C->GetName()},{"position",C->GetRelativeLocation().ToString()},{"candela",C->Intensity}})).Data);
  if(!Need(Bindings.Num()==5&&Lights.Num()==12&&Fixtures==12,TEXT("loading494 five accepted meshes twelve lights and housings")))return Finish(false);
  auto& C=R.Cargo->Model;C.EntryOpening=1;C.Platform=0;C.DeckFlaps=1;C.GroundFlap=0;R.Cargo->Apply();
  if(!Need(R.Cargo->RigError.IsEmpty(),TEXT("loading494 accepted deck-level pose")))return Finish(false);
  ActionsDone=true;return {};
 }
 const auto Root=R.VesselPlayerRoot->GetComponentTransform();const auto Eye=Root.TransformPosition(FVector(-530,-220,130)),Target=Root.TransformPosition(FVector(-770,-335,-22));
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);PC->PlayerCameraManager->UpdateCamera(0);
 if(!Need(Equal(V(Loaded).Data,V(G.Session.Data()).Data),TEXT("loading494 no session write")))return Finish(false);
 if(++Warm<90)return {};
 if(!Pending){Images.Add(V(Make({{"file","lift-deck-installed.png"},{"camera",Eye.ToString()},{"rotation",(Target-Eye).Rotation().ToString()},{"fov",76},{"state",Clone(G.Session.Data())}})).Data);ShotPath=Directory/TEXT("lift-deck-installed.png");FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};}
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("loading494 capture timeout"));return Finish(false);}return Finish(true);
}
