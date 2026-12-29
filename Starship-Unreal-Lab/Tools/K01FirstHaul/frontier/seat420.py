"""Install the shared-helm stream in both production and the isolated observer."""


def install(change, read, unit):
    change("GameRuntime.cpp",
        ('#include "WayfarerGameRuntime.h"\n#include "WayfarerEconomy.h"', '#include "WayfarerGameRuntime.h"\n#include "WayfarerEconomy.h"\n#include "WayfarerFleet.h"'),
        ('    Map Board,Intent,LastDesk;', '''    Map Board,Intent,LastDesk;
    struct FBridge420 {
        Map View;
        List Axes;
        FString Op,Token;
        int32 Rev=0;
        double At=-10.,Sample=-10.,Out=-10.,ReceivedFrom=-10.;
        bool Panel=false,Sent=false,Posted=false,Reset=false,Armed=false,Pose=false,Remote=false;
        FVector Eye=FVector::ZeroVector,Target=FVector::ZeroVector;
        FQuat Look=FQuat::Identity,Attitude=FQuat::Identity;
    } Seat420;'''),
        ('Map ReadYard279(){', unit('seat_link420.inl') + 'Map ReadYard279(){'),
        ('    if(QuayBusy()||!Request||', '    if(Passenger420()||QuayBusy()||!Request||'),
        ('    if(!Ok||!Response||Response->GetResponseCode()!=200){\n        if(Response&&Response->GetResponseCode()==409){Link->Stopped=true;ClearPeers();}',
         '''    if(!Ok||!Response||Response->GetResponseCode()!=200){
        Lost420();
        if(Response&&Response->GetResponseCode()==409){Link->Stopped=true;ClearPeers();}'''),
        ('Link->LastReply=FPlatformTime::Seconds();Link->LastPeerReply280=Link->LastReply;',
         '''Link->LastReply=FPlatformTime::Seconds();Link->LastPeerReply280=Link->LastReply;
    Received420(Data,Link->LastReply);
    if(Passenger420())ClearPeers();'''),
        ('        WatchReported(Body,G,Scene.Transit.Phase);',
         '''        WatchReported(Body,G,Scene.Transit.Phase);
        Report420(Body,G,Now);'''),
        ('void AWayfarerGameRuntime::Interact(){if(!Game', 'void AWayfarerGameRuntime::Interact(){if(WFLane::Guard420()||!Game'),
        ('    if(!Game->ReportOpen)WFField413::Record(this,Command);',
         '''    if(Command==TEXT("stop")&&WFLane::Brake420())return;
    if(WFLane::Guard420()&&!WFData::In(Command,{"pause","resume","close","report","report_close","quit","title"}))return;
    if(!Game->ReportOpen)WFField413::Record(this,Command);'''),
        ('    if(!Game||Game->Blocked()){FixedClock=0;',
         '''    if(Game)WFLane::Axes420(*Game,Manual,Vertical,Lateral,RollKey);
    if(!Game||Game->Blocked()){FixedClock=0;'''),
        ('    UpdateFlightVisuals(Delta);UpdateInterceptor();',
         '    UpdateFlightVisuals(Delta);UpdateInterceptor();WFLane::Scene420(*this,Delta);'))
    change("Gameplay.cpp",
        ('bool QueueHaven280(FWayfarerGameplay&,bool);','bool Guard420();bool Brake420();\nbool QueueHaven280(FWayfarerGameplay&,bool);'),
        ('bool FWayfarerGameplay::RequestTravel280(bool Manual280){',
         'bool FWayfarerGameplay::RequestTravel280(bool Manual280){if(WFLane::Guard420())return false;'),
        ('void FWayfarerGameplay::Stop(){','void FWayfarerGameplay::Stop(){\n    if(WFLane::Brake420())return;'))
    change("Interface225.cpp",
        ('FString PadName278();','bool Passenger420();WFData::Map Cabin420();\nFString PadName278();'),
        ('    return R;\n}\nFString Semantic(','''    if(WFLane::Passenger420()){
        // Instruments show the piloted hull, never the parked ship's manifests.
        const auto V420=WFLane::Cabin420();
        R.Speed=N(V420,"speed");
        R.Heading=FRotator::ClampAxis(-FMath::RadiansToDegrees(N(V420,"angle")));
        R.Mode=B(V420,"steering")?TEXT("副驾操纵"):TEXT("船主操纵");
        R.CurrentPort=S(V420,"berth").IsEmpty()?TEXT("启明港近空"):TEXT("启明港");
        R.Destination=TEXT("同船  ")+S(V420,"ship").Left(6).ToUpper();
        R.Distance.Empty();R.ContractDestination.Empty();R.Eta=-1;
        R.Units=0;R.Capacity=0;R.Free=0;R.BayCount=0;
        for(auto& Bay420:R.Bays)Bay420={};
    }
    return R;
}
FString Semantic('''))
    change("ClientHUD.cpp",
        ('    int QuayVersion(bool);','''    int QuayVersion(bool);
    bool Guard420();bool Passenger420();bool Deck420();bool Busy420();
    int32 Revision420();WFData::Map Cabin420();
    void Order420(const FString&,const FString&);'''),
        ('        if(Bench==EBench::Dock&&WFLane::HasQuay())',
         '''        if(WFLane::HasQuay())Key+=TEXT("|bridge:")+FString::FromInt(WFLane::Revision420());
        if(Bench==EBench::Dock&&WFLane::HasQuay())'''))
    change("Workbench298.inl",
        ('    void Switch298(EBench Next){',
         '''    void Switch298(EBench Next){
        if(WFLane::Guard420()&&Next!=EBench::Helm)return;
        if(WFLane::Deck420()&&Next!=EBench::Helm)WFLane::Order420(TEXT("panel"),FString());'''),
        ('        if(Key==EKeys::C&&BlockSeatCommand())return true;',
         '''        if(WFLane::Guard420()&&(Key==EKeys::C||Key==EKeys::Enter||Key==EKeys::H))return true;
        if(Key==EKeys::C&&BlockSeatCommand())return true;'''),
        ('    void DrawWorkbench(){',unit('seat_deck420.inl')+'''    void DrawWorkbench(){
        if(WFLane::Guard420()){Bench=EBench::Helm;ExtraServices=false;}'''),
        ('        Page->AddSlot()[OnSheet(Frame)];\n        auto Tabs=SNew(SHorizontalBox);',
         '''        Page->AddSlot()[OnSheet(Frame)];
        if(Bench==EBench::Helm&&!ExtraServices&&(WFLane::Guard420()||!NavigationOpen580())&&BridgeOverlay420(Frame))return;
        auto Tabs=SNew(SHorizontalBox);'''))


