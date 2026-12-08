"""Isolated Shipping trip: one paid industrial job across a real freight voyage.

Uses the same launch, save, GPU and rollback guards as the normal-time docking test.
Never reads a personal save. The instrumentation exists only in the disposable host.
"""
import os, sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Flight287'))
import shipping_probe as ship
def seed():
    p=(Path(os.environ['TEMP'])/'WayfarerRuntimeBuild/20261029-200714-340daa6c/Automation/Verification'
       /'save_processing268_156EE2F44112F97DC78B46BDEC424CDC/save_chain'
       /'campaign-unreal.json.upgrade-v11-a341f55b81d28399a3ec99b900a3f9301e7ec08ec880d4ddc926f1e290e01501')
    assert ship.sha(p)=='e167d9612d18f9bb060f377a24a743c3fbc8ac8bfe737d8b495146f030e3aefd'
    return p

def instrument(s,changed,module,once):
    p=module/'WayfarerRuntime/Private/WayfarerPackageAudit.cpp'
    t='#include "WayfarerProcessing.h"\n#include "WayfarerFlightVisuals.h"\n'+p.read_text('utf-8-sig')
    t=once(t,'if(!FWayfarerSession::Valid(Initial)){', '''if(Phase==35){
            FString Bytes;if(!FFileHelper::LoadFileToString(Bytes,*(Directory/TEXT("industrial-seed.json"))))return false;
            Initial=FWayfarerSaveStore::Decode(Bytes);
        }
        if(!FWayfarerSession::Valid(Initial)){''')
    changed[p]=t.encode('utf-8')
    s=once(s,'auto& G=*R.Game;', '''static int Job=0,FeesPaid=0;static bool Booking=false,Returned=false;
    auto& G=*R.Game;''')
    s=once(s,'if(Phase==35){R.Execute(TEXT("port:relay"));R.Execute(TEXT("order:bulk"));R.Execute(TEXT("act:accept"));R.Execute(TEXT("act:load"));}', '''if(Phase==35){
            const auto Quote=G.Session.ProcessingQuote();Job=I(M(Quote,"event"),"id");const int Before=I(G.Session.Data(),"credits");
            if(!Check(TEXT("owned ore and current factory quote"),B(Quote,"ok")&&I(M(Quote,"event"),"fee")==80&&Job>0))return Result();
            if(!Check(TEXT("commission submitted exactly once before a real freight booking"),G.StartProcessing(Quote)&&!G.StartProcessing(Quote)&&Before-I(G.Session.Data(),"credits")==80))return Result();
            FeesPaid=80;
        }''')
    s=once(s,'Check(TEXT("X uses existing stop delegate")','''auto JobState=WFProcessing::Status(G.Session.Data());Job=I(JobState,"id");
            Check(TEXT("same industrial order survives process restart in space"),B(JobState,"active")&&Job>0&&I(JobState,"remaining")==2);
            Check(TEXT("X uses existing stop delegate")''')
    s=once(s,'if(T.Step==0&&!G.Cargo.Busy()){','''if(!Booking&&!G.Cargo.Busy()){
            Check(TEXT("real bulk contract and load after ore is unloaded"),G.ChooseDestination(TEXT("relay"))&&G.SelectOrder(TEXT("bulk"))&&G.Act(TEXT("accept"))&&G.Act(TEXT("load")));
            Booking=true;
        }
        if(Booking&&T.Step==0&&!G.Cargo.Busy()){''')
    s=once(s,'{"dockDistanceM",G.Flight.Distance()}', '{"flightArt",R.FlightVisuals?R.FlightVisuals->Inspect():Make({})},{"processing",WFProcessing::Status(G.Session.Data())},{"dockDistanceM",G.Flight.Distance()}')
    s=once(s,'{"images",T.Images}', '{"jobId",Job},{"feeAtBooking",FeesPaid},{"collectedAtHaven",Returned},{"images",T.Images}')
    s=once(s,'if(T.Step==3&&!G.Cargo.Busy()&&!T.Pending){','''if(T.Step==3&&!G.Cargo.Busy()&&!T.Pending){
            auto J=WFProcessing::Status(G.Session.Data());
            if(!Check(TEXT("freight settlement and exactly one industrial cycle at relay"),G.Session.Stage()==TEXT("settled")&&I(J,"remaining")==1&&!G.CollectProcessing(Job)))return Result();
            if(Locked==TEXT("cockpit")){
                if(!Check(TEXT("depart on real return voyage to factory"),G.ChooseDestination(TEXT("haven"))&&Press(P,EKeys::C)))return Result();
                T.Step=4;
            }
        }
        if(T.Step==4&&G.Session.Dock()==TEXT("haven")){
            auto J=WFProcessing::Status(G.Session.Data());const int Credits=I(G.Session.Data(),"credits");
            if(!Check(TEXT("two real port arrivals make original order collectible at its factory"),Job==I(J,"id")&&B(J,"ready")&&B(J,"canCollect")))return Result();
            if(!Check(TEXT("one collection for four parts and no second fee"),G.CollectProcessing(Job)&&!G.CollectProcessing(Job)&&I(G.Session.Data(),"credits")==Credits&&I(M(M(M(G.Session.Data(),"economy"),"hold"),"parts"),"units")==4))return Result();
            T.Step=5;Returned=true;
        }
        if(T.Step==5&&!G.Cargo.Busy()&&!T.Pending){
            FString Bytes;Check(TEXT("final disk has four paid parts and no unclaimed job"),G.PrepareExit()&&FFileHelper::LoadFileToString(Bytes,*R.Save->Path())&&Json(FWayfarerSaveStore::Decode(Bytes))==Json(G.Session.Data())&&!B(WFProcessing::Status(G.Session.Data()),"active"));
            return Result();
        }
        if(T.Step==3&&!G.Cargo.Busy()&&!T.Pending){''')
    return s

if __name__=='__main__':
    seed()
    ship.MOTION=sys.modules[__name__];ship.OUT=ship.E/'Flight291-20261101/shipping';ship.OLD=ship.E/'Dock288-20261101/normal'
    if sys.argv[1:]==['build']:ship.build()
    elif sys.argv[1:] in (['external'],['cockpit']):ship.render(sys.argv[1],1080,brake=True,replay=sys.argv[1]=='external')
    else:raise SystemExit('build | external | cockpit')
