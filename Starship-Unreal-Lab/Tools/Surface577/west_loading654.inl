// Only linked into the isolated inspection executable. The normal station has no west cargo rig.
Map Console603(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot,bool=false)
{
 auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
 if(!HUD)return {};
 if(!Check(TEXT("west654 isolated transfers"),Phase==108&&!R.FixtureDirectory.IsEmpty()
     &&HUD->ClickAuditButton(TEXT("title:resume"))&&R.Game->Session.Dock()==TEXT("outer_hub")))return Make({{"passed",false}});
 auto Fail=[](FString Why){return Make({{"passed",false},{"why",Why}});};
 WFVesselInterior::FScene Scene;
 FString Err;
 if(!Scene.Build(*R.GetWorld(),M(Parse(R.VesselBindingData),"scene"),Err))return Fail(Err);
 const FVector Vertices[]={/* FLAP_VERTICES */};
 auto* Pivot=Scene.Part(TEXT("SM_C03_CargoLift_RampGround"));
 if(!Pivot)return Fail(TEXT("missing flap"));
 double MinClear=1e6,MinAt=0,EndClear=0;
 for(int I=0;I<=180;++I){
    const double Alpha=I/180.;
    if(!Scene.SetCargoPose(1,1,0,Alpha))return Fail(TEXT("flap interlock"));
    double Edge=1e6;
    for(const auto& V:Vertices)Edge=FMath::Min(Edge,Pivot->GetComponentTransform().TransformPosition(V).Y);
    EndClear=Edge-(-840.+74.);
    if(EndClear<MinClear){MinClear=EndClear;MinAt=Alpha;}
 }
 Scene.Clear();
 // Sample actual boarding actors including contacts; the park is north of their swept extent.
 const TSet<FName> BoardIds={/* BOARD_IDS */};
 TArray<UStaticMeshComponent*> Board;
 for(TActorIterator<AActor> It(R.GetWorld());It;++It){
    if(!It->ActorHasTag(TEXT("WayfarerLab")))continue;
    for(const FName Id:It->Tags)if(BoardIds.Contains(Id)){
       if(auto* C=Cast<UStaticMeshComponent>(It->GetRootComponent()))Board.Add(C);
       break;
    }
 }
 if(Board.IsEmpty())return Fail(TEXT("no boarding meshes"));
 R.Ship->SetDocked(false,true);R.Ship->SetDocked(true,false);
 double MaxY=-1e6;int Poses=0;
 for(int I=0;I<=900;++I){
    for(auto* C:Board){
       const auto Local=C->GetComponentTransform().GetRelativeTransform(R.Ship->GetActorTransform());
       MaxY=FMath::Max(MaxY,C->CalcBounds(Local).GetBox().Max.Y);
    }
    ++Poses;if(R.Ship->BoardingReady())break;
    R.Ship->Advance(1.f/120);
 }
 if(Poses<2||!R.Ship->BoardingReady())return Fail(TEXT("boarding motion incomplete"));
 List Trips;
 for(bool Snow:{true,false}){
    TArray<FWayfarerCargoTrack> Tracks;
    /* WEST_TRACKS */
    auto* Def=WFVessel::Find(Snow?TEXT("snowowl_c03"):TEXT("kestrel_k01"),1,false);
    for(bool Outbound:{false,true}){
       Map Empty=Make({{"stage","available"},{"economy",Make()}}),Full=Clone(Empty);
       Set(Full,"stage","ready");Set(Full,"loaded",8);
       auto Before=Outbound?Full:Empty,After=Outbound?Empty:Full;
       FWayfarerCargo Cargo;
       Cargo.WestBay=true;Cargo.WestKestrel=!Snow;
       if(!Def||!Cargo.ConfigureVessel(*Def,32,Tracks,Before)||!Cargo.Enqueue(Before,After))return Fail(TEXT("track rejected"));
       TSet<int> Visited;bool Wait=false;int Ticks=0;float LargestMove=0;
       while(Cargo.Busy()&&++Ticks<90000){
          const auto Last=Cargo.RoverPosition;
          if(!Wait&&Cargo.Loaded&&Cargo.HasRoverPose){
             Cargo.Tick(.025f,true,&Last);Wait=Cargo.Waiting&&Cargo.RoverPosition.Equals(Last,.00001);
          }
          Cargo.Tick(.025f,true);
          if(Cargo.HasRoverPose)LargestMove=FMath::Max(LargestMove,FVector3f::Distance(Last,Cargo.RoverPosition));
          const auto P=Cargo.CarrierPosition*100;
          for(int J=0;J<Tracks.Num();++J){
             const auto Goal=Tracks[J].Keys[0].CaseCm;
             if(Cargo.Loaded&&FVector3f::Distance(FVector3f(P.Z,P.X,P.Y),Goal)<2.f)Visited.Add(J);
          }
       }
       int Units=0;for(const auto& B:Cargo.Visible)Units+=B.Units;
       if(Outbound){
          if(Cargo.Received.Num()!=Tracks.Num())return Fail(TEXT("receipt count"));
          for(int J=0;J<Tracks.Num();++J){
             const auto& Received=Cargo.Received[J];
             if(Received.Bay.Index!=J)return Fail(TEXT("wrong slot"));
             const auto P=Received.Position*100;
             if(!FVector3f(P.Z,P.X,P.Y).Equals(Tracks[J].Keys[0].CaseCm,.1f))return Fail(TEXT("wrong receipt point"));
             Units+=Received.Bay.Units;
          }
       }
       Trips.Add(V(Make({{"snow",Snow},{"outbound",Outbound},{"baysChecked",Visited.Num()},{"units",Units},
          {"ticks",Ticks},{"crewWait",Wait},{"largestTickMoveM",LargestMove}})).Data);
       if(Cargo.Busy()||Units!=32||!Wait||Visited.Num()!=Tracks.Num()||LargestMove>1)
          return Make({{"passed",false},{"why","transfer path"},{"trips",Trips}});
    }
 }
 return Make({{"passed",true},{"rampSamples",181},{"rampClearCm",MinClear},{"flapWorstFraction",MinAt},
     {"deployedFlapClearCm",EndClear},{"boardingPoses",Poses},{"boardingComponents",Board.Num()},
     {"boardingMaxYcm",MaxY},{"boardingParkClearCm",860.-74.-MaxY},{"trips",Trips}});
}
