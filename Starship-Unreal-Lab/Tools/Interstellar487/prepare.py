"""One-time isolated navigation overlay, preserving MAIN486 and production."""
import hashlib, json, shutil, sys
from pathlib import Path
sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
H = Path(__file__).parent
C = H/'candidate'
SRC = L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
assert not C.exists(), 'Do not regenerate an edited candidate'
shutil.copytree(L/'Tools/Interstellar486/candidate', C)
baseline = json.loads((L/'Tools/Interstellar486/baseline.json').read_text('utf-8'))
for name in ('Public/WayfarerGameplay.h', 'Private/WayfarerGameplay.cpp',
             'Private/WayfarerGameplayStellar.cpp', 'Private/WayfarerFlight.cpp',
             'Private/WayfarerTransitPresentation.cpp'):
    shutil.copy2(SRC/name, C/name)
    baseline[name] = hashlib.sha256((SRC/name).read_bytes()).hexdigest()
(H/'baseline.json').write_text(json.dumps(baseline, indent=2)+'\n', encoding='utf-8', newline='\n')

def edit(name, replacements):
    p=C/name; s=p.read_text('utf-8')
    for old,new in replacements:
        assert s.count(old)==1, (name,old,s.count(old))
        s=s.replace(old,new)
    p.write_text(s,encoding='utf-8',newline='\n')

edit('Public/WayfarerGameplay.h', [
    ('#include "WayfarerStellarTransit.h"', '#include "WayfarerStellarTransit.h"\n#include "WayfarerInterstellar.h"'),
    ('    bool StellarSample(', '    bool InterstellarSample(WFInterstellar::FPlan& Plan,WFInterstellar::FState& State) const;\n    bool StellarSample('),
    ('    double StellarPending=0;', '''    bool CrossSystemRoute() const;
    bool BeginInterstellar();
    bool ResumeInterstellar();
    void StopInterstellar();
    void TickInterstellar(float Delta);
    bool CheckpointInterstellar();
    double InterstellarPending=0.;
    bool InterstellarResumeRequired=false;
    double StellarPending=0;''')])
edit('Private/WayfarerGameplay.cpp', [
    ('    Flight.Persist=', '    InterstellarResumeRequired=Flight.State.InterstellarTransfer.IsValid();\n    Flight.Persist='),
    ('Started=true;Paused=false;Panel.Empty();', 'Started=true;Paused=false;if(Flight.State.InterstellarTransfer&&!InterstellarResumeRequired&&!Flight.SaveFailed&&!ResumeInterstellar())Paused=true;Panel.Empty();'),
    ('if(Started&&!Session.ReadOnly&&!CheckpointNavigation()){Message=Flight.Notice;FlightNotice();}', 'if(Started&&!Session.ReadOnly){if(!CheckpointNavigation()||(Flight.State.InterstellarTransfer&&!Session.SetInterstellarPaused(true))){StellarFailure();FlightNotice();}else Flight.State=FWayfarerSession::FlightFrom(Session.Data());}'),
    ('if(Flight.State.StellarTransfer&&!CheckpointNavigation())', 'if((Flight.State.StellarTransfer||Flight.State.InterstellarTransfer)&&!CheckpointNavigation())'),
    ('    if(In(WFSecurity::Phase(Session.Data()),{"decision","escape"})){', '    if(Flight.State.InterstellarTransfer)return ResumeInterstellar();\n    if(In(WFSecurity::Phase(Session.Data()),{"decision","escape"})){'),
    ('        if(!Session.BeginStellarTransfer(Flight.State,Flight.OriginPort,true,Flight.Speed)', '        if(CrossSystemRoute())return BeginInterstellar();\n        if(!Session.BeginStellarTransfer(Flight.State,Flight.OriginPort,true,Flight.Speed)'),
    ('void FWayfarerGameplay::Stop(){', 'void FWayfarerGameplay::Stop(){\n    if(Flight.State.InterstellarTransfer){if(!Blocked()&&Panel.IsEmpty()&&(External||Seated))StopInterstellar();return;}'),
    ('    if(Flight.State.StellarTransfer){ApproachHistory.Reset();TickStellar', '    if(Flight.State.InterstellarTransfer){ApproachHistory.Reset();TickInterstellar(Delta);return;}\n    if(Flight.State.StellarTransfer){ApproachHistory.Reset();TickStellar'),
    ('const bool RapidExit=Session.RapidQuantumCandidate&&', 'const bool RapidExit=(Session.RapidQuantumCandidate||(Session.InterstellarCandidate&&CrossSystemRoute()))&&'),
    ('        if(!Session.BeginStellarTransfer(Flight.State,Flight.OriginPort,ManualExit,Flight.Speed))', '        if(CrossSystemRoute()){BeginInterstellar();FlightNotice();return;}\n        if(!Session.BeginStellarTransfer(Flight.State,Flight.OriginPort,ManualExit,Flight.Speed))')])
