"""Supply Claude with real cockpit snapshots and ordinary local trade-save timings."""
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from UI297 import verify as guards

trade=guards.trade
OUT=trade.E/'Helm301'
WIDGET=guards.WIDGET
SOURCES=guards.SOURCES
BUILD_WAIT=600
CAPTURE=False
CAPTURE_REASON='Read-only flight presentation and trade callback measurement in a synthetic game world.'

def instrument(hud,sales):
    hud,_=guards.instrument(hud,sales)
    sales=sales.split('    if(!Fixture(TEXT("widget")))return {};')[0]
    sales=trade.one(sales,'    auto Fixture=', '    TArray<double> Writes;\n    auto Fixture=')
    sales=trade.one(sales,'[&R](const Map& D){return R.Save->Persist(D);}',
        '[&R,&Writes](const Map& D){double Start=FPlatformTime::Seconds();const bool Ok=R.Save->Persist(D);Writes.Add((FPlatformTime::Seconds()-Start)*1000.);return Ok;}')
    return hud,sales+(HERE/'helm301.inl').read_text('utf8')

if __name__=='__main__':
    guards.NEGATIVE=False
    guards.suite296.OUT=Path('helm301')
    guards.suite296.prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
    trade.main(suite=sys.modules[__name__])
