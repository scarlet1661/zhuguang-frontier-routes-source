"""Run the turn probes, full map, real X/C/clearance, and headless trade widget."""
import datetime, os, shutil, sys, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'Flight291'))
from probe import ship,seed
sys.path.insert(0,str(HERE.parent))
from Workflow.resource_budget import reserve
from asset import REL, BEFORE

OUT=ship.E/'Flight292-20261101'
N=ship.package.native
def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)

def main():
    h=N.HOST;N.idle(h); priv=ship.SOURCE/'WayfarerRuntime/Private'
    out=OUT/'native'/datetime.datetime.now().strftime('%H%M%S');out.mkdir(parents=True)
    source=ship.read(ship.E/'Flight291-20261101/shipping/ready.json')['sourceChanges']
    keys=set(source)|{'WayfarerRuntime/Private/WayfarerClientHUD.cpp'}
    changes={h/ship.SOURCE/k:(ship.LAB/ship.SOURCE/k).read_bytes() for k in keys}
    asset=ship.read(OUT/'material/installed.json')
    assert ship.sha(h/REL)==BEFORE and ship.sha(ship.LAB/REL)==asset['installed']
    changes[h/REL]=(ship.LAB/REL).read_bytes()
    cmd=h/priv/'WayfarerFlight275AuditCommandlet.cpp'
    assert ship.sha(cmd)==ship.sha(HERE.parent/'Flight275'/cmd.name)
    script=cmd.read_text('utf-8-sig')
    script=once(script,'auto Journey=',(HERE/'profile.inl').read_text('utf-8')+'\n    auto Journey=')
    script=once(script,'auto Result=Make({{"task","MAIN275"}','extern Map Factory292(AWayfarerGameRuntime&);auto Factory=Factory292(*R);Check(TEXT("factory Slate path"),B(Factory,"passed"));auto Result=Make({{"trade",Factory},{"rates",Rates292},{"task","MAIN292"}')
    script=once(script,'flight275-native.json','flight292-native.json')
    changes[cmd]=script.encode()
    audit=h/priv/'WayfarerSmoothFlightAudit.cpp'
    journey=audit.read_text('utf-8-sig')
    journey=once(journey,'auto Step=[&]', 'Map BrakeEvidence;bool BrakeObserved=false;auto Step=[&]')
    journey=once(journey,'if(J%100==0)WorldOK',(HERE.parent/'Flight287/Brake288.inl').read_text('utf-8')+'\n        if(J%100==0)WorldOK')
    journey=once(journey,'{"trips",Trips}','{"trips",Trips},{"brake",BrakeEvidence}')
    changes[audit]=journey.encode()
    hud=h/priv/'WayfarerClientHUD.cpp'
    src=changes[hud].decode('utf-8-sig')
    src=once(src,'    void ProcessingPanel(', (HERE/'trade.inl').read_text('utf-8')+'\n    void ProcessingPanel(')
    src=once(src,'if(WFPackageAudit::Requested()){AuditButtons.Add(Text,Widget);','if(WFPackageAudit::Requested()||IsRunningCommandlet()){AuditButtons.Add(Text,Widget);')
    src += '''
#include "WayfarerCargoPresentation.h"
#include "Misc/FileHelper.h"
#include "Misc/ScopeExit.h"
#include "Null/NullApplication.h"
#include "Modules/ModuleManager.h"
#include "C:/Program Files/Epic Games/UE_5.8/Engine/Source/Runtime/SlateNullRenderer/Public/Interfaces/ISlateNullRendererModule.h"
WFData::Map Factory292(AWayfarerGameRuntime& R){
    FString Bytes;
    if(!FFileHelper::LoadFileToString(Bytes,*FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_291_SEED"))))return Make({{"passed",false},{"error","industrial seed unavailable"}});
    const bool OwnSlate=!FSlateApplication::IsInitialized();
    if(OwnSlate){
        FSlateApplication::Create(MakeShareable(FNullApplication::CreateNullApplication()));
        FSlateApplication::Get().InitializeRenderer(FModuleManager::LoadModuleChecked<ISlateNullRendererModule>("SlateNullRenderer").CreateSlateNullRenderer());
    }
    ON_SCOPE_EXIT{if(OwnSlate)FSlateApplication::Shutdown();};
    R.Game.Reset();R.Save=FWayfarerSaveStore::Fixture(R.FixtureDirectory/TEXT("save_292_trade"));
    if(!R.Save)return Make({{"passed",false},{"error","unapproved fixture path"}});
    R.Save->Load();
    auto D=FWayfarerSaveStore::Decode(Bytes);if(!R.Save->Persist(D))return Make({{"passed",false},{"error","isolated store"}});
    auto Writes=MakeShared<bool>(true);R.Cargo->Model=FWayfarerCargo();
    R.Game=MakeUnique<FWayfarerGameplay>(D,R.Cargo->Model,[&R,Writes](const Map& Next){return *Writes&&R.Save->Persist(Next);},[](int Lo,int){return Lo==0?99:18;});
    auto& G=*R.Game;G.StellarEnabled=true;G.Resume();G.External=true;G.Seated=false;
    auto Font=LoadObject<UFont>(nullptr,TEXT("/Game/Wayfarer/Runtime/FreightArt132/HarmonyOSSans.HarmonyOSSans"));
    auto UI=SNew(SWayfarerClient).Runtime(&R).Font(Font);return UI->ProbeFactory292(*Writes);
}
'''
    changes[hud]=('#include "Misc/FileHelper.h"\n'+src).encode()
    orig={p:p.read_bytes() for p in changes}
    binary=h/'Plugins/WayfarerRuntime/Binaries/Win64'
    files=[p for p in [*binary.glob('UnrealEditor*'),h/'Binaries/Win64/UnrealEditor.target'] if p.is_file()]
    assert len(files)>=3
    report=h/'Automation/Evidence/flight292-native.json';assert not report.exists()
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_FLIGHT275_FIXED='MAIN275',WAYFARER_291_SEED=str(seed()),DOTNET_CLI_TELEMETRY_OPTOUT='1')
    project=str(h/'HostProject.uproject');engine=ship.base.ENGINE
    build=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),
           'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE','-MaxParallelActions=3','-log='+str(out/'ubt.log')]
    with tempfile.TemporaryDirectory(prefix='native292-') as temp:
        for p in files:shutil.copy2(p,Path(temp)/p.name)
        try:
            with reserve('build',timeout=35,three_action_compile=True):
                for p,b in changes.items():p.write_bytes(b)
                assert N.hidden(build,h,env,'compile',out)==0,out
            rc=N.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerFlight275Audit',*N.FLAGS],h,env,'play',out)
            if report.is_file():shutil.copy2(report,out/report.name);report.unlink()
            r=ship.read(out/report.name)
            assert rc==0 and r['passed'] and r['journey']['brake']['stoppedUndocked'],out
        finally:
            for p,b in orig.items():p.write_bytes(b)
            for p in files:shutil.copy2(Path(temp)/p.name,p)
            assert all(p.read_bytes()==b for p,b in orig.items())
            assert all(ship.sha(p)==ship.sha(Path(temp)/p.name) for p in files)
    ship.write(OUT/'native.json',dict(task='MAIN292',passed=True,actualMap=True,cpuOnly=True,hostRestored=True,report=str(out/report.name),rates=r['rates'],trade=r['trade'],brake=r['journey']['brake']))
if __name__=='__main__':main()
