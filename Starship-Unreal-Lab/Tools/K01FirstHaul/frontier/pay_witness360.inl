// Independent fixtures only. Exercise actual payroll, replay and account mutations.
// Never copy the live player's content to a test profile.
if(Op==TEXT("state")&&Arg==TEXT("pay360")){
    const FString initial360=Json(St);
    const auto report360=Make();
    const auto sink360=[](const Map&){return true;};
    const auto dice360=[](int lo360,int){return lo360==0?99:18;};
    auto reopen360=[](const Map& d360){
        return FWayfarerSaveStore::Decode(FWayfarerSaveStore::Encode(d360));
    };
    auto save360=[](FWayfarerSession& s360,const FString& p360,bool free360=false){
        auto flight360=FWayfarerSession::FlightFrom(s360.Data());
        flight360.Dock=p360;
        if(!p360.IsEmpty()){
            flight360.SceneContext=p360;
            flight360.Position=FWayfarerFlight::Port(p360);
        }
        const auto row360=FWayfarerSession::FlightData(flight360);
        return free360?s360.DepartFree(row360,TEXT("relay")):s360.SaveFlight(row360);
    };
    // A supported legacy initial ledger plus correctly quoted purchases.
    // Never edit an employee's balance or bypass the campaign validator.
    auto funded360=[](int wanted360)->Map{
        for(int opening360:{1,2,3})for(bool dynamic360:{true,false}){
            auto seed360=FWayfarerSession::Initial();
            List paid360;
            for(int j360=1;j360<=opening360;++j360)paid360.Add(V(FString::Printf(TEXT("BR-%03d"),j360)).Data);
            Set(seed360,"serial",opening360+1);Set(seed360,"credits",1010*opening360);Set(seed360,"paid",paid360);
            const auto market360=WFEconomy::Initial(1010*opening360,paid360,dynamic360);
            Set(seed360,"economy",market360);
            if(!FWayfarerSession::Valid(seed360))continue;
            const auto goods360=WFEconomy::Goods(market360);
            TArray<int> choices360;choices360.Init(0,goods360.Num());
            TFunction<Map(int,int,int)> solve360;
            solve360=[&](int idx360,int left360,int sum360)->Map{
                if(idx360==goods360.Num()){
                    if(sum360)return {};
                    auto result360=Clone(seed360);
                    for(int m360=0;m360<goods360.Num();++m360)if(choices360[m360]){
                        auto price360=WFEconomy::Quote(result360,goods360[m360],choices360[m360],true);
                        if(!B(price360,"ok"))return {};
                        WFEconomy::ApplyTrade(result360,price360);
                    }
                    if(I(result360,"credits")==wanted360&&FWayfarerSession::Valid(result360))return result360;
                    return {};
                }
                const auto& good360=goods360[idx360];
                const int cap360=WFEconomy::CanTrade(market360,TEXT("haven"),good360,true)?
                    FMath::Min(left360,WFEconomy::Stock(market360,TEXT("haven"),good360)):0;
                for(int units360=0;units360<=cap360;++units360){
                    const int price360=units360?WFEconomy::TradeTotal(market360,TEXT("haven"),good360,units360,true):0;
                    if(price360>sum360)break;
                    choices360[idx360]=units360;
                    if(auto solved360=solve360(idx360+1,left360-units360,sum360-price360))return solved360;
                }
                return {};
            };
            if(auto got360=solve360(0,WFEconomy::Capacity(market360),1010*opening360-wanted360))return got360;
        }
        return {};
    };
    for(int balance360:{79,80}){
        const auto sample360=Make();
        Set(report360,balance360==79?"short":"exact",sample360);
        const auto funding360=funded360(balance360);
        if(!funding360)continue;
        bool writable360=true;
        FWayfarerSession one360(funding360,[&](const Map&){return writable360;},dice360);
        if(!one360.HireEngineer().Ok)continue;
        Set(sample360,"dock",FWayfarerSaveStore::Encode(one360.Data()));
        const auto prior360=Json(one360.Data());
        writable360=false;
        Set(sample360,"failed",!save360(one360,TEXT(""),true)&&prior360==Json(one360.Data()));
        writable360=true;
        const bool out360=save360(one360,TEXT(""),true);
        Set(sample360,"depart",out360);
        Set(sample360,"unchanged",prior360==Json(one360.Data()));
        if(!out360)continue;
        Set(sample360,"air",FWayfarerSaveStore::Encode(one360.Data()));
        auto reloaded360=reopen360(one360.Data());
        if(!reloaded360||!FWayfarerSession::Valid(reloaded360))continue;
        FWayfarerSession two360(reloaded360,[&](const Map&){return writable360;},dice360);
        bool all360=!two360.DismissEngineer().Ok;
        for(int k360=0;k360<5;++k360)all360=save360(two360,TEXT(""))&&all360;
        Set(sample360,"continued",all360);
        const auto before360=Json(two360.Data());
        writable360=false;
        Set(sample360,"held",!save360(two360,TEXT("haven"))&&before360==Json(two360.Data()));
        writable360=true;
        if(!save360(two360,TEXT("haven"))||!save360(two360,TEXT("haven")))continue;
        Set(sample360,"returned",FWayfarerSaveStore::Encode(two360.Data()));
        auto broken360=Clone(two360.Data());Set(M(broken360,"engineer"),"escrow",80);
        auto dupe360=Clone(two360.Data());
        const auto journal360=A(M(dupe360,"economy"),"ledger");
        for(const auto& value360:journal360){
            auto event360=value360->AsObject();
            if(S(event360,"kind")==TEXT("crew_paid")){Add(M(dupe360,"economy"),"ledger",Clone(event360));break;}
        }
        Set(sample360,"reject",!FWayfarerSession::Valid(broken360)&&!FWayfarerSession::Valid(dupe360));
        if(!two360.ConfigureEngineer(true,true,120).Ok||!two360.DismissEngineer().Ok||!two360.HireEngineer().Ok)continue;
        Set(sample360,"new",FWayfarerSaveStore::Encode(two360.Data()));
    }
    {
        FWayfarerSession shift360(FWayfarerSession::Initial(),sink360,dice360);
        shift360.InterstellarCandidate=true;shift360.WorkDistrict(.01);
        const auto rev360=[&](){return I(M(M(shift360.Data(),"economy"),"watch"),"rev");};
        if(shift360.HireEngineer().Ok&&shift360.Shipwatch(4,rev360()).Ok){
            const int stale360=rev360();
            const bool busy360=!shift360.DismissEngineer().Ok;
            if(shift360.Shipwatch(5,stale360).Ok&&shift360.DismissEngineer().Ok&&shift360.HireEngineer().Ok
                &&shift360.Shipwatch(4,rev360()).Ok){
                const auto move360=Json(shift360.Data());
                FString watchNote360;
                auto old360=Clone(shift360.Data()),current360=Clone(shift360.Data());
                Set(report360,"handover",busy360&&!shift360.Shipwatch(5,stale360).Ok&&move360==Json(shift360.Data())
                    &&!WFEconomy::WatchAction(old360,6,stale360,watchNote360)&&move360==Json(old360)
                    &&WFEconomy::WatchAction(current360,6,rev360(),watchNote360));
                Set(report360,"duty",FWayfarerSaveStore::Encode(shift360.Data()));
            }
        }
    }
    for(bool issued360:{false,true}){
        auto probe360=Make();Set(report360,issued360?"fitting":"pickup",probe360);
        FWayfarerSession pump360(WFPackageAudit::SyntheticSeed(),sink360,dice360);
        if(!pump360.HireEngineer().Ok||!pump360.ConfigureEngineer(true,true,120).Ok||
          !pump360.SelectOrder(TEXT("medical")).Ok||!pump360.Act(TEXT("accept")).Ok||
          !pump360.Act(TEXT("load")).Ok||!save360(pump360,TEXT("")))continue;
        pump360.AdvanceVoyage(20.);
        auto work360=[](FWayfarerSession& s360,const FString& place360,int n360){
            for(int i360=0;i360<n360;++i360)if(!s360.AdvanceEngineer(1.,{place360,true,false}).Ok)return false;
            return true;
        };
        if(!work360(pump360,TEXT("engineering"),4))continue;
        if(issued360&&(!work360(pump360,TEXT("equipment"),1)||!work360(pump360,TEXT("pump"),3)))continue;
        Set(probe360,"before",FWayfarerSaveStore::Encode(pump360.Data()));
        if(!pump360.ConfigureEngineer(true,false,0,false).Ok)continue;
        auto frozen360=reopen360(pump360.Data());
        if(!frozen360||!FWayfarerSession::Valid(frozen360))continue;
        FWayfarerSession again360(frozen360,sink360,dice360);
        const auto origin360=I(again360.Data(),"credits");
        if(!work360(again360,issued360?TEXT("pump"):TEXT("equipment"),10))continue;
        Set(probe360,"after",FWayfarerSaveStore::Encode(again360.Data()));
        if(!again360.ConfigureEngineer(true,true,120,false).Ok)continue;
        if(!issued360&&!work360(again360,TEXT("equipment"),1))continue;
        if(!work360(again360,TEXT("pump"),3))continue;
        Set(probe360,"notEarly",I(M(again360.Data(),"voyage"),"parts")==0);
        if(!work360(again360,TEXT("pump"),6))continue;
        Set(probe360,"still",origin360==I(again360.Data(),"credits"));
        Set(probe360,"finish",FWayfarerSaveStore::Encode(again360.Data()));
    }
    Set(report360,"isolated",initial360==Json(St));
    Packet->SetObjectField(TEXT("pay360"),report360);
}
