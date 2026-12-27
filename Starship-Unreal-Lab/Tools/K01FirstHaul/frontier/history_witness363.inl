// Only an independent, already valid two-ship career is accepted here.
if(Op==TEXT("state")&&Arg==TEXT("history363")){
    namespace Ch363=ZGCharter;
    const auto probe363=Make();
    const auto initial363=Json(St);
    auto stage363=Clone(St);
    const auto sink363=[](const Map&){return true;};
    const auto draw363=[](int lo363,int){return lo363==0?99:18;};
    auto measure363=[&](const char* key363){
        auto block363=Make();Set(probe363,key363,block363);
        if(!stage363)return false;
        auto before363=Json(stage363);
        ZGHistory363::Archive archive363;
        const double start363=FPlatformTime::Seconds();
        if(!WFEconomy::Statement363(stage363,archive363))return false;
        Set(block363,"readMs",(FPlatformTime::Seconds()-start363)*1000.);
        auto source363=archive363.Source;
        if(!WFEconomy::Statement363(stage363,archive363)||source363!=archive363.Source||before363!=Json(stage363))return false;
        auto eco363=M(stage363,"economy"),log363=M(eco363,"charter");
        Set(block363,"last",A(log363,"paid").Num());Set(block363,"count",archive363.All.Count);
        Set(block363,"net",archive363.All.profit());Set(block363,"shift",I(M(eco363,"district"),"shift"));
        Set(block363,"cash",I(stage363,"credits"));Set(block363,"book",Get(log363,"state"));
        for(const auto& boat363:archive363.Ships){
            const auto& sum363=boat363.Sum;
            const auto v363=Make({{"ship",boat363.Id},{"count",sum363.Count},{"goods",sum363.Goods},{"sold",sum363.Sales},
                {"wages",sum363.Payroll},{"hire",sum363.Hire},{"rent",sum363.Lease},{"investment",sum363.Plant},
                {"clear",sum363.Liquidation},{"in",int(sum363.WalletIn)},{"out",int(sum363.WalletOut)},{"net",sum363.profit()}});
            for(const auto& path363:boat363.Routes){
                auto row363=Make({{"lane",path363.Lane},{"net",path363.Sum.profit()},{"issue",path363.Issue},
                                  {"at",path363.At},{"line",path363.Line}});
                for(const auto& g363:path363.Trips)
                    Add(row363,"trips",Make({{"start",g363.Start},{"end",g363.End},{"line",g363.Line},{"units",g363.Units},
                        {"cost",g363.Cost},{"sales",g363.Sales},{"wages",g363.Payroll},{"hire",g363.Hire},{"net",g363.profit()}}));
                Add(v363,"routes",row363);
            }
            Add(block363,"ships",v363);
        }
        // Reject a changed source row and invalidate even a warm statement.
        auto bad363=Clone(stage363);
        auto rows363=A(M(bad363,"economy"),"ledger");
        bool changed363=false;
        for(const auto& raw363:rows363){
            auto r363=raw363->AsObject();
            if(S(r363,"kind")==TEXT("charter_order")){
                Set(r363,"delta",I(r363,"delta")+1);changed363=true;break;
            }
        }
        Set(block363,"badRejected",changed363&&!WFEconomy::Statement363(bad363,archive363)&&archive363.Ships.IsEmpty());
        Set(block363,"unchanged",before363==Json(stage363));
        return true;
    };
    auto run363=[&](int phase363,int until363,const char* key363){
        if(!stage363)return false;
        FWayfarerSession trial363(stage363,sink363,draw363);
        trial363.VesselCandidate=trial363.ShipbuildingCandidate=true;
        auto economy363=[&](){return M(trial363.Data(),"economy");};
        auto go363=[&](int shift363){
            const int from363=I(M(economy363(),"district"),"shift");
            if(shift363<=from363||shift363-from363>60)return false;
            trial363.WorkDistrict(double(shift363-from363)*WFEconomy::ShiftDuration());
            return I(M(economy363(),"district"),"shift")==shift363&&trial363.IsValid();
        };
        auto sign363=[&](int type363,int amount363,int cap363=400){
            auto b363=WFEconomy::Company(economy363());
            const FString id363=type363==Ch363::Commission?
                (phase363==2?TEXT("leased_shuttle"):TEXT("commissioned-1")):
                S(M(economy363(),"charter"),"target");
            auto p363=b363.Plan;
            if(type363==Ch363::Commission||type363==Ch363::Reassign)
                p363={phase363==3?2:4,2,cap363,1,0,12,0};
            const auto q363=WFEconomy::CharterQuote(trial363.Data(),type363,p363,amount363,id363);
            if(!trial363.Mandate(q363).Ok||!trial363.IsValid()){
                Set(probe363,"order",type363);Set(probe363,"error",I(q363,"reason"));return false;
            }
            return true;
        };
        Set(probe363,"target",until363);
        if(phase363==1){
            if(!sign363(Ch363::Commission,2700,1)||!go363(69)||!sign363(Ch363::Reassign,0)||
               !sign363(Ch363::Rent,0)||!sign363(Ch363::BuyLot,1)||!sign363(Ch363::ClearLot,0)||
               !sign363(Ch363::Expand,0)||!sign363(Ch363::Deposit,75)||!sign363(Ch363::Withdraw,45))return false;
        }else if(phase363==2||phase363==3){
            if(!sign363(Ch363::Release,0)||!sign363(Ch363::Commission,2700))return false;
        }
        if(!go363(until363))return false;
        const FString encoded363=FWayfarerSaveStore::Encode(trial363.Data());
        stage363=FWayfarerSaveStore::Decode(encoded363);
        if(!stage363||!FWayfarerSession::Valid(stage363)||!measure363(key363))return false;
        if(until363==232)Set(probe363,"career",encoded363);
        return true;
    };
    const bool worked363=I(St,"credits")==7247&&I(M(M(St,"economy"),"district"),"shift")==68&&
        run363(1,70,"moving")&&run363(0,120,"part")&&run363(0,155,"one")&&
        run363(2,170,"sixteen")&&run363(0,173,"seventeen")&&run363(0,195,"two")&&run363(3,232,"three");
    Set(probe363,"isolated",initial363==Json(St));
    Set(probe363,"ok",worked363);
    Packet->SetObjectField(TEXT("history363"),probe363);
}
