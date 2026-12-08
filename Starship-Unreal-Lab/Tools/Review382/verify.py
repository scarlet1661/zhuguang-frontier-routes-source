"""CPU material identity/idempotence plus existing presentation and transaction regressions."""
import ctypes,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent))
from UI297 import verify as guards
trade=guards.trade
WIDGET=guards.WIDGET
SOURCES=guards.SOURCES+('Private/WayfarerMaterial378Audit.inl',)
OUT=trade.E/'Review382/native-client'
CAPTURE=False
CAPTURE_REASON='GPU comparison and normal Shipping verification are recorded separately.'
BUILD_WAIT=600

def instrument(hud,sales):
    hud,sales=guards.instrument(hud,sales)
    hud='#include "WayfarerCabinPresentation.h"\n#include "Materials/MaterialInstanceDynamic.h"\n#include "EngineUtils.h"\n#include "Components/StaticMeshComponent.h"\n'+hud
    sales=trade.one(sales,'Measurements=Widget->Measure296();','''Measurements=Widget->Measure296();
#include "WayfarerMaterial378Audit.inl"
        Set(Measurements,"material378",CheckMaterial378());
''')
    return hud,sales

def validate_native(report):
    result=guards.validate_native(report)
    assert report['stability']['material378']['passed'],report['stability']['material378']
    return dict(result,material378=report['stability']['material378'])

if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    def hashes():
        root=trade.LAB/trade.SOURCE
        return {p.relative_to(root).as_posix():trade.sha(p) for p in root.rglob('*') if p.is_file()}
    before=hashes()
    guards.NEGATIVE=False
    guards.suite296.OUT=Path('native382')
    guards.suite296.prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
    trade.main(suite=sys.modules[__name__])
    assert before==hashes()
    r=trade.read(OUT/'verified.json')
    trade.write(OUT.parent/'cpu.json',dict(passed=r['passed'],sourceHashes=before,verification=r))
