"""Read the frozen Meadow353 save and exercise current F2 buttons with NullRHI."""
import ctypes
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from UI295 import verify as prior

trade = prior.trade
OUT = trade.E / "Orders355/native"
WIDGET = HERE / "widget.inl"
SOURCES = prior.SOURCES
CAPTURE = False
CAPTURE_REASON = "User is playing; NullRHI and Slate widget state only. No screenshot or visual acceptance."
BUILD_WAIT = 600
INPUT = trade.E / "Meadow353/shipping/1080/post-sale-test-fixture.json"
INPUT_SHA = "3bc190267522d27623d08ceeb99f7d46ea766968f7835b73d5b88dadf5e2c9f6"

def instrument(hud, sales):
    for old, new in (
        ('if(WFPackageAudit::Requested())AuditButtons.Add(Id,AuditButtons.FindRef(Text));',
         'if(IsRunningCommandlet()||WFPackageAudit::Requested())AuditButtons.Add(Id,AuditButtons.FindRef(Text));'),
    ):
        hud = trade.one(hud, old, new)
    sales = sales[:sales.index('    if(!Fixture(TEXT("widget")))return {};')]
    sales = trade.one(sales, 'auto Initial=M(Parse(Bytes),"finalState");',
                      'auto Initial=FWayfarerSaveStore::Decode(Bytes);')
    sales += '''
    if(Visual)return {};
    const auto Before=Json(Initial);
    List Branches;bool Passed=true;
    for(const FString Order:{FString(TEXT("meadow_return")),FString(TEXT("relief"))}){
        if(!Fixture(TEXT("orders355_")+Order))return {};
        R.Game->Seated=true;R.Game->External=false;R.Game->Feet=FVector3f(1.3f,.08f,1.4f);
        auto UI=SNew(SWayfarerClient).Runtime(&R).Font(Font);
        auto Branch=UI->Orders355(Order);Set(Branch,"order",Order);
        Passed &= B(Branch,"passed");Branches.Add(V(Branch).Data);
    }
    auto Result=Make({{"passed",Passed},{"branches",Branches}});
    Set(Result,"readOnlyProjection",Before==Json(Initial));
    Set(Result,"receipts",List());
    return Result;
}
'''
    return hud, sales

def validate_native(report):
    assert report['passed'] and len(report['branches'])==2
    for branch in report['branches']:
        assert branch['passed'] and all(x['pass'] for x in branch['checks'])
        assert [x['id'] for x in branch['offers']] == ['meadow_return','relief','bulk','medical','cold_bulk']
    return dict(seedSha256=INPUT_SHA, cpuOnly=True, gpuVerified=False,
                framesPending=True, checks=sum(len(x['checks']) for x in report['branches']))

if __name__ == '__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    assert trade.sha(INPUT) == INPUT_SHA
    prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
    trade.main(suite=sys.modules[__name__])
    assert trade.sha(INPUT) == INPUT_SHA
