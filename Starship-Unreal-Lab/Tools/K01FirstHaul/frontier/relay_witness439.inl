// T0042. Observer only. Six detached, deterministic careers. No profile writes.
// Resolve the market with its own clock. Positioning is a test fixture only.
if(Op==TEXT("state")&&Arg==TEXT("relay439")){
    const auto trace439=Make();
    const FString unchanged439=Json(St);
    auto test439=[](int mode439)->Map{
        using Flight439=FWayfarerSession;
        const auto result439=Make();
        bool durable439=true;
        auto sink439=[&](const Map&){return durable439;};
        auto draw439=[](int32,int32 hi439){return hi439-1;};
        Flight439 run439(Flight439::Initial(),sink439,draw439);
        auto E439=[&](){return M(run439.Data(),"economy");};
        auto stock439=[&](){return M(M(E439(),"dispatch"),"observe");};
        auto check439=[&](const char* label439,bool ok439){
            if(!ok439)Set(result439,"failed",label439);
            return ok439;
        };
        auto stamp439=[&](const char* label439){
            const auto current439=run439.Data();
            const auto rack439=stock439();
            const auto dock439=M(M(E439(),"stocks"),"relay");
            const auto status439=Make({{"bins",Clone(rack439)},{"net",I(current439,"credits")},
                {"count",A(current439,"paid").Num()},{"shifts",WFEconomy::WatchShifts(E439())},
                {"pending",WFEconomy::DueFreight(current439)},{"depot",Clone(dock439)},
                {"now",I(M(E439(),"district"),"shift")}});
            Set(result439,label439,status439);
        };
        auto step439=[&](int by439){
            const int turn439=I(M(E439(),"district"),"shift")+by439;
            run439.WorkDistrict(double(by439)*WFEconomy::ShiftDuration());
            return I(M(E439(),"district"),"shift")==turn439&&run439.IsValid();
        };
        if(!check439("arrival",run439.IsValid()&&run439.Act(TEXT("accept")).Ok&&run439.Act(TEXT("load")).Ok&&
            FrontierCases::position(run439,TEXT("relay"))&&run439.Dock()==TEXT("relay")&&run439.IsValid()))return result439;
        if(!check439("watch",step439(mode439==3?9:3)))return result439;
        stamp439("initial");
        if(mode439!=0){
            if(!check439("bill",run439.Act(TEXT("deliver")).Ok&&I(run439.Data(),"credits")==1130&&
                !run439.Act(TEXT("deliver")).Ok&&I(stock439(),"own")==0))return result439;
            stamp439("paid");
            const auto keep439=Json(run439.Data());
            const auto offers439=run439.BerthQuotes();
            durable439=false;
            const bool rejected439=!run439.PostFreight(8);
            durable439=true;
            if(!check439("retry",rejected439&&offers439.Num()>0&&Json(run439.Data())==keep439))return result439;
            const int first439=mode439==5?4:8;
            if(!check439("rack",run439.PostFreight(first439)&&!run439.PostFreight(first439)&&
                I(stock439(),"own")==first439&&run439.IsValid()))return result439;
            stamp439("piece");
            if(mode439>=4){
                if(!check439("arrival-gap",step439(6)))return result439;
                stamp439("between");
                auto altered439=Clone(run439.Data());
                const auto rows439=A(M(altered439,"economy"),"ledger");
                const auto last439=rows439.Last()->AsObject();
                if(!check439("offset",I(last439,"watch_posted")==first439&&I(last439,"count")==1))return result439;
                Set(last439,"watch_posted",12-first439);
                if(!check439("wrong-offset",!Flight439::Valid(altered439)))return result439;
                if(!check439("resume",step439(1)))return result439;
            }
            if(mode439>1){
                if(!check439("end",run439.PostFreight(12)&&!run439.PostFreight(12)&&
                    WFEconomy::DueFreight(run439.Data())==0&&run439.IsValid()))return result439;
                stamp439("stored");
                const auto receipt439=Clone(E439());
                if(!check439("redock",run439.Act(TEXT("next")).Ok&&run439.SaveFlight(Clone(M(run439.Data(),"flight")))&&
                   FrontierCases::position(run439,TEXT("relay"))&&Equal(V(E439()).Data,V(receipt439).Data)&&
                   I(run439.Data(),"credits")==1130&&A(run439.Data(),"paid").Num()==1))return result439;
                if(!check439("use",step439(6)))return result439;
                stamp439("used");
            }
        }
        auto coded439=FWayfarerSaveStore::Encode(run439.Data());
        auto reply439=FWayfarerSaveStore::Decode(coded439);
        if(!check439("reload",reply439&&Flight439::Valid(reply439)&&
            Equal(Get(reply439,"economy"),Get(run439.Data(),"economy"))))return result439;
        // Reconcile with the same statement the player opens in their ledger.
        ZGHistory363::Archive report439;
        report439.Intake.Open=true;
        if(!check439("statement",WFEconomy::Statement363(reply439,report439)))return result439;
        List receipts439;
        int us439=0,others439=0;
        for(const auto& row439:report439.Intake.List){
            if(row439.Site!=TEXT("relay")||row439.Item!=TEXT("watch"))continue;
            const auto& record439=row439.Receipt;
            if(row439.Who==ZGIntake434::Pilot)us439+=record439.Received;
            else if(row439.Who==ZGIntake434::Shuttle)others439+=record439.Received;
            else return result439;
            receipts439.Add(V(Make({{"ticket",row439.Ticket},{"turn",row439.Turn},
                {"from",record439.Before},{"through",record439.After},{"units",record439.Received}})).Data);
        }
        if(!check439("attribution",us439==I(stock439(),"own")&&others439==I(stock439(),"feeder")&&
            report439.Intake.Totals.FindRef(TEXT("BR-001"))==us439))return result439;
        Set(result439,"intake",receipts439);
        Set(result439,"records",A(E439(),"ledger"));
        Set(result439,"ok",true);
        return result439;
    };
    List cases439;
    for(int choice439=0;choice439<6;++choice439)cases439.Add(V(test439(choice439)).Data);
    Set(trace439,"cases",cases439);
    Set(trace439,"detached",unchanged439==Json(St));
    Packet->SetObjectField(TEXT("relay439"),trace439);
}
