"""ZG-DESK-104: one velocity for whoever flies, and a berth permit that is asked for separately.

install(change,read,unit) follows the other steps of install.py. Every anchor must occur exactly once.
Seven .cpp files change. No header, so the binary-only build can take it."""


def between(text,start,end):
    """The block from start up to end. Both must be unique, otherwise the version has moved on."""
    if text.count(start)!=1:raise ValueError('handover104 start: '+start[:60])
    a=text.index(start)
    b=text.find(end,a)
    if b<0:raise ValueError('handover104 end: '+end[:60])
    return text[a:b]


def flight(change,read,unit):
    cpp=read('WayfarerFlight.cpp')
    legs=between(cpp,'    auto Next=WFSurface::Step(Surfaces[LandingPort],Berth,','// One fixed flight step in ship coordinates.')
    if len(legs)>7200 or not legs.endswith('    return true;\n}\n'):raise ValueError('handover104 surface legs')
    change('Flight.cpp',
        # Final sweep, including X/C inertia and a missing first server reply.
        ('    if(Place->Surface||WFCatalog::IsOuter(Place->Id))return true;',"""    if(Place->Surface||WFCatalog::IsOuter(Place->Id))return true;
    if(Destination==TEXT("haven")&&State.SceneContext==Destination&&FMath::Abs(Q.Z)<=WFHandover104::Sill&&
       FMath::Abs(Q.X)<=34.f&&FMath::Abs(Q.Y)<=36.f&&FMath::Abs(State.Position.Z-Place->Position.Z)>=WFHandover104::Sill){
        FString Permit;
        if(WFLane::Permit104(Permit)!=2)return false;
    }"""),
        ('#include <limits>\n','#include <limits>\n#include "WayfarerInterstellar.h"\nnamespace WFLane {int32 Permit104(FString&);int32 Queue104();bool Reserved104();bool Renew369();bool Lapsed104();bool HomeRow104(FVector3f&);bool ShelfRow104(FVector3f&);bool OwnPad104(float&);}\n'+unit('helm104.inl')),
        # A half turn and another half turn used to end at 360 degrees, which the long route refuses.
        ('float MoveAngle(float Value,float Goal,float Step){return Value+FMath::Clamp(AngleDelta(Value,Goal),-Step,Step);}',
         'float MoveAngle(float Value,float Goal,float Step){return AngleDelta(0.f,Value+FMath::Clamp(AngleDelta(Value,Goal),-Step,Step));}'),
        ('bool FWayfarerFlight::TickSurface(float Delta,bool BoardingStowed)\n{',unit('handover104.inl')+'\nbool FWayfarerFlight::TickSurface(float Delta,bool BoardingStowed)\n{\n    auto Helm104=HELM104((*this));'),
        # C: the arrival keeps its own row wherever the pilot has left the ship.
        ('        auto Offset=State.Position-Port(Destination);\n','        auto Offset=State.Position-Port(Destination);\n        FVector3f Filed104;\n'),
        ('Destination==TEXT("mine_surface")&&WFLane::OnShelf273(Offset))))Leg=','Destination==TEXT("mine_surface")&&WFLane::ShelfRow104(Filed104))))Leg='),
        ('    Cruise=true;ManualThrottle=0;SaveFailed=false;StopReason.Empty();','    auto Helm104=HELM104((*this));\n    Helm104.Course104(Helm104.Velocity104()+Helm104.Drift104);Helm104.Drift104=FVector3f::ZeroVector;Helm104.Yield104=false;\n    Cruise=true;ManualThrottle=0;SaveFailed=false;StopReason.Empty();'),
        ('Notice=TEXT("正在航行，到站自动停靠。");return true;',
         'Notice=TEXT("正在航行，到站自动停靠。");\n    if(Leg==TEXT("arrive")&&Helm104.Indoors104()){Cruise=false;Docking=true;Notice=TEXT("已抵达，正在自动对位。");}\n    return true;'),
        # X: brake with the drive in every phase. Only what one frame takes off is dropped at once.
        ('if(!SurfacePhase.IsEmpty())Speed=0;Notice=TEXT("制动中。");','Keys104(*this).Yield104=false;if(Speed<=.4f)Speed=0;Notice=TEXT("制动中。");'),
        ('    FVector3f Berth=Port(LandingPort);\n    if(LandingPort==TEXT("mine_surface")){\n','''    FVector3f Berth=Port(LandingPort),Row104=FVector3f::ZeroVector;
    const bool Filed104=Arriving&&LandingPort==TEXT("mine_surface")&&WFLane::ShelfRow104(Row104);
    if(LandingPort==TEXT("mine_surface")){
        float Pad104=0.f,Off104=0.f;
        if(Departing&&WFLane::OwnPad104(Pad104)&&Helm104.Column104(Pad104,WFLane::BerthOffset(false,Off104),Delta))return true;
'''),
        ('''            Speed=0;
            SurfacePhase=WFLane::PrivateRoomOffline()?TEXT("radio_hold"):TEXT("slot_hold");
''','''            const FVector3f Here104=State.Position-Berth;
            if(Filed104&&!WFLane::PrivateRoomOffline()&&(Here104-Row104).SizeSquared()>.25f){
                // No berth yet. Wait at our own point, not wherever the pilot has left the ship.
                Helm104.Regain104(Row104,WFHandover104::OnRow(Here104,Row104),0.f,Delta);return true;
            }
            Helm104.Hold104(Delta);
            SurfacePhase=WFLane::PrivateRoomOffline()?TEXT("radio_hold"):TEXT("slot_hold");
'''),
        (legs,unit('surface104.inl')),
        ('    MainDriveOrder=0;\n    if(State.StellarTransfer||State.InterstellarTransfer)return;','''    MainDriveOrder=0;
    auto Helm104=HELM104((*this));
    const bool Stop104=Helm104.Halt104;Helm104.Halt104=false;
    const FVector3f Drifted104=Helm104.Drift104;Helm104.Drift104=FVector3f::ZeroVector;
    if(State.StellarTransfer||State.InterstellarTransfer)return;'''),
        # A key: the same velocity goes on, throttle at what of it points ahead.
        ('RollKey!=0)){Cruise=false;Docking=false;SurfacePhase.Empty();}\n','''RollKey!=0)){
        if(Cruise||Docking){ManualThrottle=FMath::Clamp(FVector3f::DotProduct(Helm104.Velocity104(),Forward()),0.f,PropulsionLimit);Helm104.Ease104=0.f;}
        Cruise=false;Docking=false;SurfacePhase.Empty();Helm104.Yield104=false;Helm104.Over104=0;
    }
    // The route ahead begins at rest.
    if(Stop104&&Cruise&&BoardingStowed){Helm104.Hold104(Delta);Helm104.Beat104(Delta);return;}
'''),
        ('''        const int32 entry=WFLane::Entry281(P,label);
        if(entry==-2){
            Speed=ManualThrottle=0;Cruise=Docking=false;Notice=label;return;
        }
''','''        const int32 entry=Helm104.Lane104(P,label,BoardingStowed,Delta);
        if(entry<0){Helm104.Beat104(Delta);return;}
'''),
        ('''            Speed=ManualThrottle=0;DockMotionDirection=FVector3f::ZeroVector;
            if(face){
                auto next=State;
                next.Yaw=MoveAngle(State.Yaw,UE_PI,Delta*.65f);
                if(!SurfaceHullClearance||SurfaceHullClearance(State,next))State=next;
                else { Cruise=false;StopReason=TEXT("collision_local");Notice=TEXT("转向受阻");return; }
''','''            if(!BoardingStowed){Speed=ManualThrottle=0;DockMotionDirection=FVector3f::ZeroVector;}
            else if(!face)Helm104.Hold104(Delta);
            if(face){
                Helm104.Face104(UE_PI,Delta);
                if(!Cruise){Notice=TEXT("转向受阻");return;}
'''),
        ('Speed=ManualThrottle=0;DockMotionDirection=FVector3f::ZeroVector;Notice=TEXT("等候前船入港");return;','Helm104.Hold104(Delta);Notice=TEXT("等候前船入港");return;'),
        ('            const auto step=WFPadMotion::segment(Length,Speed,cap,cross?4.8f:4.25f,Delta);\n','''            if(!Helm104.Begin104(D/Length,Length,cap,cross?4.8f:4.25f,UE_PI,Delta)){Helm104.Beat104(Delta);return;}
            const auto step=WFPadMotion::segment(Length,Speed,cap,cross?4.8f:4.25f,Delta);
'''),
        ('''        float NextSpeed=Speed;
        const bool FinalDock=!AlignOutside && Length<=91.f &&
    (Destination==TEXT("haven")||Destination==TEXT("meadow")||Destination==TEXT("relay"));
''','''        const bool FinalDock=!AlignOutside && Length<=91.f &&
    (Destination==TEXT("haven")||Destination==TEXT("meadow")||Destination==TEXT("relay"));
        // Never dock askew after a turn by hand inside the hangar.
        if(!AlignOutside&&Length<2.f&&FMath::Max3(FMath::Abs(AngleDelta(State.Yaw,0)),FMath::Abs(State.Pitch),FMath::Abs(State.Roll))>.01f){Helm104.Face104(0.f,Delta);Helm104.Beat104(Delta);return;}
        if(Length>0.f&&!Helm104.Begin104(Offset/Length,Length,FinalDock?17.5f:24.f,FinalDock?5.75f:8.f,State.Yaw,Delta,FinalDock)){Helm104.Beat104(Delta);return;}
        float NextSpeed=Speed;
'''),
        # Beside the outer marker the bow was already limited to this rate, in the hall it was not. Pitch as on every other leg.
        ('Candidate.Pitch=Move(State.Pitch,0,Delta);','Candidate.Pitch=Move(State.Pitch,0.f,Delta*.45f);'),
        ('Candidate.Yaw+=AlignOutside?FMath::Clamp(EaseStep,-MaxAlignStep,MaxAlignStep):EaseStep;','Candidate.Yaw+=FMath::Clamp(EaseStep,-MaxAlignStep,MaxAlignStep);'),
        # A weak drive follows the route more slowly. Meet it at that pace.
        ('if(Cruise && ExpressPilot && Leg==TEXT("depart"))Throttle=FMath::Min(Throttle,120.f/4.5f);',
         'if(Cruise && ExpressPilot && Leg==TEXT("depart"))Throttle=FMath::Min(Throttle,120.f/4.5f*PropulsionLimit/180.f);'),
        ('        const auto Before=State;\n        const bool Assisted=','        if(Cruise&&Helm104.Recover104(Delta)){Helm104.Beat104(Delta);return;}\n        const auto Before=State;\n        const bool Assisted='),
        ('        const auto Proposed=State.Position+AdvanceLocalDrive(Throttle,Delta)+Delta*Translation+Arc;\n','''        const bool Hand104=!Cruise&&!Docking;
        // The key that takes the helm pushes no harder than the drive. After that it answers as always.
        if(Hand104&&Helm104.Ease104<24.f){Helm104.Ease104+=WFHandover104::Drive*Delta;Translation=Translation.GetClampedToMaxSize(Helm104.Ease104);}
        FVector3f Step104=AdvanceLocalDrive(Throttle,Delta)+Delta*Translation+Arc;
        if(Hand104)Step104=Helm104.Doorstep104(PriorVelocity+Drifted104,Step104,Delta);
        const auto Proposed=State.Position+Step104;
'''),
        ('{State=Candidate;ManeuverOrder=Order+ArcJets;if(!State.Position.Equals(Before.Position,.0001f))StopReason.Empty();}else {',
         '{State=Candidate;ManeuverOrder=Order+ArcJets;if(Hand104)Helm104.Drift104=Helm104.Waits104?FVector3f(Translation.X,Translation.Y,0.f):Translation;if(!State.Position.Equals(Before.Position,.0001f))StopReason.Empty();}else {'))


