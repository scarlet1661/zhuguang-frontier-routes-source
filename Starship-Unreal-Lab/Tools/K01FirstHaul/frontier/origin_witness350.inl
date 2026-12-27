// Observer-only. A fresh in-memory career. The caller can select only the
// experiment; this packet cannot import a ledger, mutate G or touch a profile.
if(Op==TEXT("state")&&(Arg==TEXT("origin350")||Arg==TEXT("mix350")||Arg==TEXT("jump350")||Arg==TEXT("direct350")||Arg==TEXT("pair350"))){
    auto experiment350=[](const FString& variant350)->Map{
        namespace SA=ZGAssay;
        using FTestPilot350=FWayfarerSession;
        auto stats=Make();
        bool canWrite=true;
        auto persist=[&](const Map&){return canWrite;};
        auto roll=[](int32,int32 high350){return high350-1;};
        const bool jump350=variant350==TEXT("jump350");
        const bool direct350=variant350==TEXT("direct350");
        const bool pair350=variant350==TEXT("pair350");
        const int outside=jump350?2:variant350==TEXT("mix350")?1:0;
        const int required=jump350?WFManufacturing::JumpInput:WFManufacturing::Input;
        const FString product=jump350?TEXT("jump_core_v1"):TEXT("cold_chain_v1");
        FTestPilot350 local(FTestPilot350::Initial(),persist,roll);
        local.InterstellarCandidate=true;
        auto verify350=[&](const char* k,bool good){
            Set(stats,k,good);
            if(!good){Set(stats,"failed",k);Set(stats,"balance",I(local.Data(),"credits"));}
            return good;
        };
        auto e=[&](){return M(local.Data(),"economy");};
        auto travel=[&](const TCHAR* to){
            return local.ChooseDestination(to).Ok&&FrontierCases::position(local,to)&&local.IsValid();
        };
        auto step=[&](int op350,int site350){
            return local.Prospect(op350,site350,I(M(e(),"district"),"shift"),I(M(e(),"assay"),"batch")).Ok;
        };
        auto reopen=[&](){return FWayfarerSaveStore::Decode(FWayfarerSaveStore::Encode(local.Data()));};
        auto parts=[&](){return I(M(M(e(),"hold"),"parts"),"units");};
        auto balance350=[&](){return I(local.Data(),"credits");};
        if(!verify350("source",local.SelectOrder(TEXT("mine_supply")).Ok&&local.Act(TEXT("accept")).Ok&&local.Act(TEXT("load")).Ok&&
            FrontierCases::position(local,local.DeliveryPort())&&local.Act(TEXT("deliver")).Ok&&local.PostFreight(8)&&
            local.Act(TEXT("next")).Ok&&FrontierCases::position(local,TEXT("haven"))&&Has(e(),"industry")&&parts()==0))return stats;
        if(outside&&!verify350("purchase",local.Trade(local.Quote(TEXT("parts"),outside,true)).Ok&&parts()==outside))return stats;
        const int lots350=pair350?2:1;
        for(int leg350=0;leg350<lots350;++leg350){
            if(!verify350("arrived",travel(TEXT("belt_mine"))))return stats;
            const int beforeCount=parts();
            // The opening concession yields 1, 3, 4, 5 or 6 units. No natural 2+2 split.
            const int need350=pair350?(leg350?1:3):required-outside;
            const int face350=SA::lease(WFEconomy::ProspectTime(local.Data()));
            int site350=-1,hole350=0;
            for(int j350=0;j350<4&&site350<0;++j350){
                const int candidate=(j350+leg350+1)%4;
                if(WFEconomy::ProspectLot(e()).Last[candidate]>=face350)continue;
                for(int line350=1;line350<=7;++line350){
                    const auto bed350=SA::face(candidate,face350,line350);
                    if(bed350.Units*bed350.Grade*SA::recovery(bed350.Waste,true)/10000/6600==need350){
                        site350=candidate;hole350=line350;break;
                    }
                }
            }
            if(!verify350("sample",site350>=0&&step(SA::BoreFirst+hole350-1,site350)))return stats;
            local.WorkQuay(16.);
            if(!verify350("hire",step(SA::ReadTray,site350)&&step(SA::Hire,site350)))return stats;
            local.WorkQuay(30.);
            if(!verify350("load",step(SA::Load,site350)&&!step(SA::Load,site350)&&step(SA::Mill,site350)))return stats;
            local.WorkQuay(18.);
            if(!verify350("pack",step(SA::Pack,site350)&&!step(SA::MakeParts,site350)&&travel(TEXT("haven"))))return stats;
            const auto feed=WFEconomy::ProspectLot(e());
            if(!verify350("heat",step(SA::MakeParts,site350)&&!step(SA::MakeParts,site350)&&
                !step(SA::Collect,site350)&&WFEconomy::DueFreight(local.Data())==feed.Units))return stats;
            if(!verify350("weigh",local.PostFreight(1)&&!local.PostFreight(1)&&!step(SA::Collect,site350)&&
                local.PostFreight(feed.Units)&&!step(SA::Collect,site350)&&bool(reopen())))return stats;
            local.WorkQuay(11.);
            if(!verify350("early",!step(SA::Collect,site350)))return stats;
            local.WorkQuay(1.);
            canWrite=false;
            const bool safe=!step(SA::Collect,site350)&&parts()==beforeCount;
            canWrite=true;
            if(!verify350("pickup",safe&&step(SA::Collect,site350)&&parts()==beforeCount+need350&&!step(SA::Collect,site350)&&bool(reopen())))return stats;
        }
        const auto quote350=Origin350(e(),jump350);
        if(!verify350("planned",quote350.OK&&!quote350.Started&&quote350.Veins.Num()==lots350&&quote350.Other==outside&&parts()==required))return stats;
        const int before350=balance350();
        if(direct350){
            const auto bid=local.UpgradeQuote(TEXT("profile_cold_chain"));
            if(!verify350("direct",local.Upgrade(bid).Ok&&!local.Upgrade(bid).Ok&&parts()==0&&balance350()==before350-300))return stats;
        }else{
            const auto quoteM=local.ManufacturingQuote(product);
            Set(stats,"offer",quoteM);
            const int id350=I(M(quoteM,"event"),"id");
            canWrite=false;
            const bool rejected=!local.StartManufacturing(quoteM).Ok&&parts()==required&&before350==balance350();
            canWrite=true;
            if(!verify350("start",rejected&&B(quoteM,"ok")&&local.StartManufacturing(quoteM).Ok&&!local.StartManufacturing(quoteM).Ok&&
                parts()==0&&balance350()==before350-I(quoteM,"price")&&!local.InstallManufacturedModule(id350).Ok))return stats;
            const auto job350=Origin350(e(),jump350);
            if(!verify350("working",job350.OK&&job350.Order==id350&&job350.Fit<0&&job350.Due-job350.Begin==2&&job350.Other==outside&&bool(reopen())))return stats;
            if(!verify350("transit",travel(TEXT("relay"))&&!local.InstallManufacturedModule(id350).Ok&&travel(TEXT("haven"))))return stats;
            const int lastBalance=balance350();
            canWrite=false;
            const bool kept=!local.InstallManufacturedModule(id350).Ok&&WFManufacturing::Occupied(e())&&lastBalance==balance350();
            canWrite=true;
            if(!verify350("retry",kept&&!local.InstallManufacturedModule(id350+1).Ok&&bool(reopen())))return stats;
            if(variant350==TEXT("origin350"))Set(stats,"ready",FWayfarerSaveStore::Encode(local.Data()));
            if(!verify350("fit",local.InstallManufacturedModule(id350).Ok&&!local.InstallManufacturedModule(id350).Ok&&
                lastBalance==balance350()&&!WFManufacturing::Occupied(e())&&parts()==0))return stats;
        }
        const auto reopened350=reopen();
        if(!verify350("reload",bool(reopened350)&&!B(local.ManufacturingQuote(product),"ok")&&local.IsValid()))return stats;
        FTestPilot350 again350(reopened350,persist,roll);
        const auto proof350=Origin350(M(again350.Data(),"economy"),jump350);
        if(!verify350("trace",proof350.OK&&proof350.Started&&proof350.Direct==direct350&&proof350.Money==balance350()&&
            proof350.Other==outside&&proof350.Veins.Num()==lots350&&proof350.Usable&&
            (direct350||proof350.Fit==proof350.Due)))return stats;
        int total350=proof350.Other;
        for(const auto& b350:proof350.Veins)total350+=b350.Used;
        if(!verify350("conservation",total350==required&&parts()==0&&
            !again350.Prospect(SA::Collect,proof350.Veins[0].Site,I(M(e(),"district"),"shift"),I(M(e(),"assay"),"batch")).Ok&&
            !again350.InstallManufacturedModule(proof350.Order).Ok&&again350.IsValid()))return stats;
        Set(stats,"fitted",FWayfarerSaveStore::Encode(again350.Data()));
        if(!jump350){
            const int available=balance350();
            if(!verify350("park",local.Upgrade(local.UpgradeQuote(TEXT("profile_freight"))).Ok&&
               !Origin350(e(),false).Usable&&WFShipProfile::OwnedCold(e())&&balance350()==available))return stats;
            if(!verify350("reuse",local.Upgrade(local.UpgradeQuote(TEXT("profile_cold_chain"))).Ok&&
               Origin350(e(),false).Usable&&Origin350(e(),false).Order==proof350.Order&&parts()==0&&balance350()==available&&bool(reopen())))return stats;
        }
        auto tamper=Clone(again350.Data());
        bool altered350=false;
        for(auto r350:A(M(tamper,"economy"),"ledger")){
            auto obj350=r350->AsObject();
            if(S(obj350,"kind")==TEXT("assay_work")&&I(obj350,"op")==SA::Collect){
                Set(obj350,"batch",4200);altered350=true;break;
            }
        }
        if(!verify350("tamper",altered350&&!FTestPilot350::Valid(tamper)))return stats;
        Set(stats,"ok",true);
        return stats;
    };
    Packet->SetObjectField(TEXT("origin350"),experiment350(Arg));
}