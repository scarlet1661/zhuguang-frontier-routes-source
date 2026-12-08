"""Continue the MAIN355 departure with real mechanisms and isolated persistent data."""
import ctypes
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from UI295 import verify as prior

trade = prior.trade
OUT = trade.E / 'Orders356/native'
WIDGET = HERE / 'widget.inl'
SOURCES = prior.SOURCES
CAPTURE = False
CAPTURE_REASON = 'User deferred GPU captures; NullRHI continuation only.'
BUILD_WAIT = 600
INPUT = trade.E / 'Orders356/departure-test-fixture.json'
INPUT_SHA = 'b9ceb5cbbe9a6cb3c587b08357f4221aa93cafe2711808c4d163d24b3c25ed0d'

def instrument(hud, sales):
    hud = '#include "HAL/PlatformFileManager.h"\n#include "WayfarerMechanisms.h"\n' + hud
    hud = trade.one(hud, 'if(WFPackageAudit::Requested())AuditButtons.Add(Id,AuditButtons.FindRef(Text));',
                    'if(IsRunningCommandlet()||WFPackageAudit::Requested())AuditButtons.Add(Id,AuditButtons.FindRef(Text));')
    # Reuse the prior two accepted-order regressions, adding the actual Slate
    # double-click event at the two changing action positions.
    orders = (HERE.parent/'Orders355/widget.inl').read_text(encoding='utf-8')
    orders = orders[orders.index('Map Orders355('):]
    orders = trade.one(orders,'    const auto AcceptedData=Json(G.Session.Data());FString Saved;',
        '''    if(!Test(TEXT("double-click accept cannot arm replacement load"),DoubleClickSafe356(TEXT("act:load"))&&!G.Cargo.Busy()))return Result();
    const auto AcceptedData=Json(G.Session.Data());FString Saved;''')
    orders = trade.one(orders,'    const auto LoadedData=Json(G.Session.Data());',
        '''    if(!Test(TEXT("double-click load cannot arm departure"),DoubleClickSafe356(TEXT("travel"))&&Refusal.IsEmpty()))return Result();
    const auto LoadedData=Json(G.Session.Data());''')
    hud = trade.one(hud,'    void PartsOutlets(', '\npublic:\n'+orders+'\n    void PartsOutlets(')
    sales = sales[:sales.index('    if(!Fixture(TEXT("widget")))return {};')]
    sales = trade.one(sales, 'auto Initial=M(Parse(Bytes),"finalState");',
                      'auto Initial=FWayfarerSaveStore::Decode(Bytes);')
    sales = trade.one(sales, 'return R.Save->Persist(D);',
                      'bool Saved=R.Save->Persist(D);if(R.Game)R.Game->SaveStatusCode=R.Save->StatusCode;return Saved;')
    sales += '''
    if(Visual||!Fixture(TEXT("return356")))return {};
    const auto OriginalInput=Initial;const auto Before=Json(Initial);
    R.ApplyFlightProfile();R.Game->Seated=true;R.Game->External=false;R.Game->Feet=FVector3f(1.3f,.08f,1.4f);
    auto UI=SNew(SWayfarerClient).Runtime(&R).Font(Font);
    auto Result=UI->Return356();
    FString MeadowBytes;
    if(!FFileHelper::LoadFileToString(MeadowBytes,TEXT("MEADOW_INPUT")))return {};
    Initial=FWayfarerSaveStore::Decode(MeadowBytes);List InputBranches;
    for(const FString Order:{FString(TEXT("meadow_return")),FString(TEXT("relief"))}){
        if(!Fixture(TEXT("input356_")+Order))return {};
        R.Game->Seated=true;R.Game->External=false;R.Game->Feet=FVector3f(1.3f,.08f,1.4f);
        auto OrdersUI=SNew(SWayfarerClient).Runtime(&R).Font(Font);
        auto Branch=OrdersUI->Orders355(Order);Set(Branch,"order",Order);
        Set(Result,"passed",B(Result,"passed")&&B(Branch,"passed"));InputBranches.Add(V(Branch).Data);
    }
    Set(Result,"inputBranches",InputBranches);
    Set(Result,"readOnlyProjection",Before==Json(OriginalInput));Set(Result,"receipts",List());
    return Result;
}
'''
    sales = sales.replace('MEADOW_INPUT',(trade.E/'Meadow353/shipping/1080/post-sale-test-fixture.json').as_posix())
    return hud, sales

def validate_native(report):
    assert report['passed'] and all(x['pass'] for x in report['checks'])
    branches=report['inputBranches']
    assert len(branches)==2 and all(b['passed'] and all(c['pass'] for c in b['checks']) for b in branches)
    return dict(cpuOnly=True, gpuVerified=False, checks=len(report['checks'])+sum(len(b['checks']) for b in branches),
                seedSha256=INPUT_SHA, framesPending=True)

if __name__ == '__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    assert trade.sha(INPUT) == INPUT_SHA
    prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
    trade.main(suite=sys.modules[__name__])
    assert trade.sha(INPUT) == INPUT_SHA