def lane(change,read,unit):
    cpp=read('WayfarerGameRuntime.cpp')
    entry=between(cpp,'int32 Entry281(FVector3f P,FString& Label){','// File distinct arrival points on both directions')
    tail=between(entry,'    if(!FreshQuay()||FPlatformTime::Seconds()>Link->HomeValid281){\n        Label=TEXT("进港 · 等待重连");return 0;','\n}\n')
    change('GameRuntime.cpp',
        ('    double HomeSent281=-10.,HomeValid281=-10.;\n','    double HomeSent281=-10.,HomeValid281=-10.,Final104=-30.,Held104=-30.;\n'),
        ('        Link->HomeValid281=Link->HomeSent281+1.6;\n','        Link->HomeValid281=Link->HomeSent281+1.6;\n        const auto Phase104=S(Link->Home281,"phase");\n        Link->Final104=Phase104==TEXT("final")?Link->HomeSent281:-30.;\n        Link->Held104=Phase104==TEXT("joining")?Link->HomeSent281:Link->Final104;\n'),
        ('int32 Entry281(FVector3f,FString&);\nstatic bool Pass300(','int32 Permit104(FString&);bool FiledHome281();\nstatic bool Pass300('),
        # The lamps over the door show the permit, not who is flying.
        ('F.Destination!=TEXT("haven")||!(F.Cruise||F.Docking))return false;','F.Destination!=TEXT("haven"))return false;'),
        ('        return Entry281(F.State.Position-FWayfarerFlight::Port(TEXT("haven")),Label)==2;\n','        return FiledHome281()&&Permit104(Label)==2;\n'),
        (tail,'    return Permit104(Label);'),
        ('// File distinct arrival points on both directions','int32 ArrivalFix273(const FString&,const FString&);bool District273();\n'+unit('rightofway104.inl')+'\n// File distinct arrival points on both directions'))


