"""MAIN473 isolated navigation delta; author packages and production remain read-only."""
import hashlib,json,shutil,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]; T=Path(__file__).parent; E=L/'Automation/Evidence/Cold473'
SRC=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'; ART=L.parent/'Starship-Interior'
sys.path[:0]=[str(L/'Tools/Workflow')]
import handoff,shared_markdown as md
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def edit(name,a,b):
    p=T/'candidate'/name;s=p.read_text('utf8');assert s.count(a)==1,(name,a[:90],s.count(a));p.write_bytes(s.replace(a,b).encode())
def main():
    assert not (T/'overlay.json').exists(),'Already prepared: edit the delta, never reset it.'
    old=json.loads((L/'Tools/Cold470/overlay.json').read_text('utf8'))
    names=[x['path'] for x in old['files']]
    for row in old['files']:
        p=L/'Tools/Cold470/candidate'/row['path'];assert sha(p)==row['candidateSHA256'] and sha(SRC/row['path'])==row['productionSHA256']
        q=T/'candidate'/row['path'];q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
    for name in ['Public/WayfarerSmoothFlight.h','Private/WayfarerSmoothFlight.cpp','Private/WayfarerSessionStellar.cpp']:
        assert name not in names;names.append(name);q=T/'candidate'/name;q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(SRC/name,q)
    edit('Public/WayfarerSmoothFlight.h','StartRate=1;','StartRate=1,RouteRate=1;')
    edit('Public/WayfarerSmoothFlight.h','WAYFARERRUNTIME_API FString Phase(', 'WAYFARERRUNTIME_API double RemainingSeconds(const WFTransit::FPlan& P,const WFTransit::FState& S,double Limit);\nWAYFARERRUNTIME_API FString Phase(')
    f='Private/WayfarerSmoothFlight.cpp'
    edit(f,'C.Mode=M;C.Age=0;', 'C.Mode=M;C.RouteRate=1;C.Age=0;')
    edit(f,'C.Mode==EMode::Resume?Ease(C.Age/C.Length):C.Mode==EMode::BrakeRoute?C.StartRate*(1-Ease(C.Age/C.Length)):1.;', 'C.Mode==EMode::Resume?Ease(C.Age/C.Length)*C.RouteRate:C.Mode==EMode::BrakeRoute?C.StartRate*(1-Ease(C.Age/C.Length)):C.RouteRate;')
    edit(f,'Map Motion(const FControl& C){return Make(', 'Map Motion(const FControl& C){auto R=Make(')
    edit(f,'{"goal",Vec(C.Goal)}});}', '{"goal",Vec(C.Goal)}});if(C.RouteRate!=1)Set(R,"routeRate",C.RouteRate);return R;}')
    edit(f,'C.StartRate<0||C.StartRate>1)return false;', 'C.StartRate<0||C.StartRate>1||!FMath::IsFinite(C.RouteRate)||C.RouteRate<0||C.RouteRate>1)return false;')
    # This exact expression occurs once in validation and once in advancement.
    p=T/'candidate'/f;s=p.read_text('utf8');a='30*U*U*(1-U)*(1-U)/C.Length';assert s.count(a)==2;s=s.replace(a,a+'*C.RouteRate');p.write_bytes(s.encode())
    edit(f,'const double Dt=FMath::Min(Remaining,Timed?C.Length-C.Age:Remaining);const auto Before=C.Position;const auto BeforeMode=C.Mode;\n        if(C.Mode==EMode::Auto)RoutePose(P,R,R.Elapsed+Dt,1);', '''const bool Route=C.Mode==EMode::Auto||C.Mode==EMode::Resume;
        const bool Slow=C.Mode==EMode::Rejoin||(Route&&(R.Elapsed<P.EscapeSeconds-1e-8||R.Elapsed>=P.EscapeSeconds+P.Route.Duration()-1e-8));
        const double ClockRate=Slow?Limit/180.:1.;
        if(Route||C.Mode==EMode::Rejoin)C.RouteRate=ClockRate;
        double Dt=FMath::Min(Remaining,Timed&&ClockRate>0?(C.Length-C.Age)/ClockRate:Remaining);
        // Split only at the conventional/quantum boundaries. Thermal time still
        // consumes real Delta; route time and rendered velocity use the same rate.
        if(Route&&ClockRate>0){
            double Boundary=P.Duration();
            for(double B0:{P.EscapeSeconds,P.EscapeSeconds+P.Route.Duration()})if(B0>R.Elapsed+1e-8)Boundary=FMath::Min(Boundary,B0);
            if(C.Mode==EMode::Auto)Dt=FMath::Min(Dt,(Boundary-R.Elapsed)/ClockRate);
            else if(C.StartElapsed+C.Length*Integral(FMath::Min(C.Length,C.Age+Dt*ClockRate)/C.Length)>Boundary){
                double Lo=C.Age,Hi=FMath::Min(C.Length,C.Age+Dt*ClockRate);
                for(int I=0;I<48;++I){const double Mid=(Lo+Hi)*.5;if(C.StartElapsed+C.Length*Integral(Mid/C.Length)<Boundary)Lo=Mid;else Hi=Mid;}
                Dt=(Hi-C.Age)/ClockRate;
            }
        }
        const auto Before=C.Position;const auto BeforeMode=C.Mode;
        if(C.Mode==EMode::Auto)RoutePose(P,R,R.Elapsed+Dt*ClockRate,ClockRate);''')
    edit(f,'C.Age=FMath::Min(C.Length,C.Age+Dt);','C.Age=FMath::Min(C.Length,C.Age+Dt*ClockRate);')
    edit(f,'C.StartElapsed+C.Length*Integral(U),Ease(U));','C.StartElapsed+C.Length*Integral(U),Ease(U)*C.RouteRate);')
    edit(f,'X->Values.Num()!=15||!Type(X,"targetAuto",EJson::Boolean)', 'X->Values.Num()!=15+int(Has(X,"routeRate"))||(Has(X,"routeRate")&&!Number(Get(X,"routeRate")))||!Type(X,"targetAuto",EJson::Boolean)')
    edit(f,'C.StartRate=N(X,"startRate");', 'C.StartRate=N(X,"startRate");C.RouteRate=Has(X,"routeRate")?N(X,"routeRate"):1.;')
    edit(f,'FString WFSmoothFlight::Phase(', '''double WFSmoothFlight::RemainingSeconds(const WFTransit::FPlan& P,const WFTransit::FState& S,double Limit){
    const double Departure=FMath::Max(0.,P.EscapeSeconds-S.Elapsed);
    const double Arrival=FMath::Max(0.,P.Duration()-FMath::Max(S.Elapsed,P.EscapeSeconds+P.Route.Duration()));
    const double Quantum=FMath::Max(0.,P.EscapeSeconds+P.Route.Duration()-FMath::Max(S.Elapsed,P.EscapeSeconds));
    if(Limit<=0)return -1.;
    return (Departure+Arrival)*180./Limit+Quantum;
}
FString WFSmoothFlight::Phase(''')
    edit('Public/WayfarerCatalog.h','LatestSaveSchema=21','LatestSaveSchema=22')
    edit('Public/WayfarerSaveStore.h','LatestEnvelopeVersion=30','LatestEnvelopeVersion=31')
    edit('Private/WayfarerSaveStore.cpp','EnvelopeVersion(const Map& State){','EnvelopeVersion(const Map& State){if(I(State,"state_schema")>=22)return 31;')
    edit('Private/WayfarerSessionStellar.cpp','if(!HasTransfer)return !Diverted||S(F,"scene_context")==Target;', 'if(!HasTransfer)return !Diverted||S(F,"scene_context")==Target;\n    if(Has(M(M(F,"stellar_transfer"),"motion"),"routeRate")&&I(D,"state_schema")<22)return false;')
    edit('Private/WayfarerSessionStellar.cpp','auto D=Clone(State);Set(M(D,"flight"),"stellar_transfer",Clone(Proposed));', 'auto D=Clone(State);Set(M(D,"flight"),"stellar_transfer",Clone(Proposed));\n    if(Has(M(Proposed,"motion"),"routeRate"))Set(D,"state_schema",FMath::Max(22,I(D,"state_schema")));')
    f='Private/WayfarerInterface225.cpp'
    edit(f,'#include "WayfarerInterface225.h"','#include "WayfarerInterface225.h"\n#include "WayfarerSmoothFlight.h"')
    edit(f,'R.Eta=FMath::Max(0.,FMath::CeilToDouble(P.Duration()-S0.Elapsed));', 'R.Eta=FMath::CeilToDouble(P.Smooth?WFSmoothFlight::RemainingSeconds(P,S0,F.PropulsionLimit):P.Duration()-S0.Elapsed);')
    edit('Private/WayfarerGameplayStellar.cpp','return Name+FString::Printf(TEXT(" · 至进近点约 %.0f 秒"),FMath::CeilToDouble(P.Duration()-S0.Elapsed));','const double Remaining=P.Smooth?WFSmoothFlight::RemainingSeconds(P,S0,Flight.PropulsionLimit):P.Duration()-S0.Elapsed;\n    return Remaining<0?Name:Name+FString::Printf(TEXT(" · 至进近点约 %.0f 秒"),FMath::CeilToDouble(Remaining));')
    write(T/'overlay.json',dict(task='MAIN473',basis=str(L/'Tools/Cold470/overlay.json'),basisSHA256=sha(L/'Tools/Cold470/overlay.json'),files=[dict(path=n,productionSHA256=sha(SRC/n),candidateSHA256=sha(T/'candidate'/n)) for n in names]))
    print('Isolated MAIN473 delta prepared',len(names))
if __name__=='__main__':main()
