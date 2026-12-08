"""Measure identical input traces in the engine before/after the presentation changes."""
import argparse
import struct
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from UI295 import verify as prior

WIDGET=prior.HERE/'widget.inl'
SOURCES=prior.SOURCES

def verify_scene(receipt):
    picture=receipt['picture']
    if not picture['captured']:
        if 'exitCode' in picture:
            raise RuntimeError(f"Scene capture failed: {picture}")
        return
    folder=Path(picture['image']).parent
    assert prior.trade.read(folder/'slate.json')['passed']
    sizes={'cockpit.png':(1600,900),**{f'instrument-{i}.png':(1024,512) for i in range(3)}}
    hashes={}
    for name,size in sizes.items():
        path=folder/name
        with path.open('rb') as image:
            header=image.read(24)
        assert header[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',header[16:24])==size,name
        hashes[name]=prior.trade.sha(path)
    assert len(set(hashes.values()))==len(hashes)
    prior.trade.write(folder/'captures.json',{'scene':'WayfarerPlay / SceneCapture2D','panels':'Actual Slate, 5 seconds after departure for relay','files':hashes})

def cockpit_capture():
    # Reuse the field of view, temporal warmup, lighting and pixel checks of
    # the project's cockpit preview. Only the isolated audit links this code.
    src=(prior.trade.LAB/prior.trade.SOURCE/'WayfarerRuntime/Private/WayfarerLightingPreviewCommandlet.cpp').read_text('utf-8-sig')
    includes=src.split('#if WITH_EDITOR',1)[1].split('#endif',1)[0]
    camera=src.index('    FAssetCompilingManager::Get().FinishAllCompilation();')
    shots=src.index('    TArray<FShot> Shots=')
    shoot=src.index('        auto Actor=World->SpawnActor<ASceneCapture2D>')
    end=src.index('        Images.Add(')
    body=src[camera:shots]+'''
    const FShot Shot={TEXT("cockpit"),U(0,1.87f,7.25f),U(0,1.42f,9.5f)};
    const bool Surface213=false;
    TSet<FString> SeenWarnings;List Warnings;
'''+src[shoot:end]+'''
    Actor->Destroy();Camera->Destroy();FlushRenderingCommands();
    return 0;
}
'''
    return includes+'\n#include "WayfarerCabinPresentation.h"\nstatic int CaptureCabin296(AWayfarerGameRuntime& R,const FString& Out){\n    using namespace WFData;\n    UWorld* World=R.GetWorld();\n    R.Game->External=false;R.Game->Seated=true;R.Cabin->Apply(*R.Game,1.f);\n'+body

def instrument(hud,sales):
    hud,sales=prior.instrument(hud,sales)
    hud='#include "WayfarerFlightVisuals.h"\n#include "WayfarerInstrument225.h"\n'+prior.trade.one(hud,'public:\nbool Click295',
        (HERE/'stability.inl').read_text('utf8')+'\npublic:\nbool Click295')
    needle='    if(!Fixture(TEXT("widget")))return {};'
    sales=prior.trade.one(sales,needle,'''    if(!Fixture(TEXT("timing296")))return {};
    Map Measurements;
    {
        auto Widget=SNew(SWayfarerClient).Runtime(&R).Font(Font);
        Measurements=Widget->Measure296();
    }
'''+needle)
    if OUT.name=='scene':
        hud+='\n'+cockpit_capture()+'\n'+(HERE/'panels.inl').read_text('utf8')
        sales=prior.trade.one(sales,'    if(Visual)return Make(','''    if(Visual)Ok &= CaptureCabin296(R,FPaths::GetPath(Picture))==0;
    if(Visual && Ok)Ok=CapturePanels296(*R.Game,Font,FPaths::GetPath(Picture));
    if(Visual)return Make(''')
    return hud,prior.trade.one(sales,'{"initialComparison",Projection}','{"stability",Measurements},{"initialComparison",Projection}')

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('phase',choices=('before','after','scene'))
    OUT=prior.trade.E/'Interface296'/a.parse_args().phase
    if OUT.name=='before' and (OUT/'verified.json').exists():
        a.error('The recorded pre-optimization baseline is frozen.')
    prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
    prior.trade.main(suite=sys.modules[__name__])
    report=prior.trade.read(Path(prior.trade.read(OUT/'verified.json')['native']))
    s=report['stability']
    assert s['ledgerProjection'] and not s['unexpectedRebuilds']
    if OUT.name=='after':
        assert s['turnUpdates600']==[600,0,0] and s['rampInvalidates'] and s['overheatTintInvalidates'] and s['faultTintInvalidates']
        assert s['buoyJitterSwitches']==0 and s['buoyCrossingsPassed']
    if OUT.name=='scene':
        verify_scene(prior.trade.read(OUT/'verified.json'))
