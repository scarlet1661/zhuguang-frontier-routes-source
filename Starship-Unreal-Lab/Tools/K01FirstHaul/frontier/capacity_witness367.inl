// Derive each 16-shift fork from a read-only, certified, pre-expansion account.
// Both schedules run Session::WorkDistrict, including normal deliveries and cash.
if(Op==TEXT("state")&&Arg==TEXT("plant367")){
    namespace Cost367=ZGCharter;
    auto report367=Make();
    const FString start367=Json(St);
    auto audit367=[&](bool invested367,bool running367){
        auto record367=Make();Add(report367,"variants",record367);
        Set(record367,"built",invested367);Set(record367,"running",running367);
        bool disk367=true;
        FWayfarerSession unit367(Clone(St),[&](const Map&){return disk367;},[](int p367,int){return p367?18:99;});
        unit367.VesselCandidate=unit367.ShipbuildingCandidate=true;
        auto eco367=[&](){return M(unit367.Data(),"economy");};
        auto company367=[&](){return WFEconomy::Company(eco367());};
        auto order367=[&](int opt367){
            return WFEconomy::CharterQuote(unit367.Data(),opt367,company367().Plan,0,TEXT("commissioned-1"));
        };
        auto factory367=[&](){return I(M(eco367(),"agriculture"),"food_produced");};
        if(!unit367.IsValid()||company367().Built||!company367().Stop||company367().Float!=2700)return false;
        if(running367&&!unit367.Mandate(order367(Cost367::Resume)).Ok)return false;
        auto before367=Json(unit367.Data());
        const auto prediction367=ZGCapacity367::predict(WFEconomy::MandateView362(eco367()),company367(),1,invested367,
            [note367=WFEconomy::Logbook(eco367())](ZGRegion::State& region367,ZGRegion::Activity& activity367)mutable{
                if(note367.Support>0)ZGStrata::recover(note367,region367,activity367);
            });
        if(!prediction367.Valid||before367!=Json(unit367.Data()))return false;
        const auto proposal367=order367(Cost367::Expand);
        if(invested367){
            disk367=false;
            if(unit367.Mandate(proposal367).Ok||before367!=Json(unit367.Data()))return false;
            disk367=true;
            if(!unit367.Mandate(proposal367).Ok||unit367.Mandate(proposal367).Ok||
                I(order367(Cost367::Expand),"reason")!=Cost367::NoInvestment||company367().Float!=2060)return false;
        }
        const int initial367=factory367();
        for(int j367=1;j367<=16;++j367){
            auto base367=company367();
            unit367.WorkDistrict(double(WFEconomy::ShiftDuration()));
            auto next367=company367();
            const int at367=I(M(eco367(),"district"),"shift");
            if(at367!=68+j367||!unit367.IsValid()||I(unit367.Data(),"credits")!=4547)return false;
            if(!running367&&(next367.Float!=(invested367?2060:2700)||next367.Net!=(invested367?-640:0)||next367.Turnover))return false;
            if(next367.Turnover!=base367.Turnover&&next367.Delivered!=at367)return false;
            Add(record367,"rows",Make({{"shift",at367},{"made",I(M(eco367(),"agriculture"),"last_output")},
                {"extra",next367.Extra-base367.Extra},{"fund",next367.Float},{"sale",next367.Turnover-base367.Turnover},
                {"delivered",next367.Delivered},{"units",next367.Shipped},{"net",next367.Net}}));
        }
        const auto encoded367=FWayfarerSaveStore::Encode(unit367.Data());
        const auto restored367=FWayfarerSaveStore::Decode(encoded367);
        if(!restored367||!FWayfarerSession::Valid(restored367))return false;
        ZGHistory363::Archive trail367;
        if(!WFEconomy::Statement363(restored367,trail367)||!trail367.balanced366(company367()))return false;
        Set(record367,"receipts",trail367.All.Count);Set(record367,"sales",trail367.All.Sales);
        Set(record367,"expense",trail367.All.Plant);
        Set(record367,"before",initial367);Set(record367,"after",factory367());
        Set(record367,"forecast",prediction367.Total);Set(record367,"bonus",prediction367.Overtime);
        for(const auto& turn367:trail367.Windows366){
            const auto& row367=turn367.Line[1];
            if(row367.At>68)Add(record367,"windows",Make({{"at",row367.At},{"supply",row367.Primary},
                {"free",row367.Space},{"extra",row367.Made},{"possible",row367.Potential}}));
        }
        if(invested367&&!running367)Set(report367,"example",encoded367);
        return prediction367.Total==factory367()-initial367&&prediction367.Overtime==company367().Extra
            &&trail367.All.Sales==company367().Turnover&&trail367.All.Plant==(invested367?640:0);
    };
    const bool ok367=audit367(false,false)&&audit367(true,false)&&audit367(false,true)&&audit367(true,true);
    Set(report367,"ok",ok367);Set(report367,"isolated",start367==Json(St));
    Packet->SetObjectField(TEXT("plant367"),report367);
}