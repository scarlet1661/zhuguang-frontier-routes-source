// Fixed ordinary-client observer: normal voyage, three authored standing views.
// Economy snapshots are detached synthetic data advanced by production functions.
Map Greenhouse546(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 static bool Launched=false,AtPort=false,Applied=false,Pending=false;static int Step=0,Warm=0;static double Total=0,AtTime=0;
 static TArray<TStrongObjectPtr<UStaticMeshComponent>> Signs;static TArray<Map> States;static List Images,Rules;static Map Saved;
 const TCHAR* Keys[]={TEXT("Title"),TEXT("Shortage"),TEXT("Restoring"),TEXT("Recovered")};
 const TCHAR* Names[]={TEXT("greenhouse-exit-shortage"),TEXT("greenhouse-mid-restoring"),TEXT("greenhouse-warehouse-recovered")};
 const FVector Feet[]={FVector(182,800,-163.5),FVector(80,1500,-163.5),FVector(0,2050,-163.5)};
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto CheckVisible=[&](const Map& D,int Status){
  const auto Before=Json(D);R.Stations->UpdateSurfaceSigns(D);bool OK=Before==Json(D)&&Signs.Num()==4;
  for(int I=0;I<Signs.Num();I++)OK&=Signs[I]->IsVisible()==(Status>0&&(I==0||I==Status));
  return OK;
 };
 auto End=[&](bool OK){if(R.Stations)R.Stations->UpdateSurfaceSigns(G.Session.Data());
  Pilot.SetActorTickEnabled(true);Pilot.GetCharacterMovement()->SetMovementMode(MOVE_Walking);
  return Make({{"passed",OK},{"normalEntry",ActionsDone},{"arrived",G.Session.Dock()==TEXT("meadow")},{"samples",Images},{"stateChecks",Rules},
   {"stateSnapshotsFromProductionEconomy",true},{"readOnlyDisplay",true},{"liveSessionUnchangedDuringViews",!Saved||Equal(V(Saved).Data,V(G.Session.Data()).Data)},
   {"observerStandingViews",true},{"manualWalkingTest",false},{"personalSaveAccessed",false}});};
 auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
 auto Sync=[&](){const auto P=Pilot.GetActorLocation()-FVector(0,0,92);G.Feet=FVector3f(P.Y,P.Z,P.X)*.01f;G.SetPresentationView(Pilot.External,Pilot.Seated);R.RefreshInput();};
 if(!ActionsDone){
  if(!HUD->ClickAuditButton(TEXT("title:resume"))||!R.Stations||!R.VesselBinding||!R.VesselBinding->IsC03()||G.Session.Dock()!=TEXT("haven"))return Fail(TEXT("greenhouse normal synthetic entry"));
  G.ClosePanel();Pilot.SetExternal(false);Pilot.SetActorTickEnabled(true);
  Pilot.SetActorLocation(R.VesselPlayerRoot->GetComponentTransform().TransformPosition(FVector(830,-72,100))+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
  const auto Rot=(Pilot.VesselSeatAim()-Pilot.Camera->GetComponentLocation()).Rotation();PC->SetControlRotation(Rot);Pilot.Camera->SetWorldRotation(Rot);Sync();
  if(R.InteractionTarget()!=TEXT("seat"))return Fail(TEXT("greenhouse seat interaction"));R.Interact();if(!Pilot.Seated)return Fail(TEXT("greenhouse seated"));
  TArray<UStaticMeshComponent*> Components;R.Stations->GetComponents(Components);
  for(const TCHAR* Key:Keys){auto Found=Components.FindByPredicate([&](auto C){return C->ComponentHasTag(TEXT("Greenhouse546"))&&C->ComponentHasTag(FName(Key));});
   if(!Found||(*Found)->GetCollisionEnabled()!=ECollisionEnabled::NoCollision||(*Found)->CastShadow||(*Found)->CanEverAffectNavigation()||!(*Found)->GetAttachParent()||(*Found)->GetAttachParent()->GetName()!=TEXT("wpart_01463"))return Fail(TEXT("greenhouse native assembly"));
   Signs.Emplace(*Found);
  }
  // Missing/unknown must hide, even when the unrelated mining cache does not change.
  for(auto D:{Make(),Make({{"economy",Make({{"frontier",Make({{"phase","future"}})}})}})})if(!CheckVisible(D,0))return Fail(TEXT("greenhouse unknown hides"));
  auto D=Make({{"credits",10000},{"stage","available"},{"flight",Make({{"dock","haven"}})},{"economy",WFEconomy::Initial(10000)}});
  auto E=M(D,"economy");States.Add(Clone(D));
  auto Q=WFEconomy::Quote(D,TEXT("parts"),8,true);if(!B(Q,"ok"))return Fail(TEXT("greenhouse real buy quote"));WFEconomy::ApplyTrade(D,Q);
  if(!WFEconomy::AdvanceMarket(E,TEXT("meadow")))return Fail(TEXT("greenhouse market arrival"));Set(M(D,"flight"),"dock","meadow");
  Q=WFEconomy::Quote(D,TEXT("parts"),8,false);if(!B(Q,"ok"))return Fail(TEXT("greenhouse real supply quote"));WFEconomy::ApplyTrade(D,Q);States.Add(Clone(D));
  if(!WFEconomy::AdvanceMarket(E,TEXT("haven")))return Fail(TEXT("greenhouse repair cycle"));States.Add(Clone(D));
  const TCHAR* Phases[]={TEXT("shortage"),TEXT("restoring"),TEXT("recovered")};
  for(int I=0;I<3;I++)if(S(M(M(States[I],"economy"),"frontier"),"phase")!=Phases[I])return Fail(TEXT("greenhouse production phase transition"));
  R.Stations->UpdateSurfaceSigns(G.Session.Data());ActionsDone=true;return {};
 }
 if(!AtPort){
  const float Dt=FMath::Min(R.GetWorld()->GetDeltaSeconds(),.1f);Total+=Dt;Sync();R.Simulate(Dt);if(R.Cabin)R.Cabin->Apply(G,Dt,R.VesselBoardingExtension());R.RefreshInput();
  if(G.Flight.SaveFailed||!G.Flight.StopReason.IsEmpty()||Total>280)return Fail(TEXT("greenhouse bounded natural voyage"));
  if(!Launched){if(Total<2)return {};if(!G.ChooseDestination(TEXT("meadow"))||!G.Travel())return Fail(TEXT("greenhouse normal route"));Launched=true;return {};}
  if(G.Session.Dock()!=TEXT("meadow"))return {};AtTime+=Dt;if(AtTime<4)return {};
  G.ClosePanel();if(Pilot.Seated)R.Interact();if(Pilot.Seated)return Fail(TEXT("greenhouse leave seat"));Pilot.SetExternal(false);
  Saved=Clone(G.Session.Data());Pilot.SetActorTickEnabled(false);Pilot.GetCharacterMovement()->StopMovementImmediately();Pilot.GetCharacterMovement()->SetMovementMode(MOVE_None);AtPort=true;
  if(!CheckVisible(Make(),0)||!CheckVisible(Make({{"economy",Make({{"frontier",Make({{"phase","future"}})}})}}),0))return Fail(TEXT("greenhouse unknown hides at active port"));
  for(int I=0;I<3;I++){
   bool OK=CheckVisible(States[I],I+1)&&CheckVisible(States[I],I+1);
   // The port visibility owner must retain the dynamic phase across leaving and re-entering.
   OK&=R.Stations->SetStellarContext(TEXT("haven"),true);for(auto& C:Signs)OK&=!C->IsVisible();
   OK&=B(R.Stations->AuditStellarContext(),"passed");OK&=R.Stations->SetStellarContext(TEXT("meadow"),true);
   OK&=CheckVisible(States[I],I+1)&&B(R.Stations->AuditStellarContext(),"passed");
   Rules.Add(V(Make({{"phase",S(M(M(States[I],"economy"),"frontier"),"phase")},{"passed",OK},{"contextRoundTrip",OK},{"economy",Clone(M(States[I],"economy"))}})).Data);
   if(!OK)return Fail(TEXT("greenhouse production visibility and context roundtrip"));
  }
 }
 if(!Applied){
  const FTransform Sign=Signs[0]->GetComponentTransform();const FVector Eye=Sign.TransformPosition(Feet[Step]+FVector(0,0,168)-FVector(700,2387.52,300));
  Pilot.SetActorLocation(Eye-FVector(0,0,76),false,nullptr,ETeleportType::TeleportPhysics);const auto Aim=(Sign.GetLocation()-Eye).Rotation();
  Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,Aim);Pilot.Camera->SetFieldOfView(76);Sync();
  if(!CheckVisible(States[Step],Step+1))return Fail(TEXT("greenhouse display state changed"));Applied=true;Warm=0;
 }
 // Keep the fixed observer camera independent of possessed-pawn controller yaw.
 const FTransform CurrentSign=Signs[0]->GetComponentTransform();
 const FVector PlannedEye=CurrentSign.TransformPosition(Feet[Step]+FVector(0,0,168)-FVector(700,2387.52,300));
 Pilot.Camera->SetWorldLocationAndRotation(PlannedEye,(CurrentSign.GetLocation()-PlannedEye).Rotation());
 PC->PlayerCameraManager->UpdateCamera(0);R.UpdateFlightVisuals(0);
 if(!Equal(V(Saved).Data,V(G.Session.Data()).Data))return Fail(TEXT("greenhouse observer does not alter live session"));
 if(++Warm<60)return {};
 if(!Pending){
  const FVector Eye=PC->PlayerCameraManager->GetCameraLocation();if(!Eye.Equals(Pilot.Camera->GetComponentLocation(),.1))return Fail(TEXT("greenhouse rendered eye"));
  FVector2D Centre;int Width=0,Height=0;PC->GetViewportSize(Width,Height);
  const bool Centred=PC->ProjectWorldLocationToScreen(CurrentSign.GetLocation(),Centre,true)&&Centre.Equals(FVector2D(Width*.5,Height*.5),1.);
  if(!Centred)return Fail(TEXT("greenhouse authored view aim"));
  FString Name=Names[Step];Images.Add(V(Make({{"file",Name+TEXT(".png")},{"phase",S(M(M(States[Step],"economy"),"frontier"),"phase")},
   {"camera",Eye.ToString()},{"rotation",PC->PlayerCameraManager->GetCameraRotation().ToString()},{"fov",76},{"authoredAim",Centred},{"signCentrePixel",Array({Centre.X,Centre.Y})},{"state",Clone(G.Session.Data())},
   {"displayEconomy",Clone(M(States[Step],"economy"))},{"standingFeetBerthCm",Array({Feet[Step].X,Feet[Step].Y,Feet[Step].Z})}})).Data);
  ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<180)return {};return Fail(TEXT("greenhouse image written"));}
 if(++Step==3)return End(true);Applied=Pending=false;return {};
}
