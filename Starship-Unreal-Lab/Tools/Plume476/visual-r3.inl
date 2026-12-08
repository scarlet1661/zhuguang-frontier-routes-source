// MAIN476 isolated Shipping appearance probe. No gameplay, asset or save edits.
// Synthetic stationary thrust in the actual berth lighting; not a flown voyage.
Map Terminal372(AWayfarerGameRuntime& R, AWayfarerCharacter& Pilot)
{
 struct FView {const TCHAR* Name;FVector Eye,Target;double Output;};
 const FView Views[]={
  {TEXT("rear-oblique-off"),FVector(-2500,-1300,650),FVector(-400,0,40),0.},
  {TEXT("rear-oblique-full"),FVector(-2500,-1300,650),FVector(-400,0,40),1.},
  {TEXT("rear-full"),FVector(-2800,0,450),FVector(-400,0,40),1.}
 };
 static int Step=0,Warm=0;static bool Pending=false,Initialized=false,External=false,ActorTick=false,ControlRotation=false;
 static Map Session,Exposure;static FString Disk;static List Images;
 static FTransform CameraPose,ShipPose;static float Fov=0;
 static TArray<TPair<UStaticMeshComponent*,TArray<UMaterialInterface*>>> Materials;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto* Root=R.VesselPlayerRoot.Get();auto* Fx=R.FlightVisuals.Get();
 auto DataUnchanged=[&](){FString Now;FFileHelper::LoadFileToString(Now,*R.Save->Path());
  return Equal(V(Session).Data,V(G.Session.Data()).Data)&&Now==Disk;
 };
 auto Protected=[&](){if(!Root||!Root->GetComponentTransform().Equals(ShipPose,.0001)||!DataUnchanged())return false;
  for(const auto& P:Materials){if(!IsValid(P.Key)||P.Key->GetNumMaterials()!=P.Value.Num())return false;
   for(int I=0;I<P.Value.Num();++I)if(P.Key->GetMaterial(I)!=P.Value[I])return false;
  }return true;
 };
 auto Finish=[&](bool OK){
  if(Initialized){if(Fx)Fx->DrivePlumes(Pilot.Camera->GetComponentLocation(),.25,0,1,1,false,Root);
   Pilot.SetExternal(External);Pilot.SetActorTickEnabled(ActorTick);Pilot.Camera->bUsePawnControlRotation=ControlRotation;
   Pilot.Camera->SetWorldTransform(CameraPose);Pilot.Camera->SetFieldOfView(Fov);
  }
  const bool Restored=Initialized&&Protected();Check(TEXT("plume476 ship materials transform and independent save unchanged"),Restored);
  Materials.Empty();return Make({{"passed",OK&&Restored},{"testOnly",true},{"productionInstalled",false},
   {"engineComparison",true},{"restored",Restored},{"samples",Images},
   {"scope","Actual Shipping map and lighting; stationary synthetic output, fixed cameras; not actual flight or ordinary release."}});
 };
 if(!ActionsDone){
  if(!Check(TEXT("plume476 isolated docked C03 fixture only"),Phase==108&&!R.FixtureDirectory.IsEmpty()&&R.VesselBinding&&R.VesselBinding->IsC03()&&Root&&!G.Session.Dock().IsEmpty()))return Make({{"passed",false}});
  if(!Check(TEXT("plume476 actual title resume"),HUD->ClickAuditButton(TEXT("title:resume"))))return Make({{"passed",false}});
  // The audit owns runtime ticks: initialize the normal lazy visual path explicitly.
  R.UpdateFlightVisuals(0);Fx=R.FlightVisuals.Get();
  if(!Check(TEXT("plume476 normal lazy flight visuals initialized"),Fx&&Fx->Ready))return Make({{"passed",false}});
  Session=Clone(G.Session.Data());FFileHelper::LoadFileToString(Disk,*R.Save->Path());ShipPose=Root->GetComponentTransform();
  TArray<UStaticMeshComponent*> Parts;Root->GetOwner()->GetComponents(Parts);
  for(auto C:Parts){TArray<UMaterialInterface*> Slots;for(int I=0;I<C->GetNumMaterials();++I)Slots.Add(C->GetMaterial(I));Materials.Add({C,Slots});}
  External=Pilot.External;ActorTick=Pilot.IsActorTickEnabled();CameraPose=Pilot.Camera->GetComponentTransform();
  Fov=Pilot.Camera->FieldOfView;ControlRotation=Pilot.Camera->bUsePawnControlRotation;Initialized=true;
  Pilot.SetExternal(true);Pilot.SetActorTickEnabled(false);ActionsDone=true;return {};
 }
 const auto& Vw=Views[Step];const FVector Target=ShipPose.TransformPosition(FVector(-1685,0,79.67));
 FVector Eye=ShipPose.TransformPosition(Vw.Eye);
 // Match the real orbit camera: pull inside berth walls, never hide scene geometry.
 FHitResult CameraHit;FCollisionQueryParams CameraQuery(SCENE_QUERY_STAT(Plume476Camera),false,&Pilot);
 CameraQuery.AddIgnoredActor(Root->GetOwner());
 if(R.GetWorld()->SweepSingleByChannel(CameraHit,Target,Eye,FQuat::Identity,ECC_Camera,FCollisionShape::MakeSphere(22),CameraQuery)){
  if(!Check(TEXT("plume476 berth camera starts clear"),!CameraHit.bStartPenetrating&&CameraHit.Distance>250))return Finish(false);
  Eye=Target+(Eye-Target).GetSafeNormal()*FMath::Max(0.,CameraHit.Distance-23.);
 }
 if(!Check(TEXT("plume476 target remains in camera range"),FVector::Distance(Eye,Target)>250))return Finish(false);
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());
 Pilot.Camera->SetFieldOfView(64);PC->PlayerCameraManager->UpdateCamera(0);
 // Fixed atlas frame isolates projection/brightness from animation. No Simulate or Update.
 Fx->DrivePlumes(Eye,.25,Vw.Output,1,1,false,Root);
 if(!Protected()){Check(TEXT("plume476 protected state"),false);return Finish(false);}
 if(++Warm<60)return {};
 if(!Pending){
  auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;
  if(!Check(TEXT("plume476 real viewport"),VC&&VC->Viewport))return Finish(false);
  FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
  FVector NativeEye;FRotator NativeRotation;auto* View=LP->CalcSceneView(&Family,NativeEye,NativeRotation,VC->Viewport);
  if(!Check(TEXT("plume476 fixed camera used by renderer"),View&&NativeEye.Equals(Eye,.1)&&(NativeRotation-(Target-Eye).Rotation()).GetNormalized().IsNearlyZero(.01f)))return Finish(false);
  const auto& PP=View->FinalPostProcessSettings;
  const auto Now=Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias},{"physical",bool(PP.AutoExposureApplyPhysicalCameraExposure)}});
  if(!Exposure)Exposure=Now;
  if(!Check(TEXT("plume476 unchanged native fixed exposure"),(PP.AutoExposureMethod==AEM_Manual||FMath::IsNearlyEqual(PP.AutoExposureMinBrightness,PP.AutoExposureMaxBrightness))&&Equal(V(Exposure).Data,V(Now).Data)))return Finish(false);
  const auto State=Fx->Inspect();const auto Motors=A(State,"motors");
  bool OK=S(State,"plumeVessel")==TEXT("snowowl_c03")&&Motors.Num()==2;
  for(auto M:Motors)OK&=FMath::IsNearlyEqual(N(M->AsObject(),"output"),Vw.Output)&&B(M->AsObject(),"visible")==bool(Vw.Output)&&!B(M->AsObject(),"coreDriven");
  if(!Check(TEXT("plume476 two actual C03 plumes at requested output without core emission"),OK))return Finish(false);
  Images.Add(V(Make({{"file",FString(Vw.Name)+TEXT(".png")},{"output",Vw.Output},{"camera",NativeEye.ToString()},
   {"rotation",NativeRotation.ToString()},{"fov",64},{"exposure",Now},{"plumes",State}})).Data);
  ShotPath=Directory/(FString(Vw.Name)+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<240)return {};Check(TEXT("plume476 capture timeout"),false);return Finish(false);}
 if(++Step==UE_ARRAY_COUNT(Views))return Finish(true);Pending=false;Warm=0;return {};
}
