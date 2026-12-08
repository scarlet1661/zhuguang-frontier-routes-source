"""One-time guarded MAIN439 integration. Not a recurring build step."""
import hashlib,json
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]
SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
E=LAB/'Automation/Evidence/Quantum439'
before=json.loads((E/'before.json').read_text('utf8'))
def edit(name,pairs):
    p=SRC/name;raw=p.read_bytes();text=raw.decode('utf8').replace('\r\n','\n')
    if name not in before:
        backup=E/'source-before'/name;backup.parent.mkdir(parents=True,exist_ok=True)
        assert not backup.exists();backup.write_bytes(raw);before[name]=hashlib.sha256(raw).hexdigest()
    for old,new in pairs:
        assert text.count(old)==1,(name,old[:90],text.count(old));text=text.replace(old,new)
    assert p.read_bytes()==raw;p.write_bytes(text.replace('\n','\r\n').encode('utf8'))
    (E/'before.json').write_bytes((json.dumps(before,indent=2)+'\n').encode('utf8'))

edit('Public/WayfarerQuantumNavigation.h',[
('WAYFARERRUNTIME_API bool SafePoint', '''WAYFARERRUNTIME_API bool InQuantum(const WFTransit::FPlan& P,const WFTransit::FState& S);
struct FMaterialSegment { FVector3d From,To; };
// Clip only canonical quantum motion; all manual/rejoin motion remains solid.
WAYFARERRUNTIME_API TArray<FMaterialSegment> MaterialSegments(const WFTransit::FPlan& P,const WFTransit::FState& From,const WFTransit::FState& To);
WAYFARERRUNTIME_API bool SafePoint''')])
edit('Private/WayfarerQuantumNavigation.cpp',[
('#include "WayfarerFlightPath.h"','#include "WayfarerFlightPath.h"\n#include "WayfarerSmoothFlight.h"'),
('B.Radius+100.+Hull','B.Radius+1006.+Hull'),
('double BrakeSeconds(','''bool InQuantum(const WFTransit::FPlan& P,const WFTransit::FState& S){
    if(!P.RapidQuantum||!P.Smooth||!S.Smooth||MaterialPhase(P,S.Elapsed))return false;
    const auto M=S.Smooth->Mode;
    return M==WFSmoothFlight::EMode::Auto||M==WFSmoothFlight::EMode::Resume||M==WFSmoothFlight::EMode::BrakeRoute;
}
TArray<FMaterialSegment> MaterialSegments(const WFTransit::FPlan& P,const WFTransit::FState& A,const WFTransit::FState& B){
    auto Whole=[&](){return TArray<FMaterialSegment>{{WFTransit::Position(P,A),WFTransit::Position(P,B)}};};
    if(!P.RapidQuantum||!P.Smooth||!A.Smooth||!B.Smooth||B.Elapsed<A.Elapsed||!A.Offset.IsNearlyZero(.001)||!B.Offset.IsNearlyZero(.001))return Whole();
    using WFSmoothFlight::EMode;
    auto OnRoute=[](EMode M){return M==EMode::Auto||M==EMode::Resume||M==EMode::BrakeRoute;};
    if(!OnRoute(A.Smooth->Mode)||!(OnRoute(B.Smooth->Mode)||B.Smooth->Mode==EMode::Finished||(A.Smooth->Mode==EMode::BrakeRoute&&B.Smooth->Mode==EMode::Manual)))return Whole();
    const double Begin=P.EscapeSeconds+P.Route.ChargeSeconds,End=Begin+P.Route.CruiseSeconds;
    TArray<FMaterialSegment> R;
    if(A.Elapsed<Begin)R.Add({A.Smooth->Position,WFFlightPath::Sample(*P.Smooth,FMath::Min(B.Elapsed,Begin)).Position});
    if(B.Elapsed>=End)R.Add({WFFlightPath::Sample(*P.Smooth,FMath::Max(A.Elapsed,End)).Position,B.Smooth->Position});
    if(B.Smooth->Mode==EMode::Manual&&R.IsEmpty())R.Add({B.Smooth->Position,B.Smooth->Position});
    return R;
}
double BrakeSeconds(''')])
edit('Private/WayfarerGameRuntime.cpp',[
('#include "WayfarerSmoothFlight.h"','#include "WayfarerSmoothFlight.h"\n#include "WayfarerQuantumNavigation.h"'),
('''        auto DistantClear=[&](){return !Stations->PlanetSurfaceCandidate()||WFPlanetSurface::ClearSegment(WFTransit::Position(Plan,From),WFTransit::Position(Plan,To),20.);};
        const auto Id=WFTransit::Context(Plan,To);if(Id.IsEmpty())return DistantClear();''','''        auto SweepMaterial=[&](FVector3d WorldFrom,FVector3d WorldTo){
        auto DistantClear=[&](){return !Stations->PlanetSurfaceCandidate()||WFPlanetSurface::ClearSegment(WorldFrom,WorldTo,20.);};
        auto Id=WFTransit::Context(Plan,To);
        if(Plan.RapidQuantum){double Closest=18000.;Id.Empty();for(const auto& L:WFStellar::Locations()){const double D=(L.Frame.Origin-WorldTo).Size();if(D<Closest){Closest=D;Id=L.Id;}}}
        if(Id.IsEmpty())return DistantClear();'''),
('Place->Frame.ToLocal(WFTransit::Position(Plan,To))','Place->Frame.ToLocal(WorldTo)'),
('Place->Frame.ToLocal(WFTransit::Position(Plan,From))','Place->Frame.ToLocal(WorldFrom)'),
('''        Stations->SetStellarContext(Previous,!Game->Flight.State.SceneContext.IsEmpty());return Clear;
    };''','''        Stations->SetStellarContext(Previous,!Game->Flight.State.SceneContext.IsEmpty());return Clear;
        };
        // A frame crossing a phase boundary still checks its material portion.
        for(const auto& Segment:WFQuantumNavigation::MaterialSegments(Plan,From,To))if(!SweepMaterial(Segment.From,Segment.To))return false;
        return true;
    };'''),
('Game->Session.SmoothFlightCandidate=Continuous;','''Game->Session.SmoothFlightCandidate=Continuous;
        bool Rapid=false;
        if(GConfig)GConfig->GetBool(TEXT("WayfarerFlightExperience"),TEXT("RapidQuantumRoutes"),Rapid,GGameIni);
        Game->Session.RapidQuantumCandidate=Rapid;''')])
