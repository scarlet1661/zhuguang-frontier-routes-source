// Observer-only. Fixed independent replays; always on an in-memory clone.
if(Op==TEXT("state")&&Arg==TEXT("cold355")){
    auto replay355=[](const Map& seed355,int mode355,int route355,bool failed355)->Map{
        using namespace ZGChill355;
        auto report355=Make();
        auto expect355=[&](const char* k355,bool ok355){
            if(!ok355)Set(report355,"failed",k355);
            return ok355;
        };
        auto memory355=[](const Map&){return true;};
        auto dice355=[failed355](int32 lo355,int32 hi355){return hi355==100&&failed355?99:lo355;};
        FWayfarerSession sim355(Clone(seed355),memory355,dice355);
        auto econ355=[&](){return M(sim355.Data(),"economy");};
        auto med355=[&](){return M(M(econ355(),"hold"),"medicine");};
        auto funds355=[&](){return I(sim355.Data(),"credits");};
        auto reread355=[&](){return FWayfarerSaveStore::Decode(FWayfarerSaveStore::Encode(sim355.Data()));};
        if(!expect355("source",sim355.IsValid()&&sim355.Dock()==TEXT("haven")&&sim355.FreeFlight()&&!WFEconomy::Units(econ355())))return report355;
        const FString coldKey355=TEXT("profile_cold_chain");
        const bool ice355=mode355==1;
        const bool box355=mode355==2;
        if(ice355){
            if(!expect355("parts",sim355.Trade(sim355.Quote(TEXT("parts"),4,true)).Ok))return report355;
            if(!expect355("fit",sim355.Upgrade(sim355.UpgradeQuote(coldKey355)).Ok))return report355;
            if(!expect355("block_thermo",!B(WFEconomy::Switchboard(sim355.Data(),7),"ok")&&!sim355.Rewire(WFEconomy::Switchboard(sim355.Data(),7)).Ok))return report355;
        }
        if(box355){
            if(!expect355("thermo",sim355.Rewire(WFEconomy::Switchboard(sim355.Data(),7)).Ok))return report355;
            if(!expect355("block_ice",!B(sim355.UpgradeQuote(coldKey355),"ok")&&!sim355.Upgrade(sim355.UpgradeQuote(coldKey355)).Ok))return report355;
        }
        const FString target355=route355==0?TEXT("relay"):TEXT("meadow");
        if(!expect355("select",sim355.ChooseDestination(target355).Ok))return report355;
        auto offer355=sim355.Quote(TEXT("medicine"),4,true);
        if(!expect355("buy",sim355.Trade(offer355).Ok&&I(med355(),"units")==4&&sim355.IsValid()))return report355;
        auto before355=Json(sim355.Data());
        auto path355=Schedule(TEXT("haven"),target355,180.f,true);
        const int seconds355=path355.Seconds()+(route355==2?60:0);
        auto held355=Inspect(sim355.Data(),target355,4,N(med355(),"quality"),true);
        auto risk355=Estimate(held355,seconds355,ice355,box355);
        auto huge355=held355;huge355.Other=18;
        auto noRoom355=Estimate(huge355,seconds355,true,false);
        auto noSale355=Inspect(sim355.Data(),TEXT("mine_surface"),4,N(med355(),"quality"),true);
        if(!expect355("guard",!noRoom355.Fits&&!noRoom355.CanSell&&!Estimate(noSale355,seconds355,false,false).CanSell&&
            Json(sim355.Data())==before355))return report355;
        Set(report355,"launch",path355.Launch);Set(report355,"quantum_and_approach",path355.Cruise);
        Set(report355,"final",path355.Final);Set(report355,"seconds",seconds355);
        Set(report355,"target",target355);Set(report355,"mode",mode355);Set(report355,"fault",failed355);
        Set(report355,"before",funds355());Set(report355,"purchase",offer355);
        Set(report355,"low",risk355.Low);Set(report355,"high",risk355.High);
        Set(report355,"safe",risk355.Safe);Set(report355,"capacity",risk355.Space);
        Set(report355,"actual_space",WFEconomy::Capacity(econ355()));
        Set(report355,"min",risk355.Worst);Set(report355,"max",risk355.Best);
        Set(report355,"warm",risk355.Rate);Set(report355,"chance",held355.Chance);
        if(!expect355("route",path355.Seconds()>0&&risk355.CanSell&&risk355.Space==WFEconomy::Capacity(econ355())&&
            risk355.Rate==WFShipProfile::WarmRate(econ355(),held355.Grade)))return report355;
        auto undock355=Clone(M(sim355.Data(),"flight"));
        Set(undock355,"dock","");Set(undock355,"scene_context","haven");
        if(!expect355("depart",sim355.DepartFree(undock355,target355)))return report355;
        const int ticks355=seconds355*20;
        for(int j355=0;j355<ticks355;++j355)sim355.AdvanceVoyage(.05);
        auto actual355=N(med355(),"quality");
        Set(report355,"actual",actual355);
        Set(report355,"thermal",Clone(M(sim355.Data(),"voyage")));
        if(!expect355("quality",actual355+1.e-6>=risk355.Low&&actual355<=risk355.High+1.e-6&&
            WFCold::Broken(sim355.Data())==failed355&&sim355.IsValid()))return report355;
        if(!expect355("arrival",FrontierCases::position(sim355,target355)))return report355;
        auto sale355=sim355.Quote(TEXT("medicine"),4,false);Set(report355,"sale",sale355);
        if(!expect355("sale",sim355.Trade(sale355).Ok))return report355;
        auto paid355=I(sale355,"total");
        auto reopen355=reread355();
        Set(report355,"after",funds355());Set(report355,"receipt",A(econ355(),"ledger").Last()->AsObject());
        if(!expect355("ledger",reopen355&&I(reopen355,"credits")==funds355()&&paid355>=risk355.Worst&&paid355<=risk355.Best&&
            funds355()==I(report355,"before")+paid355&&!I(med355(),"units")&&!sim355.Trade(sale355).Ok&&sim355.IsValid()))return report355;
        Set(report355,"ok",true);return report355;
    };
    const auto unchanged355=Json(St);
    auto proof355=Make();
    for(int m355=0;m355<3;++m355)for(int n355=0;n355<3;++n355)for(int f355=0;f355<=1;++f355){
        proof355->SetObjectField(FString::Printf(TEXT("%d%d%d"),m355,n355,f355),replay355(St,m355,n355,f355!=0));
    }
    Set(proof355,"same",unchanged355==Json(St));
    Packet->SetObjectField(TEXT("cold355"),proof355);
}