"""Isolated session/storage integration. Never writes production source."""
from pathlib import Path
import hashlib, json

L = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
SRC = L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
OUT = HERE/'candidate'
baseline = {}

def change(name, before, after):
    p = OUT/name
    if not p.exists():
        source = SRC/name
        baseline[name] = hashlib.sha256(source.read_bytes()).hexdigest()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(source.read_bytes())
    s = p.read_text(encoding='utf-8')
    assert s.count(before) == 1, (name, before, s.count(before))
    p.write_text(s.replace(before, after), encoding='utf-8', newline='\n')

def main():
    assert not (OUT/'Public/WayfarerSession.h').exists(), 'Candidate exists; edit incrementally, do not overwrite'
    for p in (L/'Tools/Interstellar485/candidate').rglob('*'):
        if p.is_file():
            q = OUT/p.relative_to(L/'Tools/Interstellar485/candidate')
            q.parent.mkdir(parents=True, exist_ok=True);q.write_bytes(p.read_bytes())
    change('Public/WayfarerCatalog.h','LatestSaveSchema=22','LatestSaveSchema=23')
    change('Private/WayfarerCatalog.cpp',
        '{TEXT("silent_relay"),TEXT("寂静中继站"),FVector3f(6000,3000,9000),false,false,15}',
        '{TEXT("silent_relay"),TEXT("寂静中继站"),FVector3f(6000,3000,9000),false,false,15},\n'
        '        {TEXT("industrial_exchange"),TEXT("工业港"),FVector3f(0,0,0),false,false,23}')
    change('Public/WayfarerStellar.h','FVector3d QuantumGate;};',
        'FVector3d QuantumGate;FString System=TEXT("home");};')
    change('Public/WayfarerStellar.h','bool SegmentClear(FVector3d A,FVector3d B);',
        'bool SegmentClear(FVector3d A,FVector3d B,const FString& System=TEXT("home"));')
    change('Private/WayfarerStellar.cpp','        return R;\n    }();return Data;',
        '        FFrame Industrial;Industrial.Origin=FVector3d(1.5e9,0,0);\n'
        '        R.Add({TEXT("industrial_exchange"),TEXT(""),Industrial,Industrial.ToSystem(FVector3d(0,0,-50000)),TEXT("neighbor_industrial")});\n'
        '        return R;\n    }();return Data;')
    change('Private/WayfarerStellar.cpp','bool WFStellar::SegmentClear(FVector3d A,FVector3d B)',
        'bool WFStellar::SegmentClear(FVector3d A,FVector3d B,const FString& System)')
    change('Private/WayfarerStellar.cpp','    for(const auto& Body:Bodies()){','    if(System==TEXT("home"))for(const auto& Body:Bodies()){')
    change('Private/WayfarerStellar.cpp','    for(const auto& L:Locations()){\n        const double T=',
        '    for(const auto& L:Locations()){\n        if(L.System!=System)continue;\n        const double T=')
    change('Private/WayfarerStellar.cpp','    if(!A||!B||A==B)return R;',
        '    if(!A||!B||A==B||A->System!=B->System)return R;')
    change('Private/WayfarerStellar.cpp','SegmentClear(A->QuantumGate,B->QuantumGate)',
        'SegmentClear(A->QuantumGate,B->QuantumGate,A->System)')
    change('Private/WayfarerStellar.cpp','SegmentClear(R.Points[J-1],R.Points[J])',
        'SegmentClear(R.Points[J-1],R.Points[J],A->System)')
    change('Private/WayfarerStellar.cpp','SegmentClear(L.QuantumGate,L.QuantumGate)',
        'SegmentClear(L.QuantumGate,L.QuantumGate,L.System)')
    change('Private/WayfarerStellar.cpp','if(A.Id!=B.Id&&!Plan(A.Id,B.Id).Valid)',
        'if(A.System==B.System&&A.Id!=B.Id&&!Plan(A.Id,B.Id).Valid)')
    change('Private/WayfarerQuantumNavigation.cpp','if(!A||!B||A==B||!AdmitEntry(Origin,Entry,Manual))',
        'if(!A||!B||A==B||A->System!=B->System||!AdmitEntry(Origin,Entry,Manual))')
    change('Public/WayfarerSaveStore.h','LatestEnvelopeVersion=31','LatestEnvelopeVersion=32')
    change('Private/WayfarerSaveStore.cpp','int32 EnvelopeVersion(const Map& State){',
        'int32 EnvelopeVersion(const Map& State){if(I(State,"state_schema")>=23)return 32;')
    change('Public/WayfarerFlight.h','    WFData::Map StellarTransfer;',
        '    WFData::Map StellarTransfer;\n    WFData::Map InterstellarTransfer;')
    change('Public/WayfarerSession.h','    bool VesselCandidate=false;',
        '    bool InterstellarCandidate=false; // Isolated admission only; no fee/equipment rule yet.\n'
        '    bool BeginInterstellarTransfer(const FWayfarerFlightSnapshot& Gate,const FString& Origin);\n'
        '    bool AdvanceInterstellarTransfer(double Delta);\n'
        '    bool SetInterstellarPaused(bool Paused);\n'
        '    bool CancelInterstellarTransfer();\n'
        '    static bool ValidInterstellar(const Map& D);\n'
        '    bool VesselCandidate=false;')
    change('Private/WayfarerSession.cpp','#include "WayfarerSession.h"',
        '#include "WayfarerSession.h"\n#include "WayfarerInterstellar.h"')
    change('Private/WayfarerSession.cpp','if(F.StellarTransfer)Set(D,"stellar_transfer",Clone(F.StellarTransfer));return D;',
        'if(F.StellarTransfer)Set(D,"stellar_transfer",Clone(F.StellarTransfer));if(F.InterstellarTransfer)Set(D,"interstellar_transfer",Clone(F.InterstellarTransfer));return D;')
    change('Private/WayfarerSession.cpp','if(Has(F,"stellar_transfer"))R.StellarTransfer=Clone(M(F,"stellar_transfer"));return R;',
        'if(Has(F,"stellar_transfer"))R.StellarTransfer=Clone(M(F,"stellar_transfer"));if(Has(F,"interstellar_transfer"))R.InterstellarTransfer=Clone(M(F,"interstellar_transfer"));return R;')
    change('Private/WayfarerSession.cpp','if(Has(M(State,"flight"),"stellar_transfer")&&!Equal(V(Flight).Data,Get(State,"flight")))',
        'if((Has(M(State,"flight"),"stellar_transfer")||Has(M(State,"flight"),"interstellar_transfer"))&&!Equal(V(Flight).Data,Get(State,"flight")))')
    change('Private/WayfarerSession.cpp','if(ReadOnly||Has(M(State,"flight"),"stellar_transfer")||!WFCold::Active(State)',
        'if(ReadOnly||Has(M(State,"flight"),"stellar_transfer")||Has(M(State,"flight"),"interstellar_transfer")||!WFCold::Active(State)')
    change('Private/WayfarerSession.cpp','FWayfarerActionResult FWayfarerSession::ChooseDestination(const FString& Id)\n{',
        'FWayfarerActionResult FWayfarerSession::ChooseDestination(const FString& Id)\n{\n'
        '    const bool Cross=WFInterstellar::SystemForPort(Id)!=WFInterstellar::SystemForPort(Dock());\n'
        '    if(Cross&&(!InterstellarCandidate||!WFRelayProject::Online(M(State,"economy"))||!WFInterstellar::CorridorPlan(Dock(),Id).Valid))return Failure(TEXT("当前港没有这条跨星系航道。"));')
    change('Private/WayfarerSession.cpp','Set(D,"destination",Id);if(WFCatalog::PlaceSchema(Id)>=4)',
        'Set(D,"destination",Id);if(Cross)Set(M(D,"flight"),"scene_context",Dock());if(WFCatalog::PlaceSchema(Id)>=4)')
    change('Private/WayfarerSession.cpp','    else if(Stage()==TEXT("settled"))Reason=',
        '    else if(Dock()==TEXT("industrial_exchange"))Reason=TEXT("本站暂不提供委托。");\n    else if(Stage()==TEXT("settled"))Reason=')
    change('Private/WayfarerSession.cpp','bool FWayfarerSession::DepartFree(const Map& Flight,const FString& Target)\n{',
        'bool FWayfarerSession::DepartFree(const Map& Flight,const FString& Target)\n{\n'
        '    if(WFInterstellar::SystemForPort(Target)!=WFInterstellar::SystemForPort(Dock())&&\n'
        '        (!InterstellarCandidate||!WFRelayProject::Online(M(State,"economy"))||!WFInterstellar::CorridorPlan(Dock(),Target).Valid))return false;')
    change('Private/WayfarerSessionStellar.cpp','#include "WayfarerSession.h"',
        '#include "WayfarerSession.h"\n#include "WayfarerInterstellar.h"')
    change('Private/WayfarerSessionStellar.cpp','    for(const auto& L:WFStellar::Locations()){',
        '    for(const auto& L:WFStellar::Locations()){\n        if(L.System!=WFInterstellar::SystemForPort(P.Route.Destination))continue;')
    change('Private/WayfarerSessionStellar.cpp','bool FWayfarerSession::ValidStellar(const Map& D)\n{',
        'bool FWayfarerSession::ValidStellar(const Map& D)\n{\n'
        '    if(Has(M(D,"flight"),"interstellar_transfer"))return ValidInterstellar(D);')
    change('Private/WayfarerSessionStellar.cpp','    if(!Has(F,"stellar_transfer"))return false;',
        '    if(Has(F,"interstellar_transfer")){WFInterstellar::FPlan P;WFInterstellar::FState Step;if(!WFInterstellar::Restore(M(F,"interstellar_transfer"),P,Step))return true;}\n'
        '    if(!Has(F,"stellar_transfer"))return false;')
    change('Private/WayfarerSessionStellar.cpp','Gate.StellarTransfer||Has(M(State,"flight"),"stellar_transfer")',
        'Gate.StellarTransfer||Gate.InterstellarTransfer||Has(M(State,"flight"),"interstellar_transfer")||Has(M(State,"flight"),"stellar_transfer")')
    change('Private/WayfarerEconomy.cpp','#include "WayfarerEconomy.h"',
        '#include "WayfarerEconomy.h"\n#include "WayfarerInterstellar.h"')
    # Foreign trade prices are not invented here. Arrival still advances the
    # existing market calendar once, so manufacturing/world time is consistent.
    change('Private/WayfarerEconomy.cpp','if(!Has(E,"market")||S(M(E,"market"),"last_port")==Port)return false;',
        'if(!Has(E,"market")||S(M(E,"market"),"last_port")==Port)return false;'
        'const auto Previous=S(M(E,"market"),"last_port");'
        'if(WFInterstellar::SystemForPort(Port)!=WFInterstellar::SystemForPort(Previous)&&'
        '(!WFRelayProject::Online(E)||!WFInterstellar::CorridorPlan(Previous,Port).Valid))return false;')
    change('Private/WayfarerEconomy.cpp','(Has(Replay,"outer_market")&&WFCatalog::IsUnmanned(S(Entry,"port")))',
        '(Has(Replay,"outer_market")&&WFCatalog::IsUnmanned(S(Entry,"port")))||(I(D,"state_schema")>=23&&S(Entry,"port")==TEXT("industrial_exchange"))')
    (HERE/'baseline.json').write_text(json.dumps(baseline,indent=2)+'\n',encoding='utf-8')
    print('Prepared isolated overrides:',len(baseline))

if __name__ == '__main__': main()
