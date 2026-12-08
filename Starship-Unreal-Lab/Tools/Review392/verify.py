"""Compile the read-only adapter and compare its guards to native Execute, without GPU."""
import ctypes
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent))
from Review390 import verify as prior

guards=prior.guards
trade=prior.trade
WIDGET=prior.WIDGET
SOURCES=(*prior.SOURCES,'Public/WayfarerPracticePresentation.h','Private/WayfarerPracticePresentation.cpp')
OUT=trade.E/'Review392/native-client'
CAPTURE=False
CAPTURE_REASON='Read-only interface and native command guards; no new layout or GPU claim.'
BUILD_WAIT=600

def instrument(hud,sales):
    hud,sales=prior.instrument(hud,sales)
    hud='#include "WayfarerPracticePresentation.h"\n'+hud
    hud=trade.one(hud,'    Map AuditLayout()const{',(HERE/'HudNative.inl').read_text('utf8')+'\n    Map AuditLayout()const{')
    sales=trade.one(sales,'Measurements=Widget->Measure296();',
        'Measurements=Widget->Measure296();Set(Measurements,"practicePresentation392",Widget->VerifyPracticePresentation392());')
    return hud,sales

def validate_native(report):
    r=prior.validate_native(report)
    f=report['stability']['practicePresentation392']
    assert f['passed'],f
    return dict(r,practicePresentation392=f)

if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    def hashes():
        root=trade.LAB/trade.SOURCE
        return {p.relative_to(root).as_posix():trade.sha(p) for p in root.rglob('*') if p.is_file()}
    before=hashes()
    guards.NEGATIVE=False
    guards.suite296.OUT=Path('native392')
    guards.suite296.prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
    with prior.prior.prior.locker_assets():
        trade.main(suite=sys.modules[__name__])
    assert before==hashes(), 'Verification wrote production source'
    r=trade.read(OUT/'verified.json')
    trade.write(OUT.parent/'cpu.json',dict(passed=r['passed'],sourceHashes=before,verification=r))
