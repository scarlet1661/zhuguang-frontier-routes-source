"""Assemble an isolated ordinary client on the verified SessionEntry1007 selection."""
from pathlib import Path
import shutil
import sys
import time

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
sys.path.insert(0, str(LAB / 'Tools'))
from SessionTitle1003 import review as runtime
from VisorDeparture1004.review import replace_once
from Workflow.resource_budget import sample, admit

BASE = runtime.EV / 'SessionEntry1007'
OUT = runtime.EV / 'SharedFreightLane'
HOST = LAB / 'Builds/Wayfarer-SharedFreightLane/Windows'


def prepare():
    prior = runtime.load(BASE / 'ordinary/build.json')
    runtime.prepare()
    runtime.OUT, runtime.DELTA, runtime.BIN = OUT, OUT / 'runtime', OUT / 'ordinary'
    for original in (BASE / 'runtime').rglob('*'):
        if original.is_file():
            rel = original.relative_to(BASE / 'runtime')
            assert runtime.digest(original) == prior['sourceHashes'][rel.as_posix()], rel
            target = runtime.DELTA / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(original, target)
    folder = runtime.DELTA / 'WayfarerRuntime/Private'
    shutil.copyfile(HERE/'gateway.h', folder/'WayfarerFreightGateway.h')
    shutil.copyfile(HERE/'freight_order.h', folder/'WayfarerFreightOrder.h')
    pins = runtime.load(runtime.EV/'K01Release1000/production-selection.json')['sourcePaths']
    def production(name):
        path = 'WayfarerRuntime/Private/' + name
        return (LAB / pins[path]).read_text(encoding='utf-8-sig')
    session = production('WayfarerSession.cpp')
    session = replace_once(session,'auto P=FWayfarerFlight::Port(Dock);double Dist=',
        '''auto P=FWayfarerFlight::Port(Dock);
        // Old saves use the centre pad. A signed freight pilot can also
        // park at the surveyed second pad; keep the existing 10 cm tolerance.
        if(Dock==TEXT("mine_surface")&&!S(D,"lane_order").IsEmpty()&&FMath::Abs(Pos[2]->AsNumber()-(P.Z+42.))<=.1)P.Z+=42.f;
        double Dist=''')
    session = replace_once(session, '    const bool ReportRepair=Action!=TEXT("pump_supply")',
        (HERE/'freight_commit.inc').read_text(encoding='utf-8')+'\n    const bool ReportRepair=Action!=TEXT("pump_supply")')
    session = replace_once(session, 'if(ReadOnly)return Failure(Protected);if(!Allowed(Action))',
        'if(Action==TEXT("handover")&&S(State,"lane_order")==ContractId())return Act(TEXT("deliver"));\n    if(ReadOnly)return Failure(Protected);if(!Allowed(Action))')
    (folder/'WayfarerSession.cpp').write_text('#include "WayfarerFreightOrder.h"\n'+session, encoding='utf-8')
    game = production('WayfarerGameplay.cpp')
    game = replace_once(game, 'bool FWayfarerGameplay::Travel(){if(Blocked()', 'bool FWayfarerGameplay::Travel(){if(Has(Session.Data(),"lane_pending")||Blocked()')
    (folder/'WayfarerGameplay.cpp').write_text(game,encoding='utf-8')
    flight=production('WayfarerFlight.cpp')
    flight=replace_once(flight,'auto Next=WFSurface::Step(Surfaces[Departing?OriginPort:Destination],Port(Departing?OriginPort:Destination),',
        '''const FString LandingPort=Departing?OriginPort:Destination;
    FVector3f Berth=Port(LandingPort);
    if(LandingPort==TEXT("mine_surface")){
        float Offset=0;
        if(!WFLane::BerthOffset(Arriving,Offset)){Speed=0;Notice=TEXT("等待石脊分配泊位");return true;}
        Berth.Z+=Offset;
    }
    auto Next=WFSurface::Step(Surfaces[LandingPort],Berth,''')
    flight=replace_once(flight,'const auto Pad=Port(OriginPort);const auto Local=State.Position-Pad;',
                              'const auto Pad=Berth;const auto Local=State.Position-Pad;')
    (folder/'WayfarerFlight.cpp').write_text('namespace WFLane {bool BerthOffset(bool,float&);}\n'+flight,encoding='utf-8')
    gateway = folder/'WayfarerRuntime.cpp'
    code = replace_once(gateway.read_text(encoding='utf-8-sig'), 'Discovery->SetURL(FString::Printf(TEXT("http://127.0.0.1:%d/v1/bootstrap"),Port));',
        'const FString Base=FreightGatewayBase(Port); if(Base.IsEmpty()){Discovery.Reset();Gateway=TEXT("invalid-host");return;} Discovery->SetURL(Base+TEXT("bootstrap"));')
    gateway.write_text('#include "WayfarerFreightGateway.h"\n'+code,encoding='utf-8')
    src = folder / 'WayfarerGameRuntime.cpp'
    code = (HERE / 'presence.inc').read_text(encoding='utf-8') + '\n' + (HERE/'freight_client.inc').read_text(encoding='utf-8')+'\n'+src.read_text(encoding='utf-8-sig')
    code = replace_once(code, 'Super::Tick(Delta);if(WFPackageAudit::Requested()){WFPackageAudit::Tick(*this);return;}',
        'Super::Tick(Delta);WFLane::Tick(*this,Delta);if(WFPackageAudit::Requested()){WFPackageAudit::Tick(*this);if(!WFLaneReview::UseNormalFlightTick)return;}')
    code = replace_once(code, 'Deactivated=FCoreDelegates::ApplicationWillDeactivateDelegate.AddUObject', '''
    if(WFLane::Enabled()&&FSlateApplication::IsInitialized()){
        FSlateApplication::Get().OnApplicationActivationStateChanged().AddWeakLambda(this,[this](bool Active){if(!Active)LoseFocus();});
        if(auto* Idle=IConsoleManager::Get().FindConsoleVariable(TEXT("t.IdleWhenNotForeground")))Idle->Set(0,ECVF_SetByCode);
    }
    Deactivated=FCoreDelegates::ApplicationWillDeactivateDelegate.AddUObject''')
    code = replace_once(code, 'if(Game){Game->FocusLost();FixedClock=0;RefreshInput();}', '''
    if(Game&&WFLane::Enabled()){
        if(Player)if(auto* PC=Cast<APlayerController>(Player->GetController()))PC->FlushPressedKeys();
        Game->Flight.SuspendManual();
        return;
    }
    if(Game){Game->FocusLost();FixedClock=0;RefreshInput();}''')
    code = replace_once(code, 'Simulate(Delta,Manual,Input.Y,Input.X,RollKey);',
        '''if(WFLane::Enabled()&&FSlateApplication::IsInitialized()&&!FSlateApplication::Get().IsActive()){
        Manual=FVector3f::ZeroVector;Input=FVector2f::ZeroVector;RollKey=0;
    }
    Simulate(Delta,Manual,Input.Y,Input.X,RollKey);''')
    code = replace_once(code, 'Reason){ClearKitLocker();', 'Reason){WFLane::Close(*this);ClearKitLocker();')
    src.write_text('#include "WayfarerFreightGateway.h"\nnamespace WFLaneReview {extern bool UseNormalFlightTick;}\n'+code, encoding='utf-8')
    audit = folder / 'WayfarerPackageAudit.cpp'
    code = audit.read_text(encoding='utf-8-sig')
    code = '#include "WayfarerData.h"\nclass AActor; namespace WFLane { AActor* VisiblePeer(); bool Restored(); WFData::Map CurrentClearance(); } namespace WFLaneReview {bool UseNormalFlightTick=false;}\n' + code
    marker = '    if(Phase>=68&&Phase<=72){\n        const auto Dir=Directory/'
    code = replace_once(code, marker, '''
    if(Phase==69&&(FParse::Param(Cmd,TEXT("WayfarerLaneTrial"))||FParse::Param(Cmd,TEXT("WayfarerLaneVoyage"))||FParse::Param(Cmd,TEXT("WayfarerLaneSettlement")))){
        if(FParse::Param(Cmd,TEXT("WayfarerLaneRejoin"))&&!IFileManager::Get().FileExists(*Store->Path()))return false;
        R.FixtureDirectory=Directory;Prepared=true;return true;
    }
''' + marker)
    marker = '    if(Phase==69&&(FParse::Param(FCommandLine::Get(),TEXT("WayfarerViewRead"))'
    code = replace_once(code, marker, (HERE/'settlement_observe.inc').read_text(encoding='utf-8')+'\n'+(HERE/'voyage.inc').read_text(encoding='utf-8')+'\n'+(HERE / 'observe.inc').read_text(encoding='utf-8') + '\n' + marker)
    audit.write_text(code, encoding='utf-8')


def build():
    # A paused author render keeps its allocations. Request build priority only
    # when the shared memory budget can actually admit the compiler.
    while not admit("build", *sample()):
        if (LAB/'Automation/stop-shipping-acceptance').exists():
            raise RuntimeError("acceptance stopped")
        time.sleep(1)
    prepare()
    with runtime.background_scope(OUT, task='Shared freight lane ordinary client'):
        exe = runtime.compile_client()
    old = runtime.load(BASE / 'isolated.json')
    root = Path(old['root'])
    exe_rel = Path(old['exe']).relative_to(root)
    for name in old['hashes']:
        rel = Path(name)
        assert not rel.is_absolute() and not {'..', 'saved', 'userdata', 'playerdata'}.intersection(p.lower() for p in rel.parts)
        if rel == exe_rel:
            target = HOST / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(exe, target)
        else:
            runtime.exact_link(root / rel, HOST / rel)
    runtime.write(OUT / 'isolated.json', dict(root=str(HOST), exe=str(HOST / exe_rel), sha256=runtime.digest(exe)))


if __name__ == '__main__':
    build()
