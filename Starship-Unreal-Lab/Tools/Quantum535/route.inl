// Controlled diagnostic only: navigate normally, then hold one measured view.
// Captures without/with the probe share the same campaign, camera and FX clock.
Map Quantum535(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 static FQuantumProbe535 Probe;static bool ProbePending=false,Frozen=false,Launched=false,Pending=false;
 static int Index=0,WarmFrames=0;static double Total=0,Wait=0;static List Images;static Map Loaded,FrozenState;
 auto End=[&](bool OK){return Make({{"passed",OK},{"normalEntry",ActionsDone},
  {"diagnosticOnly",true},{"naturalNavigationUntilFreeze",true},{"fixedObserver",true},{"simulationHeld",Frozen},
  {"depthProbe",Probe.Record},{"samples",Images},{"loadedState",Loaded},{"frozenState",FrozenState},
  {"elapsedSimulationSeconds",Total},{"arrived",false},{"personalSaveAccessed",false}});};
 auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
 auto Sync=[&](){const auto F=Pilot.GetActorLocation()-FVector(0,0,92);G.Feet=FVector3f(F.Y,F.Z,F.X)*.01f;G.SetPresentationView(Pilot.External,Pilot.Seated);R.RefreshInput();};
 if(!ActionsDone){
  if(!HUD->ClickAuditButton(TEXT("title:resume"))||!R.VesselPlayerRoot.IsValid()||!R.VesselBinding||!R.VesselBinding->IsC03()||G.Session.Dock()!=TEXT("haven"))return Fail(TEXT("quantum535 independent ordinary C03 entry"));
  Loaded=Clone(G.Session.Data());G.ClosePanel();Pilot.SetExternal(false);Pilot.SetActorTickEnabled(true);Pilot.Camera->bUsePawnControlRotation=true;
  Pilot.SetActorLocation(R.VesselPlayerRoot->GetComponentTransform().TransformPosition(FVector(830,-72,100))+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
  const auto Rot=(Pilot.VesselSeatAim()-Pilot.Camera->GetComponentLocation()).Rotation();PC->SetControlRotation(Rot);Pilot.Camera->SetWorldRotation(Rot);Sync();
  if(R.InteractionTarget()!=TEXT("seat"))return Fail(TEXT("quantum535 seat reachable"));
  R.Interact();PC->SetControlRotation(FRotator::ZeroRotator);Sync();
  if(!Pilot.Seated||Pilot.External)return Fail(TEXT("quantum535 real seated entry"));ActionsDone=true;return {};
 }
 if(!Frozen){
  const float Dt=FMath::Min(R.GetWorld()->GetDeltaSeconds(),.1f);Total+=Dt;Sync();R.Simulate(Dt);
  if(R.Cabin)R.Cabin->Apply(G,Dt,R.VesselBoardingExtension());R.RefreshInput();
  if(G.Flight.SaveFailed||!G.Flight.StopReason.IsEmpty()||Total>60)return Fail(TEXT("quantum535 navigation unblocked and bounded"));
  if(!Launched){if(Total<2)return {};if(!G.ChooseDestination(TEXT("meadow"))||!G.Travel())return Fail(TEXT("quantum535 real travel command"));Launched=true;return {};}
  const auto S0=G.TransitPresentation();
  if(S0.Phase!=TEXT("cruise")||S0.ElapsedSeconds<6.48)return {};
  if(!S0.ShowQuantum||!S0.Animate)return Fail(TEXT("quantum535 quantum phase reached"));
  Pilot.SetExternal(true);Pilot.SetActorTickEnabled(false);Pilot.Camera->bUsePawnControlRotation=false;
  // Measured Route527 frame, not a new production camera preset.
  Pilot.Camera->SetWorldLocation(FVector(-418.193,-2468.894,2025.978));
  Pilot.Camera->SetWorldRotation(FRotator(-36.122185,80.386227,0));Pilot.Camera->SetFieldOfView(52);
  Sync();R.Simulate(0);FrozenState=Clone(G.Session.Data());Frozen=true;return {};
 }
 if(!Equal(V(FrozenState).Data,V(G.Session.Data()).Data))return Fail(TEXT("quantum535 held campaign unchanged"));
 Wait+=FMath::Min(R.GetWorld()->GetDeltaSeconds(),.1f);
 if(Wait>15)return Fail(TEXT("quantum535 bounded screenshot wait"));
 if(ProbePending){
  if(!Probe.Finish())return {};
  ProbePending=false;
  if(!B(Probe.Record,"depthReady"))return Fail(TEXT("quantum535 full-grid depth valid"));
 }
 if(Pending){
  if(IFileManager::Get().FileSize(*ShotPath)<=1024)return {};
  Pending=false;++Index;if(Index==2)return End(true);
 }
 if(++WarmFrames<60)return {};
 const FString Name=Index==0?TEXT("quantum-control"):TEXT("quantum-depth-probe");
 const auto S0=G.TransitPresentation();const auto Fx=R.FlightVisuals->Inspect();
 Images.Add(V(Make({{"file",Name+TEXT(".png")},{"phase",S0.Phase},{"elapsed",S0.ElapsedSeconds},
  {"external",Pilot.External},{"seated",Pilot.Seated},{"camera",Pilot.Camera->GetComponentLocation().ToString()},
  {"rotation",Pilot.Camera->GetComponentRotation().ToString()},{"fov",Pilot.Camera->FieldOfView},
  {"fx",Fx},{"probeEnabled",Index==1},{"state",Clone(G.Session.Data())}})).Data);
 if(Index==1){Probe.Begin(R,Pilot,*HUD);ProbePending=true;}
 ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
}
