"""Native rollback test for the payment write *after* a successful navigation checkpoint."""
import os
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from UI297 import verify as guards

trade=guards.trade
SOURCES=guards.SOURCES
WIDGET=guards.WIDGET
OUT=trade.E/'Berth305/r2/stability'
BUILD_WAIT=600
CAPTURE=False
CAPTURE_REASON='Full viewport acceptance is captured independently for the same revision.'
validate_native=guards.validate_native

def instrument(hud,sales):
    hud,sales=guards.instrument(hud,sales)
    trip=(HERE/'unload300.inl').read_text('utf8')
    trip=trade.one(trip,'    FWayfarerGameplay Game(Start,','    bool RejectPayment=false,CheckpointSaved=false,PaymentRefused=false;\n    FWayfarerGameplay Game(Start,')
    trip=trade.one(trip,'[&](const Map& D){return Store->Persist(D);}',r'''[&](const Map& D){
        if(RejectPayment&&S(D,"stage")==TEXT("settled")){PaymentRefused=true;return false;}
        const bool Saved=Store->Persist(D);if(RejectPayment)CheckpointSaved|=Saved;return Saved;
    }''')
    anchor='    auto Arrival=Clone(Game.Session.Data());'
    trip=trade.one(trip,anchor,anchor+r'''
    RejectPayment=true;
    if(Game.Act(TEXT("deliver"))||!CheckpointSaved||!PaymentRefused||Cargo.Busy()||Cargo.PendingUnits()!=0)return {};
    for(const auto State:{Game.Session.Data(),Store->Load()}){
        for(const auto Key:{"credits","paid","receipt","stage","economy"})
            if(!Equal(Get(Arrival,Key),Get(State,Key)))return {};
    }
    RejectPayment=false;
''')
    trip=trade.one(trip,'{"arrival",Arrival}','{"arrival",Arrival},{"checkpointSavedBeforeRefusal",CheckpointSaved},{"paymentWriteRefused",PaymentRefused}')
    needle='    if(!Fixture(TEXT("widget")))return {};'
    sales=trade.one(sales,needle,trip+'\n'+needle)
    sales=trade.one(sales,'{"receipts",Trades}','{"receipts",Trades},{"settlement305",Unload300}')
    return hud,sales

if __name__=='__main__':
    seed=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild/20261029-200714-340daa6c/Automation/Verification/save_processing268_156EE2F44112F97DC78B46BDEC424CDC/save_chain/campaign-unreal.json.upgrade-v11-a341f55b81d28399a3ec99b900a3f9301e7ec08ec880d4ddc926f1e290e01501'
    assert trade.sha(seed)=='e167d9612d18f9bb060f377a24a743c3fbc8ac8bfe737d8b495146f030e3aefd'
    os.environ['WF300_ORE_SEED']=str(seed)
    os.environ['WF300_BINDINGS']=str(trade.LAB/'SourceData/runtime-cargo-bindings.json')
    guards.NEGATIVE=False
    guards.suite296.OUT=Path('settlement305')
    guards.suite296.prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
    trade.main(suite=sys.modules[__name__])
