"""Promote the accepted isolated implementation to the normal client audit path."""
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
old=SRC/'WayfarerServiceTools402.inl';new=SRC/'WayfarerServiceToolsPresentation402.inl'
assert old.is_file() and not new.exists();old.rename(new)
p=SRC/'WayfarerCabinPresentation.cpp';s=p.read_text('utf-8-sig').replace(old.name,new.name);p.write_text(s,encoding='utf-8')
s=(Path(__file__).parent/'tools.inl').read_text('utf-8-sig')
s=s.replace('Map Terminal372(', 'Map ServiceTools402(').replace('Phase==108','Phase==121')
s=s.replace('Channel<=ECC_GameTraceChannel18','Channel<int(ECC_OverlapAll_Deprecated)')
s=s.replace('static bool Placement=true;', 'static bool Placement=true,FlightHandoff=false;')
s=s.replace('{"testOnly",true},{"productionInstalled",false}', '{"testOnly",false},{"productionInstalled",true},{"normalEntry",ActionsDone},{"flightHandoff",FlightHandoff},{"noSaveWrites",Equal(V(Loaded).Data,V(G.Session.Data()).Data)}')
s=s.replace('tools402 isolated fixture','tools402 independent normal-client fixture')
s=s.replace('  Configure(105);Pilot.SetActorLocation', '''  // Narrow handoff regression in this compiled client. The in-memory flight is
  // independent of the picture fixture; contact filtering above proves the new
  // boxes do not participate in ship/camera visibility queries.
  FWayfarerFlight F;int Commits=0;F.Persist=[&](const FWayfarerFlightSnapshot&,bool){++Commits;return true;};F.CanTravel=true;
  if(!Need(F.StartJourney(true,false),TEXT("tools402 navigator departs")))return Result(false);
  for(int I=0;I<90;++I)F.Tick(1.f/30.f,true);
  F.Stop();const auto Position=F.State.Position;
  if(!Need(!F.Cruise&&F.State.Dock.IsEmpty()&&F.StartJourney(true,false)&&F.State.Position==Position,TEXT("tools402 manual stop and navigator rejoin preserve position")))return Result(false);
  for(int I=0;I<40000&&F.State.Dock.IsEmpty();++I)F.Tick(1.f/30.f,true);
  FlightHandoff=F.State.Dock==TEXT("relay")&&Commits>1;
  if(!Need(FlightHandoff,TEXT("tools402 local navigation reaches berth")))return Result(false);
  Configure(105);Pilot.SetActorLocation''')
(SRC/'WayfarerServiceToolsAudit.inl').write_text(s,encoding='utf-8')
p=SRC/'WayfarerPackageAudit.cpp';s=p.read_text('utf-8-sig')
s='#include "Components/PoseableMeshComponent.h"\n#include "Components/BoxComponent.h"\n'+s
s=s.replace('#include "WayfarerRecovery401Audit.inl"','#include "WayfarerRecovery401Audit.inl"\n#include "WayfarerServiceToolsAudit.inl"')
s=s.replace('Phase>120','Phase>121').replace('||Phase==118||Phase==119){','||Phase==118||Phase==119||Phase==121){')
s=s.replace('    if(Phase==119||Phase==120){', '    if(Phase==121){if(auto Result=ServiceTools402(R,*Person)){PresentationMetrics=Result;Check(TEXT("service tools placement and route"),B(Result,"passed"));Finish(R);}return;}\n    if(Phase==119||Phase==120){')
assert s.count('||Phase==121){')==2
p.write_text(s,encoding='utf-8')
p=LAB/'Tools/Session370/capture.py';s=p.read_text('utf-8-sig')
s=s.replace("(LAB/'Automation/Evidence/Recovery401/normal').resolve(): (401, 'Recovery401'),", "(LAB/'Automation/Evidence/Recovery401/normal').resolve(): (401, 'Recovery401'),\n            (LAB/'Automation/Evidence/Tools402/normal').resolve(): (402, 'Tools402'),")
s=s.replace('SHOTS.keys()==({119,120} if normal_version==401','SHOTS.keys()==({121} if normal_version==402 else {119,120} if normal_version==401')
p.write_text(s,encoding='utf-8')
p=LAB/'Tools/UI298/release.py';s=p.read_text('utf-8-sig')
s=s.replace('    originals={f:', '''    if version>=402:
        assets=read(E/'Tools402/native-assets.json');assert len(assets)==9
        assert read(E/'Tools402/native/reload.json')['passed'] and read(E/'Tools402/geometry.json')['passed']
        changes[config]+=b'\\n[/Script/UnrealEd.ProjectPackagingSettings]\\n+DirectoriesToAlwaysCook=(Path="/Game/Tools402")\\n'
        for name,digest in assets.items():
            original=LAB/'Automation/Work/Tools402Assets'/name
            assert sha(original)==digest
            changes[HOST/name]=original.read_bytes()
    originals={f:''')
p.write_text(s,encoding='utf-8')
print('Prepared ordinary client integration; no personal save access.')
