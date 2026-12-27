// Move funds back using a normal account withdrawal. Derive a live lane and
// run both schedules on in-memory branches before painting the original one.
if(Op==TEXT("state")&&Arg==TEXT("line368")){
    namespace L368=ZGCharter;
    auto out368=Make();
    const auto original368=Json(St);
    auto margin368=[&](){
        FWayfarerSession owner368(Clone(St),[](const Map&){return true;},[](int p368,int){return p368?18:99;});
        owner368.VesselCandidate=owner368.ShipbuildingCandidate=true;
        auto b368=WFEconomy::Company(M(owner368.Data(),"economy"));
        auto target368=TEXT("commissioned-1");
        if(!owner368.Mandate(WFEconomy::CharterQuote(owner368.Data(),L368::Withdraw,b368.Plan,2060,target368)).Ok)return false;
        b368.Plan.Lane=0;b368.Plan.Units=1;
        if(!owner368.Mandate(WFEconomy::CharterQuote(owner368.Data(),L368::Reassign,b368.Plan,0,target368)).Ok)return false;
        const auto start368=FWayfarerSaveStore::Encode(owner368.Data());
        if(!owner368.IsValid()||I(owner368.Data(),"credits")!=6607)return false;
        Set(out368,"line",start368);
        for(int trial368:{0,1}){
            FWayfarerSession fork368(Clone(owner368.Data()),[](const Map&){return true;},[](int p368,int){return p368?18:99;});
            fork368.VesselCandidate=fork368.ShipbuildingCandidate=true;
            auto eco368=M(fork368.Data(),"economy");
            auto before368=WFEconomy::Company(eco368);
            if(before368.Float!=640||before368.Stop||before368.Shipped||before368.Extra)return false;
            auto estimate368=ZGCapacity367::predict(WFEconomy::MandateView362(eco368),before368,0,trial368>0,
                [notes368=WFEconomy::Logbook(eco368)](ZGRegion::State& sector368,ZGRegion::Activity& movement368)mutable{
                    if(notes368.Support>0)ZGStrata::recover(notes368,sector368,movement368);
                });
            if(!estimate368.Valid)return false;
            const int first368=I(M(eco368,"industry"),"parts_produced");
            if(trial368&&!fork368.Mandate(WFEconomy::CharterQuote(fork368.Data(),L368::Expand,b368.Plan,0,target368)).Ok)return false;
            for(int shift368=0;shift368<16;++shift368)fork368.WorkDistrict(double(WFEconomy::ShiftDuration()));
            const auto end368=M(fork368.Data(),"economy");
            auto after368=WFEconomy::Company(end368);
            const int actual368=I(M(end368,"industry"),"parts_produced")-first368;
            Add(out368,"costs",Make({{"investment",trial368*640},{"made",actual368},{"extra",after368.Extra},
                {"signed",after368.Shipped},{"gross",after368.Turnover},{"net",after368.Net},{"predicted",estimate368.Delivered}}));
            if(!fork368.IsValid()||actual368!=estimate368.Total||estimate368.Overtime!=after368.Extra||
                estimate368.Delivered!=after368.Shipped||I(M(end368,"district"),"shift")!=84)return false;
        }
        return start368==FWayfarerSaveStore::Encode(owner368.Data());
    };
    Set(out368,"ok",margin368());Set(out368,"isolated",original368==Json(St));
    Packet->SetObjectField(TEXT("line368"),out368);
}