def route(change,read,unit):
    change('Gameplay.cpp',
        ('#include "WayfarerCatalog.h"\nusing namespace WFData;\n','''#include "WayfarerCatalog.h"
#include "WayfarerSmoothFlight.h"
#include "Math/RotationMatrix.h"
using namespace WFData;
namespace WFLane {bool Unheard104();}
'''+unit('helm104.inl')+unit('carry104.inl')),
        # A game just loaded has no keys held.
        ('    PresentationSessionAdmitted=Session.IsValid();if(!PresentationSessionAdmitted)return;','    Keys104(Flight)=FKeys104();\n    PresentationSessionAdmitted=Session.IsValid();if(!PresentationSessionAdmitted)return;'),
        # Past the gate of a jump C used to answer with a request to fly back. The local pilot can do that.
        ('Local.Y>=120)){\n        if(!Flight.CanTravel||!Aboard()||Cargo.Busy())return false;\n        if(CrossSystemRoute())return BeginInterstellar();\n',
         'Local.Y>=120)&&!CrossSystemRoute()){\n        if(!Flight.CanTravel||!Aboard()||Cargo.Busy())return false;\n'),
        ('        if(!Session.BeginStellarTransfer(Flight.State,Flight.OriginPort,true,Flight.Speed)||!Session.SetStellarRunning(true))return StellarFailure();\n',
         '        if(!Follow104(*this,HELM104(Flight),StellarPreview,HasStellarPreview,StellarPending,true))return StellarFailure();\n'),
        ('        Flight.State=FWayfarerSession::FlightFrom(Session.Data());Flight.Cruise=true;Flight.Speed=0;Flight.SaveFailed=false;return true;\n',
         '        Flight.Cruise=true;Flight.SaveFailed=false;return true;\n'),
        ('        Flight.Speed=0;Flight.Notice=TEXT("确认进港航路");return;\n','        if(BoardingStowed)HELM104(Flight).Hold104(Delta);else Flight.Speed=0;\n        Flight.Notice=TEXT("确认进港航路");return;\n'),
        # Every route now takes its time to stop.
        ('Message=I(Flight.State.StellarTransfer,"rules")==3?TEXT("正在减速，冷链继续运行；按 C 返回航路。"):TEXT("已制动，冷链继续运行；按 C 继续航程。");return;',
         'Message=TEXT("正在减速，冷链继续运行；按 C 返回航路。");return;'),
        # Just loaded near the station: nobody goes in before the port has answered.
        ('        Flight.Speed=0;Flight.Notice=WFLane::HomeHold283();return;\n    }\n','''        if(BoardingStowed)HELM104(Flight).Hold104(Delta);else Flight.Speed=0;
        Flight.Notice=WFLane::HomeHold283();return;
    }
    if((Flight.Cruise||Flight.Docking)&&Flight.State.Dock.IsEmpty()&&Flight.Destination==TEXT("haven")&&Flight.State.SceneContext==Flight.Destination&&
       Manual.IsNearlyZero()&&Vertical==0.f&&Lateral==0.f&&RollKey==0.f&&WFLane::Unheard104()&&
       !HELM104(Flight).Enters104(Flight.State.Position-FWayfarerFlight::Port(Flight.Destination))){
        if(BoardingStowed)HELM104(Flight).Hold104(Delta);else Flight.Speed=0;
        Flight.Notice=WFLane::HomeHold283();FlightNotice();return;
    }
'''),
        ('    if(!Flight.State.SceneContext.IsEmpty()&&Flight.State.SceneContext==Flight.OriginPort&&(RapidExit||(Flight.Cruise&&Flight.Leg==TEXT("transit"))||ManualExit)){\n        if(CrossSystemRoute()){BeginInterstellar();FlightNotice();return;}\n','''    // Too fast to stop before the end of the gate: take the route from out there, as after a flight by hand.
    const bool Past104=Flight.Cruise&&Flight.Leg==TEXT("depart")&&!RapidExit&&Local.Size()>=350&&
        (!WFCatalog::IsSurface(Flight.OriginPort)||Local.Y>=120)&&!CrossSystemRoute();
    if(!Flight.State.SceneContext.IsEmpty()&&Flight.State.SceneContext==Flight.OriginPort&&(RapidExit||(Flight.Cruise&&Flight.Leg==TEXT("transit"))||ManualExit||Past104)){
        // A pilot who may not leave yet loses the way out, not the helm.
        const bool Away104=!Flight.Cruise&&FVector3f::DotProduct(Local,Flight.Forward())>0.f;
        if(CrossSystemRoute()&&ManualExit){if(Away104)Flight.ManualThrottle=0;Message=TEXT("请返回跃迁入口。");return;}
        // Routes begin at rest, those between the stations at their own pace, a weak drive at less.
        const float Pace104=120.f/4.5f*Flight.PropulsionLimit/180.f;
        const bool Rolls104=RapidExit&&Flight.ExpressPilot&&S(M(M(Session.Data(),"voyage"),"interception"),"phase")!=TEXT("armed");
        if(Flight.Cruise&&!Past104&&Flight.Speed>.01f&&!(Rolls104&&FMath::Abs(Flight.Speed-Pace104)<.01f)){
            if(!Rolls104||Flight.Speed>Pace104||Local.Z<-250.f)Keys104(Flight).Halt104=true;
            FlightNotice();return;
        }
        if(CrossSystemRoute()){BeginInterstellar();FlightNotice();return;}
'''),
        ('            Flight.Speed=0;Message=WFLane::HomeHold283();return;\n','            if(Flight.Cruise)Keys104(Flight).Halt104=true;else if(Away104)Flight.ManualThrottle=0;\n            Message=WFLane::HomeHold283();return;\n'),
        ('        if(!Session.BeginStellarTransfer(Flight.State,Flight.OriginPort,ManualExit,Flight.Speed)){StellarFailure();return;}\n        Flight.State=FWayfarerSession::FlightFrom(Session.Data());if(!RapidExit||!Flight.ExpressPilot)Flight.Speed=0;Flight.SuspendManual();\n',
         '''        if(ManualExit||Past104){
            if(!Follow104(*this,HELM104(Flight),StellarPreview,HasStellarPreview,StellarPending,Past104)){StellarFailure();return;}
        }else{
            // The session knows the rolling start by the pace of a sound drive.
            if(!Session.BeginStellarTransfer(Flight.State,Flight.OriginPort,false,Flight.Speed>.01f?120.f/4.5f:Flight.Speed)){StellarFailure();return;}
            Flight.State=FWayfarerSession::FlightFrom(Session.Data());if(!RapidExit||!Flight.ExpressPilot)Flight.Speed=0;
            Flight.DockMotionDirection=Keys104(Flight).Drift104=FVector3f::ZeroVector;
        }
        Flight.SuspendManual();
'''))
    change('GameplayStellar.cpp',('#include "WayfarerColdChain.h"\nusing namespace WFData;\n','#include "WayfarerColdChain.h"\nusing namespace WFData;\nnamespace WFLane {int32 Permit104(FString&);}\n'+unit('helm104.inl')+unit('arrive104.inl')),
        # A record that could not be written leaves the ship at rest where it was last confirmed.
        ('    Flight.SaveFailed=true;Flight.Cruise=Flight.Docking=false;Flight.Speed=0;\n    Message=Flight.Notice=TEXT("航程保存未成功','    Flight.SaveFailed=true;Flight.Cruise=Flight.Docking=false;Flight.Speed=0;Keys104(Flight).Way104=3;Keys104(Flight).Pace104=Keys104(Flight).Lift104=0.;\n    Message=Flight.Notice=TEXT("航程保存未成功'),
        ('    auto Preview=WFTransit::Pilot(P,From,Delta,AutoEvade?','''    auto& Keys=Keys104(Flight);
    const bool Old104=!P.Smooth&&!Evading&&!Waiting,Mine104=Old104&&(!From.Running||((External||Seated)&&(!Manual.IsNearlyZero()||Vertical!=0.f)));
    if(!Old104)Keys.Way104=0;
    const int32 Was104=Keys.Way104;
    auto Preview=Old104?Wind104(Keys,P,From,Delta,Manual,External||Seated,Flight.PropulsionLimit,Vertical):WFTransit::Pilot(P,From,Delta,AutoEvade?'''),
        ('    if(Preview.Valid&&StellarClearance&&!StellarClearance(P,From,Preview.State)){\n        Preview.State=From;','    if(Preview.Valid&&(Shut104(P,From,Preview.State)||(StellarClearance&&!StellarClearance(P,From,Preview.State)))){\n        Keys.Way104=0;Preview.State=From;'),
        ('Flight.Speed=Preview.State.Speed;if(Preview.Blocked)Message=','Flight.Speed=Keys.Way104>1?Keys.Pace104:Preview.State.Speed;if(Preview.Blocked)Message='),
        ('    if(Interrupted)Message=P.Smooth?TEXT(','    if(Was104==1&&Keys.Way104==0&&Mine104&&!Preview.Blocked)Message=TEXT("已交回手动驾驶");\n    if(Interrupted)Message=P.Smooth||Keys.Way104?TEXT('),
        ('        Flight.Cruise=false;Flight.Docking=false;Flight.Speed=0;\n','        Flight.Cruise=false;Flight.Docking=false;Flight.Speed=0;Flight.DockMotionDirection=Keys104(Flight).Drift104=FVector3f::ZeroVector;\n'),
        ('    if(Phase==TEXT("braking"))return TEXT("减速退出");\n','    const auto& Keys=Keys104(Flight);\n    if(Phase==TEXT("braking")||(Keys.Way104&&!S0.Running&&S0.Speed<Keys.Pace104))return TEXT("减速退出");\n'),
        ('        // Retain one-key navigation: original approach/landing owns arrival.\n','        if(Mine104){Message=TEXT("已交回手动驾驶");return;} // Taken over in the last seconds of an old route.\n        // Retain one-key navigation: original approach/landing owns arrival.\n'),
        ('            Flight.Speed=FMath::Min(32.f,Flight.PropulsionLimit);\n','            Flight.Speed=32.f*Flight.PropulsionLimit/180.f; // The speed the route really ends with.\n'),
        ('''        if(!Flight.StartNavigation(true,false,SingleArrival?Session.Data():WFData::Map{}))StellarFailure();
        else Message=Flight.Notice;
''','''        if(!Flight.StartNavigation(true,false,SingleArrival?Session.Data():WFData::Map{})){StellarFailure();return;}
        Message=Flight.Notice;
        if(Flight.Speed>0.f){
            // The route ends inside a frame. The ship flies on for what is left of it.
            const double Rest104=Delta-(P.Duration()-From.Elapsed)*180./Flight.PropulsionLimit;
            auto On104=Flight.State;On104.Position+=Flight.Forward()*float(Flight.Speed*FMath::Clamp(Rest104,0.,double(Delta)));
            if(HELM104(Flight).Free104(On104))Flight.State=On104;
        }
'''),
        ('    if(SafeManual)Message=TEXT("已交回手动驾驶");\n','    if(SafeManual)Message=TEXT("已交回手动驾驶");\n    if(const int32 There104=Arrive104(*this,HELM104(Flight),P,Preview.State)){if(There104<0)StellarFailure();return;}\n'))
    change('SessionStellar.cpp',('bool FWayfarerSession::FinishStellarTransfer()\n{',unit('session104.inl')+'bool FWayfarerSession::FinishStellarTransfer()\n{'),
        ('    if(!AdoptApproach(D))return false;\n    // Commit first.','    if(!ByHand104(D)&&!AdoptApproach(D))return false;\n    // Commit first.'))
    # A ship that stands at the route's end and takes the route up again: its frame was cut into steps of 1e-16 s and
    # never came to an end, or was refused. This one line is enough against that and may be in the source already.
    cut,kept='        if(Route&&ClockRate>0){\n','        if(Route&&ClockRate>0&&R.Elapsed<P.Duration()){\n'
    alone=() if read('WayfarerSmoothFlight.cpp').count(kept)==1 else ((cut,kept),)
    change('SmoothFlight.cpp',*alone,
        ('    if(!Input.IsNearlyZero()||Vertical!=0)if(C.Mode!=EMode::Manual)RequestMutable(P,R,false);\n','''    if(!Input.IsNearlyZero()||Vertical!=0)if(C.Mode!=EMode::Manual){
        // ZG-DESK-104. At a speed the pilot can fly the helm changes hands at once, with the velocity
        // the ship has. Above it, and in quantum travel, the route brakes first as before.
        if(C.Velocity.Size()<=FMath::Min(Limit,180.)&&WFQuantumNavigation::MaterialPhase(P,R.Elapsed)){C.Mode=EMode::Manual;C.TargetAuto=false;}
        else RequestMutable(P,R,false);
    }
'''),
        ('            const auto Yaw=FQuat4d(C.Up,','''            // Steep motion, or the climb key's own 20 m/s, is not speed along the bow.
            const double Rise=C.Velocity.Dot(C.Up),Key=FMath::Clamp(double(Vertical),-1.,1.)*20.;
            const auto Level=C.Velocity-C.Up*(FMath::Abs(Rise)>.5*C.Velocity.Size()?Rise:FMath::Clamp(Rise,FMath::Min(Key,0.),FMath::Max(Key,0.)));
            const auto Yaw=FQuat4d(C.Up,'''),
        ('const double Speed=FMath::Clamp(C.Velocity.Size()+','const double Speed=FMath::Clamp(Level.Size()+'))
    # After a flight by hand the panel names the same leg as the pilot that C would start.
    change('NavigationGuide.cpp',
        ('#include "WayfarerQuantumNavigation.h"\n','#include "WayfarerQuantumNavigation.h"\nnamespace WFLane {bool FiledHome281();}\n'),
        ('else if(State.SceneContext==Destination&&Distance()<350)GuideLeg=','else if(State.SceneContext==Destination&&(Distance()<350||(Destination==TEXT("haven")&&WFLane::FiledHome281())))GuideLeg='))


def install(change,read,unit):
    flight(change,read,unit)
    lane(change,read,unit)
    route(change,read,unit)


def observe_runtime(game,patch,unit):
    # No observer state, string allocation or per-frame diagnostics in player builds.
    anchor='// File distinct arrival points on both directions'
    game=patch(game,anchor,unit('watch104.inl')+'\n'+anchor)
    return patch(game,'RollKey,!VesselPlayerRoot.IsValid());FixedClock-=.02f;}',
                 'RollKey,!VesselPlayerRoot.IsValid());WFLane::Watch104(*Game);FixedClock-=.02f;}')


def observer(hud,patch):
    """Review build only. assemble.py calls this like keys329.observer; the state request handover104 then returns both records."""
    port='    WFData::Map QuayBoard();'
    hud=patch(hud,port,port+'\n    WFData::Map Handover104();')
    key='if(Op==TEXT("state")&&Arg==TEXT("look302")){'
    return patch(hud,key,'if(Op==TEXT("state")&&Arg==TEXT("handover104"))Packet->SetObjectField(TEXT("handover"),WFLane::Handover104());\n    '+key)