def refine421(change):
    change("GameRuntime.cpp",
        ("    Set(Body,\"helmSeat\",F);","    if(B(T.View,\"captain\")||T.Op==TEXT(\"accept\")){\n        // Only visible gauges. Leave visitor inventory, reserves, tasks and saves alone.\n        double Bays421[10]={};\n        const auto E421=M(Disk,\"economy\");\n        for(int32 J421=0;J421<FMath::Min(5,G.Cargo.Visible.Num());++J421){\n            const bool Fitted421=G.Cargo.UsesCustomRig()||(J421!=2&&J421!=4)||\n                WFEconomy::Level(E421,TEXT(\"hold\"))>=(J421==2?1:2);\n            if(Fitted421){\n                Bays421[2*J421]=G.Cargo.BayUnitsOnBoard(J421);\n                Bays421[2*J421+1]=G.Cargo.SlotCapacity(J421);\n            }\n        }\n        Set(F,\"gauge\",Array({Bays421[0],Bays421[1],Bays421[2],Bays421[3],Bays421[4],Bays421[5],Bays421[6],Bays421[7],Bays421[8],Bays421[9]}));\n    }\n    Set(Body,\"helmSeat\",F);"),
        ("if(Op==TEXT(\"give\")&&(G.Flight.State.Dock.Len()","if(Op==TEXT(\"give\")&&(!Owner->VesselStowed()||G.Flight.State.Dock.Len()"),
        ("}Stations->SetFlightPose(Game->NavigationPosition(),Game->NavigationRotation());Stations->UpdateFlightSpace(*Game);Stations->DockedPort=Game->Flight.State.Dock;\n        const auto& HelmMotion=Game->Flight;","}const bool Visiting421=WFLane::Passenger420();\n    const FString Dock421=Visiting421?WFData::S(WFLane::Cabin420(),\"berth\"):Game->Flight.State.Dock;\n    if(Visiting421)WFLane::Scene420(*this,Delta);\n    else Stations->SetFlightPose(Game->NavigationPosition(),Game->NavigationRotation());\n    Stations->UpdateFlightSpace(*Game);Stations->DockedPort=Dock421;\n        const auto& HelmMotion=Game->Flight;"),
        ("Stations->Advance(Delta,Game->Flight.State.Dock,&Feet","Stations->Advance(Delta,Dock421,&Feet"),
        ("UpdateInterceptor();WFLane::Scene420(*this,Delta);","UpdateInterceptor();"),
        ("        const FVector Offset=Self.UnrotateVector(ToUE(Frame->Frame,P.Filtered-Scene.ShipSystemMetres)*100.);","        const FVector Offset=Self.UnrotateVector(ToUE(Frame->Frame,P.Filtered-Scene.ShipSystemMetres)*100.);\n        // Separate instances share the launch origin until clear of the private sill.\n        if(!Link->Sector&&Frame->Id==TEXT(\"haven\")&&P.Frame==Frame->Id&&\n           G.NavigationPosition().SizeSquared()<3400.*3400.&&Offset.SizeSquared()<2600.*2600.){\n            P.Actor->SetActorHiddenInGame(true);continue;\n        }"))
    change("ClientHUD.cpp",
        ("        if(WFLane::HasQuay())Key+=TEXT(\"|bridge:\")+FString::FromInt(WFLane::Revision420());","        if(WFLane::HasQuay())Key+=TEXT(\"|bridge:\")+FString::FromInt(WFLane::Revision420());\n        if(WFLane::Deck420()&&Runtime->VesselStowed())Key+=TEXT(\"|clear421\");"))
    change("Interface225.cpp",
        ("        R.Speed=N(V420,\"speed\");","        R.Speed=N(V420,\"speed\");\n        R.Docked=!S(V420,\"berth\").IsEmpty();R.Unbooked=false;\n        R.ModeId=R.Docked?TEXT(\"docked\"):TEXT(\"manual\");R.DynamicVisible=true;\n        R.Auto=false;R.Guide.Valid=false;R.PortSignal287.Empty();R.Departure287.Empty();\n        R.Segment.Empty();R.FreightStrip=false;R.PadReadout.Empty();R.Next.Empty();\n        R.Ramp=R.Docked?TEXT(\"已停靠\"):TEXT(\"收拢\");\n        const auto Q421=A(V420,\"q\");\n        if(Q421.Num()==4){\n            const FQuat Att421(Q421[0]->AsNumber(),Q421[1]->AsNumber(),Q421[2]->AsNumber(),Q421[3]->AsNumber());\n            R.Pitch=Att421.Rotator().Pitch;\n            R.Bank=FMath::Atan2(Att421.GetRightVector().Z,Att421.GetUpVector().Z);\n        }"),
        ("        for(auto& Bay420:R.Bays)Bay420={};","        for(auto& Bay420:R.Bays)Bay420={};\n        R.Remaining=0;R.OnTruck=0;\n        const auto Meter421=A(V420,\"gauge\");\n        if(Meter421.Num()==10){\n            bool Valid421=true;\n            for(const auto& Count421:Meter421)if(!Integer(Count421)||Count421->AsNumber()<0.||\n                Count421->AsNumber()>128.)Valid421=false;\n            if(Valid421)for(int J421=0;J421<5;++J421)\n                if(Meter421[2*J421]->AsNumber()>Meter421[2*J421+1]->AsNumber())Valid421=false;\n            if(Valid421){\n                R.BayCount=5;\n                for(int J421=0;J421<R.BayCount;++J421){\n                    auto& Slot421=R.Bays[J421];\n                    Slot421.Capacity=int(Meter421[2*J421+1]->AsNumber());\n                    Slot421.Units=int(Meter421[2*J421]->AsNumber());\n                    Slot421.Installed=Slot421.Capacity>0;\n                    R.Units+=Slot421.Units;R.Capacity+=Slot421.Capacity;\n                }\n                R.Free=R.Capacity-R.Units;\n            }\n        }"))
    change("Workbench298.inl",
        ("            else if(G.Flight.State.Dock.IsEmpty()&&!G.Flight.Docking)Button420(TEXT(\"give\"),TEXT(\"交给副驾\"),true);","            else if(G.Flight.State.Dock.IsEmpty()&&!G.Flight.Docking){\n                if(Runtime->VesselStowed())Button420(TEXT(\"give\"),TEXT(\"交给副驾\"),true);\n                else Kicker(Rows,TEXT(\"舷梯收拢后可交舵\"),Gold);\n            }"),
        ("        Topic(Rows,State420.IsEmpty()?TEXT(\"查找搭档…\"):State420==TEXT(\"unsupported\")?TEXT(\"此联营未开放副驾\"):\n            !Here420?TEXT(\"回启明港再搭班\"):TEXT(\"请先完成当前作业或交班\"),23);","        const TCHAR* Why421=TEXT(\"等待货栈确认\");\n        if(State420.IsEmpty())Why421=TEXT(\"查找搭档…\");\n        else if(State420==TEXT(\"unsupported\"))Why421=TEXT(\"这次联营未开放副驾\");\n        else if(!Here420)Why421=TEXT(\"回启明港再搭班\");\n        else if(G.Cargo.Busy())Why421=G.Cargo.PendingUnits()<=0?TEXT(\"搬运车归位后可搭班\"):TEXT(\"装卸结束后可搭班\");\n        else if(G.Session.WaitingForWarehouse())Why421=TEXT(\"等待港口确认入库\");\n        else if(Has(M(M(WFLane::QuayBoard(),\"crew\"),\"active\"),\"number\"))Why421=TEXT(\"请先交还货管席\");\n        else if(G.Session.ReadOnly||G.Flight.SaveFailed||G.ExitSaveFailed)Why421=TEXT(\"保存成功后可搭班\");\n        Topic(Rows,Why421,23);"))


