// All mutations below use a synthetic two-hull pilot copy. The settlement,
 // district, save and journal checks are the same ones run for the live book.
if(Op==TEXT("state")&&Arg==TEXT("lease364")){
    namespace Ch364=ZGCharter;
    const auto result364=Make();
    const FString orig364=Json(St);
    auto full364=[&](){
        if(I(St,"credits")!=7247||I(M(M(St,"economy"),"district"),"shift")!=68)return false;
        bool disk364=true;
        FWayfarerSession trial364(Clone(St),[&](const Map&){return disk364;},[](int low364,int){return low364?18:99;});
        trial364.VesselCandidate=trial364.ShipbuildingCandidate=true;
        Ch364::Terms terms364{2,3,400,1,0,12,0};
        const auto book364=[&](){return WFEconomy::Company(M(trial364.Data(),"economy"));};
        auto quote364=[&](int action364,int amount364=0){
            return WFEconomy::CharterQuote(trial364.Data(),action364,terms364,amount364,TEXT("commissioned-1"));
        };
        auto apply364=[&](int action364,int value364=0){
            const auto row364=quote364(action364,value364);
            if(!trial364.Mandate(row364).Ok){
                Set(result364,"failed",action364);Set(result364,"reason",I(row364,"reason"));return false;
            }
            return trial364.IsValid()&&!trial364.Mandate(row364).Ok;
        };
        if(!apply364(Ch364::Commission,2700)||!apply364(Ch364::Pause))return false;
        const auto entry364=Json(trial364.Data());
        const auto pre364=quote364(Ch364::Rent);
        Set(result364,"preflight",I(pre364,"float")==2682&&entry364==Json(trial364.Data()));
        if(!apply364(Ch364::Rent)||!apply364(Ch364::BuyLot,8)||!apply364(Ch364::Expand)
            ||!apply364(Ch364::Withdraw,book364().Float))return false;
        auto at364=[&](){return I(M(M(trial364.Data(),"economy"),"district"),"shift");};
        auto visit364=[&](int shift364){
            if(shift364<=at364())return false;
            trial364.WorkDistrict((shift364-at364())*double(WFEconomy::ShiftDuration()));
            if(at364()!=shift364||!trial364.IsValid())return false;
            const auto encoded364=FWayfarerSaveStore::Encode(trial364.Data());
            const auto back364=FWayfarerSaveStore::Decode(encoded364);
            if(!back364||!FWayfarerSession::Valid(back364))return false;
            const auto e364=M(back364,"economy");
            auto b364=WFEconomy::Company(e364);
            const auto regional364=WFEconomy::MandateView362(e364);
            const auto turn364=ZGLease364::estimate(regional364,b364);
            const int n364=ZGLease364::portion(regional364,b364);
            Add(result364,"visits",Make({{"at",shift364},{"stored",b364.Stored},{"basis",b364.Basis},{"end",b364.End},
                {"net",b364.Net},{"wallet",I(back364,"credits")},{"fund",b364.Float},{"free",ZGLease364::opening(regional364,b364)},
                {"steps",turn364.Steps},{"lot",turn364.Units},{"rent",I(quote364(Ch364::Rent),"reason")},
                {"all",I(quote364(Ch364::ClearLot),"reason")},{"amount",n364},{"receivable",I(quote364(Ch364::ClearLot,n364),"float")}}));
            if(shift364==84)Set(result364,"full",encoded364);
            if(shift364==85)Set(result364,"room",encoded364);
            return encoded364==FWayfarerSaveStore::Encode(trial364.Data());
        };
        for(int day364:{75,76,77,84,85})if(!visit364(day364))return false;
        const auto offer364=quote364(Ch364::ClearLot,1);
        const auto changed364=Clone(offer364);
        Set(changed364,"basis",1);
        auto saved364=FWayfarerSaveStore::Encode(trial364.Data());
        bool ok364=!trial364.Mandate(changed364).Ok&&!trial364.Mandate(quote364(Ch364::ClearLot,2)).Ok;
        disk364=false;
        ok364=ok364&&!trial364.Mandate(offer364).Ok&&saved364==FWayfarerSaveStore::Encode(trial364.Data());
        disk364=true;
        Set(result364,"atomic",ok364);
        if(!ok364||!apply364(Ch364::ClearLot,1)||!visit364(86))return false;
        for(int k364=0;k364<16&&book364().Stored;k364++){
            const auto b364=book364();
            const auto x364=WFEconomy::MandateView362(M(trial364.Data(),"economy"));
            if(ZGLease364::opening(x364,b364)>0&&!apply364(Ch364::ClearLot,ZGLease364::portion(x364,b364)))return false;
            if(book364().Stored&&!visit364(at364()+1))return false;
        }
        if(book364().Stored||!apply364(Ch364::Release))return false;
        auto coded364=FWayfarerSaveStore::Encode(trial364.Data());
        auto end364=FWayfarerSaveStore::Decode(coded364);
        ZGHistory363::Archive audit364;
        if(!end364||!FWayfarerSession::Valid(end364)||!WFEconomy::Statement363(end364,audit364))return false;
        // Only send the settlement fields. The complete save was checked above.
        auto finish364=M(end364,"economy");
        auto slim364=Make({{"credits",I(end364,"credits")},{"charter",M(finish364,"charter")}});
        for(const auto& value364:A(finish364,"ledger")){
            const auto row364=value364->AsObject();
            if(S(row364,"kind")==TEXT("charter_order")&&I(row364,"at")>=85)Add(slim364,"sales",row364);
        }
        Set(result364,"settled",Json(slim364));Set(result364,"net",audit364.All.profit());
        return true;
    };
    Set(result364,"ok",full364());Set(result364,"isolated",orig364==Json(St));
    Packet->SetObjectField(TEXT("lease364"),result364);
}
