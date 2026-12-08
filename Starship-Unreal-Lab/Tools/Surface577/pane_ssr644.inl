// Isolated same-session test of the screen-space reflection response on the single K01 front pane.
Map Console603(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot,bool = false)
{
 auto& Game=*R.Game;
 auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
 if(!HUD)return {};
 static UStaticMeshComponent* Pane=nullptr;
 static UStaticMeshComponent* Wall=nullptr;
 static UMaterialInterface *Original=nullptr,*Coating=nullptr;
 static Map Loaded;static List Photos;
 static bool Started=false,Pending=false,External=false,Ticking=false,Control=false;
 static int Step=0,Warm=0,OverrideCount=0;static FTransform Camera;static float Fov=76;
 auto Finish=[&](bool Ok){
  if(Started){
   Wall->SetVisibility(true);
   if(OverrideCount)Pane->SetMaterial(0,Original);else Pane->EmptyOverrideMaterials();
   Pilot.SetExternal(External);Game.SetPresentationView(External,Pilot.Seated);
   Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->bUsePawnControlRotation=Control;
   Pilot.Camera->SetWorldTransform(Camera);Pilot.Camera->SetFieldOfView(Fov);
  }
  const bool Restored=Started&&Wall->IsVisible()&&Pane->GetMaterial(0)==Original&&Pane->OverrideMaterials.Num()==OverrideCount;
  return Make({{"passed",Ok&&Restored},{"normalEntry",Started},{"restored",Restored},{"samples",Photos},{"testOnly",true}});
 };
 if(!Started){
  if(!Check(TEXT("canopy644 local translucent SSR"),Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume"))&&Game.Session.Dock()==TEXT("haven")))return Finish(false);
  for(TActorIterator<AActor> It(R.GetWorld());It;++It){
   auto* Mesh=Cast<UStaticMeshComponent>(It->GetRootComponent());
   if(Mesh&&It->ActorHasTag(TEXT("WorldRuntime"))&&It->ActorHasTag(TEXT("wpart_00329"))){if(Wall)return Finish(false);Wall=Mesh;}
   if(Mesh&&Mesh->GetStaticMesh()&&Mesh->GetStaticMesh()->GetName()==TEXT("batch_010_part_01822"))Pane=Mesh;
  }
  if(!Wall||!Wall->IsVisible()||!Pane||Pane->GetNumMaterials()!=1)return Finish(false);
  Original=Pane->GetMaterial(0);Coating=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Wayfarer/Canopy644/MI_FrontPane"));
  if(!Check(TEXT("separate installed and candidate front pane materials"),Original&&Original->GetName()==TEXT("MI_mat_0193")&&Coating&&Coating!=Original))return Finish(false);
  OverrideCount=Pane->OverrideMaterials.Num();Loaded=Clone(Game.Session.Data());
  Camera=Pilot.Camera->GetComponentTransform();Fov=Pilot.Camera->FieldOfView;External=Pilot.External;
  Control=Pilot.Camera->bUsePawnControlRotation;Ticking=Pilot.IsActorTickEnabled();
  Started=true;Game.ClosePanel();Pilot.SetExternal(true);Game.SetPresentationView(true,Pilot.Seated);Pilot.SetActorTickEnabled(false);
 }
 const bool Seat=Step>=4,Trial=Step!=0&&Step!=4;
 if(!Warm){
  Wall->SetVisibility(Step!=2);
  Pane->SetMaterial(0,Trial?Coating:Original);
  if(Step==4){Pilot.SetExternal(false);Pilot.SetActorLocation(FVector(590,0,92),false,nullptr,ETeleportType::TeleportPhysics);
   if(!Pilot.Seated)Pilot.ToggleSeat();if(!Pilot.Seated||Pilot.External)return Finish(false);Game.SetPresentationView(false,true);}
 }
 const FVector Eye=Seat?FVector(725,0,187):FVector(1338.408126,2170.132335,879.064);
 const FRotator Rot=Seat?FRotator::ZeroRotator:FRotator(-16.435337,-123.825222,0);
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,Rot);Pilot.Camera->SetFieldOfView(76);
 if(R.Cabin)R.Cabin->Apply(Game,0,R.VesselBoardingExtension());PC->PlayerCameraManager->UpdateCamera(0);
 if(Wall->IsVisible()!=(Step!=2)||!Equal(V(Loaded).Data,V(Game.Session.Data()).Data)||Pane->GetMaterial(0)!=(Trial?Coating:Original))return Finish(false);
 if(++Warm<120)return {};
 const TCHAR* Names[]={TEXT("external-before"),TEXT("external-ssr"),TEXT("ssr-wall-hidden"),TEXT("ssr-wall-restored"),TEXT("seat-before"),TEXT("seat-ssr")};
 if(!Pending){
  auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;if(!VC||!VC->Viewport)return Finish(false);
  FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
  FVector ActualEye;FRotator ActualRot;auto* View=LP->CalcSceneView(&Family,ActualEye,ActualRot,VC->Viewport);if(!View||!ActualEye.Equals(Eye,.02))return Finish(false);
  auto& PP=View->FinalPostProcessSettings;
  Photos.Add(V(Make({{"file",FString(Names[Step])+TEXT(".png")},{"material",Pane->GetMaterial(0)->GetPathName()},{"external",Pilot.External},{"wallVisible",Wall->IsVisible()},
   {"eye",ActualEye.ToString()},{"rotation",ActualRot.ToString()},{"fov",Pilot.Camera->FieldOfView},{"exposure",Make({{"method",int(PP.AutoExposureMethod)},
   {"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}})}})).Data);
  ShotPath=Directory/(FString(Names[Step])+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<360)return {};return Finish(false);}
 if(++Step==6)return Finish(true);Warm=0;Pending=false;return {};
}
