"""CPU lifecycle checks for the exact six secured straps and existing presentation guards."""
import ctypes,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent))
from UI297 import verify as guards
trade=guards.trade
WIDGET=guards.WIDGET
SOURCES=guards.SOURCES+('Private/WayfarerCargoPresentation.cpp','Public/WayfarerCargoPresentation.h',
    'Private/WayfarerCargoLabelPresentation.inl','Private/WayfarerCargoStraps384Audit.inl')
OUT=trade.E/'Review384/native-client'
CAPTURE=False
CAPTURE_REASON='Player game active; normal Shipping images require the separate GPU gate.'
BUILD_WAIT=600

def instrument(hud,sales):
    hud,sales=guards.instrument(hud,sales)
    hud='#include "Materials/MaterialInstanceDynamic.h"\n#include "Components/StaticMeshComponent.h"\n#include "Engine/StaticMesh.h"\n#include "UObject/UObjectIterator.h"\n#include "UObject/GarbageCollection.h"\n'+hud
    sales=trade.one(sales,'Measurements=Widget->Measure296();','''Measurements=Widget->Measure296();
#include "WayfarerCargoStraps384Audit.inl"
        Set(Measurements,"straps384",CheckCargoStraps384());
''')
    return hud,sales

def validate_native(report):
    result=guards.validate_native(report)
    assert report['stability']['straps384']['passed'],report['stability']['straps384']
    return dict(result,straps384=report['stability']['straps384'])

if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    def hashes():
        root=trade.LAB/trade.SOURCE
        return {p.relative_to(root).as_posix():trade.sha(p) for p in root.rglob('*') if p.is_file()}
    before=hashes()
    guards.NEGATIVE=False
    guards.suite296.OUT=Path('native384')
    guards.suite296.prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
    trade.main(suite=sys.modules[__name__])
    assert before==hashes()
    r=trade.read(OUT/'verified.json')
    trade.write(OUT.parent/'cpu.json',dict(passed=r['passed'],sourceHashes=before,verification=r))
