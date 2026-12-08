// Final visual-route observation, staged for the completed outer-region release.
// Existing destinations and travel only; natural time, no economic replay or OS input.
Map OuterRoute(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 const TCHAR* Ports[]={TEXT("belt_mine"),TEXT("silent_relay"),TEXT("outer_hub")};
 const TCHAR* Labels[]={TEXT("mine"),TEXT("relay"),TEXT("hub")};
 static int Leg=0,Shot=0;static bool Flying=false,Pending=false;
 static double Total=0,Warm=0,PreviousWall=0;static FString LastPhase,Name;
 static Map Loaded;static List Images,Transitions;static TMap<FString,TArray<double>> Times;
 auto End=[&](bool OK){List TimingRows;for(auto& Pair:Times){auto Values=Pair.Value;Values.Sort();
  if(!Values.IsEmpty())TimingRows.Add(V(Make({{"phase",Pair.Key},{"frames",Values.Num()},
   {"medianMs",Values[Values.Num()/2]},{"p95Ms",Values[FMath::Min(Values.Num()-1,int(Values.Num()*.95))]},
   {"maxMs",Values.Last()}})).Data);}
  return Make({{"passed",OK},{"normalEntry",ActionsDone},{"naturalTime",true},{"route",Array({"outer_hub","belt_mine","silent_relay","outer_hub"})},
   {"arrived",Leg==3&&G.Session.Dock()==TEXT("outer_hub")},{"samples",Images},{"transitions",Transitions},
   {"frameTimes",TimingRows},{"elapsedSimulationSeconds",Total},{"loadedState",Loaded},{"finalState",Clone(G.Session.Data())},
   {"personalSaveAccessed",false},{"manualHelmTest",false},{"camera","existing default exterior orbit"}});};
 auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
 auto Sync=[&](){const auto Feet=Pilot.GetActorLocation()-FVector(0,0,92);
  G.Feet=FVector3f(Feet.Y,Feet.Z,Feet.X)*.01f;G.SetPresentationView(Pilot.External,Pilot.Seated);R.RefreshInput();};
 if(!ActionsDone){
  if(!HUD->ClickAuditButton(TEXT("title:resume"))||G.Session.Dock()!=TEXT("outer_hub")||
     !WFRelayProject::Online(M(G.Session.Data(),"economy")))return Fail(TEXT("outer-route earned online north-hub fixture"));
  Loaded=Clone(G.Session.Data());G.ClosePanel();Pilot.SetExternal(true);Pilot.ResetOrbit();
  Pilot.SetActorTickEnabled(false);Sync();ActionsDone=true;return {};
 }
 const float Dt=FMath::Min(R.GetWorld()->GetDeltaSeconds(),.1f);Total+=Dt;Sync();R.Simulate(Dt);R.RefreshInput();
 Pilot.UpdateOrbit(Dt);PC->PlayerCameraManager->UpdateCamera(0);
 if(G.Flight.SaveFailed||!G.Flight.StopReason.IsEmpty()||Total>310)return Fail(TEXT("outer-route natural trip bounded without navigation failure"));
 if(Leg==3)return End(true);
 if(!Flying){
  if(!G.ChooseDestination(Ports[Leg])||!G.Travel())return Fail(TEXT("outer-route existing destination and travel"));
  Flying=true;Shot=0;Warm=0;Pending=false;return {};
 }
 const auto Snap=G.TransitPresentation();
 const FString SegmentKey=FString(Labels[Leg])+TEXT("/")+Snap.Phase;
 const double Now=FPlatformTime::Seconds();if(PreviousWall>0)Times.FindOrAdd(SegmentKey).Add((Now-PreviousWall)*1000.);PreviousWall=Now;
 if(SegmentKey!=LastPhase){Transitions.Add(V(Make({{"leg",Leg},{"phase",Snap.Phase},{"time",Total}})).Data);LastPhase=SegmentKey;}
 const bool AtPort=G.Session.Dock()==Ports[Leg];
 const bool Ready=Shot==0?(Snap.Phase==TEXT("orbital_arrive")&&Snap.PhaseProgress>=.55):AtPort;
 if(!Ready){
  if(Shot==0&&AtPort)return Fail(TEXT("outer-route actual approach capture not skipped"));
  Warm=0;return {};
 }
 Warm+=Dt;if(Warm<.3)return {};
 if(!Pending){
  Name=FString(Labels[Leg])+(Shot==0?TEXT("-approach"):TEXT("-berth"));
  if(!B(R.Stations->AuditStellarContext(),"passed")||!B(R.Stations->AuditRelayRestoration(),"passed"))
   return Fail(TEXT("outer-route actual context and persistent relay presentation"));
  FVector2D HullPixel;int SizeX=0,SizeY=0;PC->GetViewportSize(SizeX,SizeY);
  const FVector HullAim=Pilot.HasVesselSeat()?Pilot.VesselSeatAim():FVector(0,0,100);
  if(Pilot.Camera->bUsePawnControlRotation||!PC->ProjectWorldLocationToScreen(HullAim,HullPixel)||
     HullPixel.X<0||HullPixel.X>SizeX||HullPixel.Y<0||HullPixel.Y>SizeY||
     !PC->PlayerCameraManager->GetCameraLocation().Equals(Pilot.Camera->GetComponentLocation(),.1)||
     PC->PlayerCameraManager->GetCameraRotation().Vector().Dot(Pilot.Camera->GetForwardVector())<.9999)
   return Fail(TEXT("outer-route actual camera uses orbit and ship is in frame"));
  Images.Add(V(Make({{"camera",Pilot.Camera->GetComponentLocation().ToString()},
   {"rotation",Pilot.Camera->GetComponentRotation().ToString()},{"shipInFrame",true},
   {"shipPixelX",HullPixel.X},{"shipPixelY",HullPixel.Y},{"file",Name+TEXT(".png")},{"time",Total},{"leg",Leg},{"phase",Snap.Phase},
   {"port",G.Session.Dock()},{"phaseProgress",Snap.PhaseProgress},{"external",Pilot.External},
   {"outer",R.Stations->AuditOuterArt()},{"relay",R.Stations->AuditRelayRestoration()},
   {"state",Clone(G.Session.Data())}})).Data);
  ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<4)return {};return Fail(TEXT("outer-route original image written"));}
 Pending=false;Warm=0;++Shot;if(Shot==2){++Leg;Flying=false;}
 return {};
}