def fresh_input422(change):
    change("GameRuntime.cpp",
        ("        bool Panel=false,Sent=false,Posted=false,Reset=false,Armed=false,Pose=false,Remote=false;","        bool Panel=false,Sent=false,Posted=false,Reset=false,Armed=false,Pose=false,Remote=false;\n        bool AfterInput422=false;"),
        ("void Tick(AWayfarerGameRuntime& R,float Delta) {\n    if(!Enabled()||IsEngineExitRequested()","static void Pulse422(AWayfarerGameRuntime& R,float Delta) {\n    if(!Enabled()||IsEngineExitRequested()"),
        ("// Observer reads the same visible actor that the normal camera renders.","// A low-frame-rate passenger must send a current sample, never reuse the\n// preceding frame or expand the dead-man interval. Owners keep their tick.\nvoid Tick(AWayfarerGameRuntime& R,float Delta){\n    if(Passenger420()&&Owner.Get()==&R){\n        Link->Seat420.AfterInput422=true;\n        return;\n    }\n    Pulse422(R,Delta);\n}\nstatic void AfterInput422(AWayfarerGameRuntime& R,float Delta){\n    if(!Link||!Link->Seat420.AfterInput422||Owner.Get()!=&R)return;\n    Link->Seat420.AfterInput422=false;\n    Pulse422(R,Delta);\n}\n// Observer reads the same visible actor that the normal camera renders."),
        ("    if(Game)WFLane::Axes420(*Game,Manual,Vertical,Lateral,RollKey);","    if(Game)WFLane::Axes420(*Game,Manual,Vertical,Lateral,RollKey);\n    WFLane::AfterInput422(*this,Delta);"))


