"""Exercise the three workbenches, MAIN299 quote probes and MAIN297 guards on an isolated map."""
import os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from UI297 import verify as guards

trade=guards.trade
WIDGET=guards.WIDGET
SOURCES=guards.SOURCES
OUT=trade.E/'Workbench300'
CAPTURE=False  # Full-viewport acceptance is run by the guarded normal Shipping client.
CAPTURE_REASON='Full-viewport visuals are verified separately in the normal Shipping client.'
BUILD_WAIT=600
def validate_native(report):
    result=guards.validate_native(report)
    rows=report['unloadC4']['phaseSamples']
    phase=[r['phase'] for r in rows]
    assert phase==[1,2,3,4,1,2,3,4,1,2,3,5,0],phase
    for i,(slot,remaining,load,onboard,z) in enumerate(((1,20,8,24,3.8),(2,12,8,16,3.8),(4,4,4,8,5.8))):
        start,grip,carry,drop,park=rows[i*4:i*4+5]
        assert [x['slot'] for x in (start,grip,carry,drop)]==[slot]*4
        assert [x['remaining'] for x in (start,grip,carry,drop)]==[remaining,remaining,remaining,remaining-load]
        assert [x['onBoard'] for x in (start,grip,carry,drop)]==[onboard,onboard,onboard-load,onboard-load]
        for a,b,t in ((start,grip,.55+7.8/1.7+z/2.5),(grip,carry,.65),(carry,drop,12.9),(drop,park,.55+2.7/1.7)):
            assert abs(b['s']-a['s']-t)<.01,(slot,a,b,t)
    return dict(result,unloadTracePassed=True)

def instrument(hud,sales):
    hud,sales=guards.instrument(hud,sales)
    sales=trade.one(sales,'    if(!Fixture(TEXT("widget")))return {};',(HERE/'unload300.inl').read_text('utf8')+'\n    if(!Fixture(TEXT("widget")))return {};')
    sales=trade.one(sales,'{"receipts",Trades}','{"receipts",Trades},{"unloadC4",Unload300}')
    marker='    const FString Before=Json(R.Game->Session.Data());'
    sales=trade.one(sales,marker,marker+'''
    const auto Data=R.Game->Session.Data(),Economy=M(Data,"economy");List Parts;
    for(int Units=1;Units<=4;++Units){
        const auto Q=R.Game->Session.Quote(TEXT("parts"),Units,false);
        Parts.Add(V(Make({{"qty",Units},{"sell",I(Q,"total")},{"cost",I(Q,"cost")},{"ports",WFTradeRoutes::Parts(Data,Units)}})).Data);
    }
    Map Prices=Make({{"cycle",I(M(Economy,"market"),"cycle")},{"parts",Parts}});
    for(FString Good:{TEXT("water"),TEXT("medicine"),TEXT("food")}){
        Set(Prices,TCHAR_TO_UTF8(*Good),Make({{"stock",WFEconomy::Stock(Economy,TEXT("haven"),Good)},{"buy4",R.Game->Session.Quote(Good,4,true)}}));
    }
''')
    return hud,trade.one(sales,'{"initialComparison",Projection}','{"pricesC3",Prices},{"initialComparison",Projection}')
if __name__=='__main__':
    seed=(Path(os.environ['TEMP'])/'WayfarerRuntimeBuild/20261029-200714-340daa6c/Automation/Verification/save_processing268_156EE2F44112F97DC78B46BDEC424CDC/save_chain/campaign-unreal.json.upgrade-v11-a341f55b81d28399a3ec99b900a3f9301e7ec08ec880d4ddc926f1e290e01501')
    assert trade.sha(seed)=='e167d9612d18f9bb060f377a24a743c3fbc8ac8bfe737d8b495146f030e3aefd'
    os.environ['WF300_ORE_SEED']=str(seed)
    os.environ['WF300_BINDINGS']=str(trade.LAB/'SourceData/runtime-cargo-bindings.json')
    guards.NEGATIVE=False
    guards.suite296.OUT=Path('native298')
    guards.suite296.prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
    trade.main(suite=sys.modules[__name__])
