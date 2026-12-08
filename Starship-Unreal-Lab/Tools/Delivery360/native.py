"""Continue the measured BR-004 fixture through delivery, unload and recovery with NullRHI."""
import ctypes
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from UI295 import verify as prior

trade = prior.trade
OUT = trade.E / "Delivery360/native"
WIDGET = HERE / "widget.inl"
SOURCES = prior.SOURCES
CAPTURE = False
CAPTURE_REASON = "User is playing; NullRHI and Slate widget state only. No screenshot or visual acceptance."
BUILD_WAIT = 600
INPUT = trade.E / "Delivery360/loaded-seed.json"
INPUT_SHA = "f009c3a3dc820510a2a4c646ddd4ca611374aea9c12df328bb2a1a332e027153"

def instrument(hud, sales):
    hud = '#include "HAL/PlatformFileManager.h"\n#include "WayfarerMechanisms.h"\n' + hud
    hud = trade.one(hud,'if(WFPackageAudit::Requested())AuditButtons.Add(Id,AuditButtons.FindRef(Text));',
        'if(IsRunningCommandlet()||WFPackageAudit::Requested())AuditButtons.Add(Id,AuditButtons.FindRef(Text));')
    sales = sales[:sales.index('    if(!Fixture(TEXT("widget")))return {};')]
    sales = trade.one(sales,'auto Initial=M(Parse(Bytes),"finalState");',
        'auto Initial=Parse(Bytes);')
    sales = trade.one(sales,'return R.Save->Persist(D);',
        'bool Saved=R.Save->Persist(D);if(R.Game)R.Game->SaveStatusCode=R.Save->StatusCode;return Saved;')
    sales += """
    if(Visual||!Fixture(TEXT("delivery360")))return {};
    const auto Before=Json(Initial);
    R.ApplyFlightProfile();R.Game->Seated=true;R.Game->External=false;R.Game->Feet=FVector3f(1.3f,.08f,1.4f);
    auto UI=SNew(SWayfarerClient).Runtime(&R).Font(Font);
    auto Result=UI->Delivery360CPU();
    Set(Result,"readOnlyProjection",Before==Json(Initial));Set(Result,"receipts",List());
    return Result;
}
"""
    return hud,sales

def validate_native(report):
    assert report['passed'] and all(x['pass'] for x in report['checks'])
    assert report['finalState']['credits']==6073 and report['finalState']['stage']=='settled'
    return dict(cpuOnly=True,gpuVerified=False,checks=len(report['checks']),seedSha256=INPUT_SHA,
                shipAndCargoRuntime=True,shippingCrossProcessPending=True,framesPending=True)

if __name__ == '__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    assert trade.sha(INPUT) == INPUT_SHA
    # MAIN359's measured loadedState is a raw state snapshot. The fixture below
    # persists it through the real store before exercising any game commands.
    snapshot=trade.read(INPUT)
    assert snapshot['contract_terms']['instance']=='BR-004' and 'payload' not in snapshot
    prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
    trade.main(suite=sys.modules[__name__])
    assert trade.sha(INPUT) == INPUT_SHA