def view423(change):
    change("GameRuntime.cpp",
        ("    R.Stations->SetFlightPose(T.Eye,T.Look);\n}","    R.Stations->SetFlightPose(T.Eye,T.Look);\n}\n\n// One reference for station, lane markers, solar direction and sky. The\n// passenger's own navigation frame (and all outgoing pose data) stays docked.\nbool SharedLens423(const AWayfarerGameRuntime& Client,FVector& Eye,FQuat& Facing,double& Speed){\n    if(!Passenger420()||Owner.Get()!=&Client||!Link->Seat420.Pose)return false;\n    const auto& T=Link->Seat420;\n    Eye=T.Eye;Facing=T.Look.GetNormalized();Speed=N(T.View,\"speed\");\n    return true;\n}"))
    change("FlightSpace.cpp",
        ("WFFlightSpace::FSnapshot WFFlightSpace::Read(const FWayfarerGameplay& G)","namespace WFFlightSpace { FSnapshot View423(const FWayfarerGameplay&,const FVector*,const FQuat*,double); }\nWFFlightSpace::FSnapshot WFFlightSpace::Read(const FWayfarerGameplay& G)\n{\n    return View423(G,nullptr,nullptr,0.);\n}\nWFFlightSpace::FSnapshot WFFlightSpace::View423(const FWayfarerGameplay& G,const FVector* Eye423,const FQuat* Facing423,double Speed423)"),
        ("        Attitude=G.Flight.PresentationRotation();","        Attitude=G.Flight.PresentationRotation();\n        if(Eye423&&Facing423&&R.FrameId==TEXT(\"haven\")){\n            // The very same centimetre to port-frame conversion as NavigationPosition, in reverse.\n            const FVector3d Position423(Eye423->Y*.01,Eye423->Z*.01,-Eye423->X*.01);\n            R.ShipSystemMetres=Frame->Frame.ToSystem(Position423-FVector3d(FWayfarerFlight::Port(R.FrameId)));\n            R.MotionSpeedMps=Speed423;\n            Attitude=*Facing423;\n        }"))
    change("FlightVisuals.cpp",
        ("void AWayfarerFlightVisuals::Update(AWayfarerGameRuntime& R,float Delta)","namespace WFFlightSpace { FSnapshot View423(const FWayfarerGameplay&,const FVector*,const FQuat*,double); }\nnamespace WFLane { bool SharedLens423(const AWayfarerGameRuntime&,FVector&,FQuat&,double&); }\nvoid AWayfarerFlightVisuals::Update(AWayfarerGameRuntime& R,float Delta)"),
        ("    if(!Ready||!R.Game||!R.Stations)return;const auto& S0=R.Stations->FlightSpace();Context=S0.LocalContext;","    if(!Ready||!R.Game||!R.Stations)return;\n    FQuat Facing423=R.Game->NavigationRotation();\n    FVector Hull423=FVector::ZeroVector;double Speed423=0.;\n    const bool AtHost423=WFLane::SharedLens423(R,Hull423,Facing423,Speed423);\n    WFFlightSpace::FSnapshot Other423;\n    if(AtHost423)Other423=WFFlightSpace::View423(*R.Game,&Hull423,&Facing423,Speed423);\n    const auto& S0=AtHost423?Other423:R.Stations->FlightSpace();Context=S0.LocalContext;"),
        ("WFWorldReference::Read(S0,R.Game->NavigationRotation(),","WFWorldReference::Read(S0,Facing423,"),
        ("AlignSun(S0,R.Game->NavigationRotation(),","AlignSun(S0,Facing423,"),
        ("WorldReference->UpdateScene(WFFlightSpace::Read(*R.Game),R.Game->NavigationRotation(),","WorldReference->UpdateScene(AtHost423?Other423:WFFlightSpace::Read(*R.Game),Facing423,"),
        ("const FQuat PortOrientation=R.Game->NavigationRotation().Inverse();","const FQuat PortOrientation=Facing423.Inverse();"),
        ("PlaceBuoys(S0,R.Game->NavigationRotation().Inverse(),","PlaceBuoys(S0,Facing423.Inverse(),"))
