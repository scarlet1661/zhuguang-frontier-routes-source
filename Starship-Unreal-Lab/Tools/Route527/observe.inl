// Opt-in ordinary-client visual observation. One synthetic haven -> meadow trip.
// No route, camera tuning, assets, gameplay or personal-save changes.
Map Route527(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 static int Group=0,View=0;static bool Pending=false,Armed=false,Launched=false;
 static double Total=0,Warm=0,PreviousFlow=-1;static List Images,Transitions;static FString LastPhase,Name;static Map Loaded;
 auto End=[&](bool OK){return Make({{"passed",OK},{"normalEntry",ActionsDone},{"naturalTime",true},
  {"routeOrigin","haven"},{"routeDestination","meadow"},{"arrived",G.Session.Dock()==TEXT("meadow")},
  {"samples",Images},{"transitions",Transitions},{"loadedState",Loaded},{"finalState",Clone(G.Session.Data())},
  {"elapsedSimulationSeconds",Total},{"manualHelmTest",false},{"observerPlacedAtSeat",true},{"personalSaveAccessed",false}});};
 auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
 auto Sync=[&](){const auto F=Pilot.GetActorLocation()-FVector(0,0,92);G.Feet=FVector3f(F.Y,F.Z,F.X)*.01f;G.SetPresentationView(Pilot.External,Pilot.Seated);R.RefreshInput();};
 auto SetView=[&](bool Outside){Pilot.SetExternal(Outside);if(Outside)Pilot.ResetOrbit();else PC->SetControlRotation(FRotator::ZeroRotator);Sync();Warm=0;};
 if(!ActionsDone){
  if(!HUD->ClickAuditButton(TEXT("title:resume"))||!R.VesselPlayerRoot.IsValid()||!R.VesselBinding||!R.VesselBinding->IsC03()||G.Session.Dock()!=TEXT("haven"))return Fail(TEXT("route527 ordinary independent C03 haven entry"));
  Loaded=Clone(G.Session.Data());G.ClosePanel();Pilot.SetExternal(false);Pilot.SetActorTickEnabled(true);Pilot.Camera->bUsePawnControlRotation=true;
  Pilot.SetActorLocation(R.VesselPlayerRoot->GetComponentTransform().TransformPosition(FVector(830,-72,100))+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
  const auto Rot=(Pilot.VesselSeatAim()-Pilot.Camera->GetComponentLocation()).Rotation();PC->SetControlRotation(Rot);Pilot.Camera->SetWorldRotation(Rot);Sync();
  if(R.InteractionTarget()!=TEXT("seat"))return Fail(TEXT("route527 existing seat remains reachable"));
  R.Interact();PC->SetControlRotation(FRotator::ZeroRotator);Sync();
  if(!Pilot.Seated||Pilot.External)return Fail(TEXT("route527 real seated camera selected"));ActionsDone=true;return {};
 }
 const float Dt=FMath::Min(R.GetWorld()->GetDeltaSeconds(),.1f);Total+=Dt;Sync();R.Simulate(Dt);
 if(R.Cabin)R.Cabin->Apply(G,Dt,R.VesselBoardingExtension());R.RefreshInput();
 if(G.Flight.SaveFailed||!G.Flight.StopReason.IsEmpty()||Total>280)return Fail(TEXT("route527 real route remains unblocked and bounded"));
 if(!Launched){if(Total<2)return {};if(!G.ChooseDestination(TEXT("meadow"))||!G.Travel())return Fail(TEXT("route527 existing destination and travel command"));Launched=true;return {};}
 const auto S0=G.TransitPresentation();
 if(S0.Phase!=LastPhase){Transitions.Add(V(Make({{"phase",S0.Phase},{"quantumPhase",S0.QuantumPhase},{"time",Total},{"elapsed",S0.ElapsedSeconds}})).Data);LastPhase=S0.Phase;}
 if(Group==3){if(G.Session.Dock()==TEXT("meadow"))return End(true);return {};}
 const TCHAR* Wanted=Group==0?TEXT("orbital_depart"):Group==1?TEXT("cruise"):TEXT("orbital_arrive");
 if(!Armed){
  const bool Ready=S0.Phase==Wanted&&(Group!=2||S0.PhaseProgress>=.5);
  if(!Ready){if(G.Session.Dock()==TEXT("meadow"))return Fail(TEXT("route527 planned phase not skipped"));return {};}
  Armed=true;View=0;SetView(false);PreviousFlow=-1;return {};
 }
 if(S0.Phase!=Wanted)return Fail(TEXT("route527 capture remains in planned real phase"));
 Warm+=Dt;if(Warm<.4)return {};
 const auto Fx=R.FlightVisuals?R.FlightVisuals->Inspect():Map();
 if(Group==1){
  if(!S0.ShowQuantum||!S0.Animate||I(Fx,"fxVisible")<1)return Fail(TEXT("route527 actual quantum is visible in both views"));
  if(PreviousFlow<0){PreviousFlow=N(Fx,"flowClock");return {};}
  if(N(Fx,"flowClock")<=PreviousFlow)return Fail(TEXT("route527 quantum flow advances with navigation"));
 }
 if(!Pending){
  const FString Label=Group==0?TEXT("depart"):Group==1?TEXT("quantum"):TEXT("approach");Name=Label+(View==0?TEXT("-cockpit"):TEXT("-exterior"));
  const auto Scene=WFFlightSpace::Read(G);const auto Projection=WFUI225::Read(G);
  Images.Add(V(Make({{"file",Name+TEXT(".png")},{"phase",S0.Phase},{"quantumPhase",S0.QuantumPhase},
   {"phaseProgress",S0.PhaseProgress},{"time",Total},{"elapsed",S0.ElapsedSeconds},{"external",Pilot.External},{"seated",Pilot.Seated},
   {"camera",Pilot.Camera->GetComponentLocation().ToString()},{"rotation",Pilot.Camera->GetComponentRotation().ToString()},
   {"fov",Pilot.Camera->FieldOfView},{"mode",Projection.ModeId},{"fx",Fx},{"speedMps",Scene.MotionSpeedMps},
   {"distanceMetres",G.Flight.Distance()},{"port",G.Session.Dock()}})).Data);
  ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<4)return {};return Fail(TEXT("route527 original screenshot written"));}
 Pending=false;
 if(View==0){View=1;SetView(true);PreviousFlow=-1;}
 else{++Group;Armed=false;SetView(false);}
 return {};
}