edit('Private/WayfarerNavigationGuide.cpp',[
('#include "WayfarerCatalog.h"','#include "WayfarerCatalog.h"\n#include "WayfarerQuantumNavigation.h"'),
('if(Kind==TEXT("quantum_turn"))return TEXT("航路转向点");','if(Kind==TEXT("quantum_turn"))return TEXT("航路转向点");\n    if(Kind==TEXT("quantum_link"))return TEXT("下一航段");'),
('Target=Origin->QuantumGate;Kind=TEXT("quantum_entry");','Target=P.RapidQuantum?P.Route.Points[0]:Origin->QuantumGate;Kind=TEXT("quantum_entry");'),
('''        Target=P.Route.Points[Next];Kind=Next==P.Route.Points.Num()-1?TEXT("quantum_exit"):TEXT("quantum_turn");''','''        if(P.RapidQuantum)Next=WFQuantumNavigation::Leg(P,S.Elapsed).Index+1;
        Target=P.Route.Points[Next];Kind=Next==P.Route.Points.Num()-1?TEXT("quantum_exit"):P.RapidQuantum?TEXT("quantum_link"):TEXT("quantum_turn");''')])
edit('Public/WayfarerTransitPresentation.h',[
('FString Origin,Destination;','// Effect phase can remain quantum while the control phase is braking/rejoin.\n    FString QuantumPhase;\n    FString Origin,Destination;')])
edit('Private/WayfarerTransitPresentation.cpp',[
('R.Phase=WFTransit::Phase(P,S);R.Control=', 'R.Phase=WFTransit::Phase(P,S);R.QuantumPhase=WFQuantumNavigation::InQuantum(P,S)?TEXT("cruise"):R.Phase;R.Control='),
('R.ShowQuantum=Healthy&&Quantum(R.Phase);','R.ShowQuantum=Healthy&&Quantum(R.QuantumPhase);')])
edit('Private/WayfarerFlightVisualState.cpp',[
('const bool Known=S.Phase==TEXT("charge")||S.Phase==TEXT("cruise")||S.Phase==TEXT("exit");','const auto& Phase=S.QuantumPhase.IsEmpty()?S.Phase:S.QuantumPhase;\n    const bool Known=Phase==TEXT("charge")||Phase==TEXT("cruise")||Phase==TEXT("exit");'),
('if(S.Phase==TEXT("charge"))','if(Phase==TEXT("charge"))'),
('else if(S.Phase==TEXT("cruise"))','else if(Phase==TEXT("cruise"))')])
edit('Public/WayfarerRoutePreview.h',[
('Query(const FString& Origin,const FString& Destination);','Query(const FString& Origin,const FString& Destination,bool RapidQuantum=false);')])
edit('Private/WayfarerRoutePreview.cpp',[
('#include "WayfarerCatalog.h"','#include "WayfarerCatalog.h"\n#include "WayfarerQuantumNavigation.h"\n#include "WayfarerSurfaceNavigation.h"'),
('Query(const FString& Origin,const FString& Destination)','Query(const FString& Origin,const FString& Destination,bool RapidQuantum)'),
('const auto Route=WFStellar::Plan(Origin,Destination,true);','''auto Route=WFStellar::Plan(Origin,Destination,true);
    if(RapidQuantum){
        const auto Entry=Origin==TEXT("agri_surface")?FVector3d(WFSurface::Gate(WFSurface::AgriculturalProfile(),{})):Origin==TEXT("mine_surface")?FVector3d(WFSurface::Gate(WFSurface::MiningProfile(),{})):FVector3d(0,0,-300);
        const auto P=WFQuantumNavigation::Plan(Origin,Destination,Entry);Route=P.Route;Route.Valid=P.Valid;
    }'''),
('(I(Preview,"quantumLegs")>1?TEXT("（含避障折线）。"):TEXT("。"))','(I(Preview,"quantumLegs")>1?(I(Preview,"revision")==2?TEXT("（自动续跳）。"):TEXT("（含避障折线）。")):TEXT("。"))')])
edit('Public/WayfarerInterface225.h',[
('RouteRow(const FString& Origin,const FString& Destination);','RouteRow(const FString& Origin,const FString& Destination,bool RapidQuantum=false);')])
edit('Private/WayfarerInterface225.cpp',[
('RouteRow(const FString& Origin,const FString& Destination){','RouteRow(const FString& Origin,const FString& Destination,bool RapidQuantum){'),
('auto P=WFRoutePreview::Query(Origin,Destination);','auto P=WFRoutePreview::Query(Origin,Destination,RapidQuantum);')])
edit('Private/WayfarerClientHUD.cpp',[
('WFRoutePreview::Query(G.Flight.State.Dock,Place.Id)','WFRoutePreview::Query(G.Flight.State.Dock,Place.Id,G.Session.RapidQuantumCandidate)'),
('WFUI225::RouteRow(G.Flight.State.Dock,Place.Id)','WFUI225::RouteRow(G.Flight.State.Dock,Place.Id,G.Session.RapidQuantumCandidate)'),
('WFRoutePreview::Query(G.Flight.State.Dock,G.Flight.Destination)','WFRoutePreview::Query(G.Flight.State.Dock,G.Flight.Destination,G.Session.RapidQuantumCandidate)')])
edit('Private/WayfarerFlightGuidance.cpp',[
('WFRoutePreview::Query(F.OriginPort,F.Destination)','WFRoutePreview::Query(F.OriginPort,F.Destination,G.Session.RapidQuantumCandidate)')])
print('MAIN439 integration written; production configuration remains disabled.')