edit('Private/WayfarerGameplayStellar.cpp', [
    ('    WFTransit::FPlan P;WFTransit::FState State;', '    if(Flight.State.InterstellarTransfer||CrossSystemRoute())return FString();\n    WFTransit::FPlan P;WFTransit::FState State;'),
    ('ClearPresentationCue();PursuitPreview.Reset();StellarPending=0;', 'ClearPresentationCue();InterstellarPending=0.;PursuitPreview.Reset();StellarPending=0;'),
    ('    if(!Flight.State.StellarTransfer){\n        const bool WasFailed=', '    if(Flight.State.InterstellarTransfer)return CheckpointInterstellar();\n    if(!Flight.State.StellarTransfer){\n        const bool WasFailed='),
    ('    const bool Suspended=Blocked()||!Panel.IsEmpty();', '''    if(Flight.State.InterstellarTransfer){
        if(InterstellarResumeRequired)return TEXT("跃迁暂停 · C 继续");
        WFInterstellar::FPlan P;WFInterstellar::FState S0;
        if(!InterstellarSample(P,S0))return TEXT("航程数据异常");
        if(Blocked()||!Panel.IsEmpty()||S0.Paused)return TEXT("跃迁暂停");
        return WFInterstellar::Phase(P,S0)==WFInterstellar::EPhase::Aligning?TEXT("跃迁准备"):
            WFInterstellar::Phase(P,S0)==WFInterstellar::EPhase::Crossing?TEXT("跨星系跃迁"):TEXT("跃迁退出");
    }
    const bool Suspended=Blocked()||!Panel.IsEmpty();'''),
    ('    WFTransit::FPlan P;WFTransit::FState S0;double Metres=Flight.Distance();', '    if(Flight.State.InterstellarTransfer||CrossSystemRoute())return FString();\n    WFTransit::FPlan P;WFTransit::FState S0;double Metres=Flight.Distance();')])
edit('Private/WayfarerFlight.cpp', [
    ('if(State.StellarTransfer){Notice=', 'if(State.StellarTransfer||State.InterstellarTransfer){Notice='),
    ('if(State.StellarTransfer)return;', 'if(State.StellarTransfer||State.InterstellarTransfer)return;')])
edit('Private/WayfarerTransitPresentation.cpp', [
    ('R.HasTransit=Flight.State.StellarTransfer.IsValid();', 'R.HasTransit=Flight.State.StellarTransfer.IsValid()||Flight.State.InterstellarTransfer.IsValid();'),
    ('    if(R.HasTransit){', '''    if(Flight.State.InterstellarTransfer){
        WFInterstellar::FPlan IP;WFInterstellar::FState IS;
        R.Valid=R.Valid&&InterstellarSample(IP,IS);
        if(R.Valid){
            const auto Phase=WFInterstellar::Phase(IP,IS);
            R.Phase=Phase==WFInterstellar::EPhase::Aligning?TEXT("charge"):
                Phase==WFInterstellar::EPhase::Crossing?TEXT("cruise"):TEXT("exit");
            R.QuantumPhase=R.Phase;R.Control=TEXT("navigation");
            R.Origin=IP.Origin.Port;R.Destination=IP.Destination.Port;R.ElapsedSeconds=IS.Elapsed;
            const double Start=R.Phase==TEXT("charge")?0:R.Phase==TEXT("cruise")?IP.AlignSeconds:IP.AlignSeconds+IP.CrossSeconds;
            R.PhaseDurationSeconds=R.Phase==TEXT("charge")?IP.AlignSeconds:R.Phase==TEXT("cruise")?IP.CrossSeconds:IP.ExitSeconds;
            R.PhaseSeconds=FMath::Clamp(IS.Elapsed-Start,0.,R.PhaseDurationSeconds);
            R.PhaseProgress=R.PhaseSeconds/R.PhaseDurationSeconds;
            R.Suspended|=IS.Paused||InterstellarResumeRequired;
        }
    }else if(R.HasTransit){'''),
    ('R.BlockReason=ReportOpen?TEXT("report"):Paused?TEXT("paused"):TEXT("panel");', 'R.BlockReason=InterstellarResumeRequired?TEXT("resume_required"):ReportOpen?TEXT("report"):Paused?TEXT("paused"):TEXT("panel");')])
print('MAIN487 isolated overlay prepared')